# GAD Budget Monitoring (Web App)

A professional Gender and Development (GAD) Budget Monitoring application built with **Flask + SQLite** and fully integrated with **Google Sheets** as the primary database.

## 🚀 Key Features

- **Automatic Background Refreshes**: The app automatically pulls the latest changes from the spreadsheet every 10 seconds and upon application startup.
- **Admin Authentication**: Secure access control for GAD officials. Sensitive budget monitoring, expenditures, and AIP program data are protected, while the Summary remains public for transparency.
- **Unified Summary Report**: A comprehensive, easy-to-read report that tracks budget thresholds and utilization across all offices.
- **Formula-Aware Updates**: The sync engine respects spreadsheet integrity by automatically skipping formula-protected columns (VLOOKUPs, calculations).

## 📄 Pages

- **Welcome**: System introduction and public navigation.
- **Summary (Public)**: Office-level and grand total reports, accessible to the general population.
- **GAD Budget Monitoring (Admin)**: Full transaction ledger with real-time spreadsheet synchronization.
- **Expenditures (Admin)**: Detailed breakdown of objects of expenditure (LBP2).
- **AIP Programs (Admin)**: AIP program list and budget allocations (LBP4).

## 🛠️ Google Sheets Integration

The application uses the Google Sheets API to maintain a two-way sync with the following spreadsheet:
- **Spreadsheet URL**: [GAD Budget Monitoring Sheet](https://docs.google.com/spreadsheets/d/1i5lppsscqkwMzUo1heUtPBxCiJmvFv6zD1SO6KY0HhA)

### 📊 Tabs Synced
- **MONITORING** ↔ `budgets` table (Real-time Two-way)
- **SUMMARY** → `office_summary` + `grand_totals` (Periodic Pull)
- **LBP2-Accounts** → `expenditures` (Periodic Pull)
- **LBP4-AIP-Obligated** → `aip_programs` (Periodic Pull)

## 🔐 Administrative Access

The application includes a secure gateway for authorized GAD officials:

- **Username**: `ADMIN`
- **Password**: `gadmontalban`

Click **"Please Login"** in the top right corner to access administrative features.

## 💻 Getting Started

### Prerequisites

1.  **Python 3.10+**
2.  **Google Service Account**: Place your `credentials.json` file in the project root.
3.  **Spreadsheet Access**: Ensure the service account email has **Editor** access to the target spreadsheet.

### Installation & Run

```powershell
# Clone or navigate to the project
cd "C:\Users\Administrator\GAD-Budget"

# Activate virtual environment
.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Start the application
python app.py
```

Open `http://127.0.0.1:5000/` in your browser.

## ⚙️ Configuration (.env)

| Variable                         | Description                                    |
| -------------------------------- | ---------------------------------------------- |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to your service account JSON file.        |
| `FLASK_SECRET_KEY`               | Secret key for Flask session security.         |
| `SPREADSHEET_ID`                 | The ID of the Google Spreadsheet to sync with. |
