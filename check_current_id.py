import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
r = db.execute("SELECT id, description, ref_code FROM aip_programs WHERE description LIKE '%Provision of Permanent%'").fetchone()
if r:
    print(f"ID: {r['id']}, Repr: {repr(r['description'])}, Hex: {r['description'].encode('utf-8').hex()}")
else:
    print("Not found")
