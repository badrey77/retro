"""The friend on the right seat, who knows what there is to see and do on the way."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from random import Random
from typing import TYPE_CHECKING

from ..events import PassengerEvent, PhotoEvent
from ..road import Road
from ..road.stages import Stage

if TYPE_CHECKING:
    from .run import Run


class Request(ABC):
    """A dare on the way to an outing. It ends as granted or not."""

    def __init__(self, text: str, seconds: float) -> None:
        self.text, self.seconds = text, seconds
        self.reason = ""
        self.time_left = seconds
        self.granted: bool | None = None    # still open

    @property
    @abstractmethod
    def progress(self) -> float:
        """From 0 to 1."""

    @property
    def note(self) -> str:
        """How far it is, in words."""
        return ""

    def step(self, run: "Run", dt: float) -> None:
        self.time_left -= dt
        self._check(run)

    @abstractmethod
    def _check(self, run: "Run") -> None: ...


class Collect(Request):
    """So much of something that the run counts anyway, before the time is up."""

    def __init__(self, text: str, seconds: float, run: "Run", count: str, amount: float, unit: str = "") -> None:
        super().__init__(text, seconds)
        self._count, self._amount, self._unit = count, amount, unit
        self._start = getattr(run, count)
        self._done = 0.0

    @property
    def progress(self) -> float:
        return min(1.0, self._done / self._amount)

    @property
    def note(self) -> str:
        done = min(self._done, self._amount)
        return f"{done:.1f} / {self._amount:.1f} {self._unit}" if self._unit else f"{done:.0f} / {self._amount:.0f}"

    def _check(self, run: "Run") -> None:
        self._done = getattr(run, self._count) - self._start
        if self._done >= self._amount:
            self.granted = True
        elif self.time_left <= 0:
            self.granted = False


class Avoid(Request):
    """Nothing of the kind must happen until the time is up."""

    def __init__(self, text: str, seconds: float, run: "Run", counts: tuple[str, ...]) -> None:
        super().__init__(text, seconds)
        self._counts = counts
        self._start = self._sum(run)

    def _sum(self, run: "Run") -> float:
        return sum(getattr(run, count) for count in self._counts)

    @property
    def progress(self) -> float:
        return 1 - max(0.0, self.time_left) / self.seconds

    @property
    def note(self) -> str:
        return f"{max(0.0, self.time_left):.0f} s to go"

    def _check(self, run: "Run") -> None:
        if self._sum(run) > self._start:
            self.granted = False
        elif self.time_left <= 0:
            self.granted = True


@dataclass(frozen=True)
class Wish:
    """An outing the passenger longs for. Before a fork it shows which way to go, afterwards how far it still is."""
    stage: Stage
    road: Road
    side: int                    # -1 left, 1 right, 0 straight on


@dataclass(frozen=True)
class Photo:
    stage: Stage
    is_golden: bool              # they had plenty of time there

    @property
    def is_grand(self) -> bool:
        """Taken at an ending."""
        return self.stage.ending is not None


class Passenger:
    POINTS, GRAND, GOLD, FLOW = 4000, 12000, 4000, 0.25    # for a photo, one at an ending, and the golden frame
    FIRST_WISH = 2000.0             # distance in the first stage
    DARES_BETWEEN = 0.05, 0.11      # shares of a stage; rivals come later
    WISH_AT = 7000.0                # before a fork
    HAPPY = ("Yes! This way!", "You remembered!", "I love this car!", "Best day of the year!")
    PRAISE = ("That was perfect.", "You are good at this!", "Yes! Again!", "We'll have plenty of time now!")
    SAD = ("Oh. The other way, then.", "Well. Maybe next year.", "But I wanted to ...")
    MISSED = ("Never mind.", "Next time, then.", "Oh well. Nice view, though.")
    CHEESE = ("Cheese!", "Smile!", "One for the album!", "This is wonderful!")
    HURT = ("My hat!", "Is the car all right?", "I'm fine. I'm fine!", "Whose idea was this?")
    PEACE = "Make it up to me, and we'll stop here too!"
    DARES = {                       # the reason, and what to do
        "overtake": ("They close soon!", "Overtake eight cars"),
        "close": ("I'm falling asleep on the way.", "Two near misses"),
        "fast": ("I can't wait any longer!", "Go over 270 km/h"),
        "wake": ("Save some petrol, and I'll pay.", "Ride in a slipstream"),
        "smooth": ("I'm doing my hair for the photo.", "No bumps, stay on the road"),
        "drift": ("Let's arrive in style!", "Drift through a bend"),
    }

    def __init__(self, rng: Random) -> None:
        self._rng = rng
        self.wish: Wish | None = None
        self.request: Request | None = None
        self.photos: list[Photo] = []
        self.wishes = 0
        self._road: Road | None = None
        self._dares_at = 0.0
        self._is_golden = self._was_there = self._has_wished = False
        self._last = ""
        self._crashes = 0

    def step(self, run: "Run", dt: float) -> None:
        road, distance = run.car.spot.road, run.car.spot.distance
        if road is not self._road:
            self._arrive(run, road)
        if self.request:
            self.request.step(run, dt)
            if self.request.granted is not None:
                self._judge(run, self.request)
        elif run.crashes > self._crashes:
            self._say(run, self._rng.choice(self.HURT))
        self._crashes = run.crashes
        if run.is_wrecked:
            return
        if road.parent is None and not self.wishes and distance > self.FIRST_WISH:
            self._long_for(run, Wish(road.stage, road, 0))
        if self._dares_at and distance > self._dares_at:
            self._dares_at = 0.0
            self._dare(run)
        if not self._was_there and distance >= road.stop:
            self._was_there = True
            self._visit(run)
        if road.forks and not self._has_wished and distance > road.length - self.WISH_AT:
            self._has_wished = True
            side = self._rng.choice((-1, 1))
            wanted = road.branches[side > 0]
            self._long_for(run, Wish(wanted.stage, wanted, side))

    def _say(self, run: "Run", text: str, is_happy: bool | None = None, points: int = 0) -> None:
        run.events.publish(PassengerEvent(text, is_happy, points))

    def _long_for(self, run: "Run", wish: Wish) -> None:
        self.wish = wish
        self.wishes += 1
        self._say(run, f"I want to {wish.stage.outing.wish}!")

    def _arrive(self, run: "Run", road: Road) -> None:
        """In a new stage: was it the one from the wish?"""
        if self.wish and self.wish.side or road.goal:
            is_other = not self.wish or self.wish.road is not road
            if road.goal or not is_other:    # every ending is worth it
                self.wish = Wish(road.stage, road, 0)
                self._say(run, f"Even better! Let's {road.stage.outing.wish}!" if is_other else self._rng.choice(self.HAPPY), True)
            else:
                self.wish = None
                self._say(run, self._rng.choice(self.SAD), False)
        self._road, self.request = road, None
        self._is_golden = self._was_there = self._has_wished = False
        self._dares_at = road.length * self._rng.uniform(*self.DARES_BETWEEN) + (2200 if road.parent is None else 0)

    def _dare(self, run: "Run") -> None:
        self.request = self._think_of_something(run)
        if not self.wish:
            self.request.reason = self.PEACE
        self._say(run, self.request.reason)

    def _judge(self, run: "Run", request: Request) -> None:
        self.request = None
        if not request.granted:
            self._say(run, self._rng.choice(self.MISSED), False)
            return
        run.reward(0, self.FLOW)
        if self.wish:
            self._is_golden = True
        else:
            self.wish = Wish(self._road.stage, self._road, 0)
        self._say(run, self._rng.choice(self.PRAISE), True)

    @classmethod
    def worth(cls, stage: Stage, is_golden: bool) -> int:
        return (cls.GRAND if stage.ending else cls.POINTS) + cls.GOLD * is_golden

    def _visit(self, run: "Run") -> None:
        """At the place of the outing."""
        self.request = None
        if self.wish:
            photo = Photo(self.wish.stage, self._is_golden)
            self.wish = None
            self.photos.append(photo)
            run.reward(self.worth(photo.stage, photo.is_golden), 0.0)
            run.mode.photo(run, photo.is_golden)
            self._say(run, self._rng.choice(self.CHEESE), True)
            run.events.publish(PhotoEvent(photo.stage.name, photo.is_golden))

    def _think_of_something(self, run: "Run") -> Request:
        """Never the same twice in a row, and drifts only where there are bends."""
        makers = {
            "overtake": lambda text: Collect(text, 22, run, "overtaken", 8),
            "close": lambda text: Collect(text, 24, run, "near_misses", 2),
            "fast": lambda text: Collect(text, 24, run, "fast_time", 8, "s"),
            "wake": lambda text: Collect(text, 24, run, "wake_time", 2, "s"),
            "smooth": lambda text: Avoid(text, 16, run, ("bumps", "crashes", "off_road_time")),
            "drift": lambda text: Collect(text, 24, run, "drift_time", 1.5, "s"),
        }
        road, distance = run.car.spot.road, run.car.spot.distance
        if sum(abs(road.curvature_at(distance + d)) > 1 / 1500 for d in range(1500, 12000, 100)) <= 16:
            del makers["drift"]
        makers.pop(self._last, None)
        self._last = self._rng.choice(list(makers))
        reason, text = self.DARES[self._last]
        request = makers[self._last](text)
        request.reason = reason
        return request
