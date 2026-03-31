from gad_store import SQLiteStore
import json

store = SQLiteStore("gad_budget.db")
summary = store.get_summary()

print("--- GRAND TOTALS (DYNAMIC) ---")
print(json.dumps(summary["grand"], indent=2))

print("\n--- PS BALANCE ---")
print(f"Calculated: {summary['grand']['ps_balance']}")

print("\n--- MOOE BALANCE ---")
print(f"Calculated: {summary['grand']['mooe_balance']}")

print("\n--- OFFICE SUMMARIES ---")
for o in summary["offices"]:
    print(f"{o['office']}: {o['budget_threshold']}")

