from __future__ import annotations

import math
from random import Random

from pygame import Vector2, Vector3

from ..track.geometry import wrap_angle
from .relief import Relief
from .stage import Eye


class ChaseCamera:
    """Flies behind a car like on an elastic band: it swings wide in corners and falls back at speed."""

    BEHIND, ABOVE, AHEAD = 92.0, 37.0, 80.0
    CLEARANCE = 16.0          # never closer to the ground
    TURN_RESPONSE = 6.5
    FOV, FOV_AT_SPEED = 60.0, 76.0

    def __init__(self, relief: Relief) -> None:
        self._relief = relief
        self._rng = Random()
        self._angle: float | None = None
        self._last = Vector2()
        self._pull = self._shake = 0.0
        self._fov = self.FOV

    def shake(self, strength: float) -> None:
        self._shake = min(5.0, max(self._shake, strength))

    def update(self, position: Vector2, heading: float, velocity: Vector2, top_speed: float, dt: float) -> None:
        speed = velocity.length()
        wanted = heading
        if speed > 60 and abs(drift := wrap_angle(math.atan2(velocity.y, velocity.x) - heading)) < 1.2:
            wanted += drift * 0.45    # in a slide, look where the car is going
        if self._angle is None or position.distance_to(self._last) > 250:    # the start, or put back on the track
            self._angle, self._pull = wanted, 0.0
        self._angle += wrap_angle(wanted - self._angle) * (1 - math.exp(-self.TURN_RESPONSE * dt))
        share = min(1.25, speed / top_speed)
        self._pull += (share * 20 - self._pull) * (1 - math.exp(-2.2 * dt))
        self._fov += (self.FOV + (self.FOV_AT_SPEED - self.FOV) * share ** 1.6 - self._fov) * (1 - math.exp(-3 * dt))
        self._shake *= math.exp(-7 * dt)
        self._last = Vector2(position)

    def eye(self, looks_back: bool = False) -> Eye:
        angle = self._angle + (math.pi if looks_back else 0)
        return self.eye_at(self._last, angle, self.BEHIND + self._pull, self.ABOVE, self._fov)

    def eye_at(self, target: Vector2, angle: float, behind: float, above: float, fov: float, ahead: float | None = None) -> Eye:
        direction = Vector2(math.cos(angle), math.sin(angle))
        ground = self._relief.on(target)
        place = self._relief.on(target - direction * behind)
        place.y = max(place.y + self.CLEARANCE, ground.y * 0.55 + place.y * 0.45 + above)
        look = self._relief.on(target + direction * (self.AHEAD if ahead is None else ahead), 9)
        look.y = ground.y * 0.6 + look.y * 0.4 + 5
        if self._shake > 0.1:
            place += Vector3(self._rng.uniform(-1, 1), self._rng.uniform(-1, 1), self._rng.uniform(-1, 1)) * self._shake
        return Eye(place, (look - place).normalize(), fov)

    def flight(self, target: Vector2, heading: float, t: float) -> Eye:
        """Before the start: from the front of the car, around it, to the usual place. t runs from 0 to 1."""
        t = t * t * (3 - 2 * t)
        angle = heading + (1 - t) * math.radians(205)
        behind = self.BEHIND + (1 - t) * 34 + math.sin(t * math.pi) * 46
        return self.eye_at(target, angle, behind, 22 + (self.ABOVE - 22) * t + math.sin(t * math.pi) * 26,
                           self.FOV - 8 * (1 - t), self.AHEAD * t)
