import argparse
import json
from pathlib import Path
from .parser import read
from .nesting import estimate
from .report import write


def main():
    cli = argparse.ArgumentParser(description="Stock bar estimator")
    cli.add_argument("input", type=Path)
    cli.add_argument("--out-dir", type=Path, default=Path("rfq_out"))
    cli.add_argument("--stock-length", default="6000")
    cli.add_argument("--kerf", default="3")
    cli.add_argument("--trim", default="20")
    cli.add_argument("--min-reusable-remnant", default="500")
    cli.add_argument("--method", choices=["auto","ffd","bfd"], default="auto")
    cli.add_argument("--prices", help="JSON object or file mapping material to EUR/kg")
    args = cli.parse_args()
    try:
        prices = args.prices
        if prices:
            prices = json.loads(prices if prices.lstrip().startswith("{") else Path(prices).read_text(encoding="utf-8-sig"))
            if not isinstance(prices, dict):
                raise ValueError("Expected a JSON object")
        r = estimate(read(args.input), args.stock_length, args.kerf, args.trim,
                     args.min_reusable_remnant, args.method, prices)
    except (OSError, ValueError) as error:
        cli.error(str(error))
    write(r,args.out_dir)
    print(r["status"], r["errors"] or r["totals"])
    return 2 if r["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
