import sqlite3
def check_db():
    conn = sqlite3.connect('gad_budget.db')
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM offices").fetchall()
    print(f"Offices in DB ({len(rows)}):")
    for r in rows:
        print(f" - {r['name']}")
    conn.close()

if __name__ == "__main__":
    check_db()
