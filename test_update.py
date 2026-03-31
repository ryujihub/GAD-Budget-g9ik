import sqlite3
from app import create_app, get_store

app = create_app()
with app.app_context():
    store = get_store(app)
    # Get a header row
    headers = [r for r in store.list_aip_programs() if r['is_header'] == 1]
    target = headers[0]
    print(f"Original: {target['description']}")
    
    # Update it
    target['description'] = target['description'] + " - DEVTEST"
    store.update_aip_program(target['id'], target)
    
    print("Updated local and pushed.")
    
    # Now trigger pull from sheets
    app.extensions["sheets_sync"].pull_lbp4(store.db_path)
    print("Pulled from sheets.")
    
    # Check if duplicate exists
    all_rows = store.list_aip_programs()
    matches = [r for r in all_rows if "DEVTEST" in r['description']]
    print(f"Found {len(matches)} matches.")
    if len(matches) > 1:
        print("DUPLICATION DETECTED!")
    else:
        print("SUCCESS! No duplication.")
        
    # Revert
    target['description'] = target['description'].replace(" - DEVTEST", "")
    store.update_aip_program(target['id'], target)
    app.extensions["sheets_sync"].pull_lbp4(store.db_path)
    print("Reverted.")
