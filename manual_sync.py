import os
import sqlite3
from sheets_sync import SheetsSync

sync = SheetsSync("credentials.json")
# Full sync pulls budgets from Monitoring, summary, LBP2, LBP4
res = sync.full_sync("gad_budget.db")
print("Sync Result:", res)
