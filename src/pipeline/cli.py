"""Shared command-line parsing and explicit configuration overrides."""

from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

from .config import ExperimentConfig, load_experiment_config


def add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", type=Path, required=True, help="Experiment JSON")
    parser.add_argument("--experiment-id")
    parser.add_argument("--algorithm", dest="method", choices=["happo", "paper_ppo", "base_stock"])
    parser.add_argument("--environment-scenario", dest="scenario_config")
    parser.add_argument("--training-seed", type=int)
    parser.add_argument("--evaluation-seed", type=int)
    parser.add_argument("--training-steps", type=int)
    parser.add_argument("--episode-length", type=int)
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"])
    parser.add_argument("--holding-costs", help="Comma-separated per-echelon values")
    parser.add_argument("--backorder-costs", help="Comma-separated per-echelon values")
    parser.add_argument("--checkpoint-directory", dest="checkpoint_root")
    parser.add_argument("--output-directory", dest="output_root")
    parser.add_argument("--mode", choices=["smoke", "pilot", "full"])


def _costs(value):
    return None if value is None else tuple(float(item) for item in value.split(","))


def resolved_from_args(args) -> ExperimentConfig:
    config = load_experiment_config(args.config)
    changes = {}
    for key in (
        "experiment_id", "method", "scenario_config", "training_seed",
        "evaluation_seed", "training_steps", "episode_length", "device",
        "checkpoint_root", "output_root", "mode",
    ):
        value = getattr(args, key, None)
        if value is not None:
            changes[key] = value
    if getattr(args, "holding_costs", None) is not None:
        changes["holding_costs"] = _costs(args.holding_costs)
    if getattr(args, "backorder_costs", None) is not None:
        changes["backorder_costs"] = _costs(args.backorder_costs)
    resolved = replace(config, **changes)
    resolved.validate()
    return resolved
