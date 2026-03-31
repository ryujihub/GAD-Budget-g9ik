import json
from sheets_sync import get_sync
sync = get_sync('credentials.json')
all_vals = sync._worksheet('MONITORING').get_all_values()
idx, col_map = sync._find_monitoring_header(all_vals)
print("COL_MAP JSON START")
print(json.dumps(col_map, indent=2))
print("COL_MAP JSON END")
