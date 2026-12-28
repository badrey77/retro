from __future__ import annotations

from pygame import Vector2

from ..entities import Car


class RoadItem:
    """Something on the road that a car takes by touching it."""

    position: Vector2
    RADIUS: float

    def touches(self, car: Car) -> bool:
        reach = self.RADIUS + car.body_radius
        return any(self.position.distance_squared_to(circle) < reach ** 2 for circle in car.body_circles())
