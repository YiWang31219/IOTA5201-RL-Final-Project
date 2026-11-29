#!/usr/bin/env python
"""Freeze Phase 9 validation/test identities before learned training."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.environments import SerialInventoryEnv, load_serial_config
from src.environments.demand import SeededDemandGenerator
from src.pipeline.records import atomic_json, provenance, utc_now


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "results/reproduction/frozen_protocol.json",
        help="New protocol path; an existing file is never overwritten",
    )
    args = parser.parse_args()
    target = args.output if args.output.is_absolute() else PROJECT_ROOT / args.output
    if target.exists():
        raise FileExistsError(f"Frozen protocol already exists; refusing overwrite: {target}")

    env_config = load_serial_config(PROJECT_ROOT / "configs/reproduction/serial_merton.json")
    validation = []
    for seed in range(90000, 90020):
        values = SeededDemandGenerator(seed, env_config.demand).generate(env_config.episode_length)
        validation.append({
            "seed": seed,
            "sha256": hashlib.sha256(json.dumps(values).encode("utf-8")).hexdigest(),
        })
    env = SerialInventoryEnv(env_config, seed=90000)
    testing = [
        {"name": record.name, "sha256": record.sha256, "periods": len(record.values)}
        for record in env.eval_trace_records
    ]
    payload = {
        "frozen_at_utc": utc_now(),
        "classification": "partial/approximate until 1M formal tasks complete",
        "environment_config": "configs/reproduction/serial_merton.json",
        "methods": ["happo", "paper_ppo", "nonstationary_base_stock"],
        "training_seeds": [0, 1, 2],
        "formal_stage1_training_steps": 1000000,
        "partial_subset_training_steps": 10000,
        "episode_length": 200,
        "validation": validation,
        "testing": testing,
        "base_stock": {
            "warmup_seeds": [89000, 89001, 89002],
            "warmup_length": 40,
            "z_grid": [0, 1, 2, 4, 6, 8, 10],
            "selection_metric": "validation mean average_total_cost",
        },
        "metrics": [
            "average_total_cost", "average_holding_cost", "average_backorder_cost",
            "average_cost_per_echelon_period", "bullwhip_effect",
            "fluctuation_amplification_percent", "service_level",
            "average_inventory_level", "average_backorder_level",
        ],
        "provenance": provenance(PROJECT_ROOT, "cpu"),
    }
    atomic_json(target, payload)
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
