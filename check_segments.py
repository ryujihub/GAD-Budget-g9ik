import sqlite3

def check():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    
    # 1. Check AIP Programs
    print("--- AIP PROGRAMS ---")
    aip_rows = db.execute("SELECT id, ref_code, description FROM aip_programs WHERE description LIKE '%Provision of Permanent%'").fetchall()
    for row in aip_rows:
        ref = row['ref_code'] or ""
        segments = ref.split("-")
        print(f"ID: {row['id']} | Ref: {repr(ref)} | Segments: {len(segments)}")
        print(f"Segments list: {segments}")

    # 2. Check Budgets
    print("\n--- BUDGETS ---")
    # Take a few records that match the description
    bud_rows = db.execute("SELECT id, no, reference_code, ppa_description FROM budgets WHERE ppa_description LIKE '%Provision of Permanent%' LIMIT 5").fetchall()
    for row in bud_rows:
        ref = row['reference_code'] or ""
        segments = ref.split("-")
        print(f"ID: {row['id']} | No: {row['no']} | Ref: {repr(ref)} | Segments: {len(segments)}")
        print(f"Segments list: {segments}")
        
    db.close()

if __name__ == "__main__":
    check()
