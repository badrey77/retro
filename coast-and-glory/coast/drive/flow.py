"""The reward for driving with style."""
from __future__ import annotations


class FlowMeter:
    """Fills with near misses, drifts and slipstreams. A full meter means a few seconds of extra speed."""

    BOOST = 6.0          # seconds
    LEAKS = 0.012        # per second
    NEAR_MISS, DRIFT, SLIPSTREAM = 0.13, 0.17, 0.10    # the last two per second

    def __init__(self) -> None:
        self.level = 0.0
        self.is_active = False

    def add(self, amount: float) -> bool:
        """Returns whether this has filled the meter."""
        if self.is_active:
            return False
        self.level = min(1.0, self.level + amount)
        self.is_active = self.level >= 1.0
        return self.is_active

    def lose(self, share: float) -> None:
        self.level *= 1 - share
        if share >= 1:
            self.is_active = False

    def step(self, dt: float) -> None:
        self.level = max(0.0, self.level - dt * (1 / self.BOOST if self.is_active else self.LEAKS))
        if self.level == 0:
            self.is_active = False
