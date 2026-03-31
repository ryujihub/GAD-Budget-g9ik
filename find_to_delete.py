import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
rows = db.execute("SELECT id, no, office, particulars FROM budgets WHERE no IN ('177', '84') OR particulars LIKE '%SAHOD%'").fetchall()
for r in rows:
    print(f"ID: {r['id']}, NO: {r['no']}, Office: {r['office']}, Particulars: {r['particulars']}")
db.close()
