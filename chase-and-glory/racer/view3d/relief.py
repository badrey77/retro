"""Hills under the flat simulation."""
from __future__ import annotations

import math
from random import Random

from pygame import Vector2, Vector3

HEIGHTS = {"Meadow": 46, "Desert": 40, "Winter": 48, "Mountain": 78, "Forest": 56, "Beach": 14, "City": 14, "Volcano": 64}


class Relief:
    """A smooth, endless surface that is the same every time for the same circuit."""

    LONGEST, SHORTEST = 3400.0, 1700.0    # from hill to hill
    WAVES = 4

    def __init__(self, seed: str, landscape: str) -> None:
        rng = Random(f"{seed}/relief")
        self._waves = []
        for i in range(self.WAVES):
            length = self.LONGEST + (self.SHORTEST - self.LONGEST) * i / (self.WAVES - 1)
            angle, rate = rng.uniform(0, math.tau), math.tau / length
            self._waves.append((math.cos(angle) * rate, math.sin(angle) * rate, rng.uniform(0, math.tau),
                                HEIGHTS.get(landscape, 40) * length / self.LONGEST * 0.62))

    def height(self, x: float, z: float) -> float:
        return sum(size * math.sin(x * a + z * b + shift) for a, b, shift, size in self._waves)

    def on(self, position: Vector2, above: float = 0.0) -> Vector3:
        """A point of the simulation, placed on the ground or some way above it."""
        return Vector3(position.x, self.height(position.x, position.y) + above, position.y)

    def frame(self, position: Vector2, heading: float, length: float = 40.0) -> tuple[Vector3, Vector3, Vector3]:
        """Forward, up and right of something that stands on the slope."""
        forward, side = Vector2(math.cos(heading), math.sin(heading)), Vector2(-math.sin(heading), math.cos(heading))
        reach = length / 2
        along = (self.on(position + forward * reach) - self.on(position - forward * reach)).normalize()
        across = (self.on(position + side * reach) - self.on(position - side * reach)).normalize()
        up = across.cross(along).normalize()
        return along, up, along.cross(up)
