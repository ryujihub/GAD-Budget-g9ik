import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
# Search by ppa_allotted_budget
rows = db.execute("SELECT id, no, office, particulars, ppa_allotted_budget, ppa_description FROM budgets WHERE ppa_allotted_budget > 7000000").fetchall()
for r in rows:
    print(f"ID: {r['id']}, NO: {r['no']}, Particulars: {r['particulars']}, Allotted: {r['ppa_allotted_budget']}, Desc: {r['ppa_description']}")
db.close()
