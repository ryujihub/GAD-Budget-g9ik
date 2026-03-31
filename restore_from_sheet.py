"""
Restore the DB from the Google Sheet as the source of truth.
This will pull all 278 rows (or however many the sheet has), 
using the full sync logic.
"""
import os, sys
from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, '.')
from gad_store import SQLiteStore
from sheets_sync import SheetsSync

DB = 'gad_budget.db'
CREDS = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")

sync = SheetsSync(CREDS)
result = sync.push_all_monitoring.__doc__  # just check it exists

# Before state
import sqlite3
db = sqlite3.connect(DB)
before = db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
print(f"DB records before restore: {before}")

# Run full pulling from sheet (this is the sheet -> DB direction)
print("Starting full sync (sheet -> DB)...")
result = sync.sync_monitoring(DB)
print(f"Result: {result}")

after = db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
print(f"DB records after restore: {after}")
