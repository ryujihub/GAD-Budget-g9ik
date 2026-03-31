import sqlite3
import reprlib

db = sqlite3.connect("gad_budget.db")
db.row_factory = sqlite3.Row

print("--- AIP PROGRAMS (Provision of Permanent) ---")
aip = db.execute("SELECT * FROM aip_programs WHERE description LIKE '%Provision of Permanent%'").fetchall()
for r in aip:
    print(f"ID: {r['id']} | Ref Code: {repr(r['ref_code'])} | Desc: {r['description']}")

print("\n--- BUDGETS (Potential Matches) ---")
# Let's check budgets that have the same description or similar ref code
budgets = db.execute("SELECT id, no, reference_code, ppa_description, actual_obligation FROM budgets WHERE ppa_description LIKE '%Provision of Permanent%' OR reference_code LIKE '%1000-001-3-9-99-001-001-001-001%'").fetchall()
for r in budgets:
    print(f"ID: {r['id']} | No: {r['no']} | Ref Code: {repr(r['reference_code'])} | Amt: {r['actual_obligation']}")

# Also check for ALL distinct reference codes in budgets to see if any are "close"
print("\n--- DISTINCT REF CODES IN BUDGETS ---")
distinct_ref = db.execute("SELECT DISTINCT reference_code FROM budgets").fetchall()
for r in distinct_ref:
    print(f"Ref Code: {repr(r['reference_code'])}")

db.close()
