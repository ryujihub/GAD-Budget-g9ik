import sqlite3
import time
import sys

def monitor(duration=30):
    db_path = 'gad_budget.db'
    conn = sqlite3.connect(db_path)
    
    # Get initial max ID
    last_id = conn.execute("SELECT MAX(id) FROM budgets").fetchone()[0] or 0
    print(f"Monitoring started. Current Max ID: {last_id}")
    
    start_time = time.time()
    while time.time() - start_time < duration:
        curr_max = conn.execute("SELECT id, no, particulars, created_at, synced_at FROM budgets WHERE id > ?", [last_id]).fetchall()
        for r in curr_max:
            print(f"[{time.strftime('%H:%M:%S')}] NEW ROW: {r}")
            last_id = max(last_id, r[0])
        time.sleep(0.5)
    print("Monitoring ended.")

if __name__ == "__main__":
    dur = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    monitor(dur)
