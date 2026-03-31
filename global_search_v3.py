import sqlite3
db = sqlite3.connect('gad_budget.db')
tables = ['budgets', 'office_summary', 'expenditures', 'aip_programs', 'grand_totals']
for t in tables:
    try:
        cur = db.execute(f"SELECT * FROM {t}")
        cols = [d[0] for d in cur.description]
        rows = cur.fetchall()
        for i, r in enumerate(rows):
            for j, val in enumerate(r):
                sval = str(val)
                if '7769794' in sval or 'SAHOD' in sval or (cols[j] == 'no' and sval == '177'):
                    print(f"Table: {t}, RowIdx: {i}, Col: {cols[j]}, Value: {val}")
    except Exception as e:
        print(f"Error in {t}: {e}")
db.close()
