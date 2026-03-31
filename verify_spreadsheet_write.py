import os
import time
from gad_store import make_store
from sheets_sync import SheetsSync

DB_PATH = "gad_budget.db"
CRED = "credentials.json"

def main():
    print("--- Starting Spreadsheet Write Verification ---")
    sync = SheetsSync(CRED)
    store = make_store(DB_PATH, sync)
    
    # 1. ADD TEST ITEM
    print("Step 1: Adding test budget item...")
    test_row = {
        "no": "TEST-001",
        "date": "2026-03-18",
        "office": "TEST OFFICE",
        "status": "Planned",
        "particulars": "VERIFY SYNC ITEM",
        "reference_code": "REF-TEST",
        "ppa_allotted_budget": 500.00,
        "actual_obligation": 100.00,
        "remarks": "Delete me if you see me"
    }
    try:
        item_id = store.add_item(test_row)
        print(f"Added local Budget ID: {item_id}.")
        store.delete_item(item_id)
        print(f"Deleted Budget ID: {item_id}.")
        
        # 2. EXPENDITURE
        print("\nStep 2: Testing Expenditure sync...")
        exp_row = {
            "no": "X-001", "object_name": "TEST OBJECT", "account_code": "5-01-01-010",
            "allotted_budget": 5000.00, "earnmarked": 0, "actual_obligated": 0
        }
        exp_id = store.add_expenditure(exp_row)
        print(f"Added local Expenditure ID: {exp_id}.")
        store.delete_expenditure(exp_id)
        print(f"Deleted Expenditure ID: {exp_id}.")

        # 3. AIP PROGRAM
        print("\nStep 3: Testing AIP Program sync...")
        aip_row = {
            "ref_code": "AIP-TEST", "office": "TEST", "description": "TEST PROGRAM",
            "ps_budget": 1000, "mooe_budget": 2000, "co_budget": 3000,
            "total_budget": 6000, "status": "Planned"
        }
        aip_id = store.add_aip_program(aip_row)
        print(f"Added local AIP ID: {aip_id}.")
        store.delete_aip_program(aip_id)
        print(f"Deleted AIP ID: {aip_id}.")

    except Exception as e:
        print(f"Verification failed: {e}")
        import traceback
        traceback.print_exc()
        return

    print("\nVerification script finished. Please check the Spreadsheet 'MONITORING' tab for results history.")

if __name__ == "__main__":
    main()
