#!/usr/bin/env python
"""Train one protected experiment run."""

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline.cli import add_common_arguments, resolved_from_args
from src.pipeline.runner import train_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_arguments(parser)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--no-skip-completed", action="store_true")
    parser.add_argument(
        "--stop-after-updates", type=int,
        help="Controlled interruption after N updates; resume later with --resume",
    )
    args = parser.parse_args()
    result = train_experiment(
        resolved_from_args(args),
        resume=args.resume,
        skip_completed=not args.no_skip_completed,
        stop_after_updates=args.stop_after_updates,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
