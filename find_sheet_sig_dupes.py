"""
Pull all rows from the sheet and show which ones would collide on the 9-field index.
"""
import os, sys
from dotenv import load_dotenv
load_dotenv()
sys.path.insert(0, '.')

CREDS = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")
from sheets_sync import SheetsSync

sync = SheetsSync(CREDS)
ws = sync._worksheet("Monitoring")
all_values = ws.get_all_values()
header_row_idx, col_map = sync._find_monitoring_header(all_values)
data_rows = all_values[header_row_idx + 1:]

def sig(row):
    r = sync._map_monitoring_row(row, col_map)
    return (
        (r.get("date") or "").strip().lower(),
        (r.get("office") or "").strip().lower(),
        (r.get("particulars") or "").strip().lower(),
        (r.get("reference_code") or "").strip().lower(),
        (r.get("account_code") or "").strip().lower(),
        (r.get("payee") or "").strip().lower(),
        (r.get("obligation_number") or "").strip().lower(),
        round(float(str(r.get("proposed_budget") or 0).replace(",", "") or 0), 2),
        round(float(str(r.get("actual_obligation") or 0).replace(",", "") or 0), 2),
    )

seen = {}
dupes = []
for i, row in enumerate(data_rows):
    s = sig(row)
    if s in seen:
        dupes.append((seen[s], i, s))
    else:
        seen[s] = i

print(f"Total sheet rows: {len(data_rows)}")
print(f"Duplicate 9-field signatures: {len(dupes)}")
for d in dupes[:10]:
    print(f"  Row {d[0]+header_row_idx+2} == Row {d[1]+header_row_idx+2}: {d[2][:3]}...")
