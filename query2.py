import sqlite3
db = sqlite3.connect('gad_budget.db')
cur = db.cursor()
print('Total:', cur.execute('SELECT COUNT(*) FROM budgets').fetchone()[0])
print('By MGADO:', cur.execute('SELECT id, no, date, office, status, particulars FROM budgets WHERE particulars="sahod ko" ORDER BY id DESC LIMIT 5').fetchall())
