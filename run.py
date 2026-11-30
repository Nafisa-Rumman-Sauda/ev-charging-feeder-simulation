from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent / "src"))
from ev_feeder_reconstruction import FeederConfig, run_case33


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the reconstructed active-power IEEE 33-bus EV profile.")
    parser.add_argument("--chargers", type=int, default=20)
    parser.add_argument("--charger-kw", type=float, default=7.0)
    parser.add_argument("--output-dir", type=Path, default=Path("results"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    config = FeederConfig(chargers=args.chargers, charger_kw=args.charger_kw)
    for mode in ("constant-power", "constant-current"):
        rows = run_case33(config, mode)
        path = args.output_dir / f"{mode}.csv"
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"Wrote illustrative active-power results to {path}")


if __name__ == "__main__":
    main()
