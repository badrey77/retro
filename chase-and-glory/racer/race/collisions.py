from __future__ import annotations

from itertools import combinations

from pygame import Vector2

from ..entities import Car
from ..events import CollisionEvent, EventBus
from ..track import Track


class CollisionSystem:
    """Resolves car-to-car, car-to-tree and world-edge contacts."""

    RESTITUTION = 0.35
    REPORT_ABOVE = 40.0
    TOUGH_MASS = 2.5         # an ordinary car weighs 1
    TOUGH_KEEPS = 0.8        # share of its speed after hitting something solid

    def __init__(self, track: Track, events: EventBus) -> None:
        self._track = track
        self._events = events

    def resolve(self, cars: list[Car]) -> None:
        solid = [car for car in cars if not car.is_intangible]
        for a, b in combinations(solid, 2):
            if a.position.distance_squared_to(b.position) < a.spec.length ** 2 * 1.2:
                self._car_to_car(a, b)
        for car in solid:
            for tree in self._track.tree_grid.near(car.position, 80):
                self._car_to_tree(car, tree.position, tree.trunk_radius)
        for car in cars:
            self._keep_inside(car)

    def _car_to_car(self, a: Car, b: Car) -> None:
        reach = a.body_radius + b.body_radius
        pa, pb = min(((p, q) for p in a.body_circles() for q in b.body_circles()),
                     key=lambda pair: pair[0].distance_squared_to(pair[1]))
        contact = self._contact(pa, pb, reach)
        if contact is None:
            return
        normal, depth = contact
        mass_a, mass_b = (self.TOUGH_MASS if car.is_tough else 1.0 for car in (a, b))
        share_a = mass_b / (mass_a + mass_b)    # the lighter car takes more of it
        a.position -= normal * depth * share_a
        b.position += normal * depth * (1 - share_a)
        closing = (a.velocity - b.velocity).dot(normal)
        if closing > 0:
            striker = a if a.velocity.dot(normal) > -b.velocity.dot(normal) else b
            change = normal * closing * (1 + self.RESTITUTION)
            a.velocity -= change * share_a
            b.velocity += change * (1 - share_a)
            self._report((pa + pb) / 2, closing, a, b, striker=striker)

    def _car_to_tree(self, car: Car, centre: Vector2, radius: float) -> None:
        for circle in car.body_circles():
            contact = self._contact(circle, centre, car.body_radius + radius)
            if contact:
                normal, depth = contact
                car.position -= normal * depth
                self._bounce(car, normal, circle)

    def _keep_inside(self, car: Car) -> None:
        bounds = self._track.bounds
        for normal, depth in ((Vector2(-1, 0), bounds.left - car.position.x),
                              (Vector2(1, 0), car.position.x - bounds.right),
                              (Vector2(0, -1), bounds.top - car.position.y),
                              (Vector2(0, 1), car.position.y - bounds.bottom)):
            if depth > 0:
                car.position -= normal * depth
                self._bounce(car, normal, car.position)

    def _bounce(self, car: Car, normal: Vector2, point: Vector2) -> None:
        closing = car.velocity.dot(normal)
        if closing > 0:
            speed = car.speed
            car.velocity -= normal * closing * (1 + self.RESTITUTION)
            if car.is_tough:
                along = car.velocity - normal * car.velocity.dot(normal)
                if along.length() > 1:     # slide on along the obstacle
                    car.velocity += along.normalize() * max(0.0, speed * self.TOUGH_KEEPS - car.speed)
            self._report(point, closing, car)

    @staticmethod
    def _contact(a: Vector2, b: Vector2, reach: float) -> tuple[Vector2, float] | None:
        delta = b - a
        distance = delta.length()
        if distance >= reach:
            return None
        return (delta / distance if distance else Vector2(1, 0)), reach - distance

    def _report(self, point: Vector2, impact: float, *cars: Car, striker: Car | None = None) -> None:
        if impact > self.REPORT_ABOVE:
            self._events.publish(CollisionEvent(Vector2(point), impact, cars, striker))
