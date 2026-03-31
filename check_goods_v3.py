import sqlite3

def check():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT * FROM budgets WHERE particulars = 'GOODS AND CONDIMENTS'").fetchall()
    print(f"FOUND {len(rows)} records:")
    for r in rows:
        d = dict(r)
        print(f"ID: {d['id']} | NO: {d['no']} | Date: {repr(d['date'])} | CAF: {repr(d['caf'])} | Ref: {repr(d['reference_code'])} | Acc: {repr(d['account_code'])}")

if __name__ == "__main__":
    check()
