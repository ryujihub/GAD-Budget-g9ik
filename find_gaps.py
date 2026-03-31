"""
Show deleted records: IDs that were cleaned up.
The DB ID range is 3805-5026 but 170 records exist.
Find the gaps.
"""
import sqlite3

db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row

all_ids = set(r[0] for r in db.execute("SELECT id FROM budgets").fetchall())
min_id = min(all_ids)
max_id = max(all_ids)

gaps = [i for i in range(min_id, max_id+1) if i not in all_ids]
print(f"Total IDs in range {min_id}-{max_id}: {max_id - min_id + 1}")
print(f"Actual records: {len(all_ids)}")
print(f"Missing IDs (gaps): {len(gaps)}")
print(f"First 20 gaps: {gaps[:20]}")
