import sqlite3
import os
from sheets_sync import SheetsSync

def cleanup():
    db_path = 'gad_budget.db'
    if not os.path.exists(db_path):
        print("Database not found.")
        return

    sync = SheetsSync('credentials.json')
    print("Fetching records from Google Sheets...")
    ws = sync._worksheet('MONITORING')
    vals = ws.get_all_values()
    header_row_idx, col_map = sync._find_monitoring_header(vals)
    
    if header_row_idx is None:
        print("Could not find header in sheet.")
        return
        
    data_rows = vals[header_row_idx+1:]
    # Map to dicts
    sheet_records = []
    for raw in data_rows:
        rec = sync._map_monitoring_row(raw, col_map)
        # Check if record is non-empty (at least has Office or Particulars)
        if rec.get('office') or rec.get('particulars'):
            sheet_records.append(rec)
            
    print(f"Found {len(sheet_records)} valid records in Google Sheets.")
    
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    
    # Check current count
    count = db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
    print(f"Current local database has {count} records.")
    
    if count == len(sheet_records):
        print("Counts already match. No cleanup needed?")
        # continue anyway to ensure data matches
    
    print("Backing up budgets table to budgets_backup...")
    db.execute("DROP TABLE IF EXISTS budgets_backup")
    db.execute("CREATE TABLE budgets_backup AS SELECT * FROM budgets")
    
    print("Clearing budgets table...")
    db.execute("DELETE FROM budgets")
    db.execute("DELETE FROM sqlite_sequence WHERE name='budgets'")
    
    print("Inserting fresh records from sheet...")
    from datetime import datetime
    now = datetime.utcnow().isoformat(timespec="seconds")
    
    cols = [
        "no", "date", "office", "status", "particulars",
        "pow_title", "pow_date_of_activity", "reference_code",
        "ppa_allotted_budget", "ppa_description",
        "accounts", "account_code",
        "proposed_budget", "actual_obligation",
        "payee", "caf", "obligation_number",
        "venue_food_honorarium", "actual_remaining_budget",
        "remarks", "created_at"
    ]
    
    def _safe_float(v):
        if not v: return 0.0
        try:
            return float(str(v).replace(',', '').replace('₱', '').replace('—', '0').strip() or 0)
        except: return 0.0

    insert_sql = f"INSERT INTO budgets ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})"
    
    for r in sheet_records:
        params = [
            r.get("no"), r.get("date"), r.get("office"), r.get("status") or "Planned",
            r.get("particulars"), r.get("pow_title"), r.get("pow_date_of_activity"),
            r.get("reference_code"), _safe_float(r.get("ppa_allotted_budget")),
            r.get("ppa_description"), r.get("accounts"), r.get("account_code"),
            _safe_float(r.get("proposed_budget")), _safe_float(r.get("actual_obligation")),
            r.get("payee"), r.get("caf"), r.get("obligation_number"),
            r.get("venue_food_honorarium"), _safe_float(r.get("actual_remaining_budget")),
            r.get("remarks"), now
        ]
        db.execute(insert_sql, params)
        
    db.commit()
    new_count = db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
    print(f"Cleanup complete. New local count: {new_count}")
    db.close()

if __name__ == "__main__":
    cleanup()
