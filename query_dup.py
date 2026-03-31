import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
print("Any records with MGADO and 7769794:")
for row in db.execute("SELECT id, no, date, office, particulars, reference_code, actual_obligation FROM budgets WHERE office='MGADO' AND actual_obligation = 7769794.0").fetchall():
    print(dict(row))
print("Any records with reference_code LIKE %1000-001-3-9-99-001-001-001%:")
for row in db.execute("SELECT id, no, date, office, particulars, reference_code, actual_obligation FROM budgets WHERE reference_code LIKE '%1000-001-3-9-99-001-001-001%'").fetchall():
    print(dict(row))
