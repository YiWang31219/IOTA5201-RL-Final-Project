"""Paper-primary and diagnostic supply-chain evaluation metrics."""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional, Sequence

import numpy as np


def _matrix(values: Sequence[Sequence[float]], name: str) -> np.ndarray:
    result = np.asarray(values, dtype=float)
    if result.ndim != 2 or result.shape[0] == 0 or result.shape[1] == 0:
        raise ValueError(f"{name} must be a non-empty periods-by-echelons matrix")
    if not np.isfinite(result).all():
        raise ValueError(f"{name} contains non-finite values")
    return result


def coefficient_of_variation(values: Sequence[float]) -> float:
    """Population standard deviation divided by mean for non-negative flows."""
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or array.size == 0 or np.any(array < 0):
        raise ValueError("flow must be a non-empty non-negative vector")
    mean = float(np.mean(array))
    if mean <= 1e-12:
        return 0.0
    return float(np.std(array, ddof=0) / mean)


def variance_ratio(numerator: Sequence[float], denominator: Sequence[float]) -> Optional[float]:
    """Population-variance ratio; None means positive numerator over zero denominator."""
    num = np.asarray(numerator, dtype=float)
    den = np.asarray(denominator, dtype=float)
    if num.shape != den.shape or num.ndim != 1 or num.size == 0:
        raise ValueError("variance-ratio series must be equal non-empty vectors")
    num_var = float(np.var(num, ddof=0))
    den_var = float(np.var(den, ddof=0))
    if den_var <= 1e-12:
        return 0.0 if num_var <= 1e-12 else None
    return num_var / den_var


def compute_episode_metrics(
    *,
    actions: Sequence[Sequence[float]],
    external_demand: Sequence[float],
    holding_costs: Sequence[Sequence[float]],
    backorder_costs: Sequence[Sequence[float]],
    inventories: Sequence[Sequence[float]],
    backorders: Sequence[Sequence[float]],
    other_costs: Optional[Sequence[Sequence[float]]] = None,
) -> Dict[str, Any]:
    """Compute one trace's metrics using all recorded periods."""
    order = _matrix(actions, "actions")
    hold = _matrix(holding_costs, "holding_costs")
    back = _matrix(backorder_costs, "backorder_costs")
    inventory = _matrix(inventories, "inventories")
    backlog = _matrix(backorders, "backorders")
    other = np.zeros_like(hold) if other_costs is None else _matrix(other_costs, "other_costs")
    if not (order.shape == hold.shape == back.shape == other.shape == inventory.shape == backlog.shape):
        raise ValueError("all episode matrices must have the same shape")
    customer = np.asarray(external_demand, dtype=float)
    if customer.shape != (order.shape[0],) or np.any(customer < 0):
        raise ValueError("external_demand must match the horizon and be non-negative")

    periods, echelons = order.shape
    total_holding = float(np.sum(hold))
    total_backorder = float(np.sum(back))
    total_other = float(np.sum(other))
    system_total = total_holding + total_backorder + total_other

    fluctuations = [coefficient_of_variation(order[:, i]) for i in range(echelons)]
    downstream = fluctuations[0]
    if downstream <= 1e-12:
        amplification = 0.0 if fluctuations[-1] <= 1e-12 else None
    else:
        amplification = fluctuations[-1] / downstream - 1.0

    stage_demands: List[np.ndarray] = [customer]
    stage_demands.extend(order[:, i] for i in range(echelons - 1))
    ratios = [
        variance_ratio(order[:, i], stage_demands[i]) for i in range(echelons)
    ]
    defined_ratios = [value for value in ratios if value is not None]

    return {
        "periods": periods,
        "num_echelons": echelons,
        "system_total_cost": system_total,
        "average_total_cost": system_total / periods,
        "average_cost_per_echelon_period": system_total / (periods * echelons),
        "average_holding_cost": total_holding / periods,
        "average_backorder_cost": total_backorder / periods,
        "average_other_cost": total_other / periods,
        "service_level": float(np.mean(backlog <= 1e-12)),
        "average_inventory_level": float(np.mean(inventory)),
        "average_backorder_level": float(np.mean(backlog)),
        "per_echelon_order_fluctuation": fluctuations,
        "bullwhip_effect": float(np.mean(fluctuations)),
        "fluctuation_amplification": amplification,
        "fluctuation_amplification_percent": (
            None if amplification is None else amplification * 100.0
        ),
        "per_echelon_variance_ratio": ratios,
        "bullwhip_variance_ratio_mean": (
            None if not defined_ratios else float(np.mean(defined_ratios))
        ),
        "undefined_variance_ratio_count": ratios.count(None),
    }


def _mean_optional(values: Iterable[Optional[float]]) -> Optional[float]:
    present = [float(value) for value in values if value is not None]
    return None if not present else float(np.mean(present))


def summarize_episode_metrics(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    if not records:
        raise ValueError("at least one episode metric record is required")
    scalar_keys = (
        "average_total_cost",
        "average_cost_per_echelon_period",
        "average_holding_cost",
        "average_backorder_cost",
        "average_other_cost",
        "service_level",
        "average_inventory_level",
        "average_backorder_level",
        "bullwhip_effect",
    )
    summary = {key: float(np.mean([row[key] for row in records])) for key in scalar_keys}
    summary["fluctuation_amplification"] = _mean_optional(
        row["fluctuation_amplification"] for row in records
    )
    summary["fluctuation_amplification_percent"] = (
        None
        if summary["fluctuation_amplification"] is None
        else summary["fluctuation_amplification"] * 100.0
    )
    summary["bullwhip_variance_ratio_mean"] = _mean_optional(
        row["bullwhip_variance_ratio_mean"] for row in records
    )
    summary["trace_count"] = len(records)
    summary["aggregation"] = "unweighted arithmetic mean across independent demand traces"
    return summary
