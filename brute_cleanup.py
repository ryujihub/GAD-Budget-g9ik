import sqlite3

def cleanup():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row

    before = db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
    print(f"Records before: {before}")

    cur = db.execute("""
        DELETE FROM budgets
        WHERE id NOT IN (
            SELECT MIN(id)
            FROM budgets
            GROUP BY
                TRIM(LOWER(COALESCE(date, ''))),
                TRIM(LOWER(COALESCE(office, ''))),
                TRIM(LOWER(COALESCE(particulars, ''))),
                ROUND(COALESCE(proposed_budget, 0), 2),
                ROUND(COALESCE(actual_obligation, 0), 2)
        )
    """)
    db.commit()

    after = db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
    print(f"Records after: {after}")
    print(f"Removed: {before - after} duplicates")

    # Verify
    remaining_dupes = db.execute("""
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

    if not remaining_dupes:
        print("SUCCESS: Database is 100% clean - 0 visually identical duplicates.")
    else:
        print(f"WARNING: {len(remaining_dupes)} duplicate groups still exist:")
        for d in remaining_dupes:
            print(f"  - {d['particulars']} (count: {d['c']})")

if __name__ == "__main__":
    cleanup()
