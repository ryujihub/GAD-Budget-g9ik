import sqlite3

def diag():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    
    rows = db.execute("SELECT * FROM budgets ORDER BY id DESC").fetchall()
    print(f"Total records in DB: {len(rows)}")
    
    # Analyze records
    valid = 0
    ghosts = 0
    for r in rows:
        office = (r['office'] or "").strip()
        parts = (r['particulars'] or "").strip()
        obl = (r['obligation_number'] or "").strip()
        payee = (r['payee'] or "").strip()
        prop = r['proposed_budget'] or 0
        act = r['actual_obligation'] or 0
        
        has_real_data = any([office, parts, obl, payee, prop > 0, act > 0])
        if has_real_data:
            valid += 1
        else:
            ghosts += 1
            if ghosts <= 10:
                print(f"Ghost sample: ID={r['id']}, NO={r['no']}, Date={r['date']}, Status={r['status']}")

    print(f"\nBreakdown:")
    print(f"  Valid records (with real data): {valid}")
    print(f"  Ghost records (blanks but in DB): {ghosts}")

if __name__ == "__main__":
    diag()
