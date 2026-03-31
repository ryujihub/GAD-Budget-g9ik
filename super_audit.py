import os
import sqlite3
from sheets_sync import SheetsSync

def audit():
    # 1. DB Audit
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    db_rows = db.execute("SELECT * FROM budgets WHERE id > 4300").fetchall()
    
    # 2. Sheet Audit
    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")
    sync = SheetsSync(creds)
    ws = sync._worksheet("MONITORING")
    sheet_vals = ws.get_all_values()
    
    print(f"--- DB AUDIT (ID > 4300) ---")
    for r in db_rows:
        print(f"DB: ID={r['id']} | NO={r['no']} | Created={r['created_at']} | Synced={r['synced_at']} | Parts={repr(r['particulars'])}")
        
    print(f"--- SHEET AUDIT ---")
    for i, r in enumerate(sheet_vals, 1):
        if any("salary" in str(cell).lower() for cell in r) or any("VERIFICATION" in str(cell).upper() for cell in r):
            print(f"SHEET: ROW {i} | Data={r}")

if __name__ == "__main__":
    audit()
