"""Method-agnostic deterministic episode execution."""

from __future__ import annotations

from typing import Any, Dict, Sequence

from src.environments.serial_env import SerialInventoryEnv

from .interface import MultiAgentMethod


def run_evaluation_episode(
    method: MultiAgentMethod,
    env: SerialInventoryEnv,
    demand_trace: Sequence[int],
    deterministic: bool = True,
) -> Dict[str, Any]:
    """Run one fixed trace without training or future-demand disclosure."""

    observations = env.reset(train=False, demand_trace=demand_trace)
    method.reset_states()
    actions_log = []
    costs_log = []
    rewards_log = []

    for period in range(env.config.episode_length):
        actions = method.act(observations, deterministic=deterministic)
        next_observations, rewards, dones, infos = env.step(actions)
        realized_demands = [float(demand_trace[period])] + [
            float(value) for value in actions[:-1]
        ]
        method.observe_transition(realized_demands)
        actions_log.append([int(value) for value in actions])
        costs_log.append([float(info["stage_cost"]) for info in infos])
        rewards_log.append([float(value[0]) for value in rewards])
        observations = next_observations

    if not all(dones):
        raise RuntimeError("Environment did not terminate at the declared horizon")
    return {
        "actions": actions_log,
        "stage_costs": costs_log,
        "rewards": rewards_log,
        "total_cost": float(sum(sum(row) for row in costs_log)),
        "periods": env.config.episode_length,
    }
