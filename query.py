import sqlite3

try:
    db = sqlite3.connect('gad_budget.db')
    cur = db.cursor()
    cur.execute("SELECT id, no, office, status, particulars FROM budgets WHERE id IN (SELECT id FROM budgets ORDER BY id DESC LIMIT 20) OR CAST(no AS INTEGER) BETWEEN 265 AND 285 ORDER BY CAST(no AS INTEGER) ASC, id ASC")
    for row in cur.fetchall():
        print(row)
except Exception as e:
    print(e)
