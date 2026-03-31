import sqlite3

db_path = "gad_budget.db"
db = sqlite3.connect(db_path)
db.row_factory = sqlite3.Row

print("--- BUDGETS (NO. 178) ---")
r = db.execute("SELECT * FROM budgets WHERE no = '178'").fetchone()
if r:
    print(dict(r))
else:
    # Try searching by particulars if 'no' is different
    print("Not found by No. 178, searching by particulars 'SALARY & INCENTIVES'...")
    r = db.execute("SELECT * FROM budgets WHERE particulars LIKE '%SALARY%' AND reference_code = '1000-001-3-9-99-001-001-001-001'").fetchall()
    for row in r:
        print(dict(row))

print("\n--- AIP PROGRAMS (Ref Code 1000-001-3-9-99-001-001-001-001) ---")
r = db.execute("SELECT * FROM aip_programs WHERE ref_code = '1000-001-3-9-99-001-001-001-001'").fetchone()
print(dict(r) if r else 'Not found')

db.close()
