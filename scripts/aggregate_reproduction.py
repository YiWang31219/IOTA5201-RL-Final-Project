#!/usr/bin/env python
"""Aggregate the retained Phase 9 partial reproduction and paper comparison."""

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ROOT = PROJECT_ROOT / "results/reproduction"
PARTIAL = ROOT / "partial_10k"


SCALARS = [
    "average_total_cost", "average_cost_per_echelon_period",
    "average_holding_cost", "average_backorder_cost", "service_level",
    "average_inventory_level", "average_backorder_level", "bullwhip_effect",
    "fluctuation_amplification_percent",
]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line]


def write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader(); writer.writerows(rows)


def interval(values, unit):
    values = np.asarray(values, dtype=float)
    n = len(values)
    mean = float(np.mean(values))
    sd = float(np.std(values, ddof=1)) if n > 1 else 0.0
    critical = 4.302652729 if n == 3 else 2.093024054 if n == 20 else 1.96
    half = critical * sd / math.sqrt(n) if n > 1 else 0.0
    return {"mean": mean, "sd": sd, "ci95_low": mean - half, "ci95_high": mean + half, "n": n, "unit": unit}


def main():
    per_seed = []
    official_hashes = None
    learned_values = {"HAPPO": [], "PaperPPO": []}
    mapping = {"happo": "HAPPO", "paper_ppo": "PaperPPO"}
    for algorithm in ("happo", "paper_ppo"):
        method = mapping[algorithm]
        for seed in (0, 1, 2):
            eval_id = f"partial_{algorithm}_seed{seed}_test"
            train_id = f"partial_{algorithm}_seed{seed}_train"
            summary = load(PARTIAL / "runs" / eval_id / "evaluation_summary.json")
            traces = jsonl(PARTIAL / "runs" / eval_id / "trace_metrics.jsonl")
            hashes = [row["trace_sha256"] for row in traces]
            if official_hashes is None:
                official_hashes = hashes
            assert hashes == official_hashes
            training = load(PARTIAL / "runs" / train_id / "result_record.json")
            row = {
                "method": method, "training_seed": seed,
                "training_steps": 10000, "evaluation_traces": len(traces),
                "training_time_seconds": training["training_time"],
                "checkpoint_path": training["checkpoint_path"],
                "status": "completed_partial_approximate", **{key: summary[key] for key in SCALARS},
            }
            per_seed.append(row); learned_values[method].append(row)

    base_traces = jsonl(ROOT / "base_stock/test_trace_metrics.jsonl")
    assert [row["trace_sha256"] for row in base_traces] == official_hashes
    base_summary = load(ROOT / "base_stock/test_summary.json")
    base_selection = load(ROOT / "base_stock/selection.json")
    per_seed.append({
        "method": "Base-stock", "training_seed": "", "training_steps": 0,
        "evaluation_traces": len(base_traces), "training_time_seconds": 0.0,
        "checkpoint_path": base_selection["checkpoint_path"],
        "status": "completed_validation_selected_z4", **{key: base_summary[key] for key in SCALARS},
    })
    per_seed_fields = ["method", "training_seed", "training_steps", "evaluation_traces", *SCALARS, "training_time_seconds", "checkpoint_path", "status"]
    write_csv(ROOT / "per_seed_results.csv", per_seed, per_seed_fields)

    summary_rows = []
    summary_lookup = {}
    for method in ("HAPPO", "PaperPPO"):
        for metric in SCALARS:
            stats = interval([row[metric] for row in learned_values[method]], "training_seed")
            record = {"method": method, "metric": metric, "classification": "partial_approximate_10k", **stats}
            summary_rows.append(record); summary_lookup[(method, metric)] = record
    for metric in SCALARS:
        stats = interval([row[metric] for row in base_traces], "test_trace")
        record = {"method": "Base-stock", "metric": metric, "classification": "validation_selected_z4", **stats}
        summary_rows.append(record); summary_lookup[("Base-stock", metric)] = record
    write_csv(ROOT / "summary.csv", summary_rows, ["method", "metric", "classification", "n", "unit", "mean", "sd", "ci95_low", "ci95_high"])

    paper = {
        ("HAPPO", "average_cost_per_echelon_period"): (24.0, "Figure 9(a), M=3"),
        ("PaperPPO", "average_cost_per_echelon_period"): (26.5, "Figure 9(a), M=3"),
        ("Base-stock", "average_cost_per_echelon_period"): (29.5, "Figure 9(a), M=3"),
        ("HAPPO", "bullwhip_effect"): (0.742, "Table 2, first row"),
        ("PaperPPO", "bullwhip_effect"): (0.804, "Table 2, first row"),
        ("Base-stock", "bullwhip_effect"): (0.687, "Table 2, first row"),
        ("HAPPO", "fluctuation_amplification_percent"): (91.51, "Table 2, first row"),
        ("PaperPPO", "fluctuation_amplification_percent"): (114.9, "Table 2, first row"),
        ("Base-stock", "fluctuation_amplification_percent"): (71.26, "Table 2, first row"),
    }
    comparison = []
    labels = {
        "average_cost_per_echelon_period": "Published-scale cost per echelon-period",
        "bullwhip_effect": "Average order fluctuation (CV)",
        "fluctuation_amplification_percent": "Fluctuation amplification (%)",
    }
    for (method, metric), (original, reference) in paper.items():
        reproduced = summary_lookup[(method, metric)]
        comparison.append({
            "Method": method,
            "Scenario": "Serial M=3, Merton, no fixed cost",
            "Metric": labels[metric],
            "Original Paper Result": original,
            "Reproduced Result": reproduced["mean"],
            "Standard Deviation": reproduced["sd"],
            "Relative Difference": (reproduced["mean"] - original) / original,
            "Paper Reference": reference,
            "Classification": reproduced["classification"],
        })
    write_csv(ROOT / "paper_comparison.csv", comparison, [
        "Method", "Scenario", "Metric", "Original Paper Result", "Reproduced Result",
        "Standard Deviation", "Relative Difference", "Paper Reference", "Classification",
    ])
    manifest = {
        "classification": "partial/approximate reproduction",
        "reason": "Learned methods completed 10k transitions (1% of frozen 1M stage); 1M queue runs separately.",
        "learned_seeds_completed": [0, 1, 2],
        "official_test_trace_hashes": official_hashes,
        "outputs": ["per_seed_results.csv", "summary.csv", "paper_comparison.csv"],
    }
    (ROOT / "partial_reproduction_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
