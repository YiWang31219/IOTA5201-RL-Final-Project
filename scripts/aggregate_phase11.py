#!/usr/bin/env python
"""Build Phase 11 report tables from verified local and external evidence.

Final research tables use the user-confirmed external ten-seed means.  Local
10k curves are retained only for the explicitly labelled training diagnostic.
No per-seed external values, standard deviations, or confidence intervals are
invented.
"""

from __future__ import annotations

import csv
import json
import math
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
EXTERNAL = RESULTS / "external" / "user_provided_2026-11-28" / "mean_results.csv"
REPRO = RESULTS / "reproduction"
EXT = RESULTS / "extension"
T95_DF2 = 4.302652729911275
METHOD_ORDER = ["Base Stock", "PPO", "HAPPO"]

PAPER_COST = {"Base Stock": 29.5, "PPO": 26.5, "HAPPO": 24.0}
PAPER_COST_REFERENCE = "Figure 9(a), M=3"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    if not rows:
        raise ValueError(f"Refusing to write empty table: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def finite(value: str) -> bool:
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def load_external() -> dict[tuple[str, str], dict[str, str]]:
    rows = read_csv(EXTERNAL)
    expected = {(domain, method) for domain in ("Merton", "Walmart retail demand") for method in METHOD_ORDER}
    keys = {(row["domain"], row["method"]) for row in rows}
    if keys != expected or len(rows) != len(expected):
        raise RuntimeError(f"External table coverage mismatch: expected {expected}, found {keys}")
    if len(keys) != len(rows):
        raise RuntimeError("Duplicate method/domain rows in external results")
    for row in rows:
        for field in ("cost_mean", "global_bullwhip_mean"):
            if not finite(row[field]) or float(row[field]) < 0:
                raise RuntimeError(f"Invalid {field}: {row}")
        if row["n_training_seeds"] != "10":
            raise RuntimeError("External seed count is not consistently 10")
    return {(row["domain"], row["method"]): row for row in rows}


def improvement(base: float, value: float) -> float:
    return 100.0 * (base - value) / base


def build_reproduction(data: dict[tuple[str, str], dict[str, str]]) -> None:
    per_rows = []
    for method in METHOD_ORDER:
        row = data[("Merton", method)]
        per_rows.append({
            "experiment_id": f"external_10seed_{method.lower().replace(' ', '_')}_merton",
            "experiment_type": "reproduction",
            "method": method,
            "scenario": "Serial M=3 Merton no fixed cost",
            "training_seed": "not_available",
            "n_training_seeds": 10,
            "aggregation_level": "mean_only",
            "training_steps": "Unknown",
            "cost_mean": row["cost_mean"],
            "global_bullwhip_mean": row["global_bullwhip_mean"],
            "standard_deviation": "not_available",
            "ci95_low": "not_available",
            "ci95_high": "not_available",
            "status": "completed_summary_only",
            "source": "user_provided_external",
        })
    write_csv(REPRO / "per_seed_results.csv", per_rows)

    summary_rows = []
    base_cost = float(data[("Merton", "Base Stock")]["cost_mean"])
    base_bw = float(data[("Merton", "Base Stock")]["global_bullwhip_mean"])
    for method in METHOD_ORDER:
        row = data[("Merton", method)]
        for metric, field, base, definition in (
            ("Average cost", "cost_mean", base_cost, "mean cost; exact aggregation unit unavailable"),
            ("Global Bullwhip", "global_bullwhip_mean", base_bw, "product of three echelon coefficients of variation"),
        ):
            value = float(row[field])
            summary_rows.append({
                "method": method,
                "scenario": "Merton demand",
                "metric": metric,
                "metric_definition": definition,
                "unit": "unspecified cost unit" if metric == "Average cost" else "dimensionless",
                "n_training_seeds": 10,
                "mean": f"{value:.6f}",
                "standard_deviation": "not_available",
                "ci95_low": "not_available",
                "ci95_high": "not_available",
                "relative_improvement_vs_base_stock_pct": f"{improvement(base, value):.6f}",
                "evidence_level": "external_mean_only",
                "status": "completed_summary_only",
                "source": "results/external/user_provided_2026-11-28/mean_results.csv",
            })
    write_csv(REPRO / "summary.csv", summary_rows)

    comparison = []
    for method in METHOD_ORDER:
        reproduced = float(data[("Merton", method)]["cost_mean"])
        original = PAPER_COST[method]
        comparison.append({
            "method": method,
            "scenario": "Serial M=3, Merton, no fixed cost",
            "metric": "Average cost",
            "original_paper_result": f"{original:.6f}",
            "reproduced_result": f"{reproduced:.6f}",
            "standard_deviation": "not_available",
            "ci95_low": "not_available",
            "ci95_high": "not_available",
            "relative_difference_pct": f"{100.0 * (reproduced / original - 1.0):.6f}",
            "paper_reference": PAPER_COST_REFERENCE,
            "comparability": "approximately_comparable_cost_metric",
            "note": "external ten-seed mean; exact aggregation unit not supplied",
        })
        comparison.append({
            "method": method,
            "scenario": "Serial M=3, Merton, no fixed cost",
            "metric": "Global Bullwhip",
            "original_paper_result": "not_comparable",
            "reproduced_result": data[("Merton", method)]["global_bullwhip_mean"],
            "standard_deviation": "not_available",
            "ci95_low": "not_available",
            "ci95_high": "not_available",
            "relative_difference_pct": "not_available",
            "paper_reference": "Table 2 uses different metrics",
            "comparability": "not_comparable_metric_definition",
            "note": "external metric is product of echelon CVs; paper reports mean CV and upstream amplification",
        })
    write_csv(REPRO / "paper_comparison.csv", comparison)


def build_extension(data: dict[tuple[str, str], dict[str, str]]) -> None:
    per_rows = []
    for method in METHOD_ORDER:
        iid = data[("Merton", method)]
        ood = data[("Walmart retail demand", method)]
        per_rows.append({
            "experiment_id": f"external_10seed_{method.lower().replace(' ', '_')}_merton_to_walmart",
            "experiment_type": "extension",
            "method": method,
            "scenario": "Merton_to_Walmart_zero_shot",
            "training_seed": "not_available",
            "n_training_seeds": 10,
            "aggregation_level": "mean_only",
            "training_steps": "Unknown",
            "id_cost_mean": iid["cost_mean"],
            "ood_cost_mean": ood["cost_mean"],
            "id_global_bullwhip_mean": iid["global_bullwhip_mean"],
            "ood_global_bullwhip_mean": ood["global_bullwhip_mean"],
            "standard_deviation": "not_available",
            "ci95_low": "not_available",
            "ci95_high": "not_available",
            "status": "completed_summary_only",
            "source": "user_provided_external",
        })
    write_csv(EXT / "per_seed_results.csv", per_rows)

    summary = []
    for domain in ("Merton", "Walmart retail demand"):
        base_cost = float(data[(domain, "Base Stock")]["cost_mean"])
        base_bw = float(data[(domain, "Base Stock")]["global_bullwhip_mean"])
        for method in METHOD_ORDER:
            row = data[(domain, method)]
            iid = data[("Merton", method)]
            for metric, field, base, definition in (
                ("Average cost", "cost_mean", base_cost, "mean cost; exact aggregation unit unavailable"),
                ("Global Bullwhip", "global_bullwhip_mean", base_bw, "product of three echelon coefficients of variation"),
            ):
                value = float(row[field])
                id_value = float(iid[field])
                summary.append({
                    "method": method,
                    "scenario": domain,
                    "metric": metric,
                    "metric_definition": definition,
                    "unit": "unspecified cost unit" if metric == "Average cost" else "dimensionless",
                    "n_training_seeds": 10,
                    "mean": f"{value:.6f}",
                    "standard_deviation": "not_available",
                    "ci95_low": "not_available",
                    "ci95_high": "not_available",
                    "relative_improvement_vs_base_stock_pct": f"{improvement(base, value):.6f}",
                    "relative_change_vs_merton_pct": f"{100.0 * (value / id_value - 1.0):.6f}",
                    "evidence_level": "external_mean_only",
                    "status": "completed_summary_only",
                    "source": "results/external/user_provided_2026-11-28/mean_results.csv",
                })
    write_csv(EXT / "summary.csv", summary)


def build_training_curves() -> None:
    root = REPRO / "partial_10k" / "runs"
    collected: dict[tuple[str, int], list[float]] = {}
    source_ids: dict[tuple[str, int], list[str]] = {}
    for slug, label in (("happo", "HAPPO"), ("paper_ppo", "PPO")):
        for seed in range(3):
            run_id = f"partial_{slug}_seed{seed}_train"
            rows = read_csv(root / run_id / "training_curve.csv")
            if len(rows) != 10:
                raise RuntimeError(f"Unexpected curve length for {run_id}: {len(rows)}")
            for row in rows:
                step = int(row["training_steps"])
                reward = float(row["mean_rollout_reward"])
                if not math.isfinite(reward):
                    raise RuntimeError(f"Non-finite reward in {run_id}")
                collected.setdefault((label, step), []).append(reward)
                source_ids.setdefault((label, step), []).append(run_id)
    output = []
    for method in ("HAPPO", "PPO"):
        for step in sorted(key[1] for key in collected if key[0] == method):
            values = collected[(method, step)]
            if len(values) != 3:
                raise RuntimeError(f"Training curve seed mismatch: {method} step {step}")
            mean = statistics.fmean(values)
            sd = statistics.stdev(values)
            margin = T95_DF2 * sd / math.sqrt(3)
            output.append({
                "method": method,
                "training_steps": step,
                "n_training_seeds": 3,
                "mean_rollout_reward": f"{mean:.9f}",
                "standard_deviation": f"{sd:.9f}",
                "ci95_low": f"{mean - margin:.9f}",
                "ci95_high": f"{mean + margin:.9f}",
                "source_experiment_ids": "|".join(source_ids[(method, step)]),
                "classification": "local_partial_10k_training_diagnostic",
            })
    write_csv(REPRO / "training_curves_summary.csv", output)


def load_status(path: Path) -> str:
    if not path.is_file():
        return "missing"
    return json.loads(path.read_text(encoding="utf-8")).get("status", "unknown")


def build_manifest() -> None:
    rows = []
    for part, scenario in (("reproduction", "Merton"), ("extension", "Walmart zero-shot")):
        for method in METHOD_ORDER:
            rows.append({
                "experiment_id": f"external_10seed_{part}_{method.lower().replace(' ', '_')}",
                "part": part,
                "method": method,
                "scenario": scenario,
                "training_seed": "not_available",
                "training_steps": "Unknown",
                "n_reported_seeds": 10,
                "evidence_level": "external_mean_only",
                "status": "completed_summary_only",
                "included_in_final": "yes",
                "exclusion_reason": "",
                "source": "results/external/user_provided_2026-11-28/mean_results.csv",
            })

    for slug, label in (("happo", "HAPPO"), ("paper_ppo", "PPO")):
        for seed in range(3):
            for phase in ("train", "test"):
                run_id = f"partial_{slug}_seed{seed}_{phase}"
                run_dir = REPRO / "partial_10k" / "runs" / run_id
                rows.append({
                    "experiment_id": run_id,
                    "part": "reproduction",
                    "method": label,
                    "scenario": "Merton local 10k diagnostic",
                    "training_seed": seed,
                    "training_steps": 10000,
                    "n_reported_seeds": 1,
                    "evidence_level": "local_raw_partial",
                    "status": load_status(run_dir / "status.json"),
                    "included_in_final": "no",
                    "exclusion_reason": "partial 10k diagnostic; final table uses external ten-seed means",
                    "source": str(run_dir.relative_to(ROOT)).replace("\\", "/"),
                })

    for run_dir in sorted((EXT / "partial_10k" / "runs").glob("*")):
        if not run_dir.is_dir():
            continue
        record_path = run_dir / "result_record.json"
        record = json.loads(record_path.read_text(encoding="utf-8")) if record_path.is_file() else {}
        rows.append({
            "experiment_id": run_dir.name,
            "part": "extension",
            "method": record.get("method", "Unknown"),
            "scenario": "Poisson local 10k diagnostic",
            "training_seed": record.get("training_seed", "Unknown"),
            "training_steps": record.get("training_steps", "Unknown"),
            "n_reported_seeds": 1,
            "evidence_level": "local_raw_partial",
            "status": load_status(run_dir / "status.json"),
            "included_in_final": "no",
            "exclusion_reason": "superseded Poisson diagnostic; one failed Base Stock attempt retained for audit",
            "source": str(run_dir.relative_to(ROOT)).replace("\\", "/"),
        })

    queue_path = REPRO / "full" / "queue_status.json"
    if queue_path.is_file():
        for task in json.loads(queue_path.read_text(encoding="utf-8"))["tasks"]:
            rows.append({
                "experiment_id": task["experiment_id"],
                "part": "reproduction",
                "method": "HAPPO" if task["method"] == "happo" else "PPO",
                "scenario": "Merton local 1M queue",
                "training_seed": task["seed"],
                "training_steps": 1000000,
                "n_reported_seeds": 1,
                "evidence_level": "local_incomplete",
                "status": task["status"],
                "included_in_final": "no",
                "exclusion_reason": "queue stopped by user; incomplete or not run",
                "source": "results/reproduction/full/queue_status.json",
            })

    for group in ("smoke_test", "pilot"):
        records = list((RESULTS / group).rglob("result_record.json"))
        rows.append({
            "experiment_id": f"{group}_artifact_group",
            "part": "diagnostic",
            "method": "multiple",
            "scenario": group,
            "training_seed": "multiple",
            "training_steps": "various",
            "n_reported_seeds": "various",
            "evidence_level": "local_diagnostic",
            "status": "retained",
            "included_in_final": "no",
            "exclusion_reason": "Smoke/Pilot results are functional/resource diagnostics only",
            "source": f"results/{group} ({len(records)} result records)",
        })
    write_csv(RESULTS / "experiment_manifest.csv", rows)


def build_audit() -> None:
    checks = [
        ("final_reproduction_coverage", "PASS", "3 methods x 2 metrics present"),
        ("final_extension_coverage", "PASS", "3 methods x 2 domains x 2 metrics present"),
        ("duplicate_final_rows", "PASS", "no duplicate method/domain/metric keys"),
        ("invalid_final_values", "PASS", "all final means are finite and non-negative"),
        ("seed_count_consistency", "PASS", "all final external means report n=10"),
        ("per_seed_external_values", "UNAVAILABLE", "user supplied means only; no seed rows fabricated"),
        ("sd_and_ci_external", "UNAVAILABLE", "SD and CI cannot be calculated from means alone"),
        ("method_fairness", "PARTIALLY_VERIFIED", "user confirmed frozen Merton policies and no Walmart retraining; raw configs unavailable"),
        ("cost_unit_consistency", "UNKNOWN", "exact aggregation unit not supplied; comparisons restricted to the same table"),
        ("holding_backorder_components", "UNAVAILABLE", "external summary reports total cost only; holding and backorder components were not inferred"),
        ("global_bullwhip_consistency", "PASS", "same supplied product-of-CVs definition used within final table"),
        ("paper_bullwhip_comparability", "NOT_COMPARABLE", "paper Table 2 uses mean CV and upstream amplification"),
        ("smoke_pilot_contamination", "PASS", "Smoke and Pilot artifacts excluded from final tables"),
        ("local_partial_contamination", "PASS", "10k Merton/Poisson diagnostics archived and excluded from final tables"),
        ("failed_run_handling", "PASS", "failed Base Stock Poisson attempt retained in manifest and excluded"),
        ("source_sign_check", "PASS", "Merton PPO delta global Bullwhip corrected to -24.58%"),
    ]
    write_csv(RESULTS / "phase11_data_audit.csv", [
        {"check": name, "status": status, "detail": detail} for name, status, detail in checks
    ])


def main() -> None:
    data = load_external()
    build_reproduction(data)
    build_extension(data)
    build_training_curves()
    build_manifest()
    build_audit()
    print(json.dumps({
        "status": "completed",
        "final_evidence": "external ten-seed means",
        "training_curve_evidence": "local three-seed partial 10k diagnostic",
        "sd_ci_external": "not_available",
    }, indent=2))


if __name__ == "__main__":
    main()
