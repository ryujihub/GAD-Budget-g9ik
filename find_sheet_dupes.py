from sheets_sync import SheetsSync
import os

sync = SheetsSync('credentials.json')

def find_sheet_dupes():
    ws = sync._worksheet('MONITORING')
    all_values = ws.get_all_values()
    header_row_idx, col_map = sync._find_monitoring_header(all_values)
    data_rows = all_values[header_row_idx + 1:]
    
    key_cols = [
        "date", "office", "particulars", "reference_code",
        "account_code", "payee", "obligation_number",
        "proposed_budget", "actual_obligation",
    ]
    
    seen = {}
    dupes = []
    
    for i, raw in enumerate(data_rows, start=header_row_idx + 2):
        row = sync._map_monitoring_row(raw, col_map)
        no = (row.get("no") or "").strip()
        if not no: continue
        
        def _get(field):
             idx = col_map.get(field)
             if idx is None or idx >= len(raw): return ""
             return (raw[idx] or "").strip().lower()
             
        sig = tuple(_get(k) for k in key_cols)
        if sig in seen:
             dupes.append((i, no, seen[sig], sig))
        else:
             seen[sig] = no
             
    print(f"Duplicates in sheet by signature: {len(dupes)}")
    for d in dupes:
         print(f"Row {d[0]} (No {d[1]}) has same signature as No {d[2]}")
         print(f"  SIG: {d[3]}")
         
if __name__ == "__main__":
    find_sheet_dupes()
