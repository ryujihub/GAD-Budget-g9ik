from sheets_sync import SheetsSync
import sqlite3
import os

db_path = 'gad_budget.db'
sync = SheetsSync('credentials.json')

def get_db_counts():
    counts = {}
    if not os.path.exists(db_path):
        return counts
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    cursor = db.cursor()
    
    # Check all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [r['name'] for r in cursor.fetchall()]
    for t in tables:
        cursor.execute(f"SELECT count(*) FROM {t}")
        counts[t] = cursor.fetchone()[0]
    db.close()
    return counts

def get_sheet_counts():
    counts = {}
    tabs = {
        'MONITORING': 'budgets',
        'LBP2-Accounts': 'expenditures',
        'LBP4-AIP-Obligated': 'aip_programs'
    }
    for tab, db_table in tabs.items():
        try:
            ws = sync._worksheet(tab)
            vals = ws.get_all_values()
            if not vals:
                counts[db_table] = 0
                continue
            
            # Use specific header finder for monitoring if needed, but for others generic
            if tab == 'MONITORING':
                header_row_idx, _ = sync._find_monitoring_header(vals)
            else:
                # Find first row with data
                header_row_idx = 0
                for i, row in enumerate(vals):
                    if any(c.strip() for c in row):
                        header_row_idx = i
                        break
            
            data_rows = vals[header_row_idx+1:]
            # filter out totally empty rows
            data_rows = [r for r in data_rows if any(c.strip() for c in r)]
            counts[db_table] = len(data_rows)
        except Exception as e:
            counts[db_table] = f"Error: {e}"
    return counts

print("DB Counts:")
print(get_db_counts())
print("\nSheet Counts:")
print(get_sheet_counts())
