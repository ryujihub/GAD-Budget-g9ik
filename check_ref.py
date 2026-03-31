import sqlite3
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
ref = '1000-001-3-9-99-001-001-001-001'
r_sums = db.execute('SELECT SUM(proposed_budget) as e, SUM(actual_obligation) as o FROM budgets WHERE reference_code = ?', [ref]).fetchone()
aip_r = db.execute('SELECT earnmarked, obligated FROM aip_programs WHERE ref_code = ?', [ref]).fetchone()
print(f'Budgets table Sums: Earn={r_sums["e"]}, Oblig={r_sums["o"]}')
print(f'AIP Programs table row values: Earn={aip_r["earnmarked"]}, Oblig={aip_r["obligated"]}')
