import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
rows = db.execute("SELECT id, no, office, particulars, reference_code, actual_obligation FROM budgets WHERE reference_code = '001-001'").fetchall()
for r in rows:
    print(f"ID: {r['id']}, NO: {r['no']}, Particulars: {r['particulars']}, Obligation: {r['actual_obligation']}")
db.close()
