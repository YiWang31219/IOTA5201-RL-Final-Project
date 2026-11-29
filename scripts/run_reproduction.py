#!/usr/bin/env python
"""Create the preregistered reproduction matrix; execution requires --execute."""

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline.config import load_experiment_config
from src.pipeline.runner import train_experiment


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--seeds", default="0,1,2,3,4")
    parser.add_argument("--methods", default="happo,paper_ppo")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    template = load_experiment_config(args.template)
    matrix = []
    for method in args.methods.split(","):
        for seed_text in args.seeds.split(","):
            seed = int(seed_text)
            algorithm_config = f"configs/algorithms/{method}.json"
            run = replace(
                template,
                experiment_id=f"reproduction_{method}_seed{seed}",
                experiment_type="reproduction",
                method=method,
                algorithm_config=algorithm_config,
                baseline_config=None,
                training_seed=seed,
            )
            run.validate()
            matrix.append(run)
    print(json.dumps([run.to_dict() for run in matrix], indent=2))
    if args.execute:
        for run in matrix:
            train_experiment(run, skip_completed=True)


if __name__ == "__main__":
    main()
