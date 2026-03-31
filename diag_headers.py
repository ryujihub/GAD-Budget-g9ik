import json
import re
from sheets_sync import get_sync

sync = get_sync('credentials.json')
ws = sync._worksheet('MONITORING')
all_vals = ws.get_all_values()
idx, _ = sync._find_monitoring_header(all_vals)
header_row = all_vals[idx]

import re
for i, val in enumerate(header_row):
    # Normalized c = c.strip().lower().replace("\n", " ").replace(" ", "_")
    c = val.strip().lower().replace("\n", " ").replace(" ", "_")
    norm = re.sub(r'[^\w\s]', '', c)
    print(f"Index {i}: Raw={repr(val)}, CleanNorm={repr(norm)}")
