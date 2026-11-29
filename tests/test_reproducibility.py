import unittest

import numpy as np

from src.environments import SerialInventoryEnv, load_serial_config
from src.environments.demand import SeededDemandGenerator, load_demand_traces
from tests.helpers import PROJECT_ROOT, small_config


class ReproducibilityTests(unittest.TestCase):
    def test_same_seed_produces_same_training_trace(self):
        config = small_config(episode_length=20)
        first = SerialInventoryEnv(config, seed=123)
        second = SerialInventoryEnv(config, seed=123)
        first.reset(train=True)
        second.reset(train=True)
        self.assertEqual(first.demand_trace, second.demand_trace)

    def test_different_seeds_produce_different_training_trace(self):
        config = small_config(episode_length=20)
        first = SerialInventoryEnv(config, seed=123)
        second = SerialInventoryEnv(config, seed=124)
        first.reset(train=True)
        second.reset(train=True)
        self.assertNotEqual(first.demand_trace, second.demand_trace)

    def test_common_fixed_trace_is_identical_across_environments(self):
        config = small_config(episode_length=4)
        trace = [2, 7, 1, 9]
        env_happo = SerialInventoryEnv(config, seed=1)
        env_ppo = SerialInventoryEnv(config, seed=999)
        env_happo.reset(train=False, demand_trace=trace)
        env_ppo.reset(train=False, demand_trace=trace)
        self.assertEqual(env_happo.demand_trace, trace)
        self.assertEqual(env_ppo.demand_trace, trace)

    def test_default_evaluation_cursor_starts_with_same_sorted_trace(self):
        config = small_config(episode_length=4)
        env_happo = SerialInventoryEnv(config, seed=1)
        env_ppo = SerialInventoryEnv(config, seed=999)
        env_happo.reset(train=False)
        env_ppo.reset(train=False)
        self.assertEqual(env_happo.demand_trace, env_ppo.demand_trace)
        self.assertEqual(
            env_happo.demand_trace,
            list(env_happo.eval_trace_records[0].values),
        )

    def test_official_test_traces_are_sorted_and_hashed(self):
        config = load_serial_config(
            PROJECT_ROOT / "configs" / "reproduction" / "serial_merton.json"
        )
        records = load_demand_traces(
            PROJECT_ROOT / config.demand.test_data_dir, config.episode_length
        )
        self.assertEqual(len(records), 20)
        self.assertEqual([record.name for record in records], sorted(record.name for record in records))
        self.assertTrue(all(len(record.sha256) == 64 for record in records))
        self.assertTrue(all(len(record.values) == 200 for record in records))

    def test_seeded_merton_matches_official_generator_prefix(self):
        config = small_config(episode_length=20)
        np.random.seed(777)
        from envs.generator import merton

        official = list(merton(20, 20).demand_list[:20])
        project = SeededDemandGenerator(777, config.demand).generate(20)
        self.assertEqual(project, official)


if __name__ == "__main__":
    unittest.main()
