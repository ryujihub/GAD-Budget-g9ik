import sqlite3
import time
from app import create_app, get_store

app = create_app()
with app.app_context():
    store = get_store(app)
    
    print("Adding dummy row to trigger push...")
    new_id = store.add_item({
        "no": "9999",
        "date": "12/31/2026",
        "office": "TEST-OFFICE",
        "particulars": "APPEND TEST RECORD",
        "ppa_allotted_budget": 5000,
        "actual_obligation": 2500,
        "status": "Request"
    })
    
    print(f"Added item ID: {new_id}. Waiting 10 seconds to ensure spreadsheet API catches up...")
    time.sleep(10)
    
    print("Now deleting item to trigger delete_rows fallback logic...")
    store.delete_item(new_id)
    print("Deleted successfully. Check Google Sheets to confirm append/delete behavior.")
