import unittest
from dataclasses import replace

from src.environments import SerialInventoryEnv
from tests.helpers import small_config


class InventoryDynamicsTests(unittest.TestCase):
    def test_manual_three_step_trajectory(self):
        config = small_config(episode_length=3)
        env = SerialInventoryEnv(config)
        env.reset(demand_trace=[4, 8, 1])

        _, rewards_1, _, info_1 = env.step([3, 4])
        self.assertEqual(env.inventory, [3, 4])
        self.assertEqual(env.backlog, [0, 0])
        self.assertEqual(env.pipeline, [[2, 3], [2, 4]])
        self.assertEqual([x["stage_cost"] for x in info_1], [3.0, 4.0])
        self.assertEqual(rewards_1, [[-3.25], [-3.75]])

        _, rewards_2, _, info_2 = env.step([6, 1])
        self.assertEqual(env.inventory, [0, 0])
        self.assertEqual(env.backlog, [3, 0])
        self.assertEqual(env.pipeline, [[3, 6], [4, 1]])
        self.assertEqual([x["stage_cost"] for x in info_2], [3.0, 0.0])
        self.assertEqual(rewards_2, [[-2.25], [-0.75]])

        _, rewards_3, done_3, info_3 = env.step([0, 0])
        self.assertEqual(env.inventory, [0, 4])
        self.assertEqual(env.backlog, [1, 0])
        self.assertEqual(env.pipeline, [[6, 0], [1, 0]])
        self.assertEqual([x["stage_cost"] for x in info_3], [1.0, 4.0])
        self.assertEqual(rewards_3, [[-1.75], [-3.25]])
        self.assertEqual(done_3, [True, True])

    def test_inventory_balance_each_stage(self):
        config = small_config(episode_length=3)
        env = SerialInventoryEnv(config)
        demands = [4, 8, 1]
        actions = [[3, 4], [6, 1], [0, 0]]
        env.reset(demand_trace=demands)

        for external_demand, action in zip(demands, actions):
            inventory_before = env.inventory
            backlog_before = env.backlog
            arrivals = [stage[0] for stage in env.pipeline]
            stage_demands = [external_demand] + action[:-1]
            env.step(action)
            for stage in range(config.num_echelons):
                lhs = env.inventory[stage] - env.backlog[stage]
                rhs = (
                    inventory_before[stage]
                    + arrivals[stage]
                    - stage_demands[stage]
                    - backlog_before[stage]
                )
                self.assertEqual(lhs, rhs)

    def test_lead_time_and_pipeline_inventory(self):
        config = small_config(
            num_echelons=1,
            holding_costs=(1.0,),
            backorder_costs=(1.0,),
            initial_inventory=0,
            initial_pipeline_order=0,
            episode_length=4,
        )
        env = SerialInventoryEnv(config)
        env.reset(demand_trace=[0, 0, 0, 0])
        env.step([5])
        self.assertEqual(env.inventory, [0])
        self.assertEqual(env.pipeline, [[0, 5]])
        env.step([0])
        self.assertEqual(env.inventory, [0])
        self.assertEqual(env.pipeline, [[5, 0]])
        env.step([0])
        self.assertEqual(env.inventory, [5])
        self.assertEqual(env.pipeline, [[0, 0]])

    def test_order_transfer_is_limited_by_upstream_availability(self):
        config = small_config(
            initial_inventory=1,
            initial_pipeline_order=2,
            episode_length=2,
        )
        env = SerialInventoryEnv(config)
        env.reset(demand_trace=[0, 0])
        env.step([10, 0])
        # Stage 1 has 1 on hand + 2 arriving, so only 3 units can be shipped
        # into stage 0's pipeline despite the downstream order of 10.
        self.assertEqual(env.pipeline[0][-1], 3)
        self.assertEqual(env.backlog[1], 7)


if __name__ == "__main__":
    unittest.main()
