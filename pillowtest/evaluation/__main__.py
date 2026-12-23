"""CLI: python -m pillowtest.evaluation"""

import argparse
import json
import os

from pillowtest.evaluation.cases import build_cases
from pillowtest.evaluation.metrics import summarize
from pillowtest.evaluation.report import format_report
from pillowtest.evaluation.runner import run_cases

HELD_OUT_SEED = 1000  # seeds below this were used while tuning the detector


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Synthetic detector evaluation.")
    parser.add_argument("--start-seed", type=int, default=HELD_OUT_SEED)
    parser.add_argument("--seeds", type=int, default=3, help="number of seeds")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    parser.add_argument("--quick", action="store_true", help="tiny matrix for a smoke run")
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    args = parser.parse_args(argv)
    seeds = range(args.start_seed, args.start_seed + args.seeds)
    options = {"snrs": (20,), "noises": ("white",), "negatives_per_seed": 1} if args.quick else {}
    summary = summarize(run_cases(build_cases(seeds, **options), args.jobs))
    print(json.dumps(summary, indent=2) if args.json else format_report(summary, seeds))


if __name__ == "__main__":
    main()
