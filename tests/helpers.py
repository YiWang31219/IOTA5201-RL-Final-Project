from dataclasses import replace
from pathlib import Path

from src.environments.config import DemandConfig, SerialEnvConfig


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def small_config(**changes):
    demand = DemandConfig(
        process="merton",
        max_demand=20,
        test_data_dir=str(
            PROJECT_ROOT
            / "upstream"
            / "original_repository"
            / "test_data"
            / "test_demand_merton"
        ),
    )
    config = SerialEnvConfig(
        name="unit_test",
        num_echelons=2,
        lead_time=2,
        episode_length=4,
        initial_inventory=5,
        initial_pipeline_order=2,
        holding_costs=(1.0, 1.0),
        backorder_costs=(1.0, 1.0),
        max_order=20,
        alpha=0.5,
        reward_mode="official_mean",
        normalize_observations=False,
        fixed_order_cost=0.0,
        demand=demand,
    )
    return replace(config, **changes)
