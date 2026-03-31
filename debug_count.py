import sqlite3
db = sqlite3.connect('gad_budget.db')
cur = db.cursor()
total = cur.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
real = cur.execute("SELECT COUNT(*) FROM budgets WHERE office != '' OR particulars != '' OR obligation_number != ''").fetchone()[0]
ghosts = cur.execute("SELECT COUNT(*) FROM budgets WHERE office = '' AND particulars = '' AND obligation_number = ''").fetchone()[0]
max_no = cur.execute("SELECT MAX(CAST(no AS INTEGER)) FROM budgets").fetchone()[0]
print(f"Total: {total}")
print(f"Real records (w/ data): {real}")
print(f"Ghost records (blank): {ghosts}")
print(f"Max No: {max_no}")

print("\nSample of ghost records:")
for r in cur.execute("SELECT id, no, office, particulars FROM budgets WHERE office = '' AND particulars = '' LIMIT 5"):
    print(r)
