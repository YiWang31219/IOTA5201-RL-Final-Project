"""Common action/checkpoint interface shared by learned and heuristic methods."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Sequence

import numpy as np


class MultiAgentMethod(ABC):
    name: str
    num_agents: int
    action_dim: int

    @abstractmethod
    def reset_states(self) -> None:
        """Reset recurrent or causal history state before a new episode."""

    @abstractmethod
    def act(self, observations: Sequence[np.ndarray], deterministic: bool = True):
        """Return one valid discrete action per agent."""

    def observe_transition(self, realized_demands: Sequence[float]) -> None:
        """Consume causal post-decision information; learned policies need no hook."""

        del realized_demands

    @abstractmethod
    def update(self) -> Dict[str, Any]:
        """Update trainable state, or return a no-op record for heuristics."""

    @abstractmethod
    def save(self, directory: Path) -> None:
        """Save sufficient state for deterministic restoration."""

    @abstractmethod
    def load(self, directory: Path) -> None:
        """Restore previously saved state."""
