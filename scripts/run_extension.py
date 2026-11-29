#!/usr/bin/env python
"""Create zero-shot Poisson evaluation jobs; execution requires --execute."""

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline.config import load_experiment_config
from src.pipeline.runner import evaluate_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--checkpoint-map", type=Path, required=True,
                        help="JSON object mapping method:seed to model directory")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    template = load_experiment_config(args.template)
    checkpoints = json.loads(args.checkpoint_map.read_text(encoding="utf-8"))
    matrix = []
    for key, checkpoint in sorted(checkpoints.items()):
        method, seed_text = key.split(":", 1)
        seed = int(seed_text)
        run = replace(
            template,
            experiment_id=f"extension_{method}_seed{seed}",
            experiment_type="extension",
            method=method,
            algorithm_config=f"configs/algorithms/{method}.json",
            baseline_config=None,
            training_seed=seed,
        )
        run.validate()
        matrix.append((run, Path(checkpoint)))
    print(json.dumps([{"config": run.to_dict(), "checkpoint": str(path)} for run, path in matrix], indent=2))
    if args.execute:
        for run, checkpoint in matrix:
            evaluate_experiment(run, split="testing", checkpoint_path=checkpoint)


if __name__ == "__main__":
    main()
