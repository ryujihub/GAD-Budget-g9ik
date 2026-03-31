import sqlite3

def diag():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    
    # 1. Total count
    count = db.execute("SELECT COUNT(*) as c FROM budgets").fetchone()['c']
    print(f"Total records in DB: {count}")
    
    # 2. Count by particulars
    print("\nTop particulars by count:")
    rows = db.execute("SELECT particulars, COUNT(*) as c FROM budgets GROUP BY particulars ORDER BY c DESC LIMIT 20").fetchall()
    for r in rows:
        print(f"  {r['c']} records: {repr(r['particulars'])}")
        
    # 3. Check for exact duplicates by all columns except ID
    print("\nExact duplicates (ignoring ID and created_at):")
    cols = "no, date, office, status, particulars, pow_title, pow_date_of_activity, pow_proposed_budget, reference_code, ppa_allotted_budget, ppa_description, accounts, account_code, proposed_budget, actual_obligation, payee, caf, obligation_number, venue_food_honorarium, actual_remaining_budget, remarks"
    sql = f"SELECT {cols}, COUNT(*) as c FROM budgets GROUP BY {cols} HAVING c > 1"
    dups = db.execute(sql).fetchall()
    print(f"Found {len(dups)} groups of exact duplicates.")
    for d in dups[:10]:
        print(f"  {d['c']} copies of: No={d['no']}, Office={d['office']}, Particulars={d['particulars']}, Obligation={d['obligation_number']}")

    # 4. Check for records with No > 176
    print("\nRecords with NO > 176:")
    rows = db.execute("SELECT id, no, office, particulars FROM budgets WHERE CAST(no AS INTEGER) > 176 OR no = '' OR no IS NULL").fetchall()
    print(f"Found {len(rows)} records with suspicious NO.")
    for r in rows[:10]:
        print(f"  ID={r['id']}, NO={r['no']}, {r['office']}, {r['particulars']}")

if __name__ == "__main__":
    diag()
