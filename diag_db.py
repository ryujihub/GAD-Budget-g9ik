import sqlite3

def diag():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    
    print("--- INDEX LIST ---")
    indices = db.execute("PRAGMA index_list(budgets)").fetchall()
    for idx in indices:
        print(dict(idx))
    
    print("\n--- DUPLICATE CHECK (Content Signature) ---")
    dupes = db.execute("""
        SELECT particulars, COUNT(*) as c
        FROM budgets
        GROUP BY 
            TRIM(LOWER(COALESCE(date, ''))),
            TRIM(LOWER(COALESCE(office, ''))),
            TRIM(LOWER(COALESCE(particulars, ''))),
            ROUND(COALESCE(proposed_budget, 0), 2),
            ROUND(COALESCE(actual_obligation, 0), 2)
        HAVING COUNT(*) > 1
    """).fetchall()
    
    if not dupes:
        print("No duplicates found by signature.")
    else:
        print(f"FOUND {len(dupes)} groups of duplicates!")
        for d in dupes:
            print(f"Parts: {d['particulars']} | Count: {d['c']}")
            
    print("\n--- RECENT 'ULTIMATE' RECORDS ---")
    ultimates = db.execute("SELECT id, no, particulars FROM budgets WHERE particulars LIKE '%ULTIMATE%'").fetchall()
    for u in ultimates:
        print(dict(u))

if __name__ == "__main__":
    diag()
