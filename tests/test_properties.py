from collections import Counter
from decimal import Decimal

from hypothesis import given, settings, strategies as st

from sw_cutlist.nesting import estimate


@settings(max_examples=36, derandomize=True, deadline=None)
@given(st.lists(st.tuples(st.integers(50, 950), st.integers(1, 7)), min_size=1, max_size=8),
       st.integers(1, 8), st.sampled_from(["ffd", "bfd", "auto"]))
def test_stock_balance_and_piece_traceability(parts, kerf, method):
    rows = [dict(line=i, PartNo=str(i), Profile="P", Material="S235JR",
                 Length_mm=length, Qty=qty, UnitMass_kg=Decimal(length) / 1000)
            for i, (length, qty) in enumerate(parts, 1)]
    report = estimate(rows, stock=1000, trim=20, kerf=kerf, method=method)
    assert report["status"] == "PASS"
    bars = report["families"][0]["bars"]
    actual = Counter()
    for bar in bars:
        assert bar["tail_mm"] >= 0
        assert sum(c["mm"] + kerf for c in bar["cuts"]) + bar["tail_mm"] == 980
        actual.update((c["line"], c["mm"]) for c in bar["cuts"])
    assert actual == Counter({(i, length): qty for i, (length, qty) in enumerate(parts, 1)})
    totals = report["totals"]
    assert totals["gross_kg"] == len(bars)
    assert totals["net_kg"] * 1000 == sum(length * qty for length, qty in parts)
    waste = sum(totals[k + "_mm"] for k in ("trim", "kerf", "reusable", "scrap"))
    assert 1000 * totals["net_kg"] + waste == 1000 * len(bars)
