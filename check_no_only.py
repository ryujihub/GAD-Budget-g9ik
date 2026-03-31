from sheets_sync import SheetsSync
import os

sync = SheetsSync('credentials.json')

def check_no_only():
    ws = sync._worksheet('MONITORING')
    all_values = ws.get_all_values()
    header_row_idx, col_map = sync._find_monitoring_header(all_values)
    data_rows = all_values[header_row_idx + 1:]
    
    has_no_count = 0
    for raw in data_rows:
        row = sync._map_monitoring_row(raw, col_map)
        if (row.get("no") or "").strip():
             has_no_count += 1
             
    print(f"Total rows with 'No' in sheet: {has_no_count}")
    
if __name__ == "__main__":
    check_no_only()
