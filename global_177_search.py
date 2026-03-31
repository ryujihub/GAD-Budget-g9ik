import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
# Search for ANY row with NO 177, or particulars containing SAHOD, or proposed_budget = 7769794
rows = db.execute("SELECT id, no, office, particulars, proposed_budget, ppa_allotted_budget, ppa_description FROM budgets WHERE no = '177' OR particulars LIKE '%SAHOD%' OR proposed_budget = 7769794 OR ppa_allotted_budget = 7769794").fetchall()
for r in rows:
    print(f"ID: {r['id']}, NO: {r['no']}, office: {r['office']}, particulars: {r['particulars']}, proposed: {r['proposed_budget']}, allotted: {r['ppa_allotted_budget']}, ppa_desc: {r['ppa_description']}")
db.close()
