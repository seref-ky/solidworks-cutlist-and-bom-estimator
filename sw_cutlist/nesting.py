from collections import defaultdict
from .audit import number, audit


def pack(parts, capacity, kerf, method):
    bars = []
    for part in sorted(parts, key=lambda p: -p["mm"]):
        need = part["mm"] + kerf
        if need > capacity:
            raise ValueError("Cut exceeds usable stock")
        fits = (b for b in bars if b["tail_mm"] >= need)
        bar = next(fits, None) if method == "ffd" else min(
            fits, key=lambda b: b["tail_mm"], default=None)
        if bar is None:
            bar = dict(cuts=[], tail_mm=capacity)
            bars.append(bar)
        bar["cuts"].append(part)
        bar["tail_mm"] -= need
    return bars


def estimate(rows, stock=6000, kerf=3, trim=20, minimum=500, method="auto", rates=None):
    stock, kerf, trim, minimum = map(number, (stock, kerf, trim, minimum))
    rates = {k.upper(): number(v) for k, v in (rates if rates is not None else {"S235JR": 1.2}).items()}
    if min(kerf, trim, minimum, *rates.values()) < 0 or trim >= stock:
        raise ValueError("Invalid rates or stock settings")
    errors = audit(rows, stock, trim, kerf)
    report = dict(status="FAIL" if errors else "PASS", errors=errors, families=[],
                  stock_mm=stock, kerf_mm=kerf, trim_mm=trim, minimum_mm=minimum,
                  reference_eur_kg=rates, rows=rows)
    if errors:
        return report
    groups = defaultdict(list)
    for r in rows:
        groups[r["Profile"], r["Material"]].extend(
            [dict(part=r["PartNo"], mm=number(r["Length_mm"]), line=r["line"])] * int(number(r["Qty"])))

    def score(candidate):
        bars = candidate[1]
        usable = [b["tail_mm"] for b in bars if b["tail_mm"] >= minimum]
        return len(bars), -sum(usable), -max(usable, default=0)

    for (profile, material), parts in sorted(groups.items()):
        methods = ("ffd", "bfd") if method == "auto" else (method,)
        chosen, bars = min(((m, pack(parts, stock-trim, kerf, m)) for m in methods), key=score)
        for bar in bars:
            bar["reuse"] = bar["tail_mm"] >= minimum
        source = [r for r in rows if (r["Profile"], r["Material"]) == (profile, material)]
        cut = sum(p["mm"] for p in parts)
        gross = net = cost = None
        if all(r["UnitMass_kg"] for r in source):
            net = sum(number(r["UnitMass_kg"]) * number(r["Qty"]) for r in source)
            gross = net * stock * len(bars) / cut
            if material in rates:
                cost = gross * rates[material]
        report["families"].append(dict(profile=profile, material=material, method=chosen,
            bars=bars, count=len(bars), cut_mm=cut, kerf_mm=len(parts)*kerf,
            trim_mm=len(bars)*trim, reusable_mm=sum(b["tail_mm"] for b in bars if b["reuse"]),
            scrap_mm=sum(b["tail_mm"] for b in bars if not b["reuse"]),
            gross_kg=gross, net_kg=net, cost_eur=cost))
    families = report["families"]
    totals = {}
    for key in "count cut_mm kerf_mm trim_mm reusable_mm scrap_mm gross_kg net_kg cost_eur".split():
        values = [f[key] for f in families]
        totals[key] = None if None in values else sum(values)
    for item in families + [totals]:
        item["stock_mm"] = item["count"] * stock
        for key in ("cut", "reusable", "scrap", "kerf", "trim"):
            item[key+"_pct"] = 100 * item[key+"_mm"] / item["stock_mm"]
    report["totals"] = totals
    return report
