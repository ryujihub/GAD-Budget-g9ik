import sqlite3
import json

def check():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT * FROM budgets WHERE particulars = 'GOODS AND CONDIMENTS'").fetchall()
    print(f"FOUND {len(rows)} records:")
    for r in rows:
        d = dict(r)
        # Check for non-standard characters
        print(f"ID: {d['id']} | NO: {d['no']} | Date: {repr(d['date'])} | Office: {repr(d['office'])} | CAF: {repr(d['caf'])} | Payee: {repr(d['payee'])}")

if __name__ == "__main__":
    check()
