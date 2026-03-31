import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
rows = db.execute("SELECT id, no, date, office, particulars, created_at FROM budgets WHERE created_at LIKE '2026-03-23%' LIMIT 50").fetchall()
for r in rows:
    print(f"{r['id']}: No={r['no']} Date={r['date']} Office={r['office']} Part={r['particulars'][:20]} @ {r['created_at']}")
