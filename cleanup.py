import sqlite3
import os
from sheets_sync import SheetsSync

db_path = "gad_budget.db"
db = sqlite3.connect(db_path)
db.row_factory = sqlite3.Row

# 1. DELETE empty rows
db.execute("DELETE FROM budgets WHERE office='' AND particulars='' AND payee='' AND status=''")
db.commit()

# 2. Resequence
rows = db.execute("SELECT id FROM budgets ORDER BY id ASC").fetchall()
for i, r in enumerate(rows, 1):
    db.execute("UPDATE budgets SET no = ? WHERE id = ?", [str(i), r["id"]])
db.commit()

# 3. Push to Sheets
sync = SheetsSync()
res = sync.push_all_monitoring(db_path)
print(res)
