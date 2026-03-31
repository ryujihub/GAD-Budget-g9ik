import os
import sys
from app import create_app, get_store

def test_delete():
    app = create_app()
    with app.app_context():
        store = get_store(app)
        sync = app.extensions.get("sheets_sync")
        
        if not sync:
            print("SheetsSync not found in app extensions.")
            return

        # 1. Create a unique test record
        test_no = "999-DELETE-TEST"
        test_parts = "DELETE TEST " + os.urandom(4).hex()
        test_data = {
            "no": test_no,
            "date": "2026-03-23",
            "office": "MGADO",
            "status": "Planned",
            "particulars": test_parts,
            "reference_code": "1000-001-3-9-99-001-001-001-001",
            "ppa_allotted_budget": 1000.0,
            "actual_obligation": 0.0,
            "proposed_budget": 0.0,
        }
        
        print(f"--- Step 1: Adding test record: {test_parts} ---")
        item_id = store.add_item(test_data)
        print(f"Added local ID: {item_id}")
        
        # Verify sync push
        try:
            print("Pushing to sheets...")
            sync.push_budget_row(store.db_path, item_id)
        except Exception as e:
            print(f"Push failed: {e}")
            return

        # 2. Check if it exists in the sheet (indirectly by calling delete)
        print("\n--- Step 2: Attempting to delete the record ---")
        try:
            # We use the same parameters gad_store uses
            success = sync.delete_budget_row(
                store.db_path, 
                row_no=test_no, 
                obligation_number="", 
                office="MGADO", 
                particulars=test_parts
            )
            print(f"Remote delete success: {success}")
            
            # 3. Check local delete
            store.delete_item(item_id)
            print("Local delete called.")
            
            row = store.get_item(item_id)
            if row:
                print("FAILURE: Local record still exists!")
            else:
                print("SUCCESS: Local record deleted.")
                
        except Exception as e:
            print(f"Delete failed with error: {e}")

if __name__ == "__main__":
    test_delete()
