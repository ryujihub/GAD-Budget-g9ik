from sheets_sync import SheetsSync, _safe_float
import sqlite3

sync = SheetsSync('credentials.json')

def find_missing_exp():
    ws = sync._worksheet('LBP2-Accounts')
    rows = ws.get_all_values()
    
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    
    sheet_rows = []
    for r in rows:
        if not r or not any(r): continue
        no_val = r[0].strip()
        if not no_val or no_val.lower() in ("no.", "no", "#"): continue
        try:
             float(no_val)
             sheet_rows.append(r)
        except:
             # This is a suspicious row that is currently rejected
             if any(str(v).strip() for v in r):
                 print(f"Suspicious rejected expenditure row: {r}")
                 
    print(f"Valid sheet expenditure rows: {len(sheet_rows)}")
    db_count = db.execute("SELECT count(*) FROM expenditures").fetchone()[0]
    print(f"DB expenditure rows: {db_count}")
    
    db.close()

find_missing_exp()
