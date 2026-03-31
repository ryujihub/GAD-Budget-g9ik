import sqlite3

db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row

total = db.execute("SELECT COUNT(*) as c FROM budgets").fetchone()["c"]
print(f"Total records in DB: {total}")

# Show what would be "visible duplicates" by 5-field signature
dupes = db.execute("""
    SELECT particulars, date, office, proposed_budget, actual_obligation, COUNT(*) as c
    FROM budgets
    GROUP BY
        TRIM(LOWER(COALESCE(date, ''))),
        TRIM(LOWER(COALESCE(office, ''))),
        TRIM(LOWER(COALESCE(particulars, ''))),
        ROUND(COALESCE(proposed_budget, 0), 2),
        ROUND(COALESCE(actual_obligation, 0), 2)
    HAVING COUNT(*) > 1
""").fetchall()
print(f"\nGroups with same 5-field signature: {len(dupes)}")
for d in dupes:
    print(dict(d))

# Show range of IDs
minmax = db.execute("SELECT MIN(id) as mn, MAX(id) as mx FROM budgets").fetchone()
print(f"\nID range: {minmax['mn']} to {minmax['mx']}")
