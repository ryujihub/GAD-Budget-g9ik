import gspread
from google.oauth2.service_account import Credentials

CRED = "credentials.json"
SS_ID = "1i5lppsscqkwMzUo1heUtPBxCiJmvFv6zD1SO6KY0HhA"

def check_tab(gc, ss_id, tab_name):
    print(f"\n--- Checking {tab_name} ---")
    ss = gc.open_by_key(ss_id)
    ws = ss.worksheet(tab_name)
    data = ws.get("A1:N20", value_render_option="FORMULA")
    if not data: return
    headers = data[0]
    for r_idx, row in enumerate(data[1:], start=2):
        for c_idx, val in enumerate(row):
            if str(val).startswith("="):
                print(f"Row {r_idx}, Col {c_idx+1}: {val}")

def main():
    creds = Credentials.from_service_account_file(CRED, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    gc = gspread.authorize(creds)
    check_tab(gc, SS_ID, "LBP2-Accounts")
    check_tab(gc, SS_ID, "LBP4-AIP-Obligated")

if __name__ == "__main__":
    main()
