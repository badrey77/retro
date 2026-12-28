"""The ways to play: what a journey is measured by, and what ends it."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from ..events import LowTimeEvent

if TYPE_CHECKING:
    from .run import Run


def clock_text(seconds: float) -> str:
    minutes, rest = divmod(max(0.0, seconds), 60)
    return f"{minutes:.0f}:{int(rest * 100) / 100:05.2f}"


class Mode(ABC):
    """Each run has its own, as some of them keep count of something."""

    name = line = ""
    traffic = 1.0                # room between other cars
    has_points = True            # otherwise the time counts, and less is better

    @abstractmethod
    def enter(self, run: "Run", seconds: float) -> tuple[float, str]:
        """In a new stage. Returns the seconds won, and a line to show."""

    def pass_time(self, run: "Run", dt: float) -> None: ...

    def factor(self, run: "Run", length: float) -> float:
        """How much the last bit of road is worth."""
        return 1.0

    def beat(self, run: "Run", seconds: float) -> float:
        """A rival was slower. Returns the change of the clock."""
        return 0.0

    def photo(self, run: "Run", is_golden: bool) -> None: ...

    def bump(self, run: "Run") -> None: ...

    def crash(self, run: "Run") -> bool:
        """Returns whether that was the last one."""
        return False

    def finish(self, run: "Run") -> None: ...

    def result(self, run: "Run") -> int:
        """What goes into the table."""
        return int(run.score)

    @staticmethod
    def text(result: int) -> str:
        return f"{result:,}".replace(",", " ")


class Arcade(Mode):
    name, line = "Arcade", "Beat the clock from fork to fork"
    POINTS_PER_SECOND = 1000     # left on the clock at the finish

    def pass_time(self, run: "Run", dt: float) -> None:
        before = math.ceil(run.time_left)
        run.time_left = max(0.0, run.time_left - dt)
        if run.time_left <= 0:
            run.give_up()
        elif math.ceil(run.time_left) != before and run.time_left < 10:
            run.events.publish(LowTimeEvent(math.ceil(run.time_left)))

    def enter(self, run: "Run", seconds: float) -> tuple[float, str]:
        run.time_left += seconds
        return seconds, f"+{seconds:.0f} seconds"

    def beat(self, run: "Run", seconds: float) -> float:
        run.time_left += seconds
        return seconds

    def finish(self, run: "Run") -> None:
        run.score += run.time_left * self.POINTS_PER_SECOND


class TimeAttack(Mode):
    """The clock only measures. Rivals and photos take seconds off."""

    name, line = "Time Attack", "Reach an ending as fast as you can"
    has_points = False
    PHOTO, GOLDEN = 2.0, 4.0

    def __init__(self) -> None:
        self.saved = 0.0

    def time(self, run: "Run") -> float:
        return max(0.0, run.time_driven - self.saved)

    def enter(self, run: "Run", seconds: float) -> tuple[float, str]:
        return 0.0, clock_text(self.time(run))

    def beat(self, run: "Run", seconds: float) -> float:
        self.saved += seconds
        return -seconds

    def photo(self, run: "Run", is_golden: bool) -> None:
        self.saved += self.GOLDEN if is_golden else self.PHOTO

    def result(self, run: "Run") -> int:
        """In hundredths of a second."""
        return round(self.time(run) * 100)

    @staticmethod
    def text(result: int) -> str:
        return clock_text(result / 100)


class Survival(Mode):
    """No clock, more traffic, three lives. Who drives fast without a scratch gets up to five times the points."""

    name, line = "Survival", "Three crashes and it is over"
    traffic = 0.80
    LIVES, LIFE_POINTS = 3, 20000
    CLEAN, MOST = 10000.0, 5     # distance for one step of the multiplier
    SLOWEST = 357.0              # 150 km/h; nothing to win below

    def __init__(self) -> None:
        self.lives = self.LIVES
        self._clean = 0.0
        self._crashes_before = 0

    @property
    def multiplier(self) -> int:
        return 1 + min(self.MOST - 1, int(self._clean / self.CLEAN))

    def enter(self, run: "Run", seconds: float) -> tuple[float, str]:
        is_clean, self._crashes_before = run.crashes == self._crashes_before, run.crashes
        if is_clean and self.lives < self.LIVES:
            self.lives += 1
            return 0.0, "No crash: one life back!"
        return 0.0, "No crash. Well done!" if is_clean else f"{self.lives} {'life' if self.lives == 1 else 'lives'} left"

    def factor(self, run: "Run", length: float) -> float:
        if run.car.speed < self.SLOWEST:
            return 0.0
        self._clean += length
        return self.multiplier

    def bump(self, run: "Run") -> None:
        self._clean = 0.0

    def crash(self, run: "Run") -> bool:
        self._clean = 0.0
        self.lives -= 1
        return self.lives <= 0

    def finish(self, run: "Run") -> None:
        run.score += self.lives * self.LIFE_POINTS


MODES: tuple[type[Mode], ...] = (Arcade, TimeAttack, Survival)
