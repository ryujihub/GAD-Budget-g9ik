import sqlite3
import os
import traceback
from sheets_sync import SheetsSync

db_path = "gad_budget.db"

try:
    sync = SheetsSync()
    res = sync.sync_monitoring(db_path)
    print("Sync monitoring result:", res)
except Exception as e:
    traceback.print_exc()
