import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from src.baselines import BaseStockConfig, NonstationaryBaseStockPolicy
from src.environments import SerialInventoryEnv
from tests.helpers import PROJECT_ROOT, small_config


def baseline_config(**changes):
    config = BaseStockConfig(
        name="test_base_stock",
        num_agents=2,
        lead_time=2,
        history_window=4,
        z_value=1.0,
        max_order=20,
        normalized_observations=False,
        observation_scale=20.0,
        rounding="ceil",
    )
    return replace(config, **changes)


class BaseStockTests(unittest.TestCase):
    def test_target_level_uses_population_mean_and_variance(self):
        policy = NonstationaryBaseStockPolicy(
            baseline_config(), warmup_histories=[[1, 2, 3, 4], [1, 2, 3, 4]]
        )
        expected = 2 * 2.5 + math.sqrt(2 * 1.25)
        self.assertAlmostEqual(policy.target_level(0), expected)

    def test_inventory_position_includes_pipeline_and_backlog(self):
        policy = NonstationaryBaseStockPolicy(
            baseline_config(z_value=0),
            warmup_histories=[[10, 10, 10, 10], [10, 10, 10, 10]],
        )
        # inventory position = 5 + 3 + 4 - 2 = 10; target = L*mean = 20.
        obs = [np.array([5, 2, 0, 3, 4]), np.array([5, 2, 0, 3, 4])]
        self.assertEqual(policy.act(obs), [10, 10])
        self.assertEqual(policy.last_inventory_positions, [10.0, 10.0])

    def test_action_is_integer_clipped_and_valid(self):
        policy = NonstationaryBaseStockPolicy(
            baseline_config(z_value=8),
            warmup_histories=[[0, 20, 0, 20], [0, 20, 0, 20]],
        )
        actions = policy.act([np.zeros(5), np.zeros(5)])
        self.assertEqual(actions, [20, 20])
        self.assertTrue(all(isinstance(value, int) for value in actions))

    def test_normalized_observation_decoding(self):
        policy = NonstationaryBaseStockPolicy(
            baseline_config(normalized_observations=True, z_value=0),
            warmup_histories=[[10] * 4, [10] * 4],
        )
        raw = np.array([5, 2, 0, 3, 4], dtype=float)
        actions = policy.act([raw / 20.0, raw / 20.0])
        self.assertEqual(actions, [10, 10])

    def test_history_is_causal_and_rolling(self):
        first = NonstationaryBaseStockPolicy(
            baseline_config(), warmup_histories=[[5] * 4, [5] * 4]
        )
        second = NonstationaryBaseStockPolicy(
            baseline_config(), warmup_histories=[[5] * 4, [5] * 4]
        )
        obs = [np.zeros(5), np.zeros(5)]
        # Different unknown future sequences cannot affect the current action.
        self.assertEqual(first.act(obs), second.act(obs))
        first.observe_demands([1, 2])
        second.observe_demands([19, 18])
        self.assertEqual(list(first.histories[0]), [5.0, 5.0, 5.0, 1.0])
        self.assertEqual(list(second.histories[0]), [5.0, 5.0, 5.0, 19.0])

    def test_environment_interaction_without_future_demand(self):
        env_config = replace(
            small_config(episode_length=4), normalize_observations=False
        )
        env = SerialInventoryEnv(env_config)
        policy = NonstationaryBaseStockPolicy(
            baseline_config(z_value=0),
            warmup_histories=[[4] * 4, [4] * 4],
        )
        external_trace = [4, 8, 1, 0]
        obs = env.reset(train=False, demand_trace=external_trace)
        for period in range(4):
            actions = policy.act(obs)
            obs, _, dones, _ = env.step(actions)
            realized_stage_demands = [external_trace[period], actions[0]]
            policy.observe_demands(realized_stage_demands)
            self.assertTrue(all(0 <= action <= 20 for action in actions))
        self.assertEqual(dones, [True, True])

    def test_checkpoint_save_load_preserves_history_and_actions(self):
        config = baseline_config()
        policy = NonstationaryBaseStockPolicy(
            config, warmup_histories=[[1, 2, 3, 4], [2, 3, 4, 5]]
        )
        policy.observe_demands([8, 9])
        observations = [np.array([5, 2, 0, 3, 4])] * 2
        expected = policy.act(observations)

        with tempfile.TemporaryDirectory(dir=PROJECT_ROOT / "work") as temp_dir:
            policy.save(Path(temp_dir))
            restored = NonstationaryBaseStockPolicy(config)
            restored.load(Path(temp_dir))
            self.assertEqual(restored.act(observations), expected)
            self.assertEqual(
                [list(values) for values in restored.histories],
                [list(values) for values in policy.histories],
            )

    def test_project_reference_configuration_loads(self):
        config = BaseStockConfig.load(
            PROJECT_ROOT / "configs" / "baselines" / "nonstationary_base_stock.json"
        )
        self.assertEqual(config.history_window, 40)
        self.assertEqual(config.z_value, 8.0)
        self.assertEqual(config.lead_time, 4)

    def test_update_is_explicit_no_op(self):
        policy = NonstationaryBaseStockPolicy(baseline_config())
        self.assertEqual(
            policy.update(),
            {"algorithm": "nonstationary_base_stock", "updated": False},
        )


if __name__ == "__main__":
    unittest.main()
