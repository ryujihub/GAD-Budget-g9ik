import sqlite3
import datetime
db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row

# From screenshot:
row = {
    "no": "177",
    "date": "", # Blank in screenshot
    "office": "MGADO",
    "status": "Planned", 
    "particulars": "", # Blank in screenshot
    "pow_title": "",
    "pow_date_of_activity": "",
    "reference_code": "1000-001-3-9-99-001-001-001",
    "ppa_allotted_budget": 7769794.00,
    "ppa_description": "Provision of Permanent",
    "accounts": "PS-Salaries & Wages-Regular",
    "account_code": "5-01-01-010",
    "proposed_budget": 0.00,
    "actual_obligation": 7769794.00,
    "payee": "",
    "caf": "",
    "obligation_number": "",
    "venue_food_honorarium": "",
    "remarks": "",
    "actual_remaining_budget": 0.00
}

def _safe_float(v):
    if not v: return 0.0
    return float(v)

try:
    db.execute(
        """
        INSERT INTO budgets (
          no, date, office, status, particulars,
          pow_title, pow_date_of_activity, reference_code,
          ppa_allotted_budget, ppa_description,
          accounts, account_code,
          proposed_budget, actual_obligation,
          payee, caf, obligation_number,
          venue_food_honorarium, actual_remaining_budget,
          remarks, created_at
        )
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        [
            row.get("no"), row.get("date"), row.get("office", ""),
            row.get("status", "Planned"), row.get("particulars"),
            row.get("pow_title"), row.get("pow_date_of_activity"),
            row.get("reference_code"),
            _safe_float(row.get("ppa_allotted_budget")),
            row.get("ppa_description"),
            row.get("accounts"), row.get("account_code"),
            _safe_float(row.get("proposed_budget")),
            _safe_float(row.get("actual_obligation")),
            row.get("payee"), row.get("caf"),
            row.get("obligation_number"),
            row.get("venue_food_honorarium"),
            _safe_float(row.get("ppa_allotted_budget")) - _safe_float(row.get("actual_obligation")), # CALCULATED
            row.get("remarks"),
            datetime.datetime.utcnow().isoformat(timespec="seconds"),
        ],
    )
    db.commit()
    print("Inserted successfully!")
except sqlite3.IntegrityError as e:
    print(f"IntegrityError: {e}")
