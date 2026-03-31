import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
r = db.execute("SELECT id, no, particulars FROM budgets WHERE particulars = 'VERIFICATION TEST'").fetchone()
if r:
    print(f"FOUND: ID={r['id']}, NO={r['no']}, Particulars={r['particulars']}")
else:
    print("NOT FOUND")
db.close()
