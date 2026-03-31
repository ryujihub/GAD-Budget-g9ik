import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
# Search for ALL rows where particulars contains 'SAHOD' AND budget is around 7.7M
rows = db.execute("SELECT id, no, office, particulars, proposed_budget, ppa_allotted_budget, ppa_description FROM budgets WHERE particulars LIKE '%SAHOD%' OR ppa_allotted_budget > 7000000").fetchall()
for r in rows:
    print(f"ID: {r['id']}, NO: {r['no']}, office: {r['office']}, particulars: {r['particulars']}, proposed: {r['proposed_budget']}, allotted: {r['ppa_allotted_budget']}, ppa_desc: {r['ppa_description']}")
db.close()
