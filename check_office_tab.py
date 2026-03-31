import os
from sheets_sync import SheetsSync

def check_office_tab():
    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "credentials.json")
    sync = SheetsSync(creds)
    ws = sync._worksheet("OFFICE")
    vals = ws.get_all_values()
    print("Values in OFFICE tab:")
    for v in vals[:20]:
        print(v)

if __name__ == "__main__":
    check_office_tab()
