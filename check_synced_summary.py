import sqlite3
import os

db_path = "gad_budget.db"
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
db = conn.cursor()

print("--- GRAND TOTALS (SYNCED FROM SHEETS SUMMARY) ---")
res = db.execute("SELECT * FROM grand_totals").fetchone()
if res:
    print(dict(res))
else:
    print("Table is empty")

print("\n--- OFFICE SUMMARY (SYNCED FROM SHEETS SUMMARY) ---")
res = db.execute("SELECT * FROM office_summary LIMIT 2").fetchall()
for r in res:
    print(dict(r))

conn.close()
