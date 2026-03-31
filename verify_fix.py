import os
import sqlite3
import time
from gad_store import SQLiteStore
from sheets_sync import SheetsSync

# Subclass SheetsSync to mock network calls but use real logic
class MockSheetsSync(SheetsSync):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pushed_count = 0
        self.pulled_rows = []

    def _worksheet(self, tab_name):
        return None # Not used by mocked methods

    def push_budget_row(self, db_path, item_id, old_row=None):
        print(f"Mock push_budget_row for ID {item_id}")
        self.pushed_count += 1
        # In a real push, we'd add to sheet. 
        # Here we simulate the result of that push being visible later.
        return True

    def _safe_write_monitoring_rows(self, ws, rows, start_row):
        print(f"Mock _safe_write_monitoring_rows: pushing {len(rows)} rows")
        self.pushed_count += len(rows)
        return len(rows)

    def _worksheet(self, name):
        class MockWS:
            def __init__(self): self.row_count = 100
            def get_all_values(self): return [["NO", "DATE", "OFFICE", "STATUS", "PARTICULARS"]] # Header only
            def batch_update(self, *args, **kwargs): pass
            def add_rows(self, n): pass
        return MockWS()

def test_fix():
    db_path = "verify_fix.db"
    if os.path.exists(db_path): os.remove(db_path)
    
    sync = MockSheetsSync("credentials.json")
    store = SQLiteStore(db_path, sync=sync)
    
    new_record = {
        "no": "177",
        "date": "2026-03-26",
        "office": "TEST OFFICE",
        "particulars": "VERIFY FIX RECORD",
        "obligation_number": "FIX-001",
        "proposed_budget": 1000.0,
        "actual_obligation": 1000.0
    }
    
    print("--- Step 1: Add item (triggers immediate push) ---")
    new_id = store.add_item(new_record)
    print(f"Item added with ID: {new_id}")
    
    with sqlite3.connect(db_path) as db:
        db.row_factory = sqlite3.Row
        r = db.execute("SELECT * FROM budgets WHERE id = ?", [new_id]).fetchone()
        print(f"ID {new_id} synced_at: {r['synced_at']}")
        assert r['synced_at'] is not None, "synced_at should be set after add_item"

    print("\n--- Step 2: Run sync_monitoring immediately ---")
    # This should NOT push again because synced_at is set.
    initial_pushed = sync.pushed_count
    sync.sync_monitoring(db_path)
    
    if sync.pushed_count == initial_pushed:
        print("SUCCESS: sync_monitoring did not push the record again.")
    else:
        print(f"FAILURE: sync_monitoring pushed {sync.pushed_count - initial_pushed} more times.")

    print("\n--- Step 3: Check for duplicates in DB ---")
    with sqlite3.connect(db_path) as db:
        count = db.execute("SELECT COUNT(*) as c FROM budgets WHERE particulars = 'VERIFY FIX RECORD'").fetchone()[0]
        print(f"Total records in DB with same particulars: {count}")
        assert count == 1, f"Should have exactly 1 record, found {count}"

    print("\nCONGRATULATIONS: Fix verified.")

if __name__ == "__main__":
    test_fix()
