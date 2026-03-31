import sqlite3

def check_suspicious_sig():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    cursor = db.cursor()
    
    # Signature of suspiciously missing row
    # accounts = 'Printing and Publication Expenses'
    # account_code = '5-02-99-020'
    # Everything else '' or 0
    
    sql = """
    SELECT * FROM budgets
    WHERE TRIM(LOWER(COALESCE(date, ''))) = ''
      AND TRIM(LOWER(COALESCE(office, ''))) = ''
      AND TRIM(LOWER(COALESCE(particulars, ''))) = ''
      AND TRIM(LOWER(COALESCE(reference_code, ''))) = ''
      AND TRIM(LOWER(COALESCE(account_code, ''))) = '5-02-99-020'
      AND TRIM(LOWER(COALESCE(payee, ''))) = ''
      AND TRIM(LOWER(COALESCE(obligation_number, ''))) = ''
      AND ROUND(COALESCE(proposed_budget, 0), 2) = 0.0
      AND ROUND(COALESCE(actual_obligation, 0), 2) = 0.0
    """
    matches = cursor.execute(sql).fetchall()
    print(f"Matches in DB for suspicious signature: {len(matches)}")
    for m in matches:
         print(dict(m))
    db.close()

check_suspicious_sig()
