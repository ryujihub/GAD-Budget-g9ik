import sqlite3
import os
from sheets_sync import SheetsSync

db_path = "gad_budget.db"

def purge_ghosts():
    print("Connecting to database...")
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    cur = db.cursor()

    # 1. Identify and delete ghost records
    # A ghost record is one where all key data fields are empty or default
    print("Purging empty records...")
    cur.execute("""
        DELETE FROM budgets 
        WHERE (office IS NULL OR office = '')
          AND (particulars IS NULL OR particulars = '')
          AND (obligation_number IS NULL OR obligation_number = '' OR obligation_number = '-')
          AND (payee IS NULL OR payee = '')
          AND (proposed_budget = 0 OR proposed_budget IS NULL)
          AND (actual_obligation = 0 OR actual_obligation IS NULL)
    """)
    deleted_count = cur.rowcount
    print(f"Deleted {deleted_count} ghost records.")

    # 2. Re-sequence the 'no' column
    print("Re-sequencing records...")
    rows = cur.execute("SELECT id FROM budgets ORDER BY id ASC").fetchall()
    for i, r in enumerate(rows, 1):
        cur.execute("UPDATE budgets SET no = ? WHERE id = ?", [str(i), r["id"]])
    
    db.commit()
    print(f"Re-sequenced {len(rows)} records.")

    # 3. Synchronize with Google Sheets
    print("Starting synchronization with Google Sheets...")
    try:
        sync = SheetsSync()
        # We use push_all_monitoring to overwrite the sheet with our clean local state
        res = sync.push_all_monitoring(db_path)
        print(f"Sync result: {res}")
    except Exception as e:
        print(f"Sync failed: {e}")

    db.close()
    print("Cleanup complete.")

if __name__ == "__main__":
    purge_ghosts()
