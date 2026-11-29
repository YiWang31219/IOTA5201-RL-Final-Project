#!/usr/bin/env python
"""Generate Phase 11 publication-ready figures from the report CSV files."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager


ROOT = Path(__file__).resolve().parents[1]
REPRO = ROOT / "results" / "reproduction"
EXT = ROOT / "results" / "extension"
FIG_REPRO = ROOT / "figures" / "reproduction"
FIG_EXT = ROOT / "figures" / "extension"

METHODS = ["Base Stock", "PPO", "HAPPO"]
COLORS = {"Base Stock": "#4C78A8", "PPO": "#F58518", "HAPPO": "#54A24B"}
DOMAIN_LABELS = {"Merton": "Merton", "Walmart retail demand": "Walmart"}


def choose_font() -> str:
    available = {item.name for item in font_manager.fontManager.ttflist}
    for candidate in ("Liberation Serif", "Times New Roman", "DejaVu Serif"):
        if candidate in available:
            return candidate
    return "serif"


FONT = choose_font()


def configure_style() -> None:
    plt.rcParams.update({
        "font.family": FONT,
        "font.size": 12,
        "axes.titlesize": 12,
        "axes.labelsize": 12,
        "xtick.labelsize": 10.5,
        "ytick.labelsize": 10.5,
        "legend.fontsize": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "figure.dpi": 120,
        "savefig.dpi": 300,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def save_figure(fig: plt.Figure, directory: Path, stem: str) -> list[str]:
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for extension in ("png", "pdf", "svg"):
        path = directory / f"{stem}.{extension}"
        fig.savefig(path, bbox_inches="tight", facecolor="white")
        paths.append(str(path.relative_to(ROOT)).replace("\\", "/"))
    plt.close(fig)
    return paths


def add_value_labels(ax: plt.Axes, bars, digits: int = 2, suffix: str = "") -> None:
    for bar in bars:
        value = bar.get_height()
        ax.annotate(
            f"{value:.{digits}f}{suffix}",
            (bar.get_x() + bar.get_width() / 2.0, value),
            xytext=(0, 4 if value >= 0 else -3),
            textcoords="offset points",
            ha="center",
            va="bottom" if value >= 0 else "top",
            fontsize=9,
        )


def external_note(fig: plt.Figure) -> None:
    fig.text(0.5, 0.005, "10-seed means; per-seed SD and CI unavailable.", ha="center", fontsize=9)


def reproduction_metric(metric: str, ylabel: str, title: str, stem: str) -> list[str]:
    rows = read_csv(REPRO / "summary.csv")
    selected = {row["method"]: row for row in rows if row["metric"] == metric}
    values = [float(selected[method]["mean"]) for method in METHODS]
    fig, ax = plt.subplots(figsize=(5.4, 3.7))
    bars = ax.bar(METHODS, values, color=[COLORS[m] for m in METHODS], width=0.64)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_ylim(bottom=0)
    ax.yaxis.grid(True, color="#D9D9D9", linewidth=0.7)
    ax.set_axisbelow(True)
    add_value_labels(ax, bars, 3 if metric == "Global Bullwhip" else 2)
    external_note(fig)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return save_figure(fig, FIG_REPRO, stem)


def paper_comparison() -> list[str]:
    rows = [row for row in read_csv(REPRO / "paper_comparison.csv") if row["metric"] == "Average cost"]
    data = {row["method"]: row for row in rows}
    original = [float(data[m]["original_paper_result"]) for m in METHODS]
    reproduced = [float(data[m]["reproduced_result"]) for m in METHODS]
    x = list(range(len(METHODS)))
    width = 0.34
    fig, ax = plt.subplots(figsize=(5.8, 3.8))
    bars_a = ax.bar([v - width / 2 for v in x], original, width, color=[COLORS[m] for m in METHODS], alpha=0.38, hatch="//", edgecolor=[COLORS[m] for m in METHODS], label="Original paper")
    bars_b = ax.bar([v + width / 2 for v in x], reproduced, width, color=[COLORS[m] for m in METHODS], label="Reproduced mean")
    ax.set_xticks(x, METHODS)
    ax.set_ylabel("Average cost")
    ax.set_title("Original Paper and Reproduced Cost")
    ax.set_ylim(bottom=0)
    ax.yaxis.grid(True, color="#D9D9D9", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=2, loc="upper center")
    add_value_labels(ax, bars_a, 1)
    add_value_labels(ax, bars_b, 2)
    external_note(fig)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return save_figure(fig, FIG_REPRO, "paper_vs_reproduced_cost")


def training_curves() -> list[str]:
    rows = read_csv(REPRO / "training_curves_summary.csv")
    fig, ax = plt.subplots(figsize=(6.0, 3.9))
    for method in ("PPO", "HAPPO"):
        selected = sorted((row for row in rows if row["method"] == method), key=lambda row: int(row["training_steps"]))
        x = [int(row["training_steps"]) for row in selected]
        mean = [float(row["mean_rollout_reward"]) for row in selected]
        sd = [float(row["standard_deviation"]) for row in selected]
        ax.plot(x, mean, color=COLORS[method], linewidth=2.0, label=method)
        ax.fill_between(x, [m - s for m, s in zip(mean, sd)], [m + s for m, s in zip(mean, sd)], color=COLORS[method], alpha=0.18, linewidth=0)
    ax.set_xlabel("Training transitions")
    ax.set_ylabel("Mean rollout reward")
    ax.set_title("Partial 10k Training Curves")
    ax.grid(True, color="#D9D9D9", linewidth=0.7)
    ax.legend(frameon=False, ncol=2, loc="best")
    fig.text(0.5, 0.005, "Mean ± 1 SD across 3 local seeds; diagnostic training only.", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return save_figure(fig, FIG_REPRO, "ppo_happo_training_curves")


def extension_metric(metric: str, ylabel: str, title: str, stem: str) -> list[str]:
    rows = read_csv(EXT / "summary.csv")
    values = {(row["scenario"], row["method"]): float(row["mean"]) for row in rows if row["metric"] == metric}
    domains = ["Merton", "Walmart retail demand"]
    x = list(range(len(domains)))
    width = 0.23
    fig, ax = plt.subplots(figsize=(6.0, 3.9))
    for index, method in enumerate(METHODS):
        positions = [value + (index - 1) * width for value in x]
        bars = ax.bar(positions, [values[(domain, method)] for domain in domains], width, color=COLORS[method], label=method)
        add_value_labels(ax, bars, 3 if metric == "Global Bullwhip" else 2)
    ax.set_xticks(x, [DOMAIN_LABELS[domain] for domain in domains])
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    maximum = max(values.values())
    ax.set_ylim(0, maximum * 1.22)
    ax.yaxis.grid(True, color="#D9D9D9", linewidth=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 0.99))
    external_note(fig)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return save_figure(fig, FIG_EXT, stem)


def relative_improvement() -> list[str]:
    rows = read_csv(EXT / "summary.csv")
    lookup = {(row["scenario"], row["metric"], row["method"]): float(row["relative_improvement_vs_base_stock_pct"]) for row in rows}
    domains = ["Merton", "Walmart retail demand"]
    methods = ["PPO", "HAPPO"]
    x = list(range(len(domains)))
    width = 0.32
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 3.7), sharex=True)
    for ax, metric, title in zip(axes, ("Average cost", "Global Bullwhip"), ("Cost improvement", "Global Bullwhip improvement")):
        for index, method in enumerate(methods):
            positions = [value + (index - 0.5) * width for value in x]
            values = [lookup[(domain, metric, method)] for domain in domains]
            bars = ax.bar(positions, values, width, color=COLORS[method], label=method)
            add_value_labels(ax, bars, 1, "%")
        ax.axhline(0, color="#333333", linewidth=0.9)
        ax.set_xticks(x, [DOMAIN_LABELS[domain] for domain in domains])
        ax.set_title(title)
        ax.set_ylabel("Improvement vs Base Stock (%)")
        ax.yaxis.grid(True, color="#D9D9D9", linewidth=0.7)
        ax.set_axisbelow(True)
        values_for_metric = [lookup[(domain, metric, method)] for domain in domains for method in methods]
        lower = min(values_for_metric)
        upper = max(values_for_metric)
        padding = max(1.5, (upper - lower) * 0.10)
        ax.set_ylim(lower - padding, max(0.5, upper + padding))
    axes[0].legend(frameon=False, ncol=2, loc="lower left")
    fig.suptitle("Relative Performance by Demand Setting", y=1.01, fontsize=12)
    fig.text(0.5, -0.01, "Positive values indicate lower cost or lower global Bullwhip than Base Stock.", ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 0.98))
    return save_figure(fig, FIG_EXT, "relative_performance_improvement")


def write_manifest(records: list[dict[str, str]]) -> None:
    path = ROOT / "figures" / "figure_manifest.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["figure_id", "title", "formats", "primary_source", "secondary_source", "metric", "evidence", "notes"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def main() -> None:
    configure_style()
    records = []

    paths = reproduction_metric("Average cost", "Average cost", "Reproduction: Average Cost", "average_cost_comparison")
    records.append({"figure_id": "R1", "title": "Reproduction: Average Cost", "formats": "|".join(paths), "primary_source": "results/reproduction/summary.csv", "secondary_source": "", "metric": "Average cost", "evidence": "external ten-seed mean", "notes": "SD/CI unavailable"})

    paths = reproduction_metric("Global Bullwhip", "Global Bullwhip", "Reproduction: Global Bullwhip", "bullwhip_effect_comparison")
    records.append({"figure_id": "R2", "title": "Reproduction: Global Bullwhip", "formats": "|".join(paths), "primary_source": "results/reproduction/summary.csv", "secondary_source": "results/external/user_provided_2026-11-28/provenance.json", "metric": "Product of echelon CVs", "evidence": "external ten-seed mean", "notes": "Not comparable to paper Table 2 metric"})

    paths = paper_comparison()
    records.append({"figure_id": "R3", "title": "Original Paper and Reproduced Cost", "formats": "|".join(paths), "primary_source": "results/reproduction/paper_comparison.csv", "secondary_source": "docs/original_paper_results.csv", "metric": "Average cost", "evidence": "paper values and external ten-seed mean", "notes": "Approximate cost comparison only"})

    paths = training_curves()
    records.append({"figure_id": "R4", "title": "Partial 10k Training Curves", "formats": "|".join(paths), "primary_source": "results/reproduction/training_curves_summary.csv", "secondary_source": "results/reproduction/partial_10k/runs/*/training_curve.csv", "metric": "Mean rollout reward", "evidence": "local three-seed diagnostic", "notes": "Mean ± 1 SD; excluded from final performance means"})

    paths = extension_metric("Average cost", "Average cost", "Extension: Cost by Demand Setting", "average_cost_across_settings")
    records.append({"figure_id": "E1", "title": "Extension: Cost by Demand Setting", "formats": "|".join(paths), "primary_source": "results/extension/summary.csv", "secondary_source": "", "metric": "Average cost", "evidence": "external ten-seed mean", "notes": "SD/CI unavailable"})

    paths = extension_metric("Global Bullwhip", "Global Bullwhip", "Extension: Global Bullwhip by Demand Setting", "bullwhip_across_settings")
    records.append({"figure_id": "E2", "title": "Extension: Global Bullwhip by Demand Setting", "formats": "|".join(paths), "primary_source": "results/extension/summary.csv", "secondary_source": "results/external/user_provided_2026-11-28/provenance.json", "metric": "Product of echelon CVs", "evidence": "external ten-seed mean", "notes": "SD/CI unavailable"})

    paths = relative_improvement()
    records.append({"figure_id": "E3", "title": "Relative Performance by Demand Setting", "formats": "|".join(paths), "primary_source": "results/extension/summary.csv", "secondary_source": "", "metric": "Improvement versus Base Stock", "evidence": "derived from external ten-seed means", "notes": "Positive is better"})

    write_manifest(records)
    print(f"Generated {len(records)} figures x 3 formats with font: {FONT}")


if __name__ == "__main__":
    main()
