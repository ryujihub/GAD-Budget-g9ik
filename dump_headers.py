from sheets_sync import get_sync
sync = get_sync()
ws = sync._worksheet('MONITORING')
all_vals = ws.get_all_values()
idx, _ = sync._find_monitoring_header(all_vals)
header = all_vals[idx]
with open('actual_headers.txt', 'w', encoding='utf-8') as f:
    for i, v in enumerate(header):
        f.write(f"{i}: {v}\n")
print(f"Wrote {len(header)} headers to actual_headers.txt")
