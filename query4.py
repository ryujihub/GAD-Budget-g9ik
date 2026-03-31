import sqlite3

db = sqlite3.connect('gad_budget.db')
cur = db.cursor()
for r in cur.execute("SELECT id, no, date, office, status, particulars FROM budgets ORDER BY CAST(no AS INTEGER) DESC LIMIT 10"):
    print(r)
