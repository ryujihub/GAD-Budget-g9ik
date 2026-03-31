from sheets_sync import SheetsSync
import os

sync = SheetsSync('credentials.json')
ws = sync._worksheet('MONITORING')
vals = ws.get_all_values()
header_row_idx, col_map = sync._find_monitoring_header(vals)
if header_row_idx is not None:
    data_rows = vals[header_row_idx+1:]
    # filter out totally empty rows (check if some key columns are present)
    data_rows = [r for r in data_rows if any(c.strip() for c in r)]
    print(f"Sheet Records (non-empty): {len(data_rows)}")
else:
    print("Header not found.")
