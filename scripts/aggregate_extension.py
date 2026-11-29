#!/usr/bin/env python
"""Aggregate the frozen 10k-checkpoint zero-shot extension evaluation.

This intentionally reuses the ID/Merton evaluation produced in Phase 9 and
never evaluates or trains a policy.  It fails closed if methods did not use
the same immutable test-trace hashes within a demand domain.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "extension"
ID_ROOT = ROOT / "results" / "reproduction" / "partial_10k" / "runs"
OOD_ROOT = OUT / "partial_10k" / "runs"
REPORT_OUT = OUT / "partial_10k" / "aggregate_snapshot"
T95_DF2 = 4.302652729911275

METRICS = (
    "average_total_cost",
    "average_cost_per_echelon_period",
    "average_holding_cost",
    "average_backorder_cost",
    "bullwhip_effect",
    "fluctuation_amplification",
    "service_level",
    "average_inventory_level",
    "average_backorder_level",
)


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def trace_hashes(path: Path) -> tuple[str, ...]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return tuple(row["trace_sha256"] for row in rows)


def check_common_hashes(paths: list[Path], label: str) -> tuple[str, ...]:
    groups = [trace_hashes(path) for path in paths]
    if not groups or any(group != groups[0] for group in groups[1:]):
        raise RuntimeError(f"{label} test-trace hashes differ across methods")
    if len(groups[0]) != 20:
        raise RuntimeError(f"{label} must contain exactly 20 official test traces")
    return groups[0]


def change(ood: float, iid: float) -> tuple[float, float | None]:
    absolute = ood - iid
    relative = None if iid == 0 else absolute / iid
    return absolute, relative


def main() -> None:
    learned = (("happo", "HAPPO"), ("paper_ppo", "PaperPPO"))
    rows: list[dict] = []
    id_trace_paths: list[Path] = []
    ood_trace_paths: list[Path] = []

    for slug, label in learned:
        for seed in range(3):
            id_id = f"partial_{slug}_seed{seed}_test"
            ood_id = f"partial_{slug}_seed{seed}_poisson_test"
            id_dir = ID_ROOT / id_id
            ood_dir = OOD_ROOT / ood_id
            iid = load_json(id_dir / "evaluation_summary.json")
            ood = load_json(ood_dir / "evaluation_summary.json")
            record = load_json(ood_dir / "result_record.json")
            id_trace_paths.append(id_dir / "trace_metrics.jsonl")
            ood_trace_paths.append(ood_dir / "trace_metrics.jsonl")
            row = {
                "method": label,
                "training_seed": seed,
                "training_steps": 10000,
                "checkpoint_path": record["checkpoint_path"],
                "checkpoint_source_experiment_id": f"partial_{slug}_seed{seed}_train",
                "id_experiment_id": id_id,
                "ood_experiment_id": ood_id,
                "id_scenario": "reproduction_serial_merton_m3",
                "ood_scenario": "extension_serial_poisson_ood_m3",
                "status": "completed",
                "result_classification": "partial_approximate_10k_zero_shot",
            }
            for metric in METRICS:
                id_value = float(iid[metric])
                ood_value = float(ood[metric])
                absolute, relative = change(ood_value, id_value)
                row[f"id_{metric}"] = id_value
                row[f"ood_{metric}"] = ood_value
                row[f"absolute_change_{metric}"] = absolute
                row[f"relative_change_{metric}"] = relative
            rows.append(row)

    base_id = ROOT / "results" / "reproduction" / "base_stock" / "test_summary.json"
    base_id_traces = ROOT / "results" / "reproduction" / "base_stock" / "test_trace_metrics.jsonl"
    base_ood_dir = OOD_ROOT / "partial_base_stock_poisson_test_v2"
    iid = load_json(base_id)
    ood = load_json(base_ood_dir / "evaluation_summary.json")
    record = load_json(base_ood_dir / "result_record.json")
    id_trace_paths.append(base_id_traces)
    ood_trace_paths.append(base_ood_dir / "trace_metrics.jsonl")
    row = {
        "method": "BaseStock-z4",
        "training_seed": "",
        "training_steps": 0,
        "checkpoint_path": record["checkpoint_path"],
        "checkpoint_source_experiment_id": "base_stock_validation_selected_z4",
        "id_experiment_id": "base_stock_merton_test_z4",
        "ood_experiment_id": "partial_base_stock_poisson_test_v2",
        "id_scenario": "reproduction_serial_merton_m3",
        "ood_scenario": "extension_serial_poisson_ood_m3",
        "status": "completed",
        "result_classification": "frozen_validation_selected_zero_shot",
    }
    for metric in METRICS:
        id_value = float(iid[metric])
        ood_value = float(ood[metric])
        absolute, relative = change(ood_value, id_value)
        row[f"id_{metric}"] = id_value
        row[f"ood_{metric}"] = ood_value
        row[f"absolute_change_{metric}"] = absolute
        row[f"relative_change_{metric}"] = relative
    rows.append(row)

    id_hashes = check_common_hashes(id_trace_paths, "Merton/ID")
    ood_hashes = check_common_hashes(ood_trace_paths, "Poisson/OOD")

    REPORT_OUT.mkdir(parents=True, exist_ok=True)
    per_seed_path = REPORT_OUT / "per_seed_results.csv"
    with per_seed_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary_rows: list[dict] = []
    for method in ("HAPPO", "PaperPPO", "BaseStock-z4"):
        method_rows = [row for row in rows if row["method"] == method]
        for metric in METRICS:
            for quantity in ("id", "ood", "absolute_change", "relative_change"):
                field = f"{quantity}_{metric}"
                values = [float(row[field]) for row in method_rows if row[field] is not None]
                mean = statistics.fmean(values)
                sd = statistics.stdev(values) if len(values) > 1 else None
                margin = T95_DF2 * sd / math.sqrt(len(values)) if len(values) == 3 else None
                summary_rows.append({
                    "method": method,
                    "metric": field,
                    "n_training_seeds": len(values) if method != "BaseStock-z4" else 0,
                    "mean": mean,
                    "standard_deviation": sd,
                    "ci95_lower": None if margin is None else mean - margin,
                    "ci95_upper": None if margin is None else mean + margin,
                    "uncertainty_unit": "training_seed" if method != "BaseStock-z4" else "not_applicable_single_frozen_policy",
                    "status": "completed",
                    "result_classification": method_rows[0]["result_classification"],
                })

    summary_path = REPORT_OUT / "summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0]))
        writer.writeheader()
        writer.writerows(summary_rows)

    audit = {
        "classification": "partial_approximate_10k_zero_shot_extension",
        "id_trace_count": len(id_hashes),
        "ood_trace_count": len(ood_hashes),
        "common_id_hashes_verified": True,
        "common_ood_hashes_verified": True,
        "id_hashes": list(id_hashes),
        "ood_hashes": list(ood_hashes),
        "learned_training_seeds": [0, 1, 2],
        "formal_1m_extension_status": "not_run_waiting_for_reproduction_checkpoint_selection",
    }
    (REPORT_OUT / "aggregation_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps({"per_seed": str(per_seed_path), "summary": str(summary_path), **audit}, indent=2))


if __name__ == "__main__":
    main()
