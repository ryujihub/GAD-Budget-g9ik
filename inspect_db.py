import sqlite3
import json

db_path = "gad_budget.db"
db = sqlite3.connect(db_path)
db.row_factory = sqlite3.Row

def dump_table(table_name):
    print(f"\n--- {table_name} ---")
    rows = db.execute(f"SELECT * FROM {table_name}").fetchall()
    for r in rows:
        print(dict(r))

dump_table("expenditures")
dump_table("aip_programs")
db.close()
