"""Configurable validation wrapper around the authors' official serial environment."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

import numpy as np

from .config import SerialEnvConfig
from .demand import DemandTrace, SeededDemandGenerator, load_demand_traces, validate_trace


PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPSTREAM_ROOT = PROJECT_ROOT / "upstream" / "original_repository"
if str(UPSTREAM_ROOT) not in sys.path:
    sys.path.insert(0, str(UPSTREAM_ROOT))

from envs import serial as official_serial  # noqa: E402


class SerialInventoryEnv:
    """Reuse official state transitions while supplying validated configuration.

    The official module stores configuration in module globals. This adapter
    re-applies its immutable config before each call. Mixing different configs
    concurrently in threads is intentionally unsupported; vectorized formal
    runs use one shared config for every environment.
    """

    def __init__(self, config: SerialEnvConfig, seed: int = 0):
        config.validate()
        self.config = config
        self._seed = int(seed)
        self._generator = SeededDemandGenerator(self._seed, config.demand)
        self._eval_cursor = 0
        self._activate_config()
        self._env = official_serial.Env()

        test_dir = self._resolve_test_data_dir()
        self.eval_trace_records: List[DemandTrace] = load_demand_traces(
            test_dir, config.episode_length
        )
        self._env.eval_data = [list(record.values) for record in self.eval_trace_records]
        self._env.n_eval = len(self.eval_trace_records)
        self._env.eval_index = 0

    def _resolve_test_data_dir(self) -> Path:
        path = Path(self.config.demand.test_data_dir)
        return path if path.is_absolute() else PROJECT_ROOT / path

    def _activate_config(self) -> None:
        cfg = self.config
        official_serial.H = list(cfg.holding_costs)
        official_serial.B = list(cfg.backorder_costs)
        official_serial.S_I = cfg.initial_inventory
        official_serial.S_O = cfg.initial_pipeline_order
        official_serial.LEAD_TIME = cfg.lead_time
        official_serial.LEVEL_NUM = cfg.num_echelons
        official_serial.ACTION_DIM = cfg.action_dim
        official_serial.OBS_DIM = cfg.observation_dim
        official_serial.EPISODE_LEN = cfg.episode_length
        official_serial.ALPHA = cfg.alpha
        official_serial.MERTON_DEMAND = cfg.demand.process == "merton"
        official_serial.EVAL_PTH = str(self._resolve_test_data_dir()) + os.sep
        official_serial.RANDOM_SHIPPING_LOSS = False
        official_serial.PRICE_DISCOUNT = False
        official_serial.FIXED_COST = cfg.fixed_order_cost > 0
        official_serial.F_C = cfg.fixed_order_cost

    @property
    def agent_num(self) -> int:
        return self.config.num_echelons

    @property
    def obs_dim(self) -> int:
        return self.config.observation_dim

    @property
    def action_dim(self) -> int:
        return self.config.action_dim

    @property
    def inventory(self) -> List[int]:
        return list(self._env.inventory)

    @property
    def backlog(self) -> List[int]:
        return list(self._env.backlog)

    @property
    def pipeline(self) -> List[List[int]]:
        return [list(stage) for stage in self._env.order]

    @property
    def step_num(self) -> int:
        return self._env.step_num

    @property
    def demand_trace(self) -> List[int]:
        return list(self._env.demand_list[: self.config.episode_length])

    def seed(self, seed: int) -> None:
        self._seed = int(seed)
        self._generator = SeededDemandGenerator(self._seed, self.config.demand)

    def reset(
        self,
        train: bool = True,
        normalize: Optional[bool] = None,
        demand_trace: Optional[Sequence[int]] = None,
    ) -> List[np.ndarray]:
        self._activate_config()
        cfg = self.config
        normalize = cfg.normalize_observations if normalize is None else bool(normalize)

        self._env.step_num = 0
        self._env.backlog = [0 for _ in range(cfg.num_echelons)]
        self._env.action_history = [[] for _ in range(cfg.num_echelons)]
        self._env.train = bool(train)
        self._env.normalize = normalize
        self._env.level_num = cfg.num_echelons
        self._env.inventory = [cfg.initial_inventory for _ in range(cfg.num_echelons)]
        self._env.order = [
            [cfg.initial_pipeline_order for _ in range(cfg.lead_time)]
            for _ in range(cfg.num_echelons)
        ]

        if demand_trace is not None:
            selected = validate_trace(demand_trace, cfg.episode_length)
        elif train:
            selected = self._generator.generate(cfg.episode_length)
        else:
            record = self.eval_trace_records[self._eval_cursor]
            selected = list(record.values)
            self._eval_cursor = (self._eval_cursor + 1) % len(self.eval_trace_records)
            self._env.eval_index = self._eval_cursor

        self._env.demand_list = selected
        return self._env.get_reset_obs(normalize)

    def _map_actions(self, actions: Iterable, one_hot: bool) -> List[int]:
        raw = list(actions)
        if len(raw) != self.agent_num:
            raise ValueError(f"Expected {self.agent_num} actions, received {len(raw)}")
        if one_hot:
            mapped: List[int] = []
            for index, vector in enumerate(raw):
                array = np.asarray(vector)
                if array.shape != (self.action_dim,):
                    raise ValueError(
                        f"Agent {index} one-hot/logit action must have shape "
                        f"({self.action_dim},), got {array.shape}"
                    )
                mapped.append(int(np.argmax(array)))
        else:
            mapped = []
            for value in raw:
                if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
                    raise TypeError("Discrete actions must be integers")
                mapped.append(int(value))

        for value in mapped:
            if not 0 <= value <= self.config.max_order:
                raise ValueError(
                    f"Action {value} is outside [0, {self.config.max_order}]"
                )
        return mapped

    def _process_rewards(self, raw_rewards: Sequence[float], train: bool) -> List[List[float]]:
        raw = np.asarray(raw_rewards, dtype=float)
        if not train or self.config.reward_mode == "individual":
            processed = raw
        elif self.config.reward_mode == "official_mean":
            processed = self.config.alpha * raw + (1 - self.config.alpha) * np.mean(raw)
        elif self.config.reward_mode == "paper_total":
            processed = self.config.alpha * raw + (1 - self.config.alpha) * np.sum(raw)
        else:  # guarded by config validation
            raise RuntimeError(f"Unknown reward mode: {self.config.reward_mode}")
        return [[float(value)] for value in processed]

    def step(self, actions: Iterable, one_hot: bool = False):
        if self._env.step_num >= self.config.episode_length:
            raise RuntimeError("Episode has terminated; call reset before another step")
        self._activate_config()
        mapped = self._map_actions(actions, one_hot=one_hot)
        action = self._env.action_map(mapped)
        raw_rewards = self._env.state_update(action)
        observations = self._env.get_step_obs(action)
        rewards = self._process_rewards(raw_rewards, train=self._env.train)
        terminated = self._env.step_num >= self.config.episode_length
        dones = [terminated for _ in range(self.agent_num)]
        infos = [
            {
                "raw_reward": float(raw_rewards[index]),
                "stage_cost": float(-raw_rewards[index]),
                "action": mapped[index],
                "step": self._env.step_num,
            }
            for index in range(self.agent_num)
        ]
        return observations, rewards, dones, infos

    def get_eval_num(self) -> int:
        return len(self.eval_trace_records)
