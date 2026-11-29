"""Configuration models for the validated serial supply-chain environment."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Tuple


@dataclass(frozen=True)
class DemandConfig:
    process: str
    max_demand: int
    test_data_dir: str
    merton_mu: float = 0.00005
    merton_sigma: float = 0.01
    merton_lambda: float = 15.0
    merton_ell1: float = 10.0
    merton_ell2: float = 0.0
    merton_ell3: float = 0.01
    merton_jump_normal_std: float = 2.0
    poisson_mean: float = 10.0

    def validate(self) -> None:
        if self.process not in {"merton", "poisson"}:
            raise ValueError(f"Unsupported demand process: {self.process}")
        if self.max_demand <= 0:
            raise ValueError("max_demand must be positive")
        if self.merton_sigma < 0 or self.merton_lambda < 0:
            raise ValueError("Merton sigma and lambda must be non-negative")
        if self.poisson_mean < 0:
            raise ValueError("poisson_mean must be non-negative")


@dataclass(frozen=True)
class SerialEnvConfig:
    name: str
    num_echelons: int
    lead_time: int
    episode_length: int
    initial_inventory: int
    initial_pipeline_order: int
    holding_costs: Tuple[float, ...]
    backorder_costs: Tuple[float, ...]
    max_order: int
    alpha: float
    reward_mode: str
    normalize_observations: bool
    fixed_order_cost: float
    demand: DemandConfig

    @property
    def observation_dim(self) -> int:
        return self.lead_time + 3

    @property
    def action_dim(self) -> int:
        return self.max_order + 1

    def validate(self) -> None:
        if self.num_echelons <= 0:
            raise ValueError("num_echelons must be positive")
        if self.lead_time <= 0:
            raise ValueError("lead_time must be positive")
        if self.episode_length <= 0:
            raise ValueError("episode_length must be positive")
        if self.initial_inventory < 0 or self.initial_pipeline_order < 0:
            raise ValueError("initial inventory and pipeline order must be non-negative")
        if len(self.holding_costs) != self.num_echelons:
            raise ValueError("holding_costs length must equal num_echelons")
        if len(self.backorder_costs) != self.num_echelons:
            raise ValueError("backorder_costs length must equal num_echelons")
        if any(value < 0 for value in self.holding_costs + self.backorder_costs):
            raise ValueError("cost coefficients must be non-negative")
        if self.max_order < 0:
            raise ValueError("max_order must be non-negative")
        if not 0.0 <= self.alpha <= 1.0:
            raise ValueError("alpha must be in [0, 1]")
        if self.reward_mode not in {"official_mean", "paper_total", "individual"}:
            raise ValueError(f"Unsupported reward_mode: {self.reward_mode}")
        if self.fixed_order_cost < 0:
            raise ValueError("fixed_order_cost must be non-negative")
        self.demand.validate()

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "SerialEnvConfig":
        data = dict(payload)
        data["holding_costs"] = tuple(float(x) for x in data["holding_costs"])
        data["backorder_costs"] = tuple(float(x) for x in data["backorder_costs"])
        data["demand"] = DemandConfig(**data["demand"])
        config = cls(**data)
        config.validate()
        return config


def load_serial_config(path: Path) -> SerialEnvConfig:
    """Load and validate a JSON configuration file."""

    path = Path(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    return SerialEnvConfig.from_dict(payload)
