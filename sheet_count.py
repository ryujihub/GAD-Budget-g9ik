"""
Check what the Google Sheet has vs what the DB has.
"""
import os, sys
from dotenv import load_dotenv
load_dotenv()

sys.path.insert(0, '.')
from sheets_sync import SheetsSync

CREDS = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")
sync = SheetsSync(CREDS)

ws = sync._worksheet("Monitoring")
all_values = ws.get_all_values()
header_row_idx, col_map = sync._find_monitoring_header(all_values)

if header_row_idx is None:
    print("Header not found!")
else:
    data_rows = all_values[header_row_idx + 1:]
    non_empty = [r for r in data_rows if any(c.strip() for c in r)]
    print(f"Sheet header at row index: {header_row_idx}")
    print(f"Total sheet data rows (non-empty): {len(non_empty)}")
    print(f"Total sheet data rows (all):       {len(data_rows)}")
