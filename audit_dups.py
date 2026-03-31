import sqlite3

def check():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT id, no, particulars, created_at, synced_at FROM budgets WHERE id > 4300 ORDER BY id ASC").fetchall()
    
    print(f"Audit of records ID > 4300 ({len(rows)} found):")
    seen_parts = {}
    for r in rows:
        d = dict(r)
        parts = d['particulars']
        if parts in seen_parts:
            print(f"DUPLICATE DETECTED: {parts}")
            print(f"  Existing: {seen_parts[parts]}")
            print(f"  Current:  {d}")
        else:
            seen_parts[parts] = d
        print(f"ID={d['id']} | NO={d['no']} | Created={d['created_at']} | Synced={d['synced_at']} | Parts={repr(d['particulars'])}")

if __name__ == "__main__":
    check()
