from decimal import Decimal, InvalidOperation


def number(value):
    try:
        n = Decimal(str(value))
        if n.is_finite():
            return n
    except InvalidOperation:
        pass
    return Decimal(-1)


def audit(rows, stock, trim, kerf):
    errors = []
    if not rows:
        errors.append((1, "Empty table"))
    for row in rows:
        line = row["line"]
        for key in ("Material", "Profile", "PartNo"):
            if not row[key]:
                errors.append((line, "Missing " + key))
        qty = number(row["Qty"])
        if qty <= 0 or qty != int(qty):
            errors.append((line, "Qty must be a positive integer"))
        length = number(row["Length_mm"])
        if length <= 0:
            errors.append((line, "Length_mm must be positive"))
        elif length + trim > stock:
            errors.append((line, "Overlength including trim"))
        elif length + trim + kerf > stock:
            errors.append((line, "Insufficient kerf allowance"))
        if row["UnitMass_kg"] and number(row["UnitMass_kg"]) <= 0:
            errors.append((line, "Invalid UnitMass_kg"))
    return errors
