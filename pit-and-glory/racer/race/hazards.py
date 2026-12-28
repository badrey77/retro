"""Traps that cars leave on the road."""
from __future__ import annotations

from dataclasses import dataclass

from pygame import Vector2

from ..entities import Car
from ..entities.status import Slipping
from ..events import EventBus, HazardHitEvent
from .road_item import RoadItem


@dataclass
class OilSlick(RoadItem):
    """The first car to touch it loses its grip. Whoever dropped it gets a moment to drive away."""

    position: Vector2
    owner: Car
    age: float = 0.0

    RADIUS = 30.0
    LIFETIME = 25.0
    GRACE = 1.5

    def can_catch(self, car: Car) -> bool:
        if car.is_intangible or (car is self.owner and self.age < self.GRACE):
            return False
        return self.touches(car)


class HazardField:
    def __init__(self, events: EventBus) -> None:
        self._events = events
        self.hazards: list[OilSlick] = []

    def add(self, hazard: OilSlick) -> None:
        self.hazards.append(hazard)

    def step(self, cars: list[Car], dt: float) -> None:
        for hazard in self.hazards[:]:
            hazard.age += dt
            victim = next((car for car in cars if hazard.can_catch(car)), None)
            if victim:
                is_blocked = victim.absorb_hit()
                if not is_blocked:
                    victim.add_status(Slipping())
                self._events.publish(HazardHitEvent(victim, is_blocked))
            if victim or hazard.age > hazard.LIFETIME:
                self.hazards.remove(hazard)
