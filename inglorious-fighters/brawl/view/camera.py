"""Looks at both fighters from the side, and stays on that side while they circle."""
from __future__ import annotations

import math

from pygame import Vector3

from ..fight import Match, Phase
from .stage import Eye

UP = Vector3(0, 1, 0)


class Camera:
    FOV = 38.0

    def __init__(self, match: Match, aside: float = 0.0) -> None:
        """aside: how many metres to the right the fighters appear, to make room for a menu."""
        self._aside = aside
        self._side = Vector3(0, 0, 1)      # from the fighters towards the camera
        self._middle, self._distance, self._height = Vector3(0, 0.95, 0), 4.2, 1.25
        self._shake, self._time = 0.0, 0.0
        self.eye = Eye(Vector3(0, 1.3, 4.5), Vector3(0, 0, -1), self.FOV)
        self.update(match, 0.0)

    def jolt(self, strength: float) -> None:
        self._shake = max(self._shake, strength)

    def update(self, match: Match, dt: float) -> None:
        a, b = match.fighters
        self._time += dt
        line = b.place - a.place
        line.y = 0
        if line.length() > 0.25 and not (match.throw and match.throw.spins):
            side = line.cross(UP).normalize()
            if side.dot(self._side) < 0:
                side = -side
            self._side = self._side.lerp(side, 1 - math.exp(-6 * dt)).normalize()
        chest = 0.98
        middle, distance, height = (a.place + b.place) / 2 + UP * chest, max(3.9, 2.55 + line.length() * 1.05), 1.32
        side = self._side
        quick = 7.0
        if match.phase is Phase.READY:
            t = min(1.0, match.time / match.CALL)
            t = t * t * (3 - 2 * t)
            side = side.rotate((1 - t) * 75, UP)
            distance, height, quick = distance + (1 - t) * 3.2, height + (1 - t) * 1.0, 30.0
        elif match.phase in (Phase.CHEER, Phase.OVER) and match.winner:
            winner = match.winner
            middle = winner.place + UP * 1.05
            away = winner.way if winner.way.dot(side) > -0.2 else winner.way + side
            side = (away + side * 0.7).normalize().rotate(math.sin(self._time * 0.5) * 14, UP)
            distance, height, quick = 3.9, 1.2, 3.0
        elif match.phase is Phase.ENDED:
            distance, height = max(3.5, distance - 0.5), 1.0
        middle.y = max(0.55, middle.y)
        share = 1 - math.exp(-quick * dt) if dt else 1.0
        self._middle = self._middle.lerp(middle, share)
        self._distance += (distance - self._distance) * share
        self._height += (height - self._height) * share
        self._view = side if not dt or match.phase is Phase.READY else self._view.lerp(side, share).normalize()
        self._shake *= math.exp(-9 * dt)
        jolt = Vector3(math.sin(self._time * 71), math.sin(self._time * 93 + 1), 0) * self._shake
        place = self._middle + self._view * self._distance + UP * (self._height - 0.98) + jolt * 0.06
        place += self._view.cross(UP) * self._aside
        self.eye = Eye(place, (self._middle + self._view.cross(UP) * self._aside + UP * 0.02 - place).normalize(), self.FOV)
