import sqlite3

db = sqlite3.connect("gad_budget.db")
db.row_factory = sqlite3.Row

print("--- EXPENDITURES ---")
rows = db.execute("SELECT id, no, object_name FROM expenditures ORDER BY CAST(no AS INTEGER) ASC").fetchall()
for r in rows:
    print(f"No: {r['no']} | {r['object_name']}")

print("\n--- AIP PROGRAMS ---")
rows = db.execute("SELECT id, ref_code, description, is_header FROM aip_programs").fetchall()
for r in rows:
    if r['is_header']:
        print(f"HEADER: {r['description']}")
    else:
        print(f"  {r['description']}")
db.close()
