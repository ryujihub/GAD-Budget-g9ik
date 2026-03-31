import sqlite3
from collections import Counter

db = sqlite3.connect('gad_budget.db')
db.row_factory = sqlite3.Row
rows = db.execute("SELECT * FROM budgets").fetchall()

print(f"Total rows: {len(rows)}")

# Key: (no, date, office, particulars)
composite_keys = []
for r in rows:
    key = (
        str(r['no']).strip(),
        str(r['date']).strip(),
        str(r['office']).strip(),
        str(r['particulars']).strip()
    )
    composite_keys.append(key)

duplicates = [k for k, v in Counter(composite_keys).items() if v > 1]
print(f"Composite Key Duplicates: {len(duplicates)}")
if duplicates:
    print("Example duplicate key:")
    print(duplicates[0])

# Obligation Number duplicates
obl_nos = [str(r['obligation_number']).strip() for r in rows if r['obligation_number'] and r['obligation_number'].strip() not in ('', '-')]
obl_dups = [k for k, v in Counter(obl_nos).items() if v > 1]
print(f"Obligation Number Duplicates: {len(obl_dups)}")
if obl_dups:
    print("Example duplicate obl_no:")
    print(obl_dups[0])

# Just particulars and office
part_offices = [(str(r['particulars']).strip(), str(r['office']).strip()) for r in rows]
po_dups = [k for k, v in Counter(part_offices).items() if v > 1]
print(f"Particulars+Office Duplicates: {len(po_dups)}")
if po_dups:
    print("Example duplicate part+office:")
    print(po_dups[0])
    # Show counts for top 5
    top = Counter(part_offices).most_common(5)
    for k, v in top:
        if v > 1:
            print(f"  {k}: {v} times")
