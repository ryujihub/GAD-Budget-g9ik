import sqlite3
db = sqlite3.connect('gad_budget.db')
r = db.execute("SELECT id FROM aip_programs WHERE description = '2'").fetchone()
print(r[0] if r else 'NOT FOUND')
db.close()
