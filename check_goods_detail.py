import sqlite3

def check():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    rows = db.execute(
        "SELECT id, no, reference_code, account_code, proposed_budget, actual_obligation "
        "FROM budgets WHERE particulars = 'GOODS AND CONDIMENTS'"
    ).fetchall()
    print(f"GOODS AND CONDIMENTS records ({len(rows)} total):")
    for r in rows:
        print(dict(r))

if __name__ == "__main__":
    check()
