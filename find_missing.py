from sheets_sync import SheetsSync, _safe_float
import sqlite3
import os

db_path = 'gad_budget.db'
sync = SheetsSync('credentials.json')

def find_missing_record():
    ws = sync._worksheet('MONITORING')
    all_values = ws.get_all_values()
    header_row_idx, col_map = sync._find_monitoring_header(all_values)
    data_rows = all_values[header_row_idx + 1:]
    
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    cursor = db.cursor()
    
    sheet_valid_rows = []
    rejected_rows = []
    for raw in data_rows:
        row = sync._map_monitoring_row(raw, col_map)
        row_no = (row.get("no") or "").strip()
        row_date = (row.get("date") or "").strip()
        row_office = (row.get("office") or "").strip()
        row_parts = (row.get("particulars") or "").strip()
        
        # Criteria from sync_monitoring
        is_valid = row_office and (row_parts or row_date)
        
        if is_valid:
            sheet_valid_rows.append(row)
        else:
            # If it has at least something, we want to see it
            if any(str(v).strip() for v in raw):
                rejected_rows.append(row)
        
    print(f"Total valid rows in sheet: {len(sheet_valid_rows)}")
    print(f"Total rejected (but non-empty) rows: {len(rejected_rows)}")
    
    has_accounts_count = 0
    for raw in data_rows:
        row = sync._map_monitoring_row(raw, col_map)
        no = (row.get("no") or "").strip()
        office = (row.get("office") or "").strip()
        date = (row.get("date") or "").strip()
        parts = (row.get("particulars") or "").strip()
        acc = (row.get("accounts") or "").strip()
        
        is_valid = office and (parts or date)
        if not is_valid and acc:
             has_accounts_count += 1
             print(f"  ACCOUNTS ONLY - No: {no}, Acc: {acc}, Office: '{office}'")
             
    print(f"Total invalid rows with 'Accounts' in sheet: {has_accounts_count}")
    
    db_rows = cursor.execute("SELECT no, office, particulars FROM budgets").fetchall()
    db_keys = set()
    for dr in db_rows:
        db_keys.add((str(dr["no"]).strip(), str(dr["office"]).strip(), str(dr["particulars"]).strip()))
        
    print(f"Total rows in DB: {len(db_rows)}")
    
    missing = []
    for sr in sheet_valid_rows:
        key = (str(sr.get("no") or "").strip(), str(sr.get("office") or "").strip(), str(sr.get("particulars") or "").strip())
        if key not in db_keys:
            missing.append(sr)
            
    print(f"Missing from DB: {len(missing)}")
    for m in missing[:5]:
        print(f"  - No: {m.get('no')}, Office: {m.get('office')}, Parts: {m.get('particulars')}")

if __name__ == "__main__":
    find_missing_record()
