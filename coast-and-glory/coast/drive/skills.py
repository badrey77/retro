"""What some cars can do at the press of a button. Afterwards it has to charge again."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from ..events import SkillEvent

if TYPE_CHECKING:
    from .run import Run


class Skill(ABC):
    name = ""
    LASTS, RECHARGE = 1.0, 8.0       # seconds
    pace = 1.0                       # of time itself while it works

    def __init__(self) -> None:
        self.left = self.wait = 0.0

    @property
    def is_active(self) -> bool:
        return self.left > 0

    @property
    def level(self) -> float:
        """How much is left of it, or how far it is charged."""
        return self.left / self.LASTS if self.is_active else 1 - max(0.0, self.wait) / self.RECHARGE

    def stop(self) -> None:
        if self.is_active:
            self.left, self.wait = 0.0, self.RECHARGE

    def step(self, run: "Run", is_wanted: bool, dt: float) -> None:
        if self.is_active:
            self.left -= dt
            if self.left <= 0:
                self.left, self.wait = 0.0, self.RECHARGE
        elif self.wait > 0:
            self.wait -= dt
        elif is_wanted and not run.car.is_flying:
            self.left = self.LASTS
            self.start(run)
            run.events.publish(SkillEvent(self.name))

    def start(self, run: "Run") -> None: ...

    @abstractmethod
    def is_useful(self, run: "Run") -> bool:
        """For drivers who are no people."""


def _is_blocked(run: "Run", near: float, far: float) -> bool:
    return any((gap := run.car.spot.to(car.spot)) and near < gap[0] < far and abs(gap[1]) < 30 for car in run.traffic.cars)


class Leap(Skill):
    """High enough for everything on the road."""

    name = "Leap"
    LASTS, RECHARGE = 1.3, 5.0
    LIFT = 172.0

    def start(self, run: "Run") -> None:
        car = run.car
        car.drift = None
        car.climb = car.spot.road.slope_at(car.spot.distance) * car.speed + self.LIFT
        car.jump = 0.01

    def is_useful(self, run: "Run") -> bool:
        return run.car.speed > 450 and _is_blocked(run, 120, 260)


class Dash(Skill):
    name = "Dash"
    LASTS, RECHARGE = 1.6, 8.0

    def is_useful(self, run: "Run") -> bool:
        spot = run.car.spot
        return not _is_blocked(run, 0, 1100) and max(abs(spot.road.curvature_at(spot.distance + d)) for d in range(0, 1300, 100)) < 1 / 3000


class SlowMotion(Skill):
    """Everything takes longer, except to think."""

    name = "Slow motion"
    LASTS, RECHARGE = 1.4, 7.0
    pace = 0.42

    def is_useful(self, run: "Run") -> bool:
        return _is_blocked(run, 100, 500)
