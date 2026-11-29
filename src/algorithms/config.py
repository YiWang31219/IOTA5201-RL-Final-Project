"""Configuration for official-network HAPPO and paper-defined PPO."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class OnPolicyConfig:
    name: str
    algorithm: str
    rollout_length: int
    n_rollout_threads: int
    hidden_size: int
    layer_count: int
    recurrent_layers: int
    actor_lr: float
    critic_lr: float
    optimizer_epsilon: float
    weight_decay: float
    ppo_epochs: int
    clip_parameter: float
    mini_batches: int
    entropy_coefficient: float
    value_loss_coefficient: float
    gamma: float
    gae_lambda: float
    huber_delta: float
    use_value_normalization: bool
    seed: int

    def validate(self) -> None:
        if self.algorithm not in {"happo", "paper_ppo"}:
            raise ValueError(f"Unsupported algorithm: {self.algorithm}")
        for name in (
            "rollout_length",
            "n_rollout_threads",
            "hidden_size",
            "layer_count",
            "recurrent_layers",
            "ppo_epochs",
            "mini_batches",
        ):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")
        if not 0 < self.clip_parameter < 1:
            raise ValueError("clip_parameter must lie in (0,1)")
        if not 0 <= self.gamma <= 1 or not 0 <= self.gae_lambda <= 1:
            raise ValueError("gamma and gae_lambda must lie in [0,1]")


def load_on_policy_config(path: Path) -> OnPolicyConfig:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    config = OnPolicyConfig(**payload)
    config.validate()
    return config
