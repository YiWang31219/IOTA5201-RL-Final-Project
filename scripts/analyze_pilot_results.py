#!/usr/bin/env python
"""Validate and summarize retained Pilot artifacts."""

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.pipeline.records import atomic_json


ROOT = PROJECT_ROOT / "results" / "pilot"
LOG_ROOT = PROJECT_ROOT / "logs" / "pilot"
METHODS = {
    "happo": "pilot_happo_seed0_train",
    "paper_ppo": "pilot_paper_ppo_seed0_train",
}
FINAL_EVALUATIONS = {
    "merton": [
        "pilot_happo_step10000_merton_eval",
        "pilot_paper_ppo_step10000_merton_eval",
        "pilot_base_stock_merton_eval",
    ],
    "poisson": [
        "pilot_happo_step10000_poisson_eval",
        "pilot_paper_ppo_step10000_poisson_eval",
        "pilot_base_stock_poisson_eval",
    ],
}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line]


def directory_bytes(path):
    return sum(item.stat().st_size for item in Path(path).rglob("*") if item.is_file())


def finite_tree(value):
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    return not isinstance(value, float) or math.isfinite(value)


def resource(method):
    prefix = "happo" if method == "happo" else "paper_ppo"
    first = load(LOG_ROOT / f"{prefix}_interrupt" / "resource_usage.json")
    resumed = load(LOG_ROOT / f"{prefix}_resume" / "resource_usage.json")
    wall = first["wall_seconds"] + resumed["wall_seconds"]
    cpu = first["process_cpu_seconds"] + resumed["process_cpu_seconds"]
    logical = first["logical_processors"]
    return {
        "monitored_wall_seconds": wall,
        "process_cpu_seconds": cpu,
        "average_total_cpu_capacity_percent": 100 * cpu / (wall * logical),
        "peak_working_set_bytes": max(first["peak_working_set_bytes"], resumed["peak_working_set_bytes"]),
        "gpu": "unavailable; no CUDA device",
    }


def main():
    summary = {"status": "passed", "methods": {}, "domains": {}}
    for method, train_id in METHODS.items():
        curve_path = ROOT / train_id / "training_curve.csv"
        with curve_path.open(newline="", encoding="utf-8") as stream:
            curve = list(csv.DictReader(stream))
        rewards = np.asarray([float(row["mean_rollout_reward"]) for row in curve])
        deltas = np.asarray([float(row["actor_parameter_delta_l2"]) for row in curve])
        assert len(curve) == 10 and np.isfinite(rewards).all() and np.all(deltas > 0)
        result = load(ROOT / train_id / "result_record.json")
        assert result["status"] == "completed" and finite_tree(result)
        resources = resource(method)
        training_seconds = float(result["training_time"])
        checkpoint_root = ROOT / "checkpoints" / train_id
        final_checkpoint = checkpoint_root / "step_000000010000"
        step1000_eval = load(ROOT / f"pilot_{method}_step1000_merton_eval" / "result_record.json")
        final_eval = load(ROOT / f"pilot_{method}_step10000_merton_eval" / "result_record.json")
        improvement = step1000_eval["average_cost"] - final_eval["average_cost"]
        summary["methods"][method] = {
            "updates": len(curve),
            "training_steps": 10000,
            "training_seconds_pipeline": training_seconds,
            "transitions_per_second": 10000 / training_seconds,
            "first_rollout_reward": float(rewards[0]),
            "last_rollout_reward": float(rewards[-1]),
            "reward_linear_slope_per_update": float(np.polyfit(np.arange(len(rewards)), rewards, 1)[0]),
            "all_actor_updates_nonzero": bool(np.all(deltas > 0)),
            "merton_cost_step1000": step1000_eval["average_cost"],
            "merton_cost_step10000": final_eval["average_cost"],
            "merton_cost_improvement": improvement,
            "merton_cost_improvement_percent": 100 * improvement / step1000_eval["average_cost"],
            "final_checkpoint_bytes": directory_bytes(final_checkpoint),
            "all_pilot_checkpoints_bytes": directory_bytes(checkpoint_root),
            **resources,
        }

    for domain, names in FINAL_EVALUATIONS.items():
        hash_sets = []
        results = {}
        for name in names:
            rows = jsonl(ROOT / name / "trace_metrics.jsonl")
            assert finite_tree(rows)
            hashes = [row["trace_sha256"] for row in rows]
            hash_sets.append(hashes)
            for trajectory_path in (ROOT / name / "trajectories").glob("*.json"):
                trajectory = load(trajectory_path)
                actions = np.asarray(trajectory["actions"])
                assert np.isfinite(actions).all() and np.all((actions >= 0) & (actions <= 20))
                assert finite_tree(trajectory)
            result = load(ROOT / name / "result_record.json")
            results[result["method"]] = {
                "average_cost": result["average_cost"],
                "bullwhip_effect": result["bullwhip_effect"],
            }
        assert all(hashes == hash_sets[0] for hashes in hash_sets[1:])
        summary["domains"][domain] = {
            "common_trace_hashes": hash_sets[0],
            "results": results,
        }

    summary["storage"] = {
        "results_pilot_bytes": directory_bytes(ROOT),
        "logs_pilot_bytes": directory_bytes(LOG_ROOT),
    }
    atomic_json(ROOT / "pilot_summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
