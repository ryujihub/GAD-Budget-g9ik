import sqlite3

def check():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT * FROM budgets WHERE particulars LIKE '%OTHER SUPPLIES%'").fetchall()
    
    print(f"FOUND {len(rows)} records for 'OTHER SUPPLIES':")
    for r in rows:
        d = dict(r)
        print(f"ID={d['id']} | NO={d['no']} | Created={d['created_at']} | Synced={d['synced_at']} | Parts={repr(d['particulars'])}")

if __name__ == "__main__":
    check()
