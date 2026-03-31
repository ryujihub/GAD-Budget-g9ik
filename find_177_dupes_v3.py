import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
# Search by both NO and by the large amount seen in the screenshot
rows = db.execute("SELECT id, no, office, particulars, reference_code, actual_obligation FROM budgets WHERE no = '177' OR actual_obligation > 7000000").fetchall()
for r in rows:
    print(f"ID: {r['id']}, NO: {r['no']}, Particulars: {r['particulars']}, Obligation: {r['actual_obligation']}, Code: {r['reference_code']}")
db.close()
