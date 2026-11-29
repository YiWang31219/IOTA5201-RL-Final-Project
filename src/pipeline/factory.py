"""Construct validated environments and methods without changing upstream code."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Optional, Sequence

import torch

from src.algorithms import HAPPOAlgorithm, PaperPPOAlgorithm, load_on_policy_config
from src.baselines import BaseStockConfig, NonstationaryBaseStockPolicy
from src.environments import SerialInventoryEnv, load_serial_config

from .config import ExperimentConfig


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def resolve_device(requested: str) -> str:
    if requested == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if requested == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA was requested but torch.cuda.is_available() is false")
    return requested


def environment_config(config: ExperimentConfig):
    env_config = load_serial_config(resolve_path(config.scenario_config))
    changes = {"episode_length": config.episode_length}
    if config.holding_costs is not None:
        changes["holding_costs"] = tuple(config.holding_costs)
    if config.backorder_costs is not None:
        changes["backorder_costs"] = tuple(config.backorder_costs)
    env_config = replace(env_config, **changes)
    env_config.validate()
    return env_config


def _warmup_histories(config: ExperimentConfig) -> Optional[Sequence[Sequence[float]]]:
    if config.warmup_histories_path is None:
        return None
    path = resolve_path(config.warmup_histories_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    histories = payload.get("histories", payload)
    if not isinstance(histories, list):
        raise ValueError("warm-up history file must contain a list or {'histories': list}")
    return histories


def make_method(config: ExperimentConfig, device: str):
    env_config = environment_config(config)
    if config.method == "base_stock":
        baseline = BaseStockConfig.load(resolve_path(config.baseline_config))
        if baseline.num_agents != env_config.num_echelons or baseline.lead_time != env_config.lead_time:
            raise ValueError("baseline and environment dimensions do not match")
        return NonstationaryBaseStockPolicy(baseline, _warmup_histories(config))

    algorithm = load_on_policy_config(resolve_path(config.algorithm_config))
    if algorithm.algorithm != config.method:
        raise ValueError(
            f"method {config.method} does not match algorithm config {algorithm.algorithm}"
        )
    algorithm = replace(
        algorithm,
        seed=config.training_seed,
        rollout_length=config.episode_length,
    )
    cls = HAPPOAlgorithm if config.method == "happo" else PaperPPOAlgorithm
    return cls(
        algorithm,
        env_config.num_echelons,
        env_config.observation_dim,
        env_config.action_dim,
        device=device,
    )


def make_environment(config: ExperimentConfig, seed: int) -> SerialInventoryEnv:
    return SerialInventoryEnv(environment_config(config), seed=seed)
