from sheets_sync import get_sync
import re

sync = get_sync('credentials.json')
ws = sync._worksheet('MONITORING')
all_vals = ws.get_all_values()
idx, _ = sync._find_monitoring_header(all_vals)
header_row = all_vals[idx]

import re
for i in (10, 11, 12):
    val = header_row[i]
    c = val.strip().lower().replace("\n", " ").replace(" ", "_")
    norm = re.sub(r'[^\w\s]', '', c)
    print(f"I:{i} R:{repr(val)[:50]}")
    print(f"I:{i} N:{repr(norm)}")
