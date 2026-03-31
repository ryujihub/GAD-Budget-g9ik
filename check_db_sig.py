import sqlite3

def check_db_sig():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    cursor = db.cursor()
    
    # Let's count how many rows have all signature columns as '' or 0.
    sql = """
    SELECT count(*) as c, 
           TRIM(LOWER(COALESCE(date, ''))) as d,
           TRIM(LOWER(COALESCE(office, ''))) as o,
           TRIM(LOWER(COALESCE(particulars, ''))) as p,
           TRIM(LOWER(COALESCE(reference_code, ''))) as rc,
           TRIM(LOWER(COALESCE(account_code, ''))) as ac,
           TRIM(LOWER(COALESCE(payee, ''))) as py,
           TRIM(LOWER(COALESCE(obligation_number, ''))) as onb,
           ROUND(COALESCE(proposed_budget, 0), 2) as pb,
           ROUND(COALESCE(actual_obligation, 0), 2) as ao
    FROM budgets
    GROUP BY d, o, p, rc, ac, py, onb, pb, ao
    HAVING c > 1
    """
    dupes = cursor.execute(sql).fetchall()
    print(f"Duplicates in DB signature: {len(dupes)}")
    for d in dupes:
         print(dict(d))
    db.close()

check_db_sig()
