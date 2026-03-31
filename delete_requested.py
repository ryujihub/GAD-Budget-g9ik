import sqlite3
from app import create_app, get_store

app = create_app()
with app.app_context():
    store = get_store(app)
    
    # 1. Delete ID 360 (NO 177, SAHOD)
    id_to_del = 360
    row = store.get_item(id_to_del)
    if row:
        print(f"Deleting ID {id_to_del}: {row['particulars']}")
        store.delete_item(id_to_del)
    else:
        print(f"ID {id_to_del} not found in DB.")

    # 2. Delete NO 84 (The blank row) from the spreadsheet directly
    # since it's not in our DB but is in the sheet.
    sync = app.extensions["sheets_sync"]
    print("Attempting to delete NO 84 from spreadsheet...")
    # Based on screenshot, row_no is 84, others seem empty/null
    success = sync.delete_budget_row(store.db_path, row_no="84", obligation_number="")
    print(f"Delete NO 84 success: {success}")
