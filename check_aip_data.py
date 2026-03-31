import sqlite3

def check_aip():
    db = sqlite3.connect("gad_budget.db")
    db.row_factory = sqlite3.Row
    rows = db.execute("SELECT id, ref_code, description, updated_at FROM aip_programs").fetchall()
    print(f"Total rows: {len(rows)}")
    for r in rows:
        print(dict(r))
    db.close()

if __name__ == "__main__":
    check_aip()
