import os
from sheets_sync import SheetsSync

def check_sheet():
    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")
    sync = SheetsSync(creds)
    ws = sync._worksheet("MONITORING")
    vals = ws.get_all_values()
    print(f"Total rows in sheet (including header): {len(vals)}")
    
    header_idx, col_map = sync._find_monitoring_header(vals)
    if header_idx is not None:
        data_rows = vals[header_idx+1:]
        print(f"Data rows in sheet: {len(data_rows)}")
        # Check for blanks in sheet
        blanks = 0
        for r in data_rows:
            # Match sync logic for has_data
            row_office = r[col_map.get("office", 2)].strip() if col_map.get("office") is not None else ""
            row_parts = r[col_map.get("particulars", 4)].strip() if col_map.get("particulars") is not None else ""
            if not row_office and not row_parts:
                blanks += 1
        print(f"Blanks/Empty office+parts in sheet: {blanks}")

if __name__ == "__main__":
    check_sheet()
