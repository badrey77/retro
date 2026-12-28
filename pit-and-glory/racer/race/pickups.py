from __future__ import annotations

from dataclasses import dataclass
from random import Random

from pygame import Vector2

from ..entities import Car
from ..events import EventBus, PowerUpUsedEvent
from ..track import Track
from .instant import InstantPowerUp, Outcome
from .road_item import RoadItem


@dataclass
class Pickup(RoadItem):
    """An instant power-up lying on the road."""

    power_up: InstantPowerUp
    position: Vector2
    lateral: float    # sideways offset from the centreline
    lifetime: float
    age: float = 0.0

    RADIUS = 27.0

    @property
    def remaining(self) -> float:
        return self.lifetime - self.age


class PickupField:
    """Makes instant power-ups appear at random on the road and vanish if nobody takes them.

    Left to pure chance, the leader would sweep up nearly all of them. So most appear some way ahead
    of a randomly chosen car, and cars further back are chosen more often.
    """

    ROAD_PER_PICKUP = 1000.0    # one for roughly this much track
    LIFETIME = (7.0, 13.0)
    CAR_CLEARANCE = 260.0       # never pop up right in front of somebody
    SPACING = 320.0
    TARGETED = 0.9              # share that appears ahead of a car, the rest is anywhere
    AHEAD = (320.0, 750.0)

    def __init__(self, track: Track, events: EventBus, rng: Random,
                 kinds: tuple[InstantPowerUp, ...], delay: tuple[float, float]) -> None:
        self._track = track
        self._events = events
        self._rng = rng
        self._kinds = kinds
        self._delay = delay    # shortest and longest wait between two pickups
        self._limit = max(3, round(track.length / self.ROAD_PER_PICKUP))
        self._next_spawn = rng.uniform(*delay)
        self.pickups: list[Pickup] = []

    def step(self, cars: list[Car], dt: float) -> list[tuple[Car, Outcome]]:
        """Advance the field; cars are given in race order, leader first. Returns who used what."""
        for pickup in self.pickups:
            pickup.age += dt
        self.pickups = [p for p in self.pickups if p.remaining > 0]
        self._next_spawn -= dt
        if self._next_spawn <= 0 and len(self.pickups) < self._limit:
            self._next_spawn = self._rng.uniform(*self._delay)
            self._try_spawn(cars)
        return self._collect(cars)

    def _try_spawn(self, cars: list[Car]) -> None:
        lateral = self._rng.uniform(-0.65, 0.65) * self._track.half_width
        position = self._track.pose_at(self._random_distance(cars), lateral).position
        if (any(position.distance_to(car.position) < self.CAR_CLEARANCE for car in cars)
                or any(position.distance_to(p.position) < self.SPACING for p in self.pickups)):
            return
        power_up = self._rng.choices(self._kinds, [kind.weight for kind in self._kinds])[0]
        self.pickups.append(Pickup(power_up, position, lateral, self._rng.uniform(*self.LIFETIME)))

    def _random_distance(self, cars: list[Car]) -> float:
        if self._rng.random() > self.TARGETED:
            return self._rng.uniform(0, self._track.length)
        car = self._rng.choices(cars, [place ** 2 for place in range(1, len(cars) + 1)])[0]
        return car.sample.distance + self._rng.uniform(*self.AHEAD)

    def _collect(self, cars: list[Car]) -> list[tuple[Car, Outcome]]:
        used = []
        for pickup in self.pickups[:]:
            taker = next((car for car in cars if not car.is_frozen and pickup.touches(car)), None)
            if taker:
                self.pickups.remove(pickup)
                outcome = pickup.power_up.use(taker, cars)
                self._events.publish(PowerUpUsedEvent(taker, pickup.power_up, outcome.hit, outcome.blocked))
                used.append((taker, outcome))
        return used
