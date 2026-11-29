"""Unified adapters around the authors' official HAPPO/PPO components."""

from __future__ import annotations

import json
import sys
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Sequence

import gym
import numpy as np
import torch

from src.environments.serial_env import PROJECT_ROOT, UPSTREAM_ROOT, SerialInventoryEnv

from .config import OnPolicyConfig
from .interface import MultiAgentMethod


if str(UPSTREAM_ROOT) not in sys.path:
    sys.path.insert(0, str(UPSTREAM_ROOT))

from algorithms.happo_policy import HAPPO_Policy as OfficialPolicy  # noqa: E402
from algorithms.happo_trainer import HAPPO as OfficialTrainer  # noqa: E402
from config import get_config as get_official_config  # noqa: E402
from runners.separated.base_runner import Runner as OfficialRunner  # noqa: E402
from utils.separated_buffer import SeparatedReplayBuffer  # noqa: E402


def _to_numpy(tensor: torch.Tensor) -> np.ndarray:
    return tensor.detach().cpu().numpy()


def _finite_float(value: Any) -> float:
    if isinstance(value, torch.Tensor):
        value = value.detach().cpu().item()
    result = float(value)
    if not np.isfinite(result):
        raise FloatingPointError(f"Non-finite training statistic: {result}")
    return result


class OfficialOnPolicyAdapter(MultiAgentMethod):
    """Common rollout/checkpoint layer for official HAPPO components."""

    def __init__(
        self,
        config: OnPolicyConfig,
        num_agents: int,
        observation_dim: int,
        action_dim: int,
        device: str = "cpu",
    ):
        config.validate()
        self.config = config
        self.name = config.name
        self.num_agents = int(num_agents)
        self.observation_dim = int(observation_dim)
        self.action_dim = int(action_dim)
        self.device = torch.device(device)
        self.episode_length = config.rollout_length
        self.n_rollout_threads = config.n_rollout_threads
        self.hidden_size = config.hidden_size
        self.recurrent_N = config.recurrent_layers
        self.use_centralized_V = config.algorithm == "happo"
        self.last_factor_sequence: List[Dict[str, Any]] = []
        self._has_rollout = False

        np.random.seed(config.seed)
        torch.manual_seed(config.seed)

        self.args = self._make_official_args()
        self.obs_spaces = [
            gym.spaces.Box(
                low=-np.inf,
                high=np.inf,
                shape=(self.observation_dim,),
                dtype=np.float32,
            )
            for _ in range(self.num_agents)
        ]
        critic_dim = (
            self.observation_dim * self.num_agents
            if self.use_centralized_V
            else self.observation_dim
        )
        self.critic_spaces = [
            gym.spaces.Box(
                low=-np.inf,
                high=np.inf,
                shape=(critic_dim,),
                dtype=np.float32,
            )
            for _ in range(self.num_agents)
        ]
        self.action_spaces = [
            gym.spaces.Discrete(self.action_dim) for _ in range(self.num_agents)
        ]

        self.policy = []
        self.trainer = []
        self.buffer = []
        for agent_id in range(self.num_agents):
            policy = OfficialPolicy(
                self.args,
                self.obs_spaces[agent_id],
                self.critic_spaces[agent_id],
                self.action_spaces[agent_id],
                self.device,
            )
            trainer = OfficialTrainer(self.args, policy, self.device)
            buffer = SeparatedReplayBuffer(
                self.args,
                self.obs_spaces[agent_id],
                self.critic_spaces[agent_id],
                self.action_spaces[agent_id],
            )
            self.policy.append(policy)
            self.trainer.append(trainer)
            self.buffer.append(buffer)

        self.reset_states()

    def _make_official_args(self) -> SimpleNamespace:
        args = get_official_config().parse_args([])
        cfg = self.config
        args.algorithm_name = "happo"
        args.num_agents = self.num_agents
        args.episode_length = cfg.rollout_length
        args.n_rollout_threads = cfg.n_rollout_threads
        args.hidden_size = cfg.hidden_size
        args.layer_N = cfg.layer_count
        args.recurrent_N = cfg.recurrent_layers
        args.lr = cfg.actor_lr
        args.critic_lr = cfg.critic_lr
        args.opti_eps = cfg.optimizer_epsilon
        args.weight_decay = cfg.weight_decay
        args.ppo_epoch = cfg.ppo_epochs
        args.clip_param = cfg.clip_parameter
        args.num_mini_batch = cfg.mini_batches
        args.entropy_coef = cfg.entropy_coefficient
        args.value_loss_coef = cfg.value_loss_coefficient
        args.gamma = cfg.gamma
        args.gae_lambda = cfg.gae_lambda
        args.huber_delta = cfg.huber_delta
        args.use_valuenorm = cfg.use_value_normalization
        args.use_popart = False
        args.use_centralized_V = self.use_centralized_V
        args.use_naive_recurrent_policy = True
        args.use_recurrent_policy = False
        return args

    def reset_states(self) -> None:
        self._eval_rnn_states = np.zeros(
            (self.num_agents, self.recurrent_N, self.hidden_size), dtype=np.float32
        )
        self._eval_masks = np.ones((self.num_agents, 1), dtype=np.float32)

    @torch.no_grad()
    def act(self, observations: Sequence[np.ndarray], deterministic: bool = True):
        if len(observations) != self.num_agents:
            raise ValueError(f"Expected {self.num_agents} observations")
        actions: List[int] = []
        for agent_id in range(self.num_agents):
            self.trainer[agent_id].prep_rollout()
            action, rnn_state = self.policy[agent_id].act(
                np.asarray(observations[agent_id], dtype=np.float32)[None, :],
                self._eval_rnn_states[agent_id][None, ...],
                self._eval_masks[agent_id][None, ...],
                deterministic=deterministic,
            )
            value = int(_to_numpy(action).reshape(-1)[0])
            if not 0 <= value < self.action_dim:
                raise RuntimeError(f"Policy generated invalid action {value}")
            self._eval_rnn_states[agent_id] = _to_numpy(rnn_state)[0]
            actions.append(value)
        return actions

    def _share_observations(self, obs_batch: np.ndarray, agent_id: int) -> np.ndarray:
        if self.use_centralized_V:
            return obs_batch.reshape(obs_batch.shape[0], -1)
        return obs_batch[:, agent_id, :]

    def collect_rollout(
        self,
        envs: Sequence[SerialInventoryEnv],
        demand_traces: Optional[Sequence[Sequence[int]]] = None,
    ) -> Dict[str, Any]:
        if len(envs) != self.n_rollout_threads:
            raise ValueError(
                f"Expected {self.n_rollout_threads} environments, got {len(envs)}"
            )
        if demand_traces is not None and len(demand_traces) != len(envs):
            raise ValueError("demand_traces length must match envs")

        obs_rows = []
        for env_index, env in enumerate(envs):
            if env.agent_num != self.num_agents or env.obs_dim != self.observation_dim:
                raise ValueError("Environment dimensions do not match algorithm")
            trace = None if demand_traces is None else demand_traces[env_index]
            obs_rows.append(env.reset(train=True, demand_trace=trace))
        obs = np.asarray(obs_rows, dtype=np.float32)
        self.last_rollout_raw_rewards = []
        self.last_rollout_environment_rewards = []

        for agent_id in range(self.num_agents):
            self.buffer[agent_id].obs[0] = obs[:, agent_id, :]
            self.buffer[agent_id].share_obs[0] = self._share_observations(obs, agent_id)

        for step in range(self.episode_length):
            values_by_agent = []
            actions_by_agent = []
            log_probs_by_agent = []
            actor_states_by_agent = []
            critic_states_by_agent = []

            for agent_id in range(self.num_agents):
                self.trainer[agent_id].prep_rollout()
                with torch.no_grad():
                    value, action, log_prob, actor_state, critic_state = self.policy[
                        agent_id
                    ].get_actions(
                        self.buffer[agent_id].share_obs[step],
                        self.buffer[agent_id].obs[step],
                        self.buffer[agent_id].rnn_states[step],
                        self.buffer[agent_id].rnn_states_critic[step],
                        self.buffer[agent_id].masks[step],
                    )
                values_by_agent.append(_to_numpy(value))
                actions_by_agent.append(_to_numpy(action))
                log_probs_by_agent.append(_to_numpy(log_prob))
                actor_states_by_agent.append(_to_numpy(actor_state))
                critic_states_by_agent.append(_to_numpy(critic_state))

            actions_array = np.asarray(actions_by_agent).transpose(1, 0, 2)
            next_obs_rows = []
            rewards_rows = []
            dones_rows = []
            for env_index, env in enumerate(envs):
                discrete_actions = [
                    int(actions_array[env_index, agent_id, 0])
                    for agent_id in range(self.num_agents)
                ]
                next_obs, processed_rewards, dones, infos = env.step(discrete_actions)
                next_obs_rows.append(next_obs)
                self.last_rollout_raw_rewards.append(
                    [float(infos[agent_id]["raw_reward"]) for agent_id in range(self.num_agents)]
                )
                self.last_rollout_environment_rewards.append(
                    [float(processed_rewards[agent_id][0]) for agent_id in range(self.num_agents)]
                )
                if self.config.algorithm == "paper_ppo":
                    rewards_rows.append(
                        [[float(infos[agent_id]["raw_reward"])] for agent_id in range(self.num_agents)]
                    )
                else:
                    rewards_rows.append(processed_rewards)
                dones_rows.append(dones)

            next_obs_array = np.asarray(next_obs_rows, dtype=np.float32)
            rewards_array = np.asarray(rewards_rows, dtype=np.float32)
            dones_array = np.asarray(dones_rows, dtype=bool)
            done_env = np.all(dones_array, axis=1)
            masks = np.ones((self.n_rollout_threads, self.num_agents, 1), dtype=np.float32)
            masks[done_env] = 0.0

            values_array = np.asarray(values_by_agent).transpose(1, 0, 2)
            log_probs_array = np.asarray(log_probs_by_agent).transpose(1, 0, 2)
            actor_states_array = np.asarray(actor_states_by_agent).transpose(1, 0, 2, 3)
            critic_states_array = np.asarray(critic_states_by_agent).transpose(1, 0, 2, 3)
            actor_states_array[done_env] = 0.0
            critic_states_array[done_env] = 0.0

            for agent_id in range(self.num_agents):
                self.buffer[agent_id].insert(
                    self._share_observations(next_obs_array, agent_id),
                    next_obs_array[:, agent_id, :],
                    actor_states_array[:, agent_id],
                    critic_states_array[:, agent_id],
                    actions_array[:, agent_id],
                    log_probs_array[:, agent_id],
                    values_array[:, agent_id],
                    rewards_array[:, agent_id],
                    masks[:, agent_id],
                )
            obs = next_obs_array

        OfficialRunner.compute(self)
        self._has_rollout = True
        return {
            "steps": self.episode_length * self.n_rollout_threads,
            "mean_reward": float(
                np.mean([buffer.rewards for buffer in self.buffer])
            ),
        }

    def _record_factor_hooks(self):
        originals = []
        self.last_factor_sequence = []
        for agent_id, buffer in enumerate(self.buffer):
            original = buffer.update_factor
            originals.append((buffer, original))

            def tracked(factor, _agent_id=agent_id, _original=original):
                self.last_factor_sequence.append(
                    {"agent_id": _agent_id, "factor": np.asarray(factor).copy()}
                )
                return _original(factor)

            buffer.update_factor = tracked
        return originals

    @staticmethod
    def _restore_factor_hooks(originals) -> None:
        for buffer, original in originals:
            buffer.update_factor = original

    def _normalize_train_infos(self, infos: Sequence[Dict[str, Any]]) -> List[Dict[str, float]]:
        return [
            {key: _finite_float(value) for key, value in info.items()}
            for info in infos
        ]

    def update(self) -> Dict[str, Any]:
        if not self._has_rollout:
            raise RuntimeError("collect_rollout must be called before update")
        originals = self._record_factor_hooks()
        try:
            if self.config.algorithm == "happo":
                infos = OfficialRunner.train(self)
            else:
                factor = np.ones(
                    (self.episode_length, self.n_rollout_threads, 1),
                    dtype=np.float32,
                )
                infos = []
                for agent_id in range(self.num_agents):
                    self.trainer[agent_id].prep_training()
                    self.buffer[agent_id].update_factor(factor)
                    infos.append(self.trainer[agent_id].train(self.buffer[agent_id]))
                    self.buffer[agent_id].after_update()
        finally:
            self._restore_factor_hooks(originals)

        self._has_rollout = False
        normalized = self._normalize_train_infos(infos)
        return {
            "algorithm": self.config.algorithm,
            "agents": normalized,
            "factor_updates": len(self.last_factor_sequence),
        }

    def save(self, directory: Path) -> None:
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        metadata = {
            "config": asdict(self.config),
            "num_agents": self.num_agents,
            "observation_dim": self.observation_dim,
            "action_dim": self.action_dim,
        }
        (directory / "metadata.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )
        for agent_id in range(self.num_agents):
            normalizer = self.trainer[agent_id].value_normalizer
            torch.save(
                {
                    "actor": self.policy[agent_id].actor.state_dict(),
                    "critic": self.policy[agent_id].critic.state_dict(),
                    "actor_optimizer": self.policy[agent_id].actor_optimizer.state_dict(),
                    "critic_optimizer": self.policy[agent_id].critic_optimizer.state_dict(),
                    "value_normalizer": (
                        None if normalizer is None else normalizer.state_dict()
                    ),
                },
                directory / f"agent_{agent_id}.pt",
            )

    def load(self, directory: Path) -> None:
        directory = Path(directory)
        metadata = json.loads((directory / "metadata.json").read_text(encoding="utf-8"))
        if metadata["config"] != asdict(self.config):
            raise ValueError("Checkpoint algorithm configuration does not match")
        expected = (self.num_agents, self.observation_dim, self.action_dim)
        found = (
            metadata["num_agents"],
            metadata["observation_dim"],
            metadata["action_dim"],
        )
        if found != expected:
            raise ValueError(f"Checkpoint dimensions {found} do not match {expected}")
        for agent_id in range(self.num_agents):
            state = torch.load(
                directory / f"agent_{agent_id}.pt", map_location=self.device
            )
            self.policy[agent_id].actor.load_state_dict(state["actor"])
            self.policy[agent_id].critic.load_state_dict(state["critic"])
            self.policy[agent_id].actor_optimizer.load_state_dict(
                state["actor_optimizer"]
            )
            self.policy[agent_id].critic_optimizer.load_state_dict(
                state["critic_optimizer"]
            )
            normalizer = self.trainer[agent_id].value_normalizer
            if normalizer is not None and state["value_normalizer"] is not None:
                normalizer.load_state_dict(state["value_normalizer"])


class HAPPOAlgorithm(OfficialOnPolicyAdapter):
    def __init__(self, config: OnPolicyConfig, *args, **kwargs):
        if config.algorithm != "happo":
            raise ValueError("HAPPOAlgorithm requires algorithm='happo'")
        super().__init__(config, *args, **kwargs)


class PaperPPOAlgorithm(OfficialOnPolicyAdapter):
    """Paper PPO: independent local actor/critic and own-cost PPO updates."""

    def __init__(self, config: OnPolicyConfig, *args, **kwargs):
        if config.algorithm != "paper_ppo":
            raise ValueError("PaperPPOAlgorithm requires algorithm='paper_ppo'")
        super().__init__(config, *args, **kwargs)
