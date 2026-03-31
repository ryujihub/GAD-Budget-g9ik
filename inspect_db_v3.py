import sqlite3
db = sqlite3.connect('gad_budget.db')
tables = ['budgets', 'office_summary', 'expenditures', 'aip_programs', 'grand_totals']
for t in tables:
    count = db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"{t}: {count}")
    # Also print some examples
    if count > 0:
        rows = db.execute(f"SELECT * FROM {t} LIMIT 1")
        print(f"  Cols: {rows.description[0][0]}...") # Just a hint
