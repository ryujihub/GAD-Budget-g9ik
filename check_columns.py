import sqlite3
conn = sqlite3.connect('gad_budget.db')
cols = [c[1] for c in conn.execute('PRAGMA table_info(aip_programs)').fetchall()]
print(f"Columns: {cols}")
conn.close()
