from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any


def _norm(s: str) -> str:
    return "".join(ch.lower() for ch in s.strip() if ch.isalnum())


def _safe_float(v: Any) -> float:
    if v is None:
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    if not s:
        return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


def _iso_now() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")


BudgetRow = dict[str, Any]


class BudgetStore:
    def list_items(self, *, filters: dict[str, str]) -> list[BudgetRow]:
        raise NotImplementedError

    def distinct(self) -> dict[str, list[str]]:
        raise NotImplementedError

    def get_item(self, item_id: int) -> BudgetRow | None:
        raise NotImplementedError

    def add_item(self, row: BudgetRow) -> int:
        raise NotImplementedError

    def is_duplicate_budget(self, row: BudgetRow) -> bool:
        raise NotImplementedError

    def update_item(self, item_id: int, row: BudgetRow) -> None:
        raise NotImplementedError

    def delete_item(self, item_id: int) -> None:
        raise NotImplementedError


    def get_next_no(self) -> int:
        raise NotImplementedError

    # --- NEW (LBP2) ---
    def get_expenditure(self, item_id: int) -> BudgetRow | None:
        raise NotImplementedError

    def add_expenditure(self, row: BudgetRow) -> int:
        raise NotImplementedError

    def update_expenditure(self, item_id: int, row: BudgetRow) -> None:
        raise NotImplementedError

    def delete_expenditure(self, item_id: int) -> None:
        raise NotImplementedError

    # --- NEW (LBP4) ---
    def get_aip_program(self, item_id: int) -> BudgetRow | None:
        raise NotImplementedError

    def add_aip_program(self, row: BudgetRow) -> int:
        raise NotImplementedError

    def update_aip_program(self, item_id: int, row: BudgetRow) -> None:
        raise NotImplementedError

    def delete_aip_program(self, item_id: int) -> None:
        raise NotImplementedError


class SQLiteStore(BudgetStore):
    def __init__(self, db_path: str, sync: Any | None = None):
        self.db_path = db_path
        self.sync = sync
        self._ensure_db()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.db_path)
        db.row_factory = sqlite3.Row
        return db

    def _enforce_budget_uniqueness(self, db: sqlite3.Connection) -> None:
        """Drop the legacy unique index to allow substance duplicates as requested."""
        db.execute("DROP INDEX IF EXISTS uq_budgets_signature")
        db.commit()

    def _trigger_derived_sync(self):
        """Dispatches a background thread to pull sheets containing Google Sheets formulas"""
        if not self.sync:
            return
        import threading
        def _bg_pull():
            try:
                self.sync.pull_lbp4(self.db_path)
                self.sync.pull_lbp2(self.db_path)
                self.sync.pull_summary(self.db_path)
            except Exception as e:
                import logging
                logging.getLogger(__name__).warning("Derived sync failed: %s", e)
        threading.Thread(target=_bg_pull, daemon=True).start()

    def _ensure_db(self) -> None:
        with self._connect() as db:
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS budgets (
                  id                      INTEGER PRIMARY KEY AUTOINCREMENT,
                  no                      TEXT,
                  date                    TEXT,
                  office                  TEXT NOT NULL DEFAULT '',
                  status                  TEXT NOT NULL DEFAULT 'Pending',
                  particulars             TEXT,
                  pow_title               TEXT,
                  pow_date_of_activity    TEXT,
                  reference_code          TEXT,
                  ppa_allotted_budget     REAL NOT NULL DEFAULT 0,
                  ppa_description         TEXT,
                  accounts                TEXT,
                  account_code            TEXT,
                  proposed_budget         REAL NOT NULL DEFAULT 0,
                  actual_obligation       REAL NOT NULL DEFAULT 0,
                  payee                   TEXT,
                  caf                     TEXT,
                  obligation_number       TEXT,
                  venue_food_honorarium   TEXT,
                  actual_remaining_budget REAL NOT NULL DEFAULT 0,
                  remarks                 TEXT,
                  created_at              TEXT NOT NULL,
                  synced_at               TEXT
                )
                """
            )

            # Ensure synced_at exists for existing databases
            try:
                db.execute("ALTER TABLE budgets ADD COLUMN synced_at TEXT")
            except sqlite3.OperationalError:
                pass # Already exists


            # self._enforce_budget_uniqueness(db)

            db.execute(
                """
                CREATE TABLE IF NOT EXISTS office_summary (
                  id                    INTEGER PRIMARY KEY AUTOINCREMENT,
                  office                TEXT NOT NULL,
                  budget_threshold      REAL NOT NULL DEFAULT 0,
                  obligated             REAL NOT NULL DEFAULT 0,
                  earnmarked            REAL NOT NULL DEFAULT 0,
                  expenses              REAL NOT NULL DEFAULT 0,
                  balance               REAL NOT NULL DEFAULT 0,
                  utilization_pct       REAL NOT NULL DEFAULT 0
                )
                """
            )

            db.execute(
                """
                CREATE TABLE IF NOT EXISTS expenditures (
                  id              INTEGER PRIMARY KEY AUTOINCREMENT,
                  no              TEXT,
                  object_name     TEXT NOT NULL,
                  account_code    TEXT,
                  allotted_budget REAL NOT NULL DEFAULT 0,
                  earnmarked      REAL NOT NULL DEFAULT 0,
                  actual_obligated REAL NOT NULL DEFAULT 0,
                  expenses_total  REAL NOT NULL DEFAULT 0,
                  balance_budget  REAL NOT NULL DEFAULT 0
                )
                """
            )

            db.execute(
                """
                CREATE TABLE IF NOT EXISTS aip_programs (
                  id                 INTEGER PRIMARY KEY AUTOINCREMENT,
                  ref_code           TEXT,
                  office             TEXT,
                  description        TEXT NOT NULL,
                  ps_budget          REAL NOT NULL DEFAULT 0,
                  mooe_budget        REAL NOT NULL DEFAULT 0,
                  co_budget          REAL NOT NULL DEFAULT 0,
                  total_budget       REAL NOT NULL DEFAULT 0,
                  earnmarked         REAL NOT NULL DEFAULT 0,
                  obligated          REAL NOT NULL DEFAULT 0,
                  expenses           REAL NOT NULL DEFAULT 0,
                  balance            REAL NOT NULL DEFAULT 0,
                  status             TEXT,
                  utilization_pct    REAL NOT NULL DEFAULT 0,
                  quarterly_schedule TEXT,
                  is_header          INTEGER NOT NULL DEFAULT 0
                )
                """
            )

            db.execute(
                """
                CREATE TABLE IF NOT EXISTS grand_totals (
                  id                       INTEGER PRIMARY KEY AUTOINCREMENT,
                  total_gad_threshold      REAL NOT NULL DEFAULT 0,
                  total_obligated          REAL NOT NULL DEFAULT 0,
                  total_earnmarked         REAL NOT NULL DEFAULT 0,
                  total_expenses           REAL NOT NULL DEFAULT 0,
                  utilization_pct          REAL NOT NULL DEFAULT 0,
                  ps_expenses              REAL NOT NULL DEFAULT 0,
                  ps_balance               REAL NOT NULL DEFAULT 0,
                  mooe_expenses            REAL NOT NULL DEFAULT 0,
                  mooe_balance             REAL NOT NULL DEFAULT 0,
                  co_expenses              REAL NOT NULL DEFAULT 0,
                  co_balance               REAL NOT NULL DEFAULT 0
                )
                """
            )

            db.execute(
                """
                CREATE TABLE IF NOT EXISTS offices (
                  id        INTEGER PRIMARY KEY AUTOINCREMENT,
                  name      TEXT NOT NULL UNIQUE
                )
                """
            )

            db.commit()

            # Only seed budgets if empty (other tables seeded via migrate)
            cur = db.execute("SELECT COUNT(*) AS c FROM budgets")
            count = cur.fetchone()["c"]
            if count:
                return

            now = _iso_now()
            seed = [
                
            ]
            db.executemany(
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
                )
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                seed,
            )
            db.commit()


    # ─────────────────────────────────────
    # MONITORING (budgets) — existing
    # ─────────────────────────────────────

    def list_items(self, *, filters: dict[str, str]) -> list[BudgetRow]:
        office = (filters.get("office") or "").strip()
        status = (filters.get("status") or "").strip()
        q = (filters.get("q") or "").strip()

        where = []
        params: list[object] = []
        if office:
            where.append("office = ?")
            params.append(office)
        if status:
            where.append("status = ?")
            params.append(status)
        if q:
            where.append(
                "(particulars LIKE ? OR pow_title LIKE ? OR office LIKE ? OR payee LIKE ? OR ppa_description LIKE ?)"
            )
            params.extend([f"%{q}%"] * 5)

        where_sql = f"WHERE {' AND '.join(where)}" if where else ""

        with self._connect() as db:
            cur = db.execute(
                f"""
                SELECT
                  id, no, date, office, status, particulars,
                  pow_title, pow_date_of_activity, reference_code,
                  ppa_allotted_budget, ppa_description,
                  accounts, account_code,
                  proposed_budget, actual_obligation,
                  payee, caf, obligation_number,
                  venue_food_honorarium, actual_remaining_budget,
                  remarks, created_at
                FROM budgets
                {where_sql}
                ORDER BY id ASC
                """,
                params,
            )
            return [dict(r) for r in cur.fetchall()]

    def distinct(self) -> dict[str, list[str]]:
        with self._connect() as db:
            offices = [r["name"] for r in db.execute(
                "SELECT name FROM offices ORDER BY name ASC"
            ).fetchall()]
            
            # If offices table is empty (fallback to budgets)
            if not offices:
                offices = [r["office"] for r in db.execute(
                    "SELECT DISTINCT office FROM budgets WHERE office != '' ORDER BY office ASC"
                ).fetchall()]

            statuses = [r["status"] for r in db.execute(
                "SELECT DISTINCT status FROM budgets ORDER BY status ASC"
            ).fetchall()]
        return {"office": offices, "status": statuses}

    def get_item(self, item_id: int) -> BudgetRow | None:
        with self._connect() as db:
            cur = db.execute("SELECT * FROM budgets WHERE id = ?", [item_id])
            r = cur.fetchone()
            return dict(r) if r else None

    def get_next_no(self) -> int:
        with self._connect() as db:
            cur = db.execute("SELECT MAX(CAST(no AS INTEGER)) AS max_no FROM budgets WHERE no != ''")
            r = cur.fetchone()
            return (r["max_no"] or 0) + 1

    def add_item(self, row: BudgetRow) -> int:
        with self._connect() as db:
            cur = db.execute(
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
                )
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                [
                    row.get("no"), row.get("date"), row.get("office", ""),
                    row.get("status", "Pending"), row.get("particulars"),
                    row.get("pow_title"), row.get("pow_date_of_activity"),
                    row.get("reference_code"),
                    _safe_float(row.get("ppa_allotted_budget")),
                    row.get("ppa_description"),
                    row.get("accounts"), row.get("account_code"),
                    _safe_float(row.get("proposed_budget")),
                    _safe_float(row.get("actual_obligation")),
                    row.get("payee"), row.get("caf"),
                    row.get("obligation_number"),
                    row.get("venue_food_honorarium"),
                    _safe_float(row.get("ppa_allotted_budget")) - _safe_float(row.get("actual_obligation")), # CALCULATED
                    row.get("remarks"),
                    _iso_now(),
                ],
            )
            db.commit()
            new_id = cur.lastrowid

            if self.sync:
                try:
                    self.sync.push_budget_row(self.db_path, new_id)
                    self._trigger_derived_sync()
                except Exception:
                    pass

            return new_id


    def update_item(self, item_id: int, row: BudgetRow) -> None:
        with self._connect() as db:
            old_row = db.execute("SELECT * FROM budgets WHERE id=?", [item_id]).fetchone()
            db.execute(
                """
                UPDATE budgets
                SET no=?, date=?, office=?, status=?, particulars=?,
                    pow_title=?, pow_date_of_activity=?, reference_code=?,
                    ppa_allotted_budget=?, ppa_description=?,
                    accounts=?, account_code=?,
                    proposed_budget=?, actual_obligation=?,
                    payee=?, caf=?, obligation_number=?,
                    venue_food_honorarium=?, actual_remaining_budget=?,
                    remarks=?
                WHERE id=?
                """,
                [
                    row.get("no"), row.get("date"), row.get("office", ""),
                    row.get("status", "Pending"), row.get("particulars"),
                    row.get("pow_title"), row.get("pow_date_of_activity"),
                    row.get("reference_code"),
                    _safe_float(row.get("ppa_allotted_budget")),
                    row.get("ppa_description"),
                    row.get("accounts"), row.get("account_code"),
                    _safe_float(row.get("proposed_budget")),
                    _safe_float(row.get("actual_obligation")),
                    row.get("payee"), row.get("caf"),
                    row.get("obligation_number"),
                    row.get("venue_food_honorarium"),
                    _safe_float(row.get("ppa_allotted_budget")) - _safe_float(row.get("actual_obligation")), # CALCULATED
                    row.get("remarks"),
                    item_id,
                ],
            )
            db.commit()

        if self.sync:
            try:
                success = self.sync.push_budget_row(self.db_path, item_id, dict(old_row) if old_row else None)
                if success:
                    with self._connect() as db:
                        db.execute("UPDATE budgets SET synced_at = ? WHERE id = ?", [_iso_now(), item_id])
                        db.commit()
                self._trigger_derived_sync()
            except Exception:
                pass

    def delete_item(self, item_id: int) -> None:
        row = self.get_item(item_id)
        obl_no = (row or {}).get("obligation_number", "")
        row_no = (row or {}).get("no", "")
        office = (row or {}).get("office", "")
        parts = (row or {}).get("particulars", "")

        with self._connect() as db:
            db.execute("DELETE FROM budgets WHERE id = ?", [item_id])
            db.commit()

        if self.sync and (obl_no or row_no):
            try:
                self.sync.delete_budget_row(self.db_path, row_no, obl_no, office=office, particulars=parts)
                self._trigger_derived_sync()
            except Exception:
                pass

    # ─────────────────────────────────────
    # SUMMARY — office-level + grand totals
    # ─────────────────────────────────────

    def get_summary(self) -> dict[str, Any]:
        """
        Calculates all totals dynamically on-the-fly from the underlying tables
        (budgets, expenditures, aip_programs) to match the Spreadsheet formulas.
        NOW: Prefers the 'grand_totals' and 'office_summary' tables if they have data 
        (populated from SheetsSync.pull_summary).
        """
        with self._connect() as db:
            # 1. Check if we have synced totals from the Spreadsheet's Summary tab
            sync_grand = db.execute("SELECT * FROM grand_totals LIMIT 1").fetchone()
            sync_offices_raw = db.execute("SELECT * FROM office_summary ORDER BY budget_threshold DESC").fetchall()

            if sync_grand and sync_offices_raw:
                grand = {
                    "total_gad_threshold": _safe_float(sync_grand["total_gad_threshold"]),
                    "total_obligated": _safe_float(sync_grand["total_obligated"]),
                    "total_earnmarked": _safe_float(sync_grand["total_earnmarked"]),
                    "total_expenses": _safe_float(sync_grand["total_expenses"]),
                    "utilization_pct": _safe_float(sync_grand["utilization_pct"]),
                    "ps_expenses": _safe_float(sync_grand["ps_expenses"]),
                    "ps_balance": _safe_float(sync_grand["ps_balance"]),
                    "mooe_expenses": _safe_float(sync_grand["mooe_expenses"]),
                    "mooe_balance": _safe_float(sync_grand["mooe_balance"]),
                    "co_expenses": _safe_float(sync_grand["co_expenses"]),
                    "co_balance": _safe_float(sync_grand["co_balance"]),
                }
                
                # Handle percentage scaling if pulled as whole number (e.g. 15.67 instead of 0.1567)
                if grand["utilization_pct"] > 1.0:
                    grand["utilization_pct"] /= 100.0

                offices = []
                for o in sync_offices_raw:
                    u_pct = _safe_float(o["utilization_pct"])
                    if u_pct > 1.0: u_pct /= 100.0
                    
                    offices.append({
                        "office": o["office"],
                        "budget_threshold": _safe_float(o["budget_threshold"]),
                        "obligated": _safe_float(o["obligated"]),
                        "earnmarked": _safe_float(o["earnmarked"]),
                        "expenses": _safe_float(o["expenses"]),
                        "balance": _safe_float(o["balance"]),
                        "utilization_pct": u_pct
                    })
                
                return {"grand": grand, "offices": offices}

            # 2. FALLBACK: Calculate dynamically if no synced data
            # First, get the dynamic totals for all data rows (non-header)
            dynamic_aip_totals = db.execute(
                """
                SELECT
                    SUM(a.total_budget) AS total_gad_threshold,
                    SUM(COALESCE(b.total_earn, 0)) AS total_earnmarked,
                    SUM(COALESCE(b.total_obl, 0)) AS total_obligated
                FROM aip_programs a
                LEFT JOIN (
                    SELECT 
                        reference_code, 
                        SUM(proposed_budget) as total_earn,
                        SUM(actual_obligation) as total_obl
                    FROM budgets
                    GROUP BY reference_code
                ) b ON TRIM(a.ref_code) = TRIM(b.reference_code)
                WHERE a.is_header = 0
                """
            ).fetchone()
            
            # CATEGORY TOTALS from Expenditures (LBP2)
            exp_data = db.execute(
                """
                SELECT object_name, earnmarked, actual_obligated, expenses_total, balance_budget
                FROM expenditures
                """
            ).fetchall()
            
            ps_exp = 0.0; ps_bal = 0.0
            mooe_exp = 0.0; mooe_bal = 0.0
            co_exp = 0.0; co_bal = 0.0
            
            for r in exp_data:
                name = (r["object_name"] or "").upper()
                if name.startswith("PS-"):
                    ps_exp += _safe_float(r["expenses_total"])
                    ps_bal += _safe_float(r["balance_budget"])
                elif name.startswith("MOOE-"):
                    mooe_exp += _safe_float(r["expenses_total"])
                    mooe_bal += _safe_float(r["balance_budget"])
                elif name.startswith("CO-"):
                    co_exp += _safe_float(r["expenses_total"])
                    co_bal += _safe_float(r["balance_budget"])

            threshold = _safe_float(dynamic_aip_totals["total_gad_threshold"])
            total_earnmarked = _safe_float(dynamic_aip_totals["total_earnmarked"])
            total_obligated = _safe_float(dynamic_aip_totals["total_obligated"])
            total_expenses = total_earnmarked + total_obligated

            grand = {
                "total_gad_threshold": threshold,
                "total_obligated": total_obligated,
                "total_earnmarked": total_earnmarked,
                "total_expenses": total_expenses,
                "utilization_pct": (total_expenses / threshold) if threshold > 0 else 0,
                "ps_expenses": ps_exp,
                "ps_balance": ps_bal,
                "mooe_expenses": mooe_exp,
                "mooe_balance": mooe_bal,
                "co_expenses": co_exp,
                "co_balance": co_bal,
            }

            # 3. PER-OFFICE SUMMARY (Fallback dynamic)
            offices_raw = db.execute(
                """
                SELECT
                    a.office,
                    SUM(a.total_budget) AS budget_threshold,
                    SUM(COALESCE(b.total_earn, 0)) AS earnmarked,
                    SUM(COALESCE(b.total_obl, 0)) AS obligated
                FROM aip_programs a
                LEFT JOIN (
                    SELECT 
                        reference_code, 
                        SUM(proposed_budget) as total_earn,
                        SUM(actual_obligation) as total_obl
                    FROM budgets
                    GROUP BY reference_code
                ) b ON TRIM(a.ref_code) = TRIM(b.reference_code)
                WHERE a.is_header = 0 AND a.office IS NOT NULL AND a.office != ''
                GROUP BY a.office
                ORDER BY budget_threshold DESC
                """
            ).fetchall()
            
            offices = []
            for o in offices_raw:
                thr = _safe_float(o["budget_threshold"])
                earn = _safe_float(o["earnmarked"])
                obl = _safe_float(o["obligated"])
                exp = earn + obl
                offices.append({
                    "office": o["office"],
                    "budget_threshold": thr,
                    "obligated": obl,
                    "earnmarked": earn,
                    "expenses": exp,
                    "balance": thr - exp,
                    "utilization_pct": (exp / thr) if thr > 0 else 0
                })

        return {
            "grand": grand,
            "offices": offices,
        }

    # ─────────────────────────────────────
    # EXPENDITURES (LBP2-Accounts)
    # ─────────────────────────────────────

    def list_expenditures(self) -> list[BudgetRow]:
        with self._connect() as db:
            rows = db.execute(
                """
                SELECT * FROM expenditures
                ORDER BY id ASC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def get_expenditure(self, item_id: int) -> BudgetRow | None:
        with self._connect() as db:
            cur = db.execute("SELECT * FROM expenditures WHERE id = ?", [item_id])
            r = cur.fetchone()
            return dict(r) if r else None

    def add_expenditure(self, row: BudgetRow) -> int:
        with self._connect() as db:
            allotted = _safe_float(row.get("allotted_budget"))
            obligated = _safe_float(row.get("actual_obligated"))
            earnmarked = _safe_float(row.get("earnmarked"))
            expenses = obligated + earnmarked
            balance = allotted - expenses
            
            cur = db.execute(
                """
                INSERT INTO expenditures (
                  no, object_name, account_code, allotted_budget,
                  earnmarked, actual_obligated, expenses_total, balance_budget
                ) VALUES (?,?,?,?,?,?,?,?)
                """,
                [
                    row.get("no"), row.get("object_name"), row.get("account_code"),
                    allotted, earnmarked, obligated, expenses, balance
                ]
            )
            db.commit()
            new_id = cur.lastrowid # type: ignore

            if self.sync:
                try:
                    self.sync.push_expenditure_row(self.db_path, new_id)
                except Exception:
                    pass

            return new_id

    def update_expenditure(self, item_id: int, row: BudgetRow) -> None:
        with self._connect() as db:
            old_row = db.execute("SELECT * FROM expenditures WHERE id=?", [item_id]).fetchone()
            allotted = _safe_float(row.get("allotted_budget"))
            obligated = _safe_float(row.get("actual_obligated"))
            earnmarked = _safe_float(row.get("earnmarked"))
            expenses = obligated + earnmarked
            balance = allotted - expenses

            db.execute(
                """
                UPDATE expenditures SET
                  no=?, object_name=?, account_code=?, allotted_budget=?,
                  earnmarked=?, actual_obligated=?, expenses_total=?, balance_budget=?
                WHERE id=?
                """,
                [
                    row.get("no"), row.get("object_name"), row.get("account_code"),
                    allotted, earnmarked, obligated, expenses, balance,
                    item_id
                ]
            )
            db.commit()

        if self.sync:
            try:
                self.sync.push_expenditure_row(self.db_path, item_id, dict(old_row) if old_row else None)
            except Exception:
                pass

    def delete_expenditure(self, item_id: int) -> None:
        row = self.get_expenditure(item_id)
        obj_name = (row or {}).get("object_name", "")

        with self._connect() as db:
            db.execute("DELETE FROM expenditures WHERE id = ?", [item_id])
            db.commit()

        if self.sync and obj_name:
            try:
                self.sync.delete_expenditure_row(obj_name)
            except Exception:
                pass

    # ─────────────────────────────────────
    # AIP PROGRAMS (LBP4-AIP-Obligated)
    # ─────────────────────────────────────

    def list_aip_programs(self) -> list[BudgetRow]:
        with self._connect() as db:
            # Dynamically calculate totals by joining with budgets table
            # This ensures the UI reflects local edits immediately.
            rows = db.execute(
                """
                SELECT 
                    a.id, a.ref_code, a.office, a.description,
                    a.ps_budget, a.mooe_budget, a.co_budget, a.total_budget,
                    COALESCE(b.total_earn, 0) as earnmarked,
                    COALESCE(b.total_obl, 0) as obligated,
                    (COALESCE(b.total_earn, 0) + COALESCE(b.total_obl, 0)) as expenses,
                    (a.total_budget - (COALESCE(b.total_earn, 0) + COALESCE(b.total_obl, 0))) as balance,
                    a.status,
                    CASE WHEN a.total_budget > 0 
                         THEN (COALESCE(b.total_earn, 0) + COALESCE(b.total_obl, 0)) / a.total_budget 
                         ELSE 0 
                    END as utilization_pct,
                    a.quarterly_schedule, a.is_header
                FROM aip_programs a
                LEFT JOIN (
                    SELECT 
                        reference_code, 
                        SUM(proposed_budget) as total_earn,
                        SUM(actual_obligation) as total_obl
                    FROM budgets
                    GROUP BY reference_code
                ) b ON TRIM(a.ref_code) = TRIM(b.reference_code)
                ORDER BY a.id ASC
                """
            ).fetchall()
        return [dict(r) for r in rows]

    def get_aip_program(self, item_id: int) -> BudgetRow | None:
        with self._connect() as db:
            cur = db.execute("SELECT * FROM aip_programs WHERE id = ?", [item_id])
            r = cur.fetchone()
            return dict(r) if r else None

    def add_aip_program(self, row: BudgetRow) -> int:
        with self._connect() as db:
            ps = _safe_float(row.get("ps_budget"))
            mooe = _safe_float(row.get("mooe_budget"))
            co = _safe_float(row.get("co_budget"))
            total = ps + mooe + co
            earn = _safe_float(row.get("earnmarked"))
            obl = _safe_float(row.get("obligated"))
            exp = earn + obl
            bal = total - exp
            util = (exp / total) if total > 0 else 0
            
            cur = db.execute(
                """
                INSERT INTO aip_programs (
                  ref_code, office, description, ps_budget, mooe_budget, co_budget,
                  total_budget, earnmarked, obligated, expenses, balance,
                  status, utilization_pct, quarterly_schedule, is_header
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                [
                    row.get("ref_code"), row.get("office"), row.get("description"),
                    ps, mooe, co, total, earn, obl, exp, bal,
                    row.get("status"), util, row.get("quarterly_schedule"),
                    int(row.get("is_header", 0))
                ]
            )
            db.commit()
            new_id = cur.lastrowid # type: ignore

            if self.sync:
                try:
                    self.sync.push_aip_program_row(self.db_path, new_id)
                except Exception:
                    pass

            return new_id

    def update_aip_program(self, item_id: int, row: BudgetRow) -> None:
        with self._connect() as db:
            old_row = db.execute("SELECT * FROM aip_programs WHERE id=?", [item_id]).fetchone()
            ps = _safe_float(row.get("ps_budget"))
            mooe = _safe_float(row.get("mooe_budget"))
            co = _safe_float(row.get("co_budget"))
            total = ps + mooe + co
            earn = _safe_float(row.get("earnmarked"))
            obl = _safe_float(row.get("obligated"))
            exp = earn + obl
            bal = total - exp
            util = (exp / total) if total > 0 else 0

            db.execute(
                """
                UPDATE aip_programs SET
                  ref_code=?, office=?, description=?, ps_budget=?, mooe_budget=?, co_budget=?,
                  total_budget=?, earnmarked=?, obligated=?, expenses=?, balance=?,
                  status=?, utilization_pct=?, quarterly_schedule=?, is_header=?
                WHERE id=?
                """,
                [
                    row.get("ref_code"), row.get("office"), row.get("description"),
                    ps, mooe, co, total, earn, obl, exp, bal,
                    row.get("status"), util, row.get("quarterly_schedule"),
                    int(row.get("is_header", 0)),
                    item_id
                ]
            )
            db.commit()

        if self.sync:
            try:
                self.sync.push_aip_program_row(self.db_path, item_id, dict(old_row) if old_row else None)
            except Exception:
                pass

    def delete_aip_program(self, item_id: int) -> None:
        row = self.get_aip_program(item_id)
        desc = (row or {}).get("description", "")

        with self._connect() as db:
            db.execute("DELETE FROM aip_programs WHERE id = ?", [item_id])
            db.commit()

        if self.sync and desc:
            try:
                self.sync.delete_aip_program_row(desc)
            except Exception:
                pass


def make_store(sqlite_db_path: str, sync: Any | None = None) -> BudgetStore:
    return SQLiteStore(sqlite_db_path, sync)
