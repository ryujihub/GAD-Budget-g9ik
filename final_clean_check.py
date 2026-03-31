import sqlite3

def check_clean():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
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
        print("SUCCESS: 0 visually identical duplicates found.")
    else:
        print(f"FAILURE: {len(dupes)} groups of duplicates still exist!")
        for d in dupes:
            print(f"- {d['particulars']} (count: {d['c']})")

if __name__ == "__main__":
    check_clean()
