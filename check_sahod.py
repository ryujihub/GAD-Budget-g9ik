import sqlite3

def check():
    db = sqlite3.connect('gad_budget.db')
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT * FROM budgets WHERE id IN (4397, 4398)").fetchall()
    
    print(f"FOUND {len(rows)} records:")
    for r in rows:
        d = dict(r)
        print(f"ID={d['id']} | NO={d['no']} | Created={d['created_at']} | Synced={d['synced_at']} | Parts={repr(d['particulars'])}")

    print("\n--- INDEXES on budgets ---")
    idxs = db.execute("PRAGMA index_list(budgets)").fetchall()
    for idx in idxs:
        print(dict(idx))
        name = idx['name']
        cols = db.execute(f"PRAGMA index_info({name})").fetchall()
        print(f"  Columns: {[dict(c)['name'] for c in cols]}")

if __name__ == "__main__":
    check()
