import sqlite3

def check_unlinked():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    
    # Check for records with no ref code
    rows = db.execute("SELECT id, no, particulars, reference_code, ppa_description FROM budgets WHERE reference_code IS NULL OR reference_code = ''").fetchall()
    
    print(f"Found {len(rows)} records with no reference code.")
    # Show last 10
    for r in rows[-10:]:
        print(f"ID: {r['id']} | No: {r['no']} | Part: {r['particulars']} | PPA: {r['ppa_description']}")
    
    db.close()

if __name__ == "__main__":
    check_unlinked()
