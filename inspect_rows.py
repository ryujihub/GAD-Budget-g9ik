import sqlite3

db = sqlite3.connect("gad_budget.db")
db.row_factory = sqlite3.Row

print("--- LBP2 EXPENDITURES (ALL) ---")
rows = db.execute("SELECT id, no, object_name FROM expenditures ORDER BY id ASC").fetchall()
for i, r in enumerate(rows, start=3):
    print(f"Row {i} | No: {r['no']} | {r['object_name']}")
db.close()
