import sqlite3
from gad_store import SQLiteStore

def verify():
    db_path = "gad_budget.db"
    store = SQLiteStore(db_path)
    
    # 1. Get summary BEFORE
    print("--- SUMMARY BEFORE ---")
    data_before = store.get_summary()
    grand_before = data_before['grand']
    mgado_before = next(o for o in data_before['offices'] if o['office'] == 'MGADO')
    print(f"Grand Obligated: {grand_before['total_obligated']}")
    print(f"MGADO Obligated: {mgado_before['obligated']}")

    # 2. Add a record
    print("\n--- ADDING TEST RECORD ---")
    test_data = {
        "no": "VERIFY-1",
        "date": "2026-03-19",
        "office": "MGADO",
        "status": "Completed",
        "particulars": "VERIFICATION RECORD",
        "reference_code": "1000-001-3-9-99-001-001-001-001",
        "ppa_allotted_budget": 1000000.0,
        "actual_obligation": 10000.0,
        "proposed_budget": 0.0,
    }
    new_id = store.add_item(test_data)

    # 3. Get summary AFTER
    print("\n--- SUMMARY AFTER ---")
    data_after = store.get_summary()
    grand_after = data_after['grand']
    mgado_after = next(o for o in data_after['offices'] if o['office'] == 'MGADO')
    print(f"Grand Obligated: {grand_after['total_obligated']}")
    print(f"MGADO Obligated: {mgado_after['obligated']}")
    
    # Verify change
    if grand_after['total_obligated'] == grand_before['total_obligated'] + 10000:
        print("\nSUCCESS: Grand Total updated dynamically!")
    else:
        print("\nFAILURE: Grand Total did not update correctly.")

    if mgado_after['obligated'] == mgado_before['obligated'] + 10000:
        print("SUCCESS: Office Summary updated dynamically!")
    else:
        print("FAILURE: Office Summary did not update correctly.")

    # Cleanup
    store.delete_item(new_id)

if __name__ == "__main__":
    verify()
