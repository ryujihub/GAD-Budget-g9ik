import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
tables = ['budgets', 'office_summary', 'expenditures', 'aip_programs', 'grand_totals']
for t in tables:
    try:
        cur = db.execute(f"SELECT * FROM {t}")
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        for r in rows:
            for c in cols:
                if r[c] and 'Provision of Permanent' in str(r[c]):
                    print(f"Table: {t}, ID: {r.get('id', 'N/A')}, Column: {c}, Value: {r[c]}")
    except Exception as e:
        print(f"Error in {t}: {e}")
db.close()
