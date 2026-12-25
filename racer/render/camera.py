from __future__ import annotations

import math
from random import Random

from pygame import Rect, Vector2

from ..track.geometry import clamp


class Camera:
    """Smoothly scrolls after a target, looking ahead in the direction of travel."""

    LOOK_AHEAD = 0.38
    MAX_LEAD = Vector2(330, 170)
    LEAD_RESPONSE = 2.6

    def __init__(self, viewport: tuple[int, int], bounds: Rect) -> None:
        self._size = Vector2(viewport)
        self._bounds = bounds
        self._lead = Vector2()
        self._centre = Vector2(bounds.center)
        self._shake = 0.0
        self._rng = Random()
        self.offset = Vector2()
        self._recompute()

    @property
    def view(self) -> Rect:
        return Rect(int(self.offset.x), int(self.offset.y), int(self._size.x), int(self._size.y))

    def shake(self, strength: float) -> None:
        self._shake = min(14.0, max(self._shake, strength))

    def update(self, target: Vector2, velocity: Vector2, dt: float) -> None:
        lead = velocity * self.LOOK_AHEAD
        lead.x = clamp(lead.x, -self.MAX_LEAD.x, self.MAX_LEAD.x)
        lead.y = clamp(lead.y, -self.MAX_LEAD.y, self.MAX_LEAD.y)
        # Only the lead is smoothed: the car itself is followed exactly, so it never jitters.
        self._lead += (lead - self._lead) * (1 - math.exp(-self.LEAD_RESPONSE * dt))
        self._centre = target + self._lead
        self._shake *= math.exp(-7 * dt)
        self._recompute()

    def _recompute(self) -> None:
        corner = self._centre - self._size / 2
        corner.x = clamp(corner.x, self._bounds.left, self._bounds.right - self._size.x)
        corner.y = clamp(corner.y, self._bounds.top, self._bounds.bottom - self._size.y)
        if self._shake > 0.3:
            corner += Vector2(self._rng.uniform(-1, 1), self._rng.uniform(-1, 1)) * self._shake
        self.offset = Vector2(round(corner.x), round(corner.y))

    def to_screen(self, world: Vector2) -> Vector2:
        return world - self.offset
