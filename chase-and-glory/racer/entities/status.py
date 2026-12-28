"""Temporary conditions a car can be in."""
from __future__ import annotations

import math
from abc import ABC
from typing import TYPE_CHECKING, Callable

from pygame import Vector2

if TYPE_CHECKING:
    from .car import Car
    from .condition import CarCondition
    from ..money import RepairBill
    from .controllers import Controller, DashAutopilot, PitAutopilot


class Status(ABC):
    """Lasts a while, then ends by itself. Subclasses override only what they change."""

    label: str
    color: tuple[int, int, int]
    duration: float
    intangible = False    # passes through cars and trees
    frozen = False        # neither moves nor thinks
    blocks_hit = False    # used up to cancel one attack
    driver: "Controller | None" = None    # drives in place of the usual controller
    grip_factor = 1.0     # of the tyres
    power_factor = 1.0    # of the engine
    aura = 0              # opacity of the coloured disc drawn around the car

    def __init__(self) -> None:
        self.remaining = self.duration

    @property
    def opacity(self) -> int:
        """How solid the car looks, up to 255."""
        return 255

    @property
    def fraction_left(self) -> float:
        return max(0.0, self.remaining / self.duration)

    def prolong(self, factor: float) -> None:
        self.duration *= factor
        self.remaining *= factor

    def begin(self, car: "Car") -> None:
        pass

    def step(self, car: "Car", dt: float) -> None:
        pass

    def end(self, car: "Car") -> None:
        pass


class Dashing(Status):
    """A burst of speed with an autopilot at the wheel, so the boost is never wasted in a corner."""

    label, color, duration = "Dash: autopilot", (255, 150, 50), 2.0
    KICK = 170.0
    THRUST = 900.0

    def __init__(self, autopilot: "DashAutopilot") -> None:
        super().__init__()
        self.driver = autopilot

    def begin(self, car: "Car") -> None:
        self._push(car, self.KICK)

    def step(self, car: "Car", dt: float) -> None:
        self._push(car, self.THRUST * dt)

    def _push(self, car: "Car", amount: float) -> None:
        """Speed up, but never beyond what the road ahead allows."""
        room = self.driver.target_speed(car) - car.velocity.dot(car.forward)
        car.velocity += car.forward * max(0.0, min(amount, room))


class Nitro(Status):
    """More thrust and top speed, with the usual driver still at the wheel."""

    label, color, duration = "Nitro", (255, 96, 60), 2.6
    THRUST = 520.0
    TOP_SPEED = 1.32    # relative to the car's own maximum

    def step(self, car: "Car", dt: float) -> None:
        room = car.spec.max_speed * self.TOP_SPEED - car.speed
        car.velocity += car.forward * max(0.0, min(self.THRUST * car.controls.throttle * dt, room))


class Drafting(Status):
    """In the slipstream of another car. It is renewed for as long as the car stays there."""

    label, color, duration = "Slipstream", (120, 214, 255), 0.35
    THRUST = 170.0
    TOP_SPEED = 1.10    # relative to the car's own maximum

    def step(self, car: "Car", dt: float) -> None:
        room = car.spec.max_speed * self.TOP_SPEED - car.speed
        car.velocity += car.forward * max(0.0, min(self.THRUST * car.controls.throttle * dt, room))


class Slipping(Status):
    label, color, duration = "Oil: no grip", (150, 130, 190), 1.2
    grip_factor = 0.16


class Zapped(Status):
    label, color, duration = "Engine out", (255, 226, 90), 1.3
    power_factor = 0.0
    aura = 70


class Shielded(Status):
    label, color, duration = "Shield", (90, 190, 255), 9.0
    blocks_hit = True
    aura = 46


class Ghostly(Status):
    label, color, duration = "Ghost", (206, 196, 255), 5.0
    intangible = True

    @property
    def opacity(self) -> int:
        return 110


class Halted(Status):
    """Standing still, to go on at the old speed afterwards."""

    intangible = True
    frozen = True

    def begin(self, car: "Car") -> None:
        self._momentum = Vector2(car.velocity)
        car.velocity.update(0, 0)

    def end(self, car: "Car") -> None:
        car.velocity.update(self._momentum)


class TimeStopped(Halted):
    label, color, duration = "Time stopped", (150, 226, 240), 1.5
    aura = 120


class Repairing(Halted):
    """In the box at the repair shop, until every part is as good as new or the money is gone."""

    label, color, duration = "Repairs", (84, 196, 110), math.inf
    PER_SECOND = 1.0    # full repairs of one part
    SETUP = 0.6

    def __init__(self, condition: "CarCondition", bill: "RepairBill",
                 on_end: Callable[[], None]) -> None:
        super().__init__()
        self._condition = condition
        self._bill = bill
        self._on_end = on_end
        self._setup = self.SETUP
        self._total = condition.work_left

    def step(self, car: "Car", dt: float) -> None:
        if self._setup > 0:
            self._setup -= dt
        elif (self._condition.work_left <= 0.001
              or not self._bill.charge(self._condition.repair(self.PER_SECOND * dt))):
            self.remaining = 0.0

    def end(self, car: "Car") -> None:
        super().end(car)
        self._on_end()

    @property
    def fraction_left(self) -> float:
        return self._condition.work_left / self._total if self._total else 0.0


class PitStop(Status):
    """An autopilot takes the car through the pit lane and gives it back on the road."""

    label, color, duration = "Pit stop: autopilot", (110, 150, 230), math.inf

    def __init__(self, autopilot: "PitAutopilot") -> None:
        super().__init__()
        self.driver = autopilot
        self._left = 1.0

    def begin(self, car: "Car") -> None:
        car.drop_other_drivers(self)

    def step(self, car: "Car", dt: float) -> None:
        lane = car.track.pit_lane
        k = lane.position_of(car.sample.index)
        on_road = abs(car.sample.lateral) < car.track.half_width - car.spec.width
        was_reset = on_road and not lane.is_past_boxes(car.sample.index)
        if k is None or was_reset:
            self.remaining = 0.0
        else:
            self._left = 1 - k / lane.count

    @property
    def fraction_left(self) -> float:
        return self._left


class Wrecked(Status):
    """Out of action after a heavy crash. The car itself is gone; a new one appears on the road afterwards."""

    label, color, duration = "Wrecked", (255, 92, 72), 3.4
    intangible = True
    frozen = True
    opacity = 0
    SPEED_AFTER = 0.55    # relative to the car's own maximum

    def begin(self, car: "Car") -> None:
        car.velocity.update(0, 0)

    def end(self, car: "Car") -> None:
        car.place_on_track(car.track.pose_at(car.sample.distance))
        car.velocity = car.forward * car.spec.max_speed * self.SPEED_AFTER
        car.add_status(Recovering())


class Recovering(Ghostly):
    label, duration = "Back on track", 2.0


class Cruising(Status):
    """Somebody else drives while the player is watching a replay."""

    label, color, duration = "Autopilot", (110, 150, 230), math.inf

    def __init__(self, autopilot: "Controller") -> None:
        super().__init__()
        self.driver = autopilot

    @property
    def fraction_left(self) -> float:
        return 1.0


class Eliminated(Status):
    """Out of the race for good: the car stops and fades away."""

    label, color, duration = "Eliminated", (255, 92, 72), math.inf
    intangible = True
    frozen = True
    FADE = 1.2

    def __init__(self) -> None:
        super().__init__()
        self._age = 0.0

    def begin(self, car: "Car") -> None:
        car.velocity.update(0, 0)

    def step(self, car: "Car", dt: float) -> None:
        self._age += dt

    @property
    def opacity(self) -> int:
        return max(0, int(255 * (1 - self._age / self.FADE)))

    @property
    def fraction_left(self) -> float:
        return 1.0
