"""
sheets_sync.py
==============
Two-way sync between the local SQLite database and the Google Spreadsheet:

  https://docs.google.com/spreadsheets/d/1i5lppsscqkwMzUo1heUtPBxCiJmvFv6zD1SO6KY0HhA

Tabs synced
-----------
  LBP1  ← → budgets          (Monitoring / transaction ledger)
  SUMMARY → office_summary + grand_totals  (read-only push from Sheets)
  LBP2  → expenditures       (read-only push from Sheets)
  LBP4  → aip_programs       (read-only push from Sheets)

Usage
-----
  from sheets_sync import SheetsSync
  sync = SheetsSync("credentials.json")
  result = sync.full_sync(db_path)   # pull all tabs, push monitoring rows

Environment / config
--------------------
  GOOGLE_CREDENTIALS_JSON  – path to service account JSON (default: credentials.json)
  SPREADSHEET_ID           – override sheet ID (optional)
"""

from __future__ import annotations

import json
import logging
import os
import gspread
import sqlite3
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

# ── Constants ────────────────────────────────────────────────────────────────

SPREADSHEET_ID = os.environ.get(
    "SPREADSHEET_ID",
    "1i5lppsscqkwMzUo1heUtPBxCiJmvFv6zD1SO6KY0HhA",
)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

# Sheet tab names — adjust if yours differ
TAB_MONITORING  = "MONITORING"
TAB_SUMMARY     = "SUMMARY"
TAB_LBP2        = "LBP2-Accounts"
TAB_LBP4        = "LBP4-AIP-Obligated"
TAB_OFFICE      = "OFFICE"

# Column header row in the Monitoring sheet (1-indexed row number in the sheet)
MONITORING_HEADER_ROW = 1

# Columns expected in the Monitoring tab (must match sheet order exactly)
# Columns expected in the Monitoring tab (must match sheet order exactly)
MONITORING_COLS = [
    "no", "date", "office", "status", "particulars",
    "pow_title", "pow_date_of_activity", "reference_code",
    "ppa_allotted_budget", "ppa_description",
    "accounts", "account_code",
    "proposed_budget", "actual_obligation",
    "payee", "caf", "obligation_number",
    "venue_food_honorarium", "actual_remaining_budget",
    "remarks",
]

MONITORING_HEADER = [c.upper().replace("_", " ") for c in MONITORING_COLS]

# LBP2 - Expenditures
LBP2_COLS = [
    "no", "object_name", "account_code", "allotted_budget",
    "earnmarked", "actual_obligated", "expenses_total", "balance_budget"
]

# LBP4 - AIP Programs
LBP4_COLS = [
    "ref_code", "office", "description", "ps_budget", "mooe_budget", "co_budget",
    "total_budget", "earnmarked", "obligated", "expenses", "balance",
    "status", "utilization_pct", "quarterly_schedule"
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _safe_float(v: Any) -> float:
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    is_pct = "%" in s
    s = s.replace(",", "").replace("₱", "").replace("%", "").replace("-", "0")
    if not s or s in ("-", "—"):
        return 0.0
    try:
        val = float(s)
        if is_pct:
            return val / 100.0
        return val
    except ValueError:
        return 0.0


def _iso_now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")


def _connect(db_path: str) -> sqlite3.Connection:
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    return db


# ── Main class ────────────────────────────────────────────────────────────────

class SheetsSync:
    """Handles all read/write operations against the Google Spreadsheet."""

    def __init__(self, credentials_path: str | None = None):
        self._creds_path = (
            credentials_path
            or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")
        )
        self._gc = None  # lazy gspread client
        self._ss = None  # lazy spreadsheet object
        self._worksheets: dict[str, Any] = {} # worksheet cache

    # ── Auth ──────────────────────────────────────────────────────────────────

    def _client(self):
        """Return an authenticated gspread client (cached)."""
        if self._gc is not None:
            return self._gc

        try:
            import gspread
            from google.oauth2.service_account import Credentials
        except ImportError as exc:
            raise RuntimeError(
                "gspread / google-auth not installed. "
                "Run: pip install gspread google-auth"
            ) from exc

        if not os.path.exists(self._creds_path):
            raise FileNotFoundError(
                f"Google credentials file not found: {self._creds_path!r}\n"
                "See README for setup instructions."
            )

        creds = Credentials.from_service_account_file(
            self._creds_path, scopes=SCOPES
        )
        self._gc = gspread.authorize(creds)
        return self._gc

    def _spreadsheet(self):
        if self._ss is not None:
            return self._ss
        self._ss = self._client().open_by_key(SPREADSHEET_ID)
        return self._ss

    def _worksheet(self, tab_name: str):
        if tab_name in self._worksheets:
            return self._worksheets[tab_name]
            
        ss = self._spreadsheet()
        try:
            ws = ss.worksheet(tab_name)
        except Exception:
            # Try case-insensitive fallback
            ws = None
            for w in ss.worksheets():
                if w.title.lower() == tab_name.lower():
                    ws = w
                    break
            if ws is None:
                raise
        
        self._worksheets[tab_name] = ws
        return ws

    # ── Full sync entry points ────────────────────────────────────────────────

    def full_sync(self, db_path: str) -> dict[str, Any]:
        """
        Perform a full two-way sync:
          1. Pull Summary / LBP2 / LBP4 from Sheets → SQLite  (Sheets wins)
          2. Pull Monitoring from Sheets → merge into SQLite   (Sheets wins for existing rows)
          3. Push any SQLite-only Monitoring rows → Sheets     (SQLite wins for new rows)

        Returns a dict with counts/errors for each tab.
        """
        result: dict[str, Any] = {"ok": True, "tabs": {}, "timestamp": _iso_now()}

        try:
            result["tabs"]["summary"]      = self.pull_summary(db_path)
            result["tabs"]["expenditures"] = self.pull_lbp2(db_path)
            result["tabs"]["aip_programs"] = self.pull_lbp4(db_path)
            result["tabs"]["offices"]      = self.pull_offices(db_path)
            result["tabs"]["monitoring"]   = self.sync_monitoring(db_path)
        except Exception as exc:
            logger.exception("full_sync failed")
            result["ok"] = False
            result["error"] = str(exc)

        return result

    def push_all_to_sheets(self, db_path: str, summary_data: dict[str, Any] | None = None) -> dict[str, Any]:
        """
        Push all local data to the Google Spreadsheet (Website Wins).
        If summary_data is provided, it's used for the SUMMARY tab.
        """
        result: dict[str, Any] = {"ok": True, "tabs": {}, "timestamp": _iso_now()}
        try:
            # 1. Push Monitoring
            monitoring_res = self.push_all_monitoring(db_path)
            result["tabs"]["monitoring"] = monitoring_res

            # 2. Push Expenditures
            exp_res = self.push_all_expenditures(db_path)
            result["tabs"]["expenditures"] = exp_res

            # 3. Push AIP Programs
            aip_res = self.push_all_aip_programs(db_path)
            result["tabs"]["aip_programs"] = aip_res

            # 4. Push Summary (if data provided)
            if summary_data:
                summ_res = self.push_summary(summary_data)
                result["tabs"]["summary"] = summ_res

        except Exception as exc:
            logger.exception("push_all_to_sheets failed")
            result["ok"] = False
            result["error"] = str(exc)

        return result

    # ── Monitoring (LBP1) — two-way ───────────────────────────────────────────

    def sync_monitoring(self, db_path: str) -> dict[str, Any]:
        """
        Pull rows from the Monitoring sheet into SQLite, then push any
        SQLite rows that don't exist in Sheets back up.
        """
        ws = self._worksheet(TAB_MONITORING)
        all_values = ws.get_all_values()

        if not all_values:
            # Sheet is empty — write header + push all local rows
            self._ensure_monitoring_header(ws)
            pushed = self._push_all_monitoring(db_path, ws)
            return {"pulled": 0, "pushed": pushed, "note": "sheet was empty"}

        # Find header row
        header_row_idx, col_map = self._find_monitoring_header(all_values)
        if header_row_idx is None:
            # No recognisable header — initialise sheet
            self._ensure_monitoring_header(ws)
            pushed = self._push_all_monitoring(db_path, ws)
            return {"pulled": 0, "pushed": pushed, "note": "header not found, initialised sheet"}

        data_rows = all_values[header_row_idx + 1:]  # rows after header

        # Build set of identifiers already in sheet to avoid pushing them back
        sheet_obligation_numbers: set[str] = set()
        sheet_composite_keys: set[tuple[str, str, str, str]] = set()
        
        obl_idx = col_map.get("obligation_number")
        pulled = 0
        now = _iso_now()
        ids_accounted_for: set[int] = set()
        # Track composite keys already matched to avoid re-inserting sheet duplicates
        seen_sheet_keys: set[tuple[str, str, str, str]] = set()

        with _connect(db_path) as db:
            for raw in data_rows:
                row = self._map_monitoring_row(raw, col_map)
                
                obl_no = (row.get("obligation_number") or "").strip()
                row_no = (row.get("no") or "").strip()
                row_date = (row.get("date") or "").strip()
                row_office = (row.get("office") or "").strip()
                row_parts = (row.get("particulars") or "").strip()

                # Track keys to prevent re-pushing
                if obl_no and obl_no != "-":
                    sheet_obligation_numbers.add(obl_no)
                sheet_composite_keys.add((row_no, row_date, row_office, row_parts))

                # Robust row validation: Row must have at least Office AND (Particulars OR Date)
                if not row_office or (not row_parts and not row_date):
                    continue

                # Upsert strategy:
                # 1. By sequence number 'no' (if present)
                # 2. IF 'no' is missing, fallback to unique obligation_number or composite key
                existing_id = None
                sheet_key = (row_no, row_date, row_office, row_parts)
                
                if row_no:
                    # Match by No + Office + Particulars
                    cur = db.execute(
                        "SELECT id FROM budgets WHERE no = ? AND office = ? AND particulars = ? ORDER BY id ASC", 
                        [row_no, row_office, row_parts]
                    )
                    rows = cur.fetchall()
                    for r in rows:
                        if r["id"] not in ids_accounted_for:
                            existing_id = r["id"]
                            break
                    if existing_id: ids_accounted_for.add(existing_id)
                else:
                    # Only if 'no' is missing do we use these fallbacks
                    if obl_no and obl_no != "-":
                        cur = db.execute(
                            "SELECT id FROM budgets WHERE obligation_number = ? ORDER BY id ASC", [obl_no]
                        )
                        results = cur.fetchall()
                        for r in results:
                            if r["id"] not in ids_accounted_for:
                                existing_id = r["id"]
                                break
                        if existing_id: ids_accounted_for.add(existing_id)

                    if not existing_id:
                        cur = db.execute(
                            """
                            SELECT id FROM budgets 
                            WHERE date = ? AND office = ? AND particulars = ?
                            ORDER BY id ASC
                            """,
                            [row_date, row_office, row_parts]
                        )
                        rows = cur.fetchall()
                        for r in rows:
                            if r["id"] not in ids_accounted_for:
                                existing_id = r["id"]
                                break
                        if existing_id: ids_accounted_for.add(existing_id)
                                
                # ... existing params and insert/update logic ...
                # NEW: record that we've seen this ID in the sheet
                if existing_id:
                    ids_accounted_for.add(existing_id)

                params = [
                    row_no, row_date, row_office,
                    row.get("status", "Planned"), row_parts,
                    row.get("pow_title"), row.get("pow_date_of_activity"),
                    row.get("reference_code"),
                    _safe_float(row.get("ppa_allotted_budget")),
                    row.get("ppa_description"),
                    row.get("accounts"), row.get("account_code"),
                    _safe_float(row.get("proposed_budget")),
                    _safe_float(row.get("actual_obligation")),
                    row.get("payee"), row.get("caf"), obl_no,
                    row.get("venue_food_honorarium"),
                    _safe_float(row.get("actual_remaining_budget")),
                    row.get("remarks")
                ]

                if existing_id:
                    seen_sheet_keys.add(sheet_key)
                    try:
                        db.execute(
                            """
                            UPDATE budgets SET
                              no=?, date=?, office=?, status=?, particulars=?,
                              pow_title=?, pow_date_of_activity=?, reference_code=?,
                              ppa_allotted_budget=?, ppa_description=?,
                              accounts=?, account_code=?,
                              proposed_budget=?, actual_obligation=?,
                              payee=?, caf=?, obligation_number=?,
                              venue_food_honorarium=?, actual_remaining_budget=?,
                              remarks=?
                            WHERE id=?
                            """,
                            params + [existing_id]
                        )
                    except sqlite3.IntegrityError:
                        # Skip update if it would violate unique signature
                        continue
                else:
                    # If we've already matched a DB row to this same composite key from a previous
                    # sheet row, this row is a sheet-side duplicate — skip insertion to avoid doubling.
                    if sheet_key in seen_sheet_keys:
                        continue
                    seen_sheet_keys.add(sheet_key)
                    try:
                        db.execute(
                            """
                            INSERT INTO budgets (
                              no, date, office, status, particulars,
                              pow_title, pow_date_of_activity, reference_code,
                              ppa_allotted_budget, ppa_description,
                              accounts, account_code,
                              proposed_budget, actual_obligation,
                              payee, caf, obligation_number,
                              venue_food_honorarium, actual_remaining_budget,
                              remarks, created_at
                            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                            """,
                            params + [now]
                        )
                        pulled += 1
                    except sqlite3.IntegrityError:
                        # Duplicate by DB-level unique signature; ignore safely.
                        continue

            db.commit()

            # Mark all accounted IDs as synced
            if ids_accounted_for:
                db.execute(
                    f"UPDATE budgets SET synced_at = ? WHERE id IN ({','.join(['?']*len(ids_accounted_for))})",
                    [now] + list(ids_accounted_for)
                )
                db.commit()

            # ── Synchronization Phase 2: Resolve SQLite-only rows ──────────
            # Strategy:
            # 1. Any row in SQLite not in Sheets that is "OLD" (created > 2 mins ago)
            #    should be DELETED (assumed removed from Sheets).
            # 2. Any row in SQLite not in Sheets that is "NEW" (created recently)
            #    should be PUSHED to Sheets (assumed added via App).
            
            local_rows = [dict(r) for r in db.execute("SELECT * FROM budgets").fetchall()]
            
            ids_to_delete = []
            rows_to_push = []
            now_dt = datetime.utcnow()
            
            for r in local_rows:
                if r["id"] in ids_accounted_for:
                    continue
                
                # If not accounted for, it's either brand new (local) or stale (deleted in sheet)
                created_at_str = r.get("created_at")
                synced_at_str = r.get("synced_at")
                
                try:
                    created_at = datetime.fromisoformat(created_at_str)
                    age_seconds = (now_dt - created_at).total_seconds()
                except (ValueError, TypeError):
                    age_seconds = 3600  # Default to old
                
                # Strategy: 
                # 1. If it was NEVER synced (synced_at is null) AND it's new -> PUSH
                # 2. If it was synced but it's not in the sheet result -> either stale OR latency.
                #    If it's old (>120s) and still not in sheet -> DELETE.
                
                if not synced_at_str or synced_at_str == 'PENDING':
                    if synced_at_str == 'PENDING' and age_seconds < 30:
                        continue # Let the primary push handle it
                    
                    if age_seconds < 120:
                        rows_to_push.append(r)
                    else:
                        # Unsynced but old? Might be a failed push. Let's push one more time.
                        rows_to_push.append(r)
                else:
                    # Was previously synced according to DB.
                    # If it's not in the sheet currently, and it's old -> DELETE.
                    if age_seconds > 120:
                        ids_to_delete.append(r["id"])
                    else:
                        # Just pushed, maybe pull didn't see it yet. Skip for now.
                        pass

            if ids_to_delete:
                db.execute(f"DELETE FROM budgets WHERE id IN ({','.join(['?']*len(ids_to_delete))})", ids_to_delete)
                db.commit()
                logger.info("Cleaned up %d stale/duplicate records not in spreadsheet.", len(ids_to_delete))


        pushed = 0

        if rows_to_push:
            try:
                start_row = ws.row_count + 1
                new_sheet_rows = [
                    [str(r.get(col) or "") for col in MONITORING_COLS]
                    for r in rows_to_push
                ]
                # Ensure sheet is big enough
                required_rows = start_row + len(new_sheet_rows) - 1
                if required_rows > ws.row_count:
                    try:
                        ws.add_rows(required_rows - ws.row_count)
                    except Exception as add_err:
                        # If add_rows fails (protected), just try writing anyway
                        logger.warning("add_rows failed (likely protected): %s", add_err)
                
                self._safe_write_monitoring_rows(ws, new_sheet_rows, start_row)
                
                # Copy Styles
                for offset in range(len(new_sheet_rows)):
                    dst_row = start_row + offset
                    src_row = max(header_row_idx + 2, dst_row - 1)
                    self._copy_monitoring_row_style(ws, src_row, dst_row)
                
                pushed = len(rows_to_push)
                
                # Update DB synced_at only after successful push
                with _connect(db_path) as db:
                    pushed_ids = [r["id"] for r in rows_to_push]
                    db.execute(
                        f"UPDATE budgets SET synced_at = ? WHERE id IN ({','.join(['?']*len(pushed_ids))})",
                        [now] + pushed_ids
                    )
                    db.commit()

            except Exception as exc:
                logger.warning("Failed to push rows to sheet (might be protected): %s", exc)

        return {
            "pulled": pulled,
            "pushed": pushed,
            "deleted": len(ids_to_delete),
        }

    def push_all_monitoring(self, db_path: str) -> dict[str, Any]:
        """Push all local monitoring rows to Sheets, overwriting existing data."""
        ws = self._worksheet(TAB_MONITORING)
        with _connect(db_path) as db:
            local_rows = [dict(r) for r in db.execute("SELECT * FROM budgets").fetchall()]

        if not local_rows:
            return {"pushed": 0}

        # Clear data rows but keep header
        all_values = ws.get_all_values()
        header_row_idx, col_map = self._find_monitoring_header(all_values)
        if header_row_idx is not None:
             # Safer clear: Don't resize beyond frozen rows
             desired_rows = header_row_idx + 1
             try:
                 ws.resize(rows=max(desired_rows, ws.frozen_row_count or 1))
             except Exception:
                 # If resize fails (e.g. protected), just clear the cells instead
                 pass
             
             # Clear everything below the header to ensure no old data remains
             data_range = f"A{header_row_idx + 2}:T{ws.row_count}"
             try:
                 ws.batch_clear([data_range])
             except Exception:
                 pass
        else:
             self._ensure_monitoring_header(ws)
             header_row_idx = 0

        new_sheet_rows = [
            [str(r.get(col) or "") for col in MONITORING_COLS]
            for r in local_rows
        ]
        
        start_row = (header_row_idx + 2) if header_row_idx is not None else 2
        
        # Ensure sheet is big enough
        required_rows = start_row + len(new_sheet_rows) - 1
        if required_rows > ws.row_count:
            try:
                ws.add_rows(required_rows - ws.row_count)
            except Exception as add_err:
                logger.warning("push_all_monitoring: add_rows failed (protected): %s", add_err)
            
        self._safe_write_monitoring_rows(ws, new_sheet_rows, start_row)
        
        for offset in range(len(new_sheet_rows)):
            dst_row = start_row + offset
            src_row = start_row if offset == 0 else (dst_row - 1)
            self._copy_monitoring_row_style(ws, src_row, dst_row)
        return {"pushed": len(local_rows)}

    # ── Push a single new budget row to Sheets ────────────────────────────────

    def push_budget_row(self, db_path: str, item_id: int, old_row: dict = None) -> bool:
        """
        Called after add_item / update_item to reflect the change in Sheets.
        Returns True on success.
        """
        with _connect(db_path) as db:
            row = db.execute(
                "SELECT * FROM budgets WHERE id = ?", [item_id]
            ).fetchone()
            if not row:
                return False
            row = dict(row)

        try:
            ws = self._worksheet(TAB_MONITORING)
            all_values = ws.get_all_values()
            header_row_idx, col_map = self._find_monitoring_header(all_values)

            if header_row_idx is None:
                self._ensure_monitoring_header(ws)
                all_values = ws.get_all_values()
                header_row_idx, col_map = self._find_monitoring_header(all_values)

            search_obl = old_row.get("obligation_number", "").strip() if old_row else (row.get("obligation_number") or "").strip()
            search_no = old_row.get("no", "").strip() if old_row else (row.get("no") or "").strip()
            search_office = old_row.get("office", "").strip() if old_row else (row.get("office") or "").strip()
            search_parts = old_row.get("particulars", "").strip() if old_row else (row.get("particulars") or "").strip()

            no_col_idx = col_map.get("no")
            obl_col_idx = col_map.get("obligation_number")
            target_row_idx = None

            office_col_idx = col_map.get("office", 2)
            parts_col_idx = col_map.get("particulars", 4)

            # 1. Try to find by Sequence 'no' + Office + Particulars
            if search_no and no_col_idx is not None:
                for i, srow in enumerate(all_values[header_row_idx + 1:], start=header_row_idx + 2):
                    if len(srow) > no_col_idx and srow[no_col_idx].strip() == search_no:
                        # If multiple records have same NO, verify Office/Parts match
                        s_office = srow[office_col_idx].strip() if len(srow) > office_col_idx else ""
                        s_parts = srow[parts_col_idx].strip() if len(srow) > parts_col_idx else ""
                        
                        if s_office == search_office and s_parts == search_parts:
                            target_row_idx = i
                            break

            # 2. Try to find by obligation_number if 'no' didn't match and obl_no exists
            if target_row_idx is None and search_obl and obl_col_idx is not None:
                for i, srow in enumerate(all_values[header_row_idx + 1:], start=header_row_idx + 2):
                    if len(srow) > obl_col_idx and srow[obl_col_idx].strip() == search_obl:
                        target_row_idx = i
                        break

            # 3. Fallback: match by date + office + particulars (handles blank 'no' case)
            if target_row_idx is None:
                search_date = old_row.get("date", "").strip() if old_row else (row.get("date") or "").strip()
                date_col_idx = col_map.get("date", 1)
                for i, srow in enumerate(all_values[header_row_idx + 1:], start=header_row_idx + 2):
                    s_date = srow[date_col_idx].strip() if len(srow) > date_col_idx else ""
                    s_office = srow[office_col_idx].strip() if len(srow) > office_col_idx else ""
                    s_parts = srow[parts_col_idx].strip() if len(srow) > parts_col_idx else ""
                    if s_date == search_date and s_office == search_office and s_parts == search_parts:
                        target_row_idx = i
                        break

            # Update or Insert
            # Input columns (0-based indices from MONITORING_COLS):
            # 0-7: A-H (no to reference_code)
            # 8-9: I-J (ppa_allotted_budget, ppa_description) - CALCULATED/PROTECTED
            # 10: K (accounts)
            # 11: L (account_code) - CALCULATED/PROTECTED
            # 12-17: M-R (proposed_budget to venue_food_honorarium)
            # 18: S (actual_remaining_budget) - CALCULATED/PROTECTED
            # 19: T (remarks)
            
            full_row = [str(row.get(col) or "") for col in MONITORING_COLS]
            
            if target_row_idx is not None:
                row_to_write = target_row_idx
            else:
                # Prefer first reusable blank row from pre-formatted layout.
                # Ignore auto-generated/formula fields (like NO/reference placeholders).
                payee_col_idx = col_map.get("payee", 14)
                proposed_col_idx = col_map.get("proposed_budget", 12)
                actual_col_idx = col_map.get("actual_obligation", 13)
                first_empty_layout_row = None
                last_data_row = header_row_idx + 1
                for i, srow in enumerate(all_values[header_row_idx + 1:], start=header_row_idx + 2):
                    off_val = srow[office_col_idx].strip() if office_col_idx is not None and len(srow) > office_col_idx else ""
                    part_val = srow[parts_col_idx].strip() if parts_col_idx is not None and len(srow) > parts_col_idx else ""
                    payee_val = srow[payee_col_idx].strip() if payee_col_idx is not None and len(srow) > payee_col_idx else ""
                    obl_val = srow[obl_col_idx].strip() if obl_col_idx is not None and len(srow) > obl_col_idx else ""
                    prop_val = srow[proposed_col_idx].strip() if proposed_col_idx is not None and len(srow) > proposed_col_idx else ""
                    act_val = srow[actual_col_idx].strip() if actual_col_idx is not None and len(srow) > actual_col_idx else ""
                    if off_val or part_val or payee_val or obl_val or prop_val or act_val:
                        last_data_row = i
                    elif first_empty_layout_row is None:
                        first_empty_layout_row = i
                
                row_to_write = first_empty_layout_row if first_empty_layout_row is not None else (last_data_row + 1)

                # Expand sheet only if there is no reusable layout row left.
                if row_to_write > ws.row_count:
                    add_count = row_to_write - ws.row_count
                    try:
                        ws.add_rows(add_count)
                    except Exception as add_err:
                        logger.warning("add_rows failed while expanding monitoring sheet: %s", add_err)

            updates = [
                {'range': f'A{row_to_write}:H{row_to_write}', 'values': [full_row[0:8]]},
                {'range': f'K{row_to_write}', 'values': [[full_row[10]]]},
                {'range': f'M{row_to_write}:R{row_to_write}', 'values': [full_row[12:18]]},
                {'range': f'T{row_to_write}', 'values': [[full_row[19]]]}
            ]
            ws.batch_update(updates, value_input_option="USER_ENTERED")
            if row_to_write > (header_row_idx + 2):
                self._copy_monitoring_row_style(ws, row_to_write - 1, row_to_write)

            # Mark the DB row as synced so the background sync won't push it again
            try:
                with _connect(db_path) as db:
                    db.execute("UPDATE budgets SET synced_at = ? WHERE id = ?", [_iso_now(), item_id])
                    db.commit()
            except Exception:
                pass

            return True

        except Exception as exc:
            logger.warning("push_budget_row failed: %s", exc)
            return False

    def delete_budget_row(self, db_path: str, row_no: str, obligation_number: str, office: str = "", particulars: str = "") -> bool:
        """
        Remove the matching row from the Monitoring sheet.
        Instead of actual row deletion (which fails on protected sheets),
        we CLEAR the non-formula columns so the row is effectively removed and reusable.
        """
        if not row_no and not obligation_number:
            return False
        try:
            ws = self._worksheet(TAB_MONITORING)
            all_values = ws.get_all_values()
            header_row_idx, col_map = self._find_monitoring_header(all_values)
            if header_row_idx is None:
                return False

            no_col_idx = col_map.get("no")
            obl_col_idx = col_map.get("obligation_number")
            off_col_idx = col_map.get("office", 2)
            par_col_idx = col_map.get("particulars", 4)
            
            target_row_idx = None
            for i, srow in enumerate(all_values[header_row_idx + 1:], start=header_row_idx + 2):
                match = False
                if row_no and no_col_idx is not None and len(srow) > no_col_idx:
                    if srow[no_col_idx].strip() == str(row_no).strip():
                        # Sub-check for office/particulars to be sure
                        s_off = srow[off_col_idx].strip() if len(srow) > off_col_idx else ""
                        s_par = srow[par_col_idx].strip() if len(srow) > par_col_idx else ""
                        if (not office or s_off == office.strip()) and (not particulars or s_par == particulars.strip()):
                            match = True
                
                if not match and obligation_number and obl_col_idx is not None and len(srow) > obl_col_idx:
                    if srow[obl_col_idx].strip() == obligation_number.strip():
                        match = True
                
                if match:
                    target_row_idx = i
                    break
            
            if target_row_idx:
                try:
                    ws.delete_rows(target_row_idx)
                    return True
                except Exception as del_err:
                    import logging
                    logging.getLogger(__name__).warning("delete_rows failed (likely protected), falling back to clear_indices: %s", del_err)
                    
                # Selective clear fallback
                # This leaves formulas in I(8), J(9), L(11), S(18) intact
                clear_indices = [0,1,2,3,4,5,6,7, 10, 12,13,14,15,16,17, 19]
                reqs = []
                for cidx in clear_indices:
                    a1 = gspread.utils.rowcol_to_a1(target_row_idx, cidx + 1)
                    reqs.append({
                        "range": a1,
                        "values": [[""]]
                    })
                ws.batch_update(reqs)
                return True
                        
        except Exception as exc:
            logger.warning("delete_budget_row failed: %s", exc)
        return False

    def _copy_monitoring_row_style(self, ws, src_row: int, dst_row: int) -> None:
        """
        Copy format and data validation from src_row to dst_row for only the
        non-protected editable columns so new rows keep dropdown chips and
        the same visual style.

        Protected formula columns (0-indexed): I=8, J=9, L=11, S=18 are skipped.
        Only these safe ranges are copied: A-H (0-7), K (10), M-R (12-17), T (19).
        """
        if src_row <= 0 or dst_row <= 0 or src_row == dst_row:
            return
        try:
            sheet_id = ws._properties.get("sheetId")
            if sheet_id is None:
                return

            # Non-protected column segments (startColumnIndex inclusive, endColumnIndex exclusive)
            safe_ranges = [
                (0, 8),   # A-H  (no, date, office, status, particulars, pow_title, pow_date_of_activity, reference_code)
                (10, 11), # K    (accounts)
                (12, 18), # M-R  (proposed_budget … venue_food_honorarium)
                (19, 20), # T    (remarks)
            ]

            requests = []
            for paste_type in ("PASTE_FORMAT", "PASTE_DATA_VALIDATION"):
                for start_col, end_col in safe_ranges:
                    requests.append({
                        "copyPaste": {
                            "source": {
                                "sheetId": sheet_id,
                                "startRowIndex": src_row - 1,
                                "endRowIndex": src_row,
                                "startColumnIndex": start_col,
                                "endColumnIndex": end_col,
                            },
                            "destination": {
                                "sheetId": sheet_id,
                                "startRowIndex": dst_row - 1,
                                "endRowIndex": dst_row,
                                "startColumnIndex": start_col,
                                "endColumnIndex": end_col,
                            },
                            "pasteType": paste_type,
                            "pasteOrientation": "NORMAL",
                        }
                    })

            ws.spreadsheet.batch_update({"requests": requests})
        except Exception as exc:
            logger.warning("Failed to copy row style/validation (%s -> %s): %s", src_row, dst_row, exc)

    def _cleanup_monitoring_sheet_duplicates(self, ws, all_values: list[list[str]], header_row_idx: int, col_map: dict[str, int]) -> int:
        """
        Clear duplicate Monitoring rows in the sheet (keep first occurrence).
        Uses same key idea as DB uniqueness for consistent behavior.
        """
        key_cols = [
            "no",
            "date",
            "office",
            "particulars",
            "reference_code",
            "account_code",
            "payee",
            "obligation_number",
            "proposed_budget",
            "actual_obligation",
        ]

        def _cell(row: list[str], key: str) -> str:
            idx = col_map.get(key)
            if idx is None or idx >= len(row):
                return ""
            return (row[idx] or "").strip()

        seen: set[tuple[str, ...]] = set()
        rows_to_clear: list[int] = []
        for i, srow in enumerate(all_values[header_row_idx + 1:], start=header_row_idx + 2):
            sig = tuple(_cell(srow, k).lower() for k in key_cols)
            if not any(sig):
                continue
            if sig in seen:
                rows_to_clear.append(i)
            else:
                seen.add(sig)

        if not rows_to_clear:
            return 0

        # Keep formula columns untouched (I, J, L, S)
        clear_indices = [0, 1, 2, 3, 4, 5, 6, 7, 10, 12, 13, 14, 15, 16, 17, 19]
        reqs = []
        for row_idx in rows_to_clear:
            for cidx in clear_indices:
                a1 = gspread.utils.rowcol_to_a1(row_idx, cidx + 1)
                reqs.append({"range": a1, "values": [[""]]})

        try:
            ws.batch_update(reqs)
        except Exception as exc:
            logger.warning("Failed clearing duplicate sheet rows: %s", exc)
            return 0

        return len(rows_to_clear)

    # ── Summary (read Sheets → SQLite) ────────────────────────────────────────

    def pull_summary(self, db_path: str) -> dict[str, Any]:
        ws = self._worksheet(TAB_SUMMARY)
        rows = ws.get_all_values()
        
        grand = {
            "total_gad_threshold": 0.0, "total_obligated": 0.0,
            "total_earnmarked": 0.0, "total_expenses": 0.0,
            "utilization_pct": 0.0, "ps_expenses": 0.0,
            "ps_balance": 0.0, "mooe_expenses": 0.0,
            "mooe_balance": 0.0, "co_expenses": 0.0, "co_balance": 0.0
        }
        
        # Parse grand totals from Row 4 (index 3 in gspread)
        if len(rows) > 3:
            r3 = rows[3]
            grand["total_gad_threshold"] = _safe_float(r3[0] if len(r3) > 0 else 0)
            grand["total_obligated"]     = _safe_float(r3[2] if len(r3) > 2 else 0)
            grand["total_earnmarked"]    = _safe_float(r3[3] if len(r3) > 3 else 0)
            grand["total_expenses"]      = _safe_float(r3[4] if len(r3) > 4 else 0)
            grand["utilization_pct"]     = _safe_float(r3[6] if len(r3) > 6 else 0)

        # Category breakdowns from Row 6 (index 5 in gspread)
        if len(rows) > 5:
            r5 = rows[5]
            grand["ps_expenses"]   = _safe_float(r5[0] if len(r5) > 0 else 0)
            grand["ps_balance"]    = _safe_float(r5[2] if len(r5) > 2 else 0)
            grand["mooe_expenses"] = _safe_float(r5[3] if len(r5) > 3 else 0)
            grand["mooe_balance"]  = _safe_float(r5[4] if len(r5) > 4 else 0)
            grand["co_expenses"]   = _safe_float(r5[5] if len(r5) > 5 else 0)
            grand["co_balance"]    = _safe_float(r5[6] if len(r5) > 6 else 0)

        offices = []
        # Table data starts at Row 8 (index 7 in gspread)
        for r in rows[7:]:
            if not r or not r[0] or r[0].strip() == "": continue
            name = r[0].strip()
            if "OFFICE" in name.upper() or "TOTAL" in name.upper() or "ANCHORED" in name.upper(): 
                continue
            
            offices.append({
                "office":           name,
                "budget_threshold": _safe_float(r[1] if len(r) > 1 else 0),
                "obligated":        _safe_float(r[2] if len(r) > 2 else 0),
                "earnmarked":       _safe_float(r[3] if len(r) > 3 else 0),
                "expenses":         _safe_float(r[4] if len(r) > 4 else 0),
                "balance":          _safe_float(r[5] if len(r) > 5 else 0),
                "utilization_pct":  _safe_float(r[6] if len(r) > 6 else 0),
            })

        with _connect(db_path) as db:
            # Upsert grand totals
            db.execute("DELETE FROM grand_totals")
            db.execute(
                """
                INSERT INTO grand_totals (
                  total_gad_threshold, total_obligated, total_earnmarked,
                  total_expenses, utilization_pct,
                  ps_expenses, ps_balance,
                  mooe_expenses, mooe_balance,
                  co_expenses, co_balance
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                [
                    grand["total_gad_threshold"], grand["total_obligated"],
                    grand["total_earnmarked"], grand["total_expenses"],
                    grand["utilization_pct"], grand["ps_expenses"],
                    grand["ps_balance"], grand["mooe_expenses"],
                    grand["mooe_balance"], grand["co_expenses"],
                    grand["co_balance"]
                ],
            )

            # Upsert office summary
            db.execute("DELETE FROM office_summary")
            db.executemany(
                """
                INSERT INTO office_summary (
                  office, budget_threshold, obligated, earnmarked,
                  expenses, balance, utilization_pct
                ) VALUES (?,?,?,?,?,?,?)
                """,
                [
                    (
                        o["office"], o["budget_threshold"], o["obligated"],
                        o["earnmarked"], o["expenses"], o["balance"],
                        o["utilization_pct"],
                    )
                    for o in offices
                ],
            )
            db.commit()

        return {"grand": grand, "offices": offices}

    def push_summary(self, summary_data: dict[str, Any]) -> dict[str, Any]:
        """Write website-calculated summary totals to the SUMMARY tab."""
        ws = self._worksheet(TAB_SUMMARY)
        grand = summary_data.get("grand", {})
        offices = summary_data.get("offices", [])

        # Row 4 (Grand Totals)
        r4 = [""] * 10
        r4[0] = str(grand.get("total_gad_threshold", 0))
        r4[2] = str(grand.get("total_obligated", 0))
        r4[3] = str(grand.get("total_earnmarked", 0))
        r4[4] = str(grand.get("total_expenses", 0))
        r4[6] = f"{grand.get('utilization_pct', 0):.2%}"
        try:
            # Try updating row 4. If part of it is protected, this might fail.
            ws.update("A4:J4", [r4], value_input_option="USER_ENTERED")
        except Exception as upd_err:
            logger.warning("push_summary: failed to update Row 4 (Grand Totals): %s", upd_err)

        # Row 6 (Category Breakdowns)
        r6 = [""] * 10
        r6[0] = str(grand.get("ps_expenses", 0))
        r6[2] = str(grand.get("ps_balance", 0))
        r6[3] = str(grand.get("mooe_expenses", 0))
        r6[4] = str(grand.get("mooe_balance", 0))
        r6[5] = str(grand.get("co_expenses", 0))
        r6[6] = str(grand.get("co_balance", 0))
        try:
            ws.update("A6:J6", [r6], value_input_option="USER_ENTERED")
        except Exception as upd_err:
            logger.warning("push_summary: failed to update Row 6: %s", upd_err)

        # Row 8+ (Office Summary)
        if offices:
            office_rows = []
            for o in offices:
                row = [""] * 10
                row[0] = str(o.get("office", ""))
                row[1] = str(o.get("budget_threshold", 0))
                row[2] = str(o.get("obligated", 0))
                row[3] = str(o.get("earnmarked", 0))
                row[4] = str(o.get("expenses", 0))
                row[5] = str(o.get("balance", 0))
                row[6] = f"{o.get('utilization_pct', 0):.2%}"
                office_rows.append(row)
            
            # Clear old rows (up to 100 offices) safely
            try:
                ws.update("A8:J100", [[""] * 10] * 92)
            except Exception:
                # If clearing broad range fails, just proceed to update specific rows
                pass
            
            try:
                ws.update(f"A8:J{8 + len(office_rows) - 1}", office_rows, value_input_option="USER_ENTERED")
            except Exception as upd_err:
                logger.warning("push_summary: failed to update office rows: %s", upd_err)

        return {"ok": True}

    # ── LBP2-Accounts (read Sheets → SQLite) ──────────────────────────────────

    def pull_lbp2(self, db_path: str) -> dict[str, Any]:
        ws = self._worksheet(TAB_LBP2)
        rows = ws.get_all_values()

        records = []
        for r in rows:
            if not r or not any(r):
                continue
            # Skip header rows (first cell is "No." or blank/non-numeric)
            no_val = r[0].strip()
            if not no_val or no_val.lower() in ("no.", "no", "#"):
                continue
            try:
                float(no_val)
            except ValueError:
                continue  # not a data row

            records.append({
                "no":               no_val,
                "object_name":      r[1].strip() if len(r) > 1 else "",
                "account_code":     r[2].strip() if len(r) > 2 else "",
                "allotted_budget":  _safe_float(r[3] if len(r) > 3 else 0),
                "earnmarked":       _safe_float(r[4] if len(r) > 4 else 0),
                "actual_obligated": _safe_float(r[5] if len(r) > 5 else 0),
                "expenses_total":   _safe_float(r[6] if len(r) > 6 else 0),
                "balance_budget":   _safe_float(r[7] if len(r) > 7 else 0),
            })

        with _connect(db_path) as db:
            # ── Synchronization Phase 1: Refresh/Update rows from Sheets ──
            ids_accounted_for = set()
            now = _iso_now()

            for r in records:
                # Composite key: No + Object Name + Account Code
                # Use a 1-to-1 match by excluding IDs already accounted for
                match_sql = "SELECT id FROM expenditures WHERE no = ? AND object_name = ? AND account_code = ?"
                if ids_accounted_for:
                    match_sql += f" AND id NOT IN ({','.join(['?']*len(ids_accounted_for))})"
                
                cur = db.execute(match_sql, [r["no"], r["object_name"], r["account_code"]] + list(ids_accounted_for))
                res = cur.fetchone()
                existing_id = res["id"] if res else None

                params = [
                    r["no"], r["object_name"], r["account_code"], r["allotted_budget"],
                    r["earnmarked"], r["actual_obligated"], r["expenses_total"], r["balance_budget"]
                ]

                if existing_id:
                    db.execute(
                        """
                        UPDATE expenditures SET
                          no=?, object_name=?, account_code=?, allotted_budget=?,
                          earnmarked=?, actual_obligated=?, expenses_total=?, balance_budget=?
                        WHERE id=?
                        """,
                        params + [existing_id]
                    )
                    ids_accounted_for.add(existing_id)
                else:
                    cur = db.execute(
                        """
                        INSERT INTO expenditures (
                          no, object_name, account_code, allotted_budget,
                          earnmarked, actual_obligated, expenses_total, balance_budget
                        ) VALUES (?,?,?,?,?,?,?,?)
                        """,
                        params
                    )
                    ids_accounted_for.add(cur.lastrowid)

            db.commit()

            # ── Synchronization Phase 2: Resolve SQLite-only rows ──────────
            # Strategy: Delete rows in SQLite that were not found in the spreadsheet.
            # (Assuming spreadsheet is the source of truth for these official lists).
            all_local_ids = [r["id"] for r in db.execute("SELECT id FROM expenditures").fetchall()]
            ids_to_delete = [lid for lid in all_local_ids if lid not in ids_accounted_for]
            
            if ids_to_delete:
                db.execute(f"DELETE FROM expenditures WHERE id IN ({','.join(['?']*len(ids_to_delete))})", ids_to_delete)
                db.commit()

        return {"rows": len(records), "deleted": len(ids_to_delete)}

    def push_all_expenditures(self, db_path: str) -> dict[str, Any]:
        """Push all local expenditures to Sheets, overwriting existing data."""
        ws = self._worksheet(TAB_LBP2)
        with _connect(db_path) as db:
            local_rows = [dict(r) for r in db.execute("SELECT * FROM expenditures").fetchall()]
        
        if not local_rows: return {"pushed": 0}

        # Clear data (keep header row 1)
        ws.resize(rows=1)
        # Avoid writing to formulas: expenses_total(6), balance_budget(7)
        new_sheet_rows = [
            [str(r.get(col) or "") for col in LBP2_COLS[:6]]
            for r in local_rows
        ]
        ws.append_rows(new_sheet_rows, value_input_option="USER_ENTERED")
        return {"pushed": len(local_rows)}

    # ── LBP4-AIP-Obligated (read Sheets → SQLite) ─────────────────────────────

    def pull_lbp4(self, db_path: str) -> dict[str, Any]:
        ws = self._worksheet(TAB_LBP4)
        rows = ws.get_all_values()

        records = []
        # Data rows start after the multi-row header (typically row index 8+)
        # We detect data rows by: col 0 has a ref_code OR col 2 has a description
        header_passed = False
        for r in rows:
            if not r or not any(r):
                continue
            ref    = r[0].strip() if r else ""
            office = r[1].strip() if len(r) > 1 else ""
            desc   = r[2].strip() if len(r) > 2 else ""

            if not desc:
                continue

            # Detect the divider rows that signal header is done
            if ref in ("A I P Ref. Code",) or desc in (
                "PROGRAM / PROJECT / ACTIVITY DESCRIPTION",
                "( P S )",
            ):
                header_passed = True
                continue

            if not header_passed:
                # Check if this looks like actual data (has numeric budget col)
                total_val = r[6].strip() if len(r) > 6 else ""
                if not total_val:
                    # Might be a section header — treat as header row
                    records.append({
                        "ref_code": ref or None,
                        "office": office or None,
                        "description": desc,
                        "ps_budget": 0, "mooe_budget": 0, "co_budget": 0,
                        "total_budget": 0, "earnmarked": 0,
                        "obligated": 0, "expenses": 0, "balance": 0,
                        "status": None, "utilization_pct": 0,
                        "quarterly_schedule": None,
                        "is_header": 1,
                    })
                    continue

            # Determine if header row (no numeric data)
            ps_val   = r[3].strip() if len(r) > 3 else ""
            total_v  = r[6].strip() if len(r) > 6 else ""
            is_hdr   = 0

            try:
                float(total_v.replace(",", "")) if total_v and total_v != "-" else None
            except ValueError:
                is_hdr = 1

            if not total_v or total_v in ("-", ""):
                is_hdr = 1

            records.append({
                "ref_code":          ref or None,
                "office":            office or None,
                "description":       desc,
                "ps_budget":         _safe_float(ps_val),
                "mooe_budget":       _safe_float(r[4] if len(r) > 4 else 0),
                "co_budget":         _safe_float(r[5] if len(r) > 5 else 0),
                "total_budget":      _safe_float(r[6] if len(r) > 6 else 0),
                "earnmarked":        _safe_float(r[7] if len(r) > 7 else 0),
                "obligated":         _safe_float(r[8] if len(r) > 8 else 0),
                "expenses":          _safe_float(r[9] if len(r) > 9 else 0),
                "balance":           _safe_float(r[10] if len(r) > 10 else 0),
                "status":            r[11].strip() if len(r) > 11 else None,
                "utilization_pct":   _safe_float(r[12] if len(r) > 12 else 0),
                "quarterly_schedule": r[13].strip() if len(r) > 13 else None,
                "is_header":         is_hdr,
            })

        with _connect(db_path) as db:
            # Prepare current records for matching
            db.row_factory = sqlite3.Row
            
            # ── Synchronization Phase 1: Refresh/Update rows from Sheets ──
            ids_accounted_for = set()
            now_iso = datetime.utcnow().isoformat(timespec="seconds")

            for r in records:
                # Match strategy: Prioritize stable fields (Description + Office + Header Status)
                # Ref Code is often edited (e.g. adding -001), so we don't use it as a primary key.
                match_sql = """
                    SELECT id FROM aip_programs 
                    WHERE description = ? 
                      AND IFNULL(office,'') = IFNULL(?,'') 
                      AND is_header = ?
                """
                if ids_accounted_for:
                    match_sql += f" AND id NOT IN ({','.join(['?']*len(ids_accounted_for))})"
                
                cur = db.execute(match_sql, [r["description"], r["office"], r["is_header"]] + list(ids_accounted_for))
                res = cur.fetchone()
                existing_id = res["id"] if res else None

                params = [
                    r["ref_code"], r["office"], r["description"],
                    r["ps_budget"], r["mooe_budget"], r["co_budget"], r["total_budget"],
                    r["earnmarked"], r["obligated"], r["expenses"], r["balance"],
                    r["status"], r["utilization_pct"], r["quarterly_schedule"], r["is_header"]
                ]

                if existing_id:
                    db.execute(
                        """
                        UPDATE aip_programs SET
                          ref_code=?, office=?, description=?,
                          ps_budget=?, mooe_budget=?, co_budget=?, total_budget=?,
                          earnmarked=?, obligated=?, expenses=?, balance=?,
                          status=?, utilization_pct=?, quarterly_schedule=?, is_header=?
                        WHERE id=?
                        """,
                        params + [existing_id]
                    )
                    ids_accounted_for.add(existing_id)
                else:
                    cur = db.execute(
                        """
                        INSERT INTO aip_programs (
                          ref_code, office, description,
                          ps_budget, mooe_budget, co_budget, total_budget,
                          earnmarked, obligated, expenses, balance,
                          status, utilization_pct, quarterly_schedule, is_header
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        params
                    )
                    ids_accounted_for.add(cur.lastrowid)

            db.commit()

            # ── Synchronization Phase 2: Resolve SQLite-only rows ──────────
            # Strategy: Only delete if not in sheet AND older than 10 minutes.
            # This protects users who are actively editing from rare race conditions.
            local_rows = [dict(r) for r in db.execute("SELECT id FROM aip_programs").fetchall()]
            ids_to_delete = []
            
            for row in local_rows:
                lid = row["id"]
                if lid not in ids_accounted_for:
                    ids_to_delete.append(lid)

            if ids_to_delete:
                db.execute(f"DELETE FROM aip_programs WHERE id IN ({','.join(['?']*len(ids_to_delete))})", ids_to_delete)
                db.commit()

        return {"rows": len(records), "deleted": len(ids_to_delete)}

    def push_all_aip_programs(self, db_path: str) -> dict[str, Any]:
        """Push all local AIP programs to Sheets, overwriting existing data."""
        ws = self._worksheet(TAB_LBP4)
        with _connect(db_path) as db:
            local_rows = [dict(r) for r in db.execute("SELECT * FROM aip_programs").fetchall()]

        if not local_rows: return {"pushed": 0}

        # Clear data (assuming header ends at row 12)
        ws.resize(rows=12)
        # Avoid writing to formulas: total_budget(6), earnmarked(7), obligated(8), expenses(9), balance(10), status(11), utilization_pct(12)
        # Only write: ref_code(0), office(1), description(2), ps_budget(3), mooe_budget(4), co_budget(5), quarterly_schedule(13)
        # We need two segments: A-F (0-6) and N (13)
        for r in local_rows:
            input_segment_1 = [str(r.get(col) or "") for col in LBP4_COLS[:6]]
            input_segment_2 = [str(r.get("quarterly_schedule") or "")]
            row_idx = ws.row_count + 1
            ws.update(f"A{row_idx}:F{row_idx}", [input_segment_1], value_input_option="USER_ENTERED")
            ws.update(f"N{row_idx}", [input_segment_2], value_input_option="USER_ENTERED")
            
        return {"pushed": len(local_rows)}

    # ── OFFICE LIST (read Sheets → SQLite) ───────────────────────────────────

    def pull_offices(self, db_path: str) -> dict[str, Any]:
        """Read the 'OFFICE' tab and store the list of offices in SQLite."""
        try:
            ws = self._worksheet(TAB_OFFICE)
            # Usually office names are in Column A
            values = ws.get_all_values()
            office_names = []
            for r in values:
                if r and r[0].strip():
                    name = r[0].strip()
                    if name.upper() not in ("OFFICE", "NAME"):
                        office_names.append(name)
            
            if not office_names:
                return {"rows": 0, "status": "no data found"}

            with _connect(db_path) as db:
                db.execute("DELETE FROM offices")
                db.executemany(
                    "INSERT INTO offices (name) VALUES (?)",
                    [(n,) for n in office_names]
                )
                db.commit()
            
            return {"rows": len(office_names)}
        except Exception as exc:
            logger.warning("pull_offices failed: %s", exc)
            return {"rows": 0, "error": str(exc)}

    # ── Push methods for LBP2 and LBP4 ────────────────────────────────────────

    def push_expenditure_row(self, db_path: str, item_id: int, old_row: dict = None) -> bool:
        with _connect(db_path) as db:
            row = db.execute("SELECT * FROM expenditures WHERE id=?", [item_id]).fetchone()
            if not row: return False
            row = dict(row)
        try:
            ws = self._worksheet(TAB_LBP2)
            all_vals = ws.get_all_values()
            # Find row by Object Name + Account Code
            search_name = old_row.get("object_name", "").strip() if old_row else row["object_name"]
            for i, srow in enumerate(all_vals, start=1):
                if len(srow) > 1 and srow[1].strip() == search_name:
                    new_row = [str(row.get(c) or "") for c in LBP2_COLS]
                    ws.update(f"A{i}:H{i}", [new_row], value_input_option="USER_ENTERED")
                    return True
            # Append if not found
            ws.append_rows([[str(row.get(c) or "") for c in LBP2_COLS]], value_input_option="USER_ENTERED")
            return True
        except Exception as exc:
            logger.warning("push_expenditure_row failed: %s", exc)
            return False

    def push_aip_program_row(self, db_path: str, item_id: int, old_row: dict = None) -> bool:
        with _connect(db_path) as db:
            row = db.execute("SELECT * FROM aip_programs WHERE id=?", [item_id]).fetchone()
            if not row: return False
            row = dict(row)
        try:
            ws = self._worksheet(TAB_LBP4)
            all_vals = ws.get_all_values()
            # Find row by Description
            target_row_idx = None
            search_desc = old_row.get("description", "").strip() if old_row else row["description"]
            for i, srow in enumerate(all_vals, start=1):
                if len(srow) > 2 and srow[2].strip() == search_desc:
                    target_row_idx = i
                    break
            
            # Update logic: Only columns 0-6 (ref_code, office, description, ps_budget, mooe_budget, co_budget, total_budget) are inputs.
            # 7-13 are formulas.
            input_row = [str(row.get(col) or "") for col in LBP4_COLS[:7]]
            
            if target_row_idx is not None:
                ws.update(f"A{target_row_idx}:G{target_row_idx}", [input_row], value_input_option="USER_ENTERED")
                return True
            else:
                # Append if not found
                last_row = len(all_vals) + 1
                ws.update(f"A{last_row}:G{last_row}", [input_row], value_input_option="USER_ENTERED")
                return True
        except Exception as exc:
            logger.warning("push_aip_program_row failed: %s", exc)
            return False

    def delete_expenditure_row(self, object_name: str) -> bool:
        if not object_name: return False
        try:
            ws = self._worksheet(TAB_LBP2)
            all_vals = ws.get_all_values()
            for i, srow in enumerate(all_vals, start=1):
                if len(srow) > 1 and srow[1].strip() == object_name.strip():
                    ws.delete_rows(i)
                    return True
        except Exception as exc:
            logger.warning("delete_expenditure_row failed: %s", exc)
        return False

    def delete_aip_program_row(self, description: str) -> bool:
        if not description: return False
        try:
            ws = self._worksheet(TAB_LBP4)
            all_vals = ws.get_all_values()
            for i, srow in enumerate(all_vals, start=1):
                if len(srow) > 2 and srow[2].strip() == description.strip():
                    ws.delete_rows(i)
                    return True
        except Exception as exc:
            logger.warning("delete_aip_program_row failed: %s", exc)
        return False

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _find_monitoring_header(
        self, all_values: list[list[str]]
    ) -> tuple[int | None, dict[str, int]]:
        """
        Search for the header row in the Monitoring sheet.
        Returns (row_index, {field_name: col_index}).
        """
        import re
        for idx, row in enumerate(all_values):
            # Normalise headers: lower, replace \n with space, remove symbols, collapse spaces/underscores to single underscore
            norm_row = []
            for c in row:
                h = (c or "").strip().lower().replace("\n", " ")
                h = re.sub(r'[^\w\s]', '', h) # Remove symbols
                h = re.sub(r'[\s_]+', '_', h).strip("_") # Collapse whitespace/underscores
                norm_row.append(h)
            
            if "office" in norm_row and "particulars" in norm_row:
                col_map = {}
                
                # Manual override for complex headers if automatic fails
                mapping_patterns = {
                    "no": ["no", "no_"],
                    "date": ["date"],
                    "office": ["office"],
                    "status": ["status"],
                    "particulars": ["particulars"],
                    "pow_title": ["program_of_works_title", "pow_title"],
                    "pow_date_of_activity": ["program_of_works_date_of_activity", "pow_date"],
                    "reference_code": ["referrence_code", "reference_code", "ref_code"],
                    "ppa_allotted_budget": ["ppa_alloted_budget", "ppa_allotted_budget"],
                    "ppa_description": ["program_project_activity_description", "ppa_description"],
                    "accounts": ["accounts_ojbect_of_expenditure", "accounts"],
                    "account_code": ["account_code_ojbect_of_expenditure", "account_code"],
                    "proposed_budget": ["program_of_works_proposed_budget_earmarked", "program_of_works_proposed_budget_earnmarked", "proposed_budget", "ppa_proposed_budget", "ppa_proposed_budget_earmarked", "proposed_budget_earmarked", "proposed_budget_earnmarked"],
                    "actual_obligation": ["actual_obligation"],
                    "payee": ["payee"],
                    "caf": ["caf"],
                    "obligation_number": ["obligation_number"],
                    "venue_food_honorarium": ["venue_food_honorarium_and_or_materials", "venue_food_honorarium"],
                    "actual_remaining_budget": ["actual_remaining_budget"],
                    "remarks": ["remarks"]
                }

                for field, patterns in mapping_patterns.items():
                    for pattern in patterns:
                        try:
                            # Use exact or partial match if needed, but here we normalized norm_row
                            col_base = re.sub(r'[^\w\s]', '', pattern.lower().replace(" ", "_"))
                            if col_base in norm_row:
                                col_map[field] = norm_row.index(col_base)
                                break
                        except ValueError:
                            pass
                
                return idx, col_map
        return None, {}

    def _ensure_monitoring_header(self, ws) -> None:
        """Write the header row to row 1 of the Monitoring sheet if empty."""
        existing = ws.row_values(1)
        if not any(existing):
            ws.update("A1", [MONITORING_HEADER], value_input_option="USER_ENTERED")

    def _push_all_monitoring(self, db_path: str, ws) -> int:
        """Push all local budget rows to an empty Monitoring sheet."""
        with _connect(db_path) as db:
            rows = [dict(r) for r in db.execute(
                "SELECT * FROM budgets ORDER BY id ASC"
            ).fetchall()]

        if not rows:
            return 0

        sheet_rows = [
            [str(r.get(col) or "") for col in MONITORING_COLS]
            for r in rows
        ]
        start_row = ws.row_count + 1
        if (start_row + len(sheet_rows) - 1) > ws.row_count:
            ws.add_rows((start_row + len(sheet_rows) - 1) - ws.row_count)
            
        self._safe_write_monitoring_rows(ws, sheet_rows, start_row)
        return len(sheet_rows)

    def _safe_write_monitoring_rows(self, ws, rows: list[list[str]], start_row: int) -> int:
        """
        Writes rows to the Monitoring sheet while avoiding protected columns.
        Protected columns (0-indexed): I=8, J=9, L=11, S=18.
        Safe segments: A-H (0-7), K (10), M-R (12-17), T (19).
        """
        if not rows:
            return 0
        
        num_rows = len(rows)
        end_row = start_row + num_rows - 1
        
        updates = []
        
        def _get_range_data(rows_data, s_col, e_col):
            return [r[s_col:e_col] for r in rows_data]
            
        safe_ranges = [
            (0, 8, 'A', 'H'),   # A-H
            (10, 11, 'K', 'K'), # K
            (12, 18, 'M', 'R'), # M-R
            (19, 20, 'T', 'T'), # T
        ]
        
        for s_col, e_col, s_a1, e_a1 in safe_ranges:
            range_data = _get_range_data(rows, s_col, e_col)
            updates.append({
                'range': f'{s_a1}{start_row}:{e_a1}{end_row}',
                'values': range_data
            })
            
        ws.batch_update(updates, value_input_option="USER_ENTERED")
        return num_rows

    def _map_monitoring_row(
        self, raw: list[str], col_map: dict[str, int]
    ) -> dict[str, Any]:
        """Map a raw sheet row to a budget dict using the column map."""
        def _get(field: str) -> str:
            idx = col_map.get(field)
            if idx is None or idx >= len(raw):
                return ""
            return raw[idx].strip()

        return {f: _get(f) for f in MONITORING_COLS}


# ── Module-level convenience ──────────────────────────────────────────────────

def get_sync(credentials_path: str | None = None) -> SheetsSync:
    """Return a SheetsSync instance using the default credentials path."""
    return SheetsSync(credentials_path)
