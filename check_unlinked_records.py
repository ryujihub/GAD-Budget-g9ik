import sqlite3

db = sqlite3.connect("gad_budget.db")
db.row_factory = sqlite3.Row

print("--- RECORDS MATCHING DESCRIPTION BUT MAYBE MISSING REF CODE ---")
rows = db.execute("""
    SELECT id, no, reference_code, ppa_description, actual_obligation 
    FROM budgets 
    WHERE (ppa_description LIKE '%Provision of Permanent%' 
       OR particulars LIKE '%Provision of Permanent%')
      AND (reference_code IS NULL OR reference_code = '' OR reference_code NOT LIKE '1000-001-3-9-99-001-001-001-001')
""").fetchall()

for r in rows:
    print(f"ID: {r['id']} | No: {r['no']} | Ref: {repr(r['reference_code'])} | Desc: {r['ppa_description']} | Amt: {r['actual_obligation']}")

print("\n--- AIP PROGRAM ENTRY FOR PROVISION OF PERMANENT ---")
aip = db.execute("SELECT * FROM aip_programs WHERE description LIKE '%Provision of Permanent%'").fetchall()
for r in aip:
    print(f"ID: {r['id']} | Ref: {repr(r['ref_code'])} | Desc: {r['description']}")

db.close()
