#!/usr/bin/env python
"""Freeze official ID/OOD trace identities and demand diagnostics."""

import json
import sys
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.environments import SerialInventoryEnv, load_serial_config
from src.pipeline.records import atomic_json, provenance, utc_now


def diagnostics(records):
    values = np.asarray([record.values for record in records], dtype=float)
    flattened = values.reshape(-1)
    lag_pairs = [(row[:-1], row[1:]) for row in values]
    left = np.concatenate([pair[0] for pair in lag_pairs])
    right = np.concatenate([pair[1] for pair in lag_pairs])
    return {
        "trace_count": int(values.shape[0]), "periods_per_trace": int(values.shape[1]),
        "mean": float(np.mean(flattened)), "variance": float(np.var(flattened, ddof=0)),
        "coefficient_of_variation": float(np.std(flattened, ddof=0) / np.mean(flattened)),
        "lag1_autocorrelation": float(np.corrcoef(left, right)[0, 1]),
        "zero_frequency": float(np.mean(flattened == 0)), "maximum": int(np.max(flattened)),
        "hashes": [{"name": row.name, "sha256": row.sha256} for row in records],
    }


def main():
    merton = SerialInventoryEnv(
        load_serial_config(PROJECT_ROOT / "configs/reproduction/serial_merton.json"), seed=90000
    ).eval_trace_records
    poisson = SerialInventoryEnv(
        load_serial_config(PROJECT_ROOT / "configs/extension/serial_poisson.json"), seed=90000
    ).eval_trace_records
    payload = {
        "frozen_at_utc": utc_now(),
        "extension": "zero-shot Merton-to-stationary-Poisson demand shift",
        "training": "reuse frozen Merton checkpoints; no Poisson retraining",
        "methods": ["happo", "paper_ppo", "base_stock_z4"],
        "partial_checkpoint_source": "results/reproduction/partial_10k/checkpoints",
        "formal_checkpoint_source": "pending results/reproduction/full validation selection",
        "id_merton": diagnostics(merton),
        "ood_poisson": diagnostics(poisson),
        "provenance": provenance(PROJECT_ROOT, "cpu"),
    }
    target = PROJECT_ROOT / "results/extension/frozen_protocol.json"
    if target.exists():
        raise FileExistsError("Extension protocol already frozen; refusing overwrite")
    atomic_json(target, payload)
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
