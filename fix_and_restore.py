"""
1. Drop the old 5-field unique index
2. Rebuild with 9-field index
3. Restore all rows from the sheet
"""
import os, sys, sqlite3
from dotenv import load_dotenv
load_dotenv()
sys.path.insert(0, '.')

DB = 'gad_budget.db'
CREDS = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")

# Step 1: Fix the index in the DB
db = sqlite3.connect(DB)
print("Dropping old index...")
db.execute("DROP INDEX IF EXISTS uq_budgets_signature")
print("Creating 9-field index...")
db.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS uq_budgets_signature
    ON budgets (
        TRIM(LOWER(COALESCE(date, ''))),
        TRIM(LOWER(COALESCE(office, ''))),
        TRIM(LOWER(COALESCE(particulars, ''))),
        TRIM(LOWER(COALESCE(reference_code, ''))),
        TRIM(LOWER(COALESCE(account_code, ''))),
        TRIM(LOWER(COALESCE(payee, ''))),
        TRIM(LOWER(COALESCE(obligation_number, ''))),
        ROUND(COALESCE(proposed_budget, 0), 2),
        ROUND(COALESCE(actual_obligation, 0), 2)
    )
""")
db.commit()
print("Index rebuilt.")

before = db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
print(f"Records before restore: {before}")

# Step 2: Restore from sheet
from sheets_sync import SheetsSync
sync = SheetsSync(CREDS)
result = sync.sync_monitoring(DB)
print(f"Sync result: {result}")

after = db.execute("SELECT COUNT(*) FROM budgets").fetchone()[0]
print(f"Records after restore: {after}")
