#!/usr/bin/env python
"""Evaluate one checkpoint on validation or immutable testing traces."""

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline.cli import add_common_arguments, resolved_from_args
from src.pipeline.runner import evaluate_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_arguments(parser)
    parser.add_argument("--split", choices=["validation", "testing"], required=True)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--no-skip-completed", action="store_true")
    args = parser.parse_args()
    result = evaluate_experiment(
        resolved_from_args(args),
        split=args.split,
        checkpoint_path=args.checkpoint,
        skip_completed=not args.no_skip_completed,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
