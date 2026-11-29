import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from src.environments import SerialInventoryEnv, load_serial_config
from tests.helpers import PROJECT_ROOT, small_config


class EnvironmentInterfaceTests(unittest.TestCase):
    def test_environment_reset(self):
        config = small_config()
        env = SerialInventoryEnv(config, seed=11)
        obs = env.reset(demand_trace=[4, 8, 1, 0])
        self.assertEqual(env.inventory, [5, 5])
        self.assertEqual(env.backlog, [0, 0])
        self.assertEqual(env.pipeline, [[2, 2], [2, 2]])
        self.assertEqual(env.step_num, 0)
        self.assertEqual([x.tolist() for x in obs], [[5, 0, 2, 2, 2]] * 2)

    def test_observation_dimension(self):
        config = small_config(lead_time=3)
        env = SerialInventoryEnv(config)
        obs = env.reset(demand_trace=[1, 1, 1, 1])
        self.assertEqual(config.observation_dim, 6)
        self.assertTrue(all(item.shape == (6,) for item in obs))

    def test_action_dimension(self):
        config_path = PROJECT_ROOT / "configs" / "reproduction" / "serial_merton.json"
        config = load_serial_config(config_path)
        env = SerialInventoryEnv(config)
        self.assertEqual(env.action_dim, 21)
        self.assertEqual(env.agent_num, 3)

    def test_action_boundaries(self):
        config = small_config()
        env = SerialInventoryEnv(config)
        env.reset(demand_trace=[0, 0, 0, 0])
        env.step([0, 20])

        env.reset(demand_trace=[0, 0, 0, 0])
        with self.assertRaises(ValueError):
            env.step([-1, 0])
        with self.assertRaises(ValueError):
            env.step([0, 21])
        with self.assertRaises(TypeError):
            env.step([0.0, 1])

    def test_one_hot_action_shape_and_mapping(self):
        config = small_config()
        env = SerialInventoryEnv(config)
        env.reset(demand_trace=[0, 0, 0, 0])
        actions = [np.eye(config.action_dim)[3], np.eye(config.action_dim)[4]]
        _, _, _, infos = env.step(actions, one_hot=True)
        self.assertEqual([item["action"] for item in infos], [3, 4])

    def test_holding_and_backorder_cost(self):
        config = small_config(
            holding_costs=(2.0, 3.0),
            backorder_costs=(5.0, 7.0),
            alpha=1.0,
        )
        env = SerialInventoryEnv(config)
        env.reset(demand_trace=[10, 0, 0, 0])
        _, rewards, _, infos = env.step([3, 0])
        # Stage 0: available 7, demand 10 -> backlog 3 -> cost 15.
        # Stage 1: available 7, demand 3 -> inventory 4 -> cost 12.
        self.assertEqual(env.inventory, [0, 4])
        self.assertEqual(env.backlog, [3, 0])
        self.assertEqual([x["stage_cost"] for x in infos], [15.0, 12.0])
        self.assertEqual(rewards, [[-15.0], [-12.0]])

    def test_reward_calculation_modes(self):
        base = small_config(alpha=0.5)
        trace = [4, 0, 0, 0]

        official = SerialInventoryEnv(base)
        official.reset(demand_trace=trace)
        _, official_reward, _, _ = official.step([3, 4])
        self.assertEqual(official_reward, [[-3.25], [-3.75]])

        paper = SerialInventoryEnv(replace(base, reward_mode="paper_total"))
        paper.reset(demand_trace=trace)
        _, paper_reward, _, _ = paper.step([3, 4])
        self.assertEqual(paper_reward, [[-5.0], [-5.5]])

        evaluation = SerialInventoryEnv(base)
        evaluation.reset(train=False, demand_trace=trace)
        _, eval_reward, _, _ = evaluation.step([3, 4])
        self.assertEqual(eval_reward, [[-3.0], [-4.0]])

    def test_episode_termination(self):
        config = small_config(episode_length=3)
        env = SerialInventoryEnv(config)
        env.reset(demand_trace=[0, 0, 0])
        self.assertEqual(env.step([0, 0])[2], [False, False])
        self.assertEqual(env.step([0, 0])[2], [False, False])
        self.assertEqual(env.step([0, 0])[2], [True, True])
        with self.assertRaises(RuntimeError):
            env.step([0, 0])

    def test_reproduction_and_extension_configs_only_change_demand_domain(self):
        reproduction = load_serial_config(
            PROJECT_ROOT / "configs" / "reproduction" / "serial_merton.json"
        )
        extension = load_serial_config(
            PROJECT_ROOT / "configs" / "extension" / "serial_poisson.json"
        )
        self.assertEqual(reproduction.demand.process, "merton")
        self.assertEqual(extension.demand.process, "poisson")
        comparable_fields = [
            "num_echelons",
            "lead_time",
            "episode_length",
            "initial_inventory",
            "initial_pipeline_order",
            "holding_costs",
            "backorder_costs",
            "max_order",
            "alpha",
            "reward_mode",
        ]
        for field in comparable_fields:
            self.assertEqual(getattr(reproduction, field), getattr(extension, field))

    def test_poisson_demand_may_exceed_order_cap(self):
        config = small_config(episode_length=2)
        env = SerialInventoryEnv(config)
        env.reset(train=False, demand_trace=[24, 0])
        env.step([0, 0])
        self.assertEqual(env.backlog[0], 17)


if __name__ == "__main__":
    unittest.main()
