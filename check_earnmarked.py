import sqlite3
import os

db_path = "gad_budget.db"
if not os.path.exists(db_path):
    print("DB not found")
    exit()

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
db = conn.cursor()

print("--- EXPENDITURES (LBP2) ---")
res = db.execute("SELECT SUM(earnmarked) as total_earn, SUM(actual_obligated) as total_obl FROM expenditures").fetchone()
print(f"Total Earnmarked in expenditures: {res['total_earn']}")
print(f"Total Actual Obligated in expenditures: {res['total_obl']}")

print("\n--- BUDGETS ---")
res = db.execute("SELECT SUM(proposed_budget) as total_earn, SUM(actual_obligation) as total_obl FROM budgets").fetchone()
print(f"Total Proposed Budget (Earnmarked) in budgets: {res['total_earn']}")
print(f"Total Actual Obligation in budgets: {res['total_obl']}")

print("\n--- AIP PROGRAMS (LBP4) PER OFFICE ---")
res = db.execute("SELECT office, SUM(earnmarked) as total_earn FROM aip_programs WHERE is_header=0 GROUP BY office ORDER BY total_earn DESC LIMIT 5").fetchall()
for r in res:
    print(f"Office: {r['office']}, Earnmarked: {r['total_earn']}")

print("\n--- SUMMARY ---")
res = db.execute("SELECT SUM(earnmarked) as total_earn, SUM(obligated) as total_obl FROM aip_programs WHERE is_header=0").fetchone()
print(f"Grand Total Earnmarked in aip_programs: {res['total_earn']}")
print(f"Grand Total Obligated in aip_programs: {res['total_obl']}")

conn.close()
