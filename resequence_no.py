import sqlite3
db_path = r"C:\Users\Admin\Desktop\GAD Budget\gad_budget.db"
db = sqlite3.connect(db_path)
db.row_factory = sqlite3.Row
rows = db.execute("SELECT id FROM budgets ORDER BY id ASC").fetchall()
for i, r in enumerate(rows, 1):
    db.execute("UPDATE budgets SET no = ? WHERE id = ?", (str(i), r["id"]))
db.commit()
print(f"Resequenced {len(rows)} records.")
