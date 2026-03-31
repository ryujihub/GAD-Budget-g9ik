import sqlite3
def check_offices():
    conn = sqlite3.connect('gad_budget.db')
    conn.row_factory = sqlite3.Row
    offices = ['MILVESDC', 'MTLVESDC']
    for off in offices:
        r = conn.execute("SELECT SUM(proposed_budget) as p, SUM(actual_obligation) as o FROM budgets WHERE office = ?", (off,)).fetchone()
        print(f"Office: {off}, Proposed: {r['p']}, Obligated: {r['o']}, Total: {(r['p'] or 0) + (r['o'] or 0)}")
    conn.close()

if __name__ == '__main__':
    check_offices()
