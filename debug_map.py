import re

def find_header(all_values):
    for idx, row in enumerate(all_values):
        norm_row = [re.sub(r'[^\w\s]', '', c.strip().lower().replace("\n", " ").replace(" ", "_")) for c in row]
        if "office" in norm_row and "particulars" in norm_row:
            col_map = {}
            mapping_patterns = {
                "no": ["no", "no_"],
                "date": ["date"],
                "office": ["office"],
                "status": ["status"],
                "particulars": ["particulars"],
                "pow_title": ["program_of_works_title", "pow_title"],
                "pow_date_of_activity": ["program_of_works_date_of_activity", "pow_date"],
                "reference_code": ["referrence_code", "reference_code", "ref_code"],
                "ppa_allotted_budget": ["ppa_alloted_budget", "ppa_allotted_budget"],
                "ppa_description": ["program_project_activity_description", "program__project__activity_description", "ppa_description"],
                "accounts": ["accounts_object_of_expenditure", "accounts_ojbect_of_expenditure", "accounts"],
                "account_code": ["account_code_object_of_expenditure", "account_code_ojbect_of_expenditure", "account_code"],
                "proposed_budget": ["proposed_budget_earmarked", "program_of_works_proposed_budget_earmarked", "proposed_budget"],
                "actual_obligation": ["actual_obligation"],
                "payee": ["payee"],
                "caf": ["caf"],
                "obligation_number": ["obligation_number"],
                "venue_food_honorarium": ["venue_food_honorarium_and_or_materials", "venue_food_honorarium"],
                "actual_remaining_budget": ["actual_remaining_budget"],
                "remarks": ["remarks"]
            }
            for field, patterns in mapping_patterns.items():
                for pattern in patterns:
                    col_base = re.sub(r'[^\w\s]', '', pattern.lower().replace(" ", "_"))
                    if col_base in norm_row:
                        col_map[field] = norm_row.index(col_base)
                        break
            return idx, col_map, norm_row
    return None, None, None

vals = [['', '', '', ''], ['NO.', 'DATE', 'OFFICE', 'STATUS', 'PARTICULARS', 'PROGRAM OF WORKS : TITLE', 'PROGRAM OF WORKS : DATE OF ACTIVITY', 'REFERENCE CODE', 'PPA ALLOTTED BUDGET', 'PROGRAM / PROJECT / ACTIVITY DESCRIPTION', 'ACCOUNTS (OBJECT OF EXPENDITURE)', 'ACCOUNT CODE (OBJECT OF EXPENDITURE)', 'PROPOSED BUDGET EARMARKED', 'ACTUAL OBLIGATION', 'PAYEE', 'CAF', 'OBLIGATION NUMBER', 'VENUE FOOD HONORARIUM AND / OR MATERIALS', 'ACTUAL REMAINING BUDGET', 'REMARKS']]
idx, col_map, norm = find_header(vals)
print(f"Index: {idx}")
print(f"Norm at idx: {norm}")
print(f"Index for proposed_budget: {col_map.get('proposed_budget')}")
print(f"Target norm string was: {norm[12]}")
print(f"Target pattern was: 'proposed_budget_earmarked'")
print(f"Comparison: {norm[12] == 'proposed_budget_earmarked'}")
