import csv
import re
from pathlib import Path
from openpyxl import load_workbook

FIELDS = "ItemNo PartNo Profile Material Length_mm Qty UnitMass_kg Angle1_deg Angle2_deg".split()


def normalize(value):
    value = re.sub(r"\s+", " ", value.strip().upper())
    value = re.sub(r"(?<=\d)\s*[X×]\s*(?=\d)", "x", value)
    return re.sub(r"^(RHS|SHS|IPE|L)\s*(?=\d)", r"\1 ", value)


def read(path):
    path = Path(path)
    if path.suffix.lower() == ".xlsx":
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            table = list(book.active.values)
        finally:
            book.close()
    elif path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            table = list(csv.reader(stream))
    else:
        raise ValueError("Expected CSV or XLSX")
    if not table:
        return []
    keys = [str(k).strip().lower() for k in table[0]]
    if len(set(keys)) != len(keys):
        raise ValueError("Duplicate headers")
    rows = []
    for i, cells in enumerate(table[1:], 2):
        data = dict(zip(keys, ("" if c is None else str(c).strip() for c in cells)))
        if any(data.values()):
            row = {k: data.get(k.lower(), "") for k in FIELDS}
            row.update(line=i, Profile=normalize(row["Profile"]), Material=row["Material"].upper())
            rows.append(row)
    return rows
