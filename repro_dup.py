import os
import sqlite3
import time
from gad_store import SQLiteStore
from sheets_sync import SheetsSync

# Dummy sync class to avoid network calls but simulate delay
class MockSync:
    def push_budget_row(self, db_path, item_id, old_row=None):
        print(f"Pushing row {item_id} to sheet...")
        time.sleep(0.5) # Simulate latency
        return True
    
    def pull_summary(self, db_path): return {"ok": True}
    def pull_lbp2(self, db_path): return {"ok": True}
    def pull_lbp4(self, db_path): return {"ok": True}
    
    def sync_monitoring(self, db_path):
        print("Syncing monitoring...")
        # Simulate Phase 1: pull from sheet (return empty if push hasn't landed)
        # Phase 2: push SQLite-only
        with sqlite3.connect(db_path) as db:
            db.row_factory = sqlite3.Row
            local_rows = db.execute("SELECT * FROM budgets").fetchall()
            for r in local_rows:
                # In real code, it checks age_seconds < 120
                print(f"Detected SQLite-only row {r['id']}, age is new. PUSHING AGAIN.")
        return {"pushed": 1}

def test():
    db_path = "repro.db"
    if os.path.exists(db_path): os.remove(db_path)
    
    sync = MockSync()
    store = SQLiteStore(db_path, sync=sync)
    
    new_record = {
        "no": "177",
        "date": "2026-03-26",
        "office": "TEST OFFICE",
        "particulars": "REPRO RECORD",
        "obligation_number": "REF-001",
        "proposed_budget": 1000.0,
        "actual_obligation": 1000.0
    }
    
    print("Adding item...")
    new_id = store.add_item(new_record)
    print(f"Item added with ID: {new_id}")
    
    # Simulate background sync running immediately
    sync.sync_monitoring(db_path)

if __name__ == "__main__":
    test()
