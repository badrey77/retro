"""Money lying on the road, for the player only."""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

from pygame import Vector2

from ..entities import Car
from ..events import CoinCollectedEvent, EventBus
from ..garage import PermanentPowerUp
from ..money import Money
from ..track import Track
from .road_item import RoadItem


@dataclass
class Coin(RoadItem):
    value: Money
    position: Vector2
    returns_after: float
    hidden_for: float = 0.0

    RADIUS = 15.0

    @property
    def is_gold(self) -> bool:
        return self.value.gold > 0


class CoinField:
    """Short rows of silver, and a single gold coin. Each comes back some time after it was taken."""

    ROAD_PER_ROW = 1900.0
    ROW = 3
    GAP = 70.0
    SILVER_RETURNS, GOLD_RETURNS = 25.0, 45.0
    CAR_CLEARANCE = 300.0
    MAGNET_REACH = 120.0

    def __init__(self, track: Track, events: EventBus, rng: Random) -> None:
        self._events = events
        self._coins: list[Coin] = []
        rows = max(3, round(track.length / self.ROAD_PER_ROW))
        for row in range(rows):
            start = (row + rng.uniform(0.25, 0.75)) * track.length / rows
            lateral = rng.uniform(-0.7, 0.7) * track.half_width
            for i in range(self.ROW):
                self._add(track, Money(1), start + i * self.GAP, lateral, self.SILVER_RETURNS)
        self._add(track, Money.of(gold=1), rng.uniform(0.2, 0.9) * track.length,
                  rng.choice((-0.8, 0.8)) * track.half_width, self.GOLD_RETURNS)

    def _add(self, track: Track, value: Money, distance: float, lateral: float, returns_after: float) -> None:
        self._coins.append(Coin(value, track.pose_at(distance, lateral).position, returns_after))

    @property
    def visible(self) -> list[Coin]:
        return [coin for coin in self._coins if coin.hidden_for <= 0]

    def step(self, car: Car, dt: float) -> Money:
        """Returns what the car has just picked up."""
        found = Money()
        reach = self.MAGNET_REACH if PermanentPowerUp.MAGNET in car.setup.loadout else 0.0
        for coin in self._coins:
            if coin.hidden_for > 0:
                near = coin.position.distance_to(car.position) < self.CAR_CLEARANCE
                coin.hidden_for = max(dt if near else 0.0, coin.hidden_for - dt)
            elif not car.is_frozen and (coin.touches(car) or coin.position.distance_to(car.position) < reach):
                coin.hidden_for = coin.returns_after
                found += coin.value
                self._events.publish(CoinCollectedEvent(car, coin.value))
        return found
