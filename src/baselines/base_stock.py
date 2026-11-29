"""Causal non-stationary base-stock policy from paper Supplement Appendix D."""

from __future__ import annotations

import json
import math
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

import numpy as np

from src.algorithms.interface import MultiAgentMethod


@dataclass(frozen=True)
class BaseStockConfig:
    name: str
    num_agents: int
    lead_time: int
    history_window: int
    z_value: float
    max_order: int
    normalized_observations: bool
    observation_scale: float
    rounding: str = "ceil"
    note: str = ""

    def validate(self) -> None:
        if self.num_agents <= 0 or self.lead_time <= 0 or self.history_window <= 0:
            raise ValueError("agent, lead-time, and history-window values must be positive")
        if self.max_order < 0 or self.observation_scale <= 0:
            raise ValueError("invalid action bound or observation scale")
        if self.rounding not in {"ceil", "nearest", "floor"}:
            raise ValueError(f"Unsupported rounding rule: {self.rounding}")

    @classmethod
    def load(cls, path: Path) -> "BaseStockConfig":
        config = cls(**json.loads(Path(path).read_text(encoding="utf-8")))
        config.validate()
        return config


class NonstationaryBaseStockPolicy(MultiAgentMethod):
    """Rolling-statistic base-stock controller with no future-demand access."""

    def __init__(
        self,
        config: BaseStockConfig,
        warmup_histories: Optional[Sequence[Sequence[float]]] = None,
    ):
        config.validate()
        self.config = config
        self.name = config.name
        self.num_agents = config.num_agents
        self.action_dim = config.max_order + 1
        self._initial_histories = self._validate_warmup(warmup_histories)
        self.reset_states()

    def _validate_warmup(self, warmup_histories):
        if warmup_histories is None:
            return [tuple() for _ in range(self.num_agents)]
        if len(warmup_histories) != self.num_agents:
            raise ValueError("warmup_histories must contain one sequence per agent")
        validated = []
        for history in warmup_histories:
            values = tuple(float(value) for value in history)
            if any(value < 0 for value in values):
                raise ValueError("demand history must be non-negative")
            validated.append(values[-self.config.history_window :])
        return validated

    def reset_states(self) -> None:
        self.histories = [
            deque(history, maxlen=self.config.history_window)
            for history in self._initial_histories
        ]
        self.last_targets = [0.0 for _ in range(self.num_agents)]
        self.last_inventory_positions = [0.0 for _ in range(self.num_agents)]

    def _decode_observation(self, observation: np.ndarray):
        values = np.asarray(observation, dtype=float)
        expected = self.config.lead_time + 3
        if values.shape != (expected,):
            raise ValueError(f"Expected observation shape ({expected},), got {values.shape}")
        if self.config.normalized_observations:
            values = values * self.config.observation_scale
        on_hand = values[0]
        backlog = values[1]
        pipeline = values[3:]
        return on_hand, backlog, pipeline

    def target_level(self, agent_id: int) -> float:
        history = np.asarray(self.histories[agent_id], dtype=float)
        if history.size == 0:
            mean = 0.0
            variance = 0.0
        else:
            mean = float(np.mean(history))
            variance = float(np.var(history, ddof=0))
        return (
            self.config.lead_time * mean
            + self.config.z_value
            * math.sqrt(self.config.lead_time * variance)
        )

    def _integer_order(self, gap: float) -> int:
        positive = max(0.0, gap)
        if self.config.rounding == "ceil":
            quantity = math.ceil(positive)
        elif self.config.rounding == "nearest":
            quantity = int(np.rint(positive))
        else:
            quantity = math.floor(positive)
        return int(np.clip(quantity, 0, self.config.max_order))

    def act(self, observations: Sequence[np.ndarray], deterministic: bool = True):
        del deterministic
        if len(observations) != self.num_agents:
            raise ValueError(f"Expected {self.num_agents} observations")
        actions = []
        for agent_id, observation in enumerate(observations):
            on_hand, backlog, pipeline = self._decode_observation(observation)
            inventory_position = float(on_hand + np.sum(pipeline) - backlog)
            target = self.target_level(agent_id)
            self.last_inventory_positions[agent_id] = inventory_position
            self.last_targets[agent_id] = target
            actions.append(self._integer_order(target - inventory_position))
        return actions

    def observe_demands(self, realized_demands: Sequence[float]) -> None:
        """Update histories after the period; never call before that period's action."""
        if len(realized_demands) != self.num_agents:
            raise ValueError(f"Expected {self.num_agents} realized demands")
        for agent_id, value in enumerate(realized_demands):
            value = float(value)
            if value < 0:
                raise ValueError("realized demand must be non-negative")
            self.histories[agent_id].append(value)

    def observe_transition(self, realized_demands: Sequence[float]) -> None:
        self.observe_demands(realized_demands)

    def update(self) -> Dict[str, Any]:
        return {"algorithm": "nonstationary_base_stock", "updated": False}

    def save(self, directory: Path) -> None:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        payload = {
            "config": asdict(self.config),
            "initial_histories": [list(values) for values in self._initial_histories],
            "histories": [list(values) for values in self.histories],
        }
        (directory / "base_stock.json").write_text(
            json.dumps(payload, indent=2), encoding="utf-8"
        )

    def load(self, directory: Path) -> None:
        payload = json.loads(
            (Path(directory) / "base_stock.json").read_text(encoding="utf-8")
        )
        loaded_config = BaseStockConfig(**payload["config"])
        if loaded_config != self.config:
            raise ValueError("Checkpoint base-stock configuration does not match")
        self._initial_histories = [
            tuple(float(value) for value in values)
            for values in payload["initial_histories"]
        ]
        self.histories = [
            deque((float(value) for value in values), maxlen=self.config.history_window)
            for values in payload["histories"]
        ]
