import sqlite3
from gad_store import SQLiteStore

db_path = "gad_budget.db"
store = SQLiteStore(db_path)

# 1. Check current state
print("--- BEFORE ADDING RECORD ---")
aip = [r for r in store.list_aip_programs() if "Provision of Permanent" in r["description"]]
if aip:
    p = aip[0]
    print(f"Obligated: {p['obligated']} | Expenses: {p['expenses']} | Balance: {p['balance']}")

# 2. Add a test record
print("\n--- ADDING TEST RECORD ---")
test_data = {
    "no": "TEST-999",
    "date": "2026-03-19",
    "office": "MGADO",
    "status": "Completed",
    "particulars": "TEST RECORD FOR REPRODUCTION",
    "reference_code": "1000-001-3-9-99-001-001-001-001",
    "ppa_allotted_budget": 1000000.0,
    "actual_obligation": 50000.0,
    "proposed_budget": 0.0,
}
new_id = store.add_item(test_data)
print(f"Added record ID: {new_id}")

# 3. Check state after adding
print("\n--- AFTER ADDING RECORD ---")
aip = [r for r in store.list_aip_programs() if "Provision of Permanent" in r["description"]]
if aip:
    p = aip[0]
    print(f"Obligated: {p['obligated']} | Expenses: {p['expenses']} | Balance: {p['balance']}")

# 4. Cleanup (optional, but let's keep it for a second to verify manually if needed)
# store.delete_item(new_id)
