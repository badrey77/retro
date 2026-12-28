from __future__ import annotations

from ..entities import Car
from ..entities.status import Drafting


class Slipstream:
    """Whoever drives close behind another car is pulled along by it."""

    FROM, TO = 42.0, 240.0      # distance between the middles of the cars
    WIDTH = 17.0
    MIN_SPEED = 300.0
    SAME_WAY = 0.93             # cosine of the angle between the two

    def step(self, cars: list[Car]) -> None:
        for car in cars:
            if car.speed > self.MIN_SPEED and not car.is_frozen and any(self._shelters(other, car) for other in cars):
                car.add_status(Drafting())

    def _shelters(self, leader: Car, car: Car) -> bool:
        if leader is car or leader.is_intangible or leader.speed < self.MIN_SPEED:
            return False
        gap = leader.position - car.position
        return (self.FROM < gap.dot(car.forward) < self.TO and abs(gap.dot(car.right)) < self.WIDTH
                and leader.forward.dot(car.forward) > self.SAME_WAY)
