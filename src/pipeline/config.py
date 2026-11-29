"""Resolved configuration for independent, reproducible experiment runs."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


MODE_LIMITS = {
    "smoke": {"max_training_steps": 1_000, "max_evaluation_traces": 2},
    "pilot": {"max_training_steps": 100_000, "max_evaluation_traces": 5},
    "full": {"max_training_steps": None, "max_evaluation_traces": None},
}


@dataclass(frozen=True)
class ExperimentConfig:
    experiment_id: str
    experiment_type: str
    mode: str
    method: str
    scenario_config: str
    algorithm_config: Optional[str]
    baseline_config: Optional[str]
    training_seed: int
    evaluation_seed: int
    training_steps: int
    episode_length: int
    device: str
    output_root: str
    checkpoint_root: str
    holding_costs: Optional[Tuple[float, ...]] = None
    backorder_costs: Optional[Tuple[float, ...]] = None
    checkpoint_interval_updates: int = 1
    evaluation_traces: int = 20
    deterministic_evaluation: bool = True
    warmup_histories_path: Optional[str] = None

    def validate(self) -> None:
        if not self.experiment_id or any(c in self.experiment_id for c in "\\/:*?\"<>|"):
            raise ValueError("experiment_id must be a non-empty filesystem-safe name")
        if self.experiment_type not in {"reproduction", "extension", "diagnostic"}:
            raise ValueError(f"Unsupported experiment_type: {self.experiment_type}")
        if self.mode not in MODE_LIMITS:
            raise ValueError(f"Unsupported mode: {self.mode}")
        if self.method not in {"happo", "paper_ppo", "base_stock"}:
            raise ValueError(f"Unsupported method: {self.method}")
        if self.method == "base_stock" and not self.baseline_config:
            raise ValueError("base_stock requires baseline_config")
        if self.method != "base_stock" and not self.algorithm_config:
            raise ValueError("learned methods require algorithm_config")
        if self.training_seed < 0 or self.evaluation_seed < 0:
            raise ValueError("seeds must be non-negative")
        if self.training_steps < 0 or self.episode_length <= 0:
            raise ValueError("invalid training_steps or episode_length")
        if self.device not in {"auto", "cpu", "cuda"}:
            raise ValueError("device must be auto, cpu, or cuda")
        if self.checkpoint_interval_updates <= 0 or self.evaluation_traces <= 0:
            raise ValueError("checkpoint interval and evaluation_traces must be positive")
        for costs in (self.holding_costs, self.backorder_costs):
            if costs is not None and any(value < 0 for value in costs):
                raise ValueError("cost parameters must be non-negative")
        limits = MODE_LIMITS[self.mode]
        max_steps = limits["max_training_steps"]
        if max_steps is not None and self.training_steps > max_steps:
            raise ValueError(
                f"{self.mode} mode permits at most {max_steps} training steps"
            )
        max_traces = limits["max_evaluation_traces"]
        if max_traces is not None and self.evaluation_traces > max_traces:
            raise ValueError(
                f"{self.mode} mode permits at most {max_traces} evaluation traces"
            )

    @classmethod
    def from_dict(cls, payload: Dict[str, Any]) -> "ExperimentConfig":
        data = dict(payload)
        for key in ("holding_costs", "backorder_costs"):
            if data.get(key) is not None:
                data[key] = tuple(float(value) for value in data[key])
        config = cls(**data)
        config.validate()
        return config

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def load_experiment_config(path: Path) -> ExperimentConfig:
    return ExperimentConfig.from_dict(
        json.loads(Path(path).read_text(encoding="utf-8"))
    )
