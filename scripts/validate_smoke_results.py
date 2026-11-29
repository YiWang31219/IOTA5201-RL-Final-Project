#!/usr/bin/env python
"""Validate retained Phase 8 Smoke artifacts without producing research claims."""

import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.environments import SerialInventoryEnv, load_serial_config
from src.pipeline.records import atomic_json


ROOT = PROJECT_ROOT / "results" / "smoke_test"
EVALUATIONS = {
    "merton": [
        "smoke_happo_merton_eval",
        "smoke_paper_ppo_merton_eval",
        "smoke_base_stock_merton_eval",
    ],
    "poisson": [
        "smoke_happo_poisson_eval",
        "smoke_paper_ppo_poisson_eval",
        "smoke_base_stock_poisson_eval",
    ],
}
TRAINING = ["smoke_happo_seed0_train", "smoke_paper_ppo_seed0_train"]


def finite_tree(value):
    if isinstance(value, dict):
        return all(finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(finite_tree(item) for item in value)
    if isinstance(value, float):
        return math.isfinite(value)
    return True


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def replay_evaluation(directory):
    config = json.loads((directory / "config_resolved.json").read_text(encoding="utf-8"))
    scenario_path = Path(config["scenario_config"])
    if not scenario_path.is_absolute():
        scenario_path = PROJECT_ROOT / scenario_path
    env_config = load_serial_config(scenario_path)
    checks = []
    for trajectory_path in sorted((directory / "trajectories").glob("*.json")):
        trajectory = json.loads(trajectory_path.read_text(encoding="utf-8"))
        trace = trajectory["external_demand"]
        env = SerialInventoryEnv(env_config, seed=config["evaluation_seed"])
        env.reset(train=False, demand_trace=trace)
        for period, actions in enumerate(trajectory["actions"]):
            assert len(actions) == env.agent_num
            assert all(isinstance(action, int) and 0 <= action <= env.config.max_order for action in actions)
            _, _, _, infos = env.step(actions)
            assert np.allclose(env.inventory, trajectory["inventories"][period])
            assert np.allclose(env.backlog, trajectory["backorders"][period])
            expected_cost = np.asarray(trajectory["holding_costs"][period]) + np.asarray(
                trajectory["backorder_costs"][period]
            ) + np.asarray(trajectory["other_costs"][period])
            actual_cost = np.asarray([info["stage_cost"] for info in infos])
            raw_reward = np.asarray([info["raw_reward"] for info in infos])
            assert np.allclose(expected_cost, actual_cost)
            assert np.allclose(raw_reward, -actual_cost)
            assert np.all(actual_cost >= 0)
        checks.append({"trajectory": trajectory_path.name, "periods": len(trace), "replay_match": True})
    return checks


def models_equal(left, right):
    for agent_id in range(3):
        left_state = torch.load(left / f"agent_{agent_id}.pt", map_location="cpu")
        right_state = torch.load(right / f"agent_{agent_id}.pt", map_location="cpu")
        for section in ("actor", "critic"):
            if left_state[section].keys() != right_state[section].keys():
                return False
            if not all(torch.equal(left_state[section][key], right_state[section][key]) for key in left_state[section]):
                return False
    return True


def main():
    report = {"finite": True, "training": {}, "domains": {}, "replay": {}}
    for name in TRAINING:
        directory = ROOT / name
        required = ["config_resolved.json", "provenance.json", "status.json", "result_record.json", "training_log.jsonl", "training_curve.csv", "training_curve.svg"]
        assert all((directory / item).is_file() for item in required)
        logs = jsonl(directory / "training_log.jsonl")
        assert finite_tree(logs)
        deltas = [row["actor_parameter_delta_l2"] for row in logs]
        assert all(value > 0 and math.isfinite(value) for value in deltas)
        report["training"][name] = {"updates": len(logs), "actor_deltas": deltas, "outputs_complete": True}

    for domain, names in EVALUATIONS.items():
        hashes = []
        for name in names:
            directory = ROOT / name
            required = ["config_resolved.json", "provenance.json", "status.json", "result_record.json", "trace_metrics.jsonl", "evaluation_summary.json"]
            assert all((directory / item).is_file() for item in required)
            rows = jsonl(directory / "trace_metrics.jsonl")
            assert finite_tree(rows)
            assert all(row["average_total_cost"] >= 0 for row in rows)
            hashes.append([row["trace_sha256"] for row in rows])
            report["replay"][name] = replay_evaluation(directory)
        assert all(value == hashes[0] for value in hashes[1:])
        report["domains"][domain] = {"common_trace_hashes": hashes[0], "methods": names}

    original = ROOT / "checkpoints" / "smoke_happo_seed0_train" / "step_000000001000" / "model"
    repeated = ROOT / "checkpoints" / "smoke_happo_seed0_repeat" / "step_000000001000" / "model"
    report["seed_reproducible_exact_model"] = models_equal(original, repeated)
    assert report["seed_reproducible_exact_model"]
    original_curve = (ROOT / "smoke_happo_seed0_train" / "training_curve.csv").read_bytes()
    repeat_curve = (ROOT / "smoke_happo_seed0_repeat" / "training_curve.csv").read_bytes()
    report["seed_reproducible_exact_curve"] = original_curve == repeat_curve
    assert report["seed_reproducible_exact_curve"]
    report["status"] = "passed"
    atomic_json(ROOT / "verification.json", report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
