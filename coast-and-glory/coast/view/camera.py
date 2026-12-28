from __future__ import annotations

import math
from random import Random

from pygame import Vector3

from ..drive.car import Car, approach
from ..road import Spot
from .stage import Eye


class ChaseCamera:
    """Low behind the car. It swings wide in drifts, drops back with speed and rises over crests."""

    BEHIND, ABOVE, AHEAD = 82.0, 28.0, 130.0
    FOV, FOV_AT_SPEED = 58.0, 74.0

    def __init__(self) -> None:
        self._rng = Random()
        self._turn = self._pull = self._shake = self._lift = 0.0
        self._fov = self.FOV

    def shake(self, strength: float) -> None:
        self._shake = min(6.0, max(self._shake, strength))

    def update(self, car: Car, dt: float) -> None:
        share = car.speed / car.TOP_SPEED
        sliding = math.atan2(car.sideways, max(200.0, car.speed))
        self._turn = approach(self._turn, sliding * 0.6 + car.turned * 0.22, 5, dt)
        self._pull = approach(self._pull, share * 22, 2.2, dt)
        self._fov = approach(self._fov, self.FOV + (self.FOV_AT_SPEED - self.FOV) * share ** 1.6, 3, dt)
        self._lift = approach(self._lift, car.jump, 7, dt)
        self._shake = approach(self._shake, 1.2 if car.is_off_road and car.speed > 120 else 0, 7, dt)

    def eye(self, car: Car, looks_back: bool = False) -> Eye:
        spot, back = car.spot, -1 if looks_back else 1
        behind = self.BEHIND + self._pull
        here = spot.place
        heading = spot.road.heading_at(spot.distance) + self._turn
        away = Vector3(math.cos(heading), 0, math.sin(heading)) * back
        place = here - away * behind
        ground = spot.moved(-behind * back).place.y
        place.y = max(ground, here.y * 0.6 + ground * 0.4) + self.ABOVE + self._lift * 0.75
        ahead = spot.moved(self.AHEAD * back).place
        look = Vector3(here.x, 0, here.z) + away * self.AHEAD
        look.y = here.y * 0.45 + ahead.y * 0.55 + 9 + self._lift * 0.6
        if self._shake > 0.05:
            place += Vector3(*(self._rng.uniform(-1, 1) for _ in range(3))) * self._shake
        return Eye(place, (look - place).normalize(), self._fov)

    @staticmethod
    def at(spot: Spot, target: Vector3, along: float, aside: float, above: float, fov: float = 50.0) -> Eye:
        """From a place seen from the road, looking at the target."""
        place = spot.moved(along).road.place(spot.moved(along).distance, spot.lateral + aside, above)
        return Eye(place, (target - place).normalize(), fov)


class ArrivalCamera:
    """Swings out from behind the car until the car and the sight behind the finish are in the picture."""

    SWING = 2.6     # seconds

    def __init__(self, start: Eye, sight: Vector3) -> None:
        self._start, self._sight, self._time = start, sight, 0.0

    def update(self, dt: float) -> None:
        self._time += dt

    def eye(self, car: Car) -> Eye:
        forward, _, right = car.spot.road.axes(car.spot.distance)
        here = car.spot.place
        place = here - forward * (165 + 3 * self._time) - right * 74 + Vector3(0, 40 + 2 * self._time, 0)
        aim = (here + Vector3(0, 10, 0) - place).normalize() * 0.9 + (self._sight + Vector3(0, 215, 0) - place).normalize()
        t = min(1.0, self._time / self.SWING)
        t = t * t * (3 - 2 * t)
        chase = ChaseCamera()
        behind = here - forward * 100 + Vector3(0, 28, 0)
        look = self._start.forward.lerp(aim.normalize(), t).normalize()
        return Eye(behind.lerp(place, t), look, chase.FOV_AT_SPEED + (64 - chase.FOV_AT_SPEED) * t)


class TitleCamera:
    """Goes round the car and changes the shot every few seconds."""

    SHOT = 7.5
    SHOTS = ((-105, 0, 32, 100, 0, 58), (95, 52, 14, 95, 40, 46), (-60, -62, 22, -20, -40, 52), (150, -30, 40, 110, 20, 46), (-190, 30, 90, -120, 60, 44))

    def __init__(self) -> None:
        self._time = 0.0

    def update(self, dt: float) -> None:
        self._time += dt

    def eye(self, car: Car) -> Eye:
        shot, t = divmod(self._time / self.SHOT, 1.0)
        along, aside, above, _, aside_after, fov = self.SHOTS[int(shot) % len(self.SHOTS)]
        aside += (aside_after - aside) * t if shot % len(self.SHOTS) else 0
        return ChaseCamera.at(car.spot, car.spot.place + Vector3(0, 9, 0), along, aside, above, fov)
