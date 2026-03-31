import sqlite3

def check_empty_sig():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    cursor = db.cursor()
    
    sql = """
    SELECT count(*) as c FROM budgets
    WHERE TRIM(LOWER(COALESCE(date, ''))) = ''
      AND TRIM(LOWER(COALESCE(office, ''))) = ''
      AND TRIM(LOWER(COALESCE(particulars, ''))) = ''
      AND TRIM(LOWER(COALESCE(reference_code, ''))) = ''
      AND TRIM(LOWER(COALESCE(account_code, ''))) = ''
      AND TRIM(LOWER(COALESCE(payee, ''))) = ''
      AND TRIM(LOWER(COALESCE(obligation_number, ''))) = ''
      AND ROUND(COALESCE(proposed_budget, 0), 2) = 0.0
      AND ROUND(COALESCE(actual_obligation, 0), 2) = 0.0
    """
    count = cursor.execute(sql).fetchone()["c"]
    print(f"Empty status rows: {count}")
    db.close()

check_empty_sig()
