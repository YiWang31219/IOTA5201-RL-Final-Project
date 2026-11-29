#!/usr/bin/env python
"""Select base-stock z on validation only, then evaluate once on official Merton tests."""

import csv
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.baselines import BaseStockConfig, NonstationaryBaseStockPolicy
from src.environments import SerialInventoryEnv, load_serial_config
from src.environments.demand import SeededDemandGenerator
from src.pipeline.metrics import summarize_episode_metrics
from src.pipeline.records import atomic_json, provenance, utc_now
from src.pipeline.runner import _episode


Z_GRID = [0.0, 1.0, 2.0, 4.0, 6.0, 8.0, 10.0]


def main():
    output = PROJECT_ROOT / "results/reproduction/base_stock"
    if (output / "selection.json").exists():
        raise FileExistsError("Base-stock formal selection already exists; refusing overwrite")
    output.mkdir(parents=True, exist_ok=True)
    env_config = load_serial_config(PROJECT_ROOT / "configs/reproduction/serial_merton.json")
    base = BaseStockConfig.load(PROJECT_ROOT / "configs/baselines/nonstationary_base_stock.json")
    warmups = [
        SeededDemandGenerator(seed, env_config.demand).generate(base.history_window)
        for seed in (89000, 89001, 89002)
    ]
    atomic_json(output / "warmup_histories.json", {
        "seeds": [89000, 89001, 89002], "histories": warmups,
        "note": "Independent Merton histories, one per echelon; excluded from metrics.",
    })
    validation_traces = [
        SeededDemandGenerator(seed, env_config.demand).generate(env_config.episode_length)
        for seed in range(90000, 90020)
    ]
    selection_rows = []
    per_trace = []
    for z_value in Z_GRID:
        policy = NonstationaryBaseStockPolicy(replace(base, z_value=z_value), warmups)
        metrics = []
        for offset, trace in enumerate(validation_traces):
            episode = _episode(policy, SerialInventoryEnv(env_config, seed=90000 + offset), trace, True)
            row = episode["metrics"]
            row.update({"z_value": z_value, "trace_seed": 90000 + offset})
            metrics.append(row)
            per_trace.append(row)
        summary = summarize_episode_metrics(metrics)
        selection_rows.append({"z_value": z_value, **summary})
    selected = min(selection_rows, key=lambda row: (row["average_total_cost"], row["z_value"]))
    selected_z = float(selected["z_value"])

    with (output / "validation_per_z.csv").open("w", newline="", encoding="utf-8") as stream:
        keys = ["z_value", "average_total_cost", "average_holding_cost", "average_backorder_cost", "bullwhip_effect", "fluctuation_amplification_percent", "trace_count"]
        writer = csv.DictWriter(stream, fieldnames=keys, extrasaction="ignore")
        writer.writeheader(); writer.writerows(selection_rows)
    with (output / "validation_trace_metrics.jsonl").open("w", encoding="utf-8") as stream:
        for row in per_trace:
            stream.write(json.dumps(row, sort_keys=True) + "\n")

    selected_policy = NonstationaryBaseStockPolicy(replace(base, z_value=selected_z), warmups)
    checkpoint = output / "checkpoint"
    selected_policy.save(checkpoint)
    test_env = SerialInventoryEnv(env_config, seed=90000)
    test_metrics = []
    with (output / "test_trace_metrics.jsonl").open("w", encoding="utf-8") as stream:
        for record in test_env.eval_trace_records:
            episode = _episode(
                selected_policy, SerialInventoryEnv(env_config, seed=90000),
                list(record.values), True,
            )
            row = episode["metrics"]
            row.update({"trace_name": record.name, "trace_sha256": record.sha256, "split": "testing"})
            test_metrics.append(row)
            stream.write(json.dumps(row, sort_keys=True) + "\n")
    test_summary = summarize_episode_metrics(test_metrics)
    atomic_json(output / "test_summary.json", test_summary)
    atomic_json(output / "selection.json", {
        "status": "completed", "selected_z": selected_z,
        "selection_metric": "validation mean average_total_cost",
        "selected_validation_summary": selected,
        "test_summary_path": str(output / "test_summary.json"),
        "checkpoint_path": str(checkpoint), "completed_at_utc": utc_now(),
        "provenance": provenance(PROJECT_ROOT, "cpu"),
    })
    print(json.dumps({"selected_z": selected_z, "validation": selected, "testing": test_summary}, indent=2))


if __name__ == "__main__":
    main()
