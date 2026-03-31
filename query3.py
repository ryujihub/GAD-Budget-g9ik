import sqlite3

db = sqlite3.connect('gad_budget.db')
cur = db.cursor()
print("Count:", cur.execute("SELECT COUNT(*) FROM budgets").fetchone()[0])
print("Last 3 records:")
for r in cur.execute("SELECT id, no, office, particulars FROM budgets ORDER BY id DESC LIMIT 3"):
    print(r)
