import unittest

from src.pipeline.metrics import (
    coefficient_of_variation,
    compute_episode_metrics,
    summarize_episode_metrics,
    variance_ratio,
)


class MetricTests(unittest.TestCase):
    def test_cost_and_paper_bullwhip_formulas(self):
        metrics = compute_episode_metrics(
            actions=[[2, 4], [4, 8]],
            external_demand=[1, 3],
            holding_costs=[[1, 2], [3, 4]],
            backorder_costs=[[0, 1], [2, 1]],
            inventories=[[1, 2], [3, 4]],
            backorders=[[0, 1], [2, 1]],
        )
        self.assertEqual(metrics["system_total_cost"], 14.0)
        self.assertEqual(metrics["average_total_cost"], 7.0)
        self.assertEqual(metrics["average_cost_per_echelon_period"], 3.5)
        self.assertEqual(metrics["average_holding_cost"], 5.0)
        self.assertEqual(metrics["average_backorder_cost"], 2.0)
        self.assertAlmostEqual(metrics["bullwhip_effect"], 1 / 3)
        self.assertEqual(metrics["fluctuation_amplification"], 0.0)
        self.assertEqual(metrics["per_echelon_variance_ratio"], [1.0, 4.0])
        self.assertEqual(metrics["bullwhip_variance_ratio_mean"], 2.5)

    def test_population_coefficient_of_variation(self):
        self.assertAlmostEqual(coefficient_of_variation([2, 4]), 1 / 3)
        self.assertEqual(coefficient_of_variation([0, 0, 0]), 0.0)

    def test_variance_ratio_zero_denominator_policy(self):
        self.assertEqual(variance_ratio([2, 2], [1, 1]), 0.0)
        self.assertIsNone(variance_ratio([1, 2], [1, 1]))

    def test_zero_downstream_fluctuation_does_not_create_infinity(self):
        metrics = compute_episode_metrics(
            actions=[[0, 1], [0, 2], [0, 3]],
            external_demand=[1, 1, 1],
            holding_costs=[[0, 0]] * 3,
            backorder_costs=[[0, 0]] * 3,
            inventories=[[0, 0]] * 3,
            backorders=[[0, 0]] * 3,
        )
        self.assertIsNone(metrics["fluctuation_amplification"])
        self.assertEqual(metrics["undefined_variance_ratio_count"], 1)

    def test_trace_summary_is_unweighted_mean(self):
        first = {
            "average_total_cost": 2.0,
            "average_cost_per_echelon_period": 1.0,
            "average_holding_cost": 1.5,
            "average_backorder_cost": 0.5,
            "average_other_cost": 0.0,
            "service_level": 0.5,
            "average_inventory_level": 2.0,
            "average_backorder_level": 1.0,
            "bullwhip_effect": 0.2,
            "fluctuation_amplification": None,
            "bullwhip_variance_ratio_mean": None,
        }
        second = dict(first, average_total_cost=4.0, bullwhip_effect=0.4,
                      fluctuation_amplification=0.5, bullwhip_variance_ratio_mean=2.0)
        summary = summarize_episode_metrics([first, second])
        self.assertEqual(summary["average_total_cost"], 3.0)
        self.assertAlmostEqual(summary["bullwhip_effect"], 0.3)
        self.assertEqual(summary["fluctuation_amplification"], 0.5)
        self.assertEqual(summary["trace_count"], 2)

    def test_shape_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            compute_episode_metrics(
                actions=[[1, 2]], external_demand=[1],
                holding_costs=[[1]], backorder_costs=[[1, 2]],
                inventories=[[1, 2]], backorders=[[1, 2]],
            )


if __name__ == "__main__":
    unittest.main()
