"""Seeded demand generation and deterministic test-trace loading."""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence

import numpy as np

from .config import DemandConfig


@dataclass(frozen=True)
class DemandTrace:
    name: str
    values: tuple
    sha256: str


class SeededDemandGenerator:
    """Local legacy-RandomState generator matching the official NumPy calls."""

    def __init__(self, seed: int, config: DemandConfig):
        self.seed = int(seed)
        self.config = config
        self.rng = np.random.RandomState(self.seed)

    def generate(self, periods: int) -> List[int]:
        if periods <= 0:
            raise ValueError("periods must be positive")
        if self.config.process == "merton":
            return self._merton(periods)
        if self.config.process == "poisson":
            return [int(x) for x in self.rng.poisson(self.config.poisson_mean, periods)]
        raise ValueError(f"Unsupported demand process: {self.config.process}")

    def _merton(self, periods: int) -> List[int]:
        cfg = self.config
        # The official generator calls its loop `length` times after inserting
        # the initial latent state, yielding length+1 values. The environment
        # consumes only the first `length`; preserve that exact behavior.
        for _attempt in range(10000):
            latent = [0.0]
            for _ in range(periods):
                z = self.rng.normal(0, 1)
                jumps = self.rng.poisson(cfg.merton_lambda)
                z_jump = self.rng.normal(0, cfg.merton_jump_normal_std)
                jump_term = (
                    cfg.merton_ell2 * jumps
                    + cfg.merton_ell3 * (jumps ** 0.5) * z_jump
                )
                next_value = (
                    latent[-1]
                    + cfg.merton_mu
                    - 0.5 * cfg.merton_sigma**2
                    + (cfg.merton_lambda**0.5) * cfg.merton_sigma * z
                    + jump_term
                )
                latent.append(next_value)

            demand = [int(math.exp(value) * cfg.merton_ell1) for value in latent]
            if 0 < float(np.mean(demand)) < cfg.max_demand:
                clipped = [min(cfg.max_demand, value) for value in demand]
                return clipped[:periods]
        raise RuntimeError("Merton rejection sampler did not accept within 10,000 attempts")


def load_demand_traces(directory: Path, horizon: int) -> List[DemandTrace]:
    """Load integer traces in deterministic filename order and hash raw files."""

    directory = Path(directory)
    if not directory.is_dir():
        raise FileNotFoundError(f"Demand directory not found: {directory}")
    records: List[DemandTrace] = []
    for path in sorted((p for p in directory.iterdir() if p.is_file()), key=lambda p: p.name):
        raw = path.read_bytes()
        values = tuple(int(line.strip()) for line in raw.splitlines() if line.strip())
        if len(values) < horizon:
            raise ValueError(
                f"Trace {path.name} has {len(values)} values; {horizon} required"
            )
        records.append(
            DemandTrace(
                name=path.name,
                values=values[:horizon],
                sha256=hashlib.sha256(raw).hexdigest(),
            )
        )
    if not records:
        raise ValueError(f"No demand traces found in {directory}")
    return records


def validate_trace(values: Sequence[int], horizon: int) -> List[int]:
    trace = [int(value) for value in values]
    if len(trace) < horizon:
        raise ValueError(f"Demand trace has {len(trace)} values; {horizon} required")
    trace = trace[:horizon]
    # Poisson demand is not clipped by the official generator, and packaged
    # stationary traces contain values above the action/Merton cap of 20.
    if any(value < 0 for value in trace):
        raise ValueError("Demand values must be non-negative")
    return trace
