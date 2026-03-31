import os
import sqlite3
import json
import re
from sheets_sync import get_sync

sync = get_sync('credentials.json')
ws = sync._worksheet('MONITORING')
all_vals = ws.get_all_values()
idx, col_map = sync._find_monitoring_header(all_vals)
norm_header = [re.sub(r'[^\w\s]', '', c.strip().lower().replace("\n", " ").replace(" ", "_")) for c in all_vals[idx]]

print(f"Header Index: {idx}")
print(f"Normalized Header (idx {idx}): {norm_header}")
print(f"Col Map (json): {json.dumps(col_map, indent=2)}")

# Find 'sahod ko' row
sh_row = None
for i, r in enumerate(all_vals):
    if i > idx and len(r) > 4 and r[4].strip().lower() == 'sahod ko':
        sh_row = r
        break

if sh_row:
    p_idx = col_map.get('proposed_budget')
    a_idx = col_map.get('actual_obligation')
    print(f"Row values: {sh_row}")
    p_val = sh_row[p_idx] if p_idx is not None else "MAP_MISSING"
    a_val = sh_row[a_idx] if a_idx is not None else "MAP_MISSING"
    print(f"Proposed ({p_idx}): {p_val}, Obliged ({a_idx}): {a_val}")
else:
    print("'sahod ko' row NOT FOUND")
