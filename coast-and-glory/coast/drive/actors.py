"""Everything out of the ordinary that stands, walks, rolls or flies near the road."""
from __future__ import annotations

import math
from dataclasses import dataclass

from ..road import Spot
from .vehicles import Vehicle
from .traffic import LANE, TrafficCar


@dataclass(eq=False)
class Actor:
    """What it looks like is decided by the view, from its kind and motion."""

    kind: str
    spot: Spot
    turned: float = 0.0              # against the road
    speed: float = 0.0               # along the road
    aside: float = 0.0               # and across it
    above: float = 0.0
    size: float = 1.0
    motion: str = ""
    phase: float = 0.0
    color: tuple[int, int, int] = (255, 255, 255)
    text: str = ""
    effect: str = ""                 # on a car that touches it: bump, slick or crash
    half: tuple[float, float] = (0.0, 0.0)    # length and width
    tall: float = 20.0
    friction: float = 0.0
    is_light: bool = False           # flies away when it is hit
    life: float = math.inf
    age: float = 0.0
    knocked: float | None = None     # seconds since it was hit
    rolled: float = 0.0

    GRAVITY = 420.0

    @property
    def is_dangerous(self) -> bool:
        return bool(self.effect) and self.knocked is None and self.above < 12

    def knock(self, speed: float, aside: float) -> None:
        self.knocked, self.speed, self.aside, self.friction = 0.0, speed, aside, 0.6
        self.life = min(self.life, self.age + 4)

    def step(self, dt: float) -> None:
        self.age += dt
        self.speed *= math.exp(-self.friction * dt)
        if self.knocked is not None:
            self.knocked += dt
            self.above = max(0.0, 170 * self.knocked - self.GRAVITY / 2 * self.knocked ** 2)
        if self.speed or self.aside:
            self.spot = self.spot.moved(self.speed * dt, self.aside * dt)
            self.rolled += math.hypot(self.speed, self.aside) * dt


class Weaver(TrafficCar):
    """Changes lanes with purpose."""

    SIDEWAYS, RESPONSE = 230.0, 4.0
    wanders = False
    SEES = 1000.0
    is_led = False           # somebody else tells it where to go

    def __init__(self, vehicle: Vehicle, color, spot: Spot, lane: int, side: int, speed: float) -> None:
        super().__init__(vehicle, color, spot, lane, side, speed)
        self._thinks_in = 0.0

    def weave(self, player: Spot, others: list, dt: float) -> None:
        self._thinks_in -= dt
        if self._thinks_in <= 0:
            self._thinks_in = 0.15
            self.lane = min((-1, 0, 1), key=lambda lane: self._cost(lane, player, others))

    def change_to(self, lane: int, player: Spot, others: list) -> None:
        """If nobody is in the way."""
        if self._cost(lane, player, others) < 40:
            self.lane = lane

    def _cost(self, lane: int, player: Spot, cars: list) -> float:
        middle = self.wanted_lateral - self.lane * LANE
        target, here = middle + lane * LANE, self.spot.lateral
        cost = abs(target - here) / LANE * 0.6
        others = [(gap, 0.0) for car in cars if car is not self and (gap := self.spot.to(car.spot))]
        if gap := self.spot.to(player):
            others.append((gap, 1.0))
        for (ahead, aside), is_player in others:
            there = here + aside
            if abs(ahead) < 85 and min(here, target) - 26 < there < max(here, target) + 26 and abs(aside) > 14:
                cost += 60    # somebody is in the way
            elif 0 < ahead < (300 if is_player else self.SEES) and abs(there - target) < 40:
                cost += 4 + 10 * (1 - ahead / self.SEES)
        return cost


class Saucer(Weaver):
    """Flies over whoever is in the way."""

    HIGH = 52.0

    def rise(self, others: list, dt: float) -> None:
        is_blocked = any(car is not self and car.above < 14 and (gap := self.spot.to(car.spot)) and -110 < gap[0] < 190 and abs(gap[1]) < 38 for car in others)
        self.above += ((self.HIGH if is_blocked else 0.0) - self.above) * min(1.0, 6 * dt)

    def step(self, dt: float, room: float) -> None:
        super().step(dt, self.cruising)
