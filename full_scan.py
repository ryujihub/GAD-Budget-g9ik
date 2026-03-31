import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
rows = db.execute("SELECT id, no, particulars, ppa_allotted_budget FROM budgets ORDER BY id ASC").fetchall()
for r in rows:
    # Print only if NO is 177 or budget is large or particulars is SAHOD
    if r['no'] == '177' or (r['ppa_allotted_budget'] and r['ppa_allotted_budget'] > 7000000) or r['particulars'] == 'SAHOD':
        print(f"ID: {r['id']}, NO: {r['no']}, Particulars: {r['particulars']}, Allotted: {r['ppa_allotted_budget']}")
db.close()
