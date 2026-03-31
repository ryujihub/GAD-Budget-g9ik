import sqlite3

def find_permanent():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    
    query = """
    SELECT id, no, date, office, particulars, pow_title, ppa_description, reference_code, actual_obligation 
    FROM budgets 
    WHERE particulars LIKE '%Permanent%' 
       OR pow_title LIKE '%Permanent%' 
       OR ppa_description LIKE '%Permanent%'
    """
    rows = db.execute(query).fetchall()
    
    print(f"Found {len(rows)} matching records.")
    for row in rows:
        print(f"ID: {row['id']} | No: {row['no']} | Ref: {repr(row['reference_code'])} | Part: {row['particulars']} | Amt: {row['actual_obligation']}")
    
    # Also check if any have the same ref code but different description
    print("\n--- ALL RECORDS WITH REF CODE 1000-001-3-9-99-001-001-001-001 ---")
    ref_code = '1000-001-3-9-99-001-001-001-001'
    rows_ref = db.execute("SELECT id, no, particulars, actual_obligation FROM budgets WHERE reference_code = ?", (ref_code,)).fetchall()
    print(f"Found {len(rows_ref)} records with this ref code.")
    
    total_obl = sum(r['actual_obligation'] or 0 for r in rows_ref)
    print(f"Total Obligation for this ref code: {total_obl}")
    
    db.close()

if __name__ == "__main__":
    find_permanent()
