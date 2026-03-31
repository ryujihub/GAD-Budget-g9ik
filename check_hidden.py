import sqlite3

def check_hidden():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    
    print("--- HIDDEN CHARS IN AIP PROGRAMS ---")
    rows = db.execute("SELECT id, ref_code FROM aip_programs WHERE description LIKE '%Provision of Permanent%'").fetchall()
    for r in rows:
        ref = r['ref_code'] or ""
        print(f"ID: {r['id']} | Ref: {repr(ref)}")
        if "\xa0" in ref: print("  FOUND NON-BREAKING SPACE")
        if ref != ref.strip(): print("  FOUND TRAILING/LEADING SPACE")
        
    print("\n--- HIDDEN CHARS IN BUDGETS ---")
    rows = db.execute("SELECT id, reference_code FROM budgets WHERE reference_code LIKE '%1000-001-3-9-99-001-001-001-001%'").fetchall()
    for r in rows:
        ref = r['reference_code'] or ""
        print(f"ID: {r['id']} | Ref: {repr(ref)}")
        if "\xa0" in ref: print("  FOUND NON-BREAKING SPACE")
        if ref != ref.strip(): print("  FOUND TRAILING/LEADING SPACE")
    
    db.close()

if __name__ == "__main__":
    check_hidden()
