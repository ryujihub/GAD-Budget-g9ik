import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
rows = db.execute("SELECT created_at, COUNT(*) as c FROM budgets GROUP BY created_at ORDER BY created_at").fetchall()
for r in rows:
    print(f"{r['created_at']}: {r['c']}")
