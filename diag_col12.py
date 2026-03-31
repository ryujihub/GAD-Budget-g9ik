from sheets_sync import get_sync
import re

sync = get_sync('credentials.json')
ws = sync._worksheet('MONITORING')
all_vals = ws.get_all_values()
idx, _ = sync._find_monitoring_header(all_vals)
header_row = all_vals[idx]

val = header_row[12]
c = val.strip().lower().replace("\n", " ").replace(" ", "_")
norm = re.sub(r'[^\w\s]', '', c)
print(f"Index 12 Raw: {repr(val)}")
print(f"Index 12 Norm: {repr(norm)}")
