import sqlite3
from app import create_app, get_store

app = create_app()
with app.app_context():
    store = get_store(app)
    db = sqlite3.connect('gad_budget.db')
    row = db.execute("SELECT id FROM budgets WHERE particulars = 'VERIFICATION TEST'").fetchone()
    if row:
        print(f"Deleting test record ID {row[0]}...")
        store.delete_item(row[0])
    db.close()
