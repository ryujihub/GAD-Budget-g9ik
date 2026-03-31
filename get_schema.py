import sqlite3
db = sqlite3.connect('gad_budget.db')
print(db.execute("SELECT sql FROM sqlite_master WHERE name='budgets'").fetchone()[0])
db.close()
