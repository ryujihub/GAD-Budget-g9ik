from sheets_sync import get_sync
import gspread

sync = get_sync()
ws = sync._worksheet('MONITORING')
all_vals = ws.get_all_values()
idx, col_map = sync._find_monitoring_header(all_vals)

rows_to_clear = []
for i, srow in enumerate(all_vals[idx+1:], start=idx+2):
    no = srow[col_map.get('no', 0)].strip() if 'no' in col_map else ""
    office = srow[col_map.get('office', 2)].strip() if 'office' in col_map else ""
    parts = srow[col_map.get('particulars', 4)].strip() if 'particulars' in col_map else ""
    
    # Garbage criteria: Duplicate NO. with blank particulars
    # Or rows that have "Enter Reference Code" in Reference Code column (7) but blank office
    ref = srow[col_map.get('reference_code', 7)].strip() if 'reference_code' in col_map else ""
    
    is_garbage = False
    if (no == '175' and not parts and i > 176): # Only keep the first 175
         is_garbage = True
    elif no in ('176', '177', '178') and not parts:
         is_garbage = True
    elif not office and not parts and (no or ref):
         is_garbage = True
         
    if is_garbage:
        rows_to_clear.append(i)

print(f"Planning to clear {len(rows_to_clear)} rows: {rows_to_clear}")

# Formula columns (0-indexed): I(8), J(9), L(11), S(18)
# We clear everything else: A-H(0-7), K(10), M-R(12-17), T(19)
clear_indices = [0, 1, 2, 3, 4, 5, 6, 7, 10, 12, 13, 14, 15, 16, 17, 19]

reqs = []
for row_idx in rows_to_clear:
    for cidx in clear_indices:
        a1 = gspread.utils.rowcol_to_a1(row_idx, cidx + 1)
        reqs.append({"range": a1, "values": [[""]]})

if reqs:
    try:
        ws.batch_update(reqs)
        print(f"Cleared {len(rows_to_clear)} rows.")
    except Exception as e:
        print(f"Failed to clear rows: {e}")
else:
    print("Nothing to clear.")
