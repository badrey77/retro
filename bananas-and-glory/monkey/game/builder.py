"""The tools the stages are built with. A cursor moves along the way; every tool adds something and moves it on."""
from __future__ import annotations

import math

from .things import SPECIES, Chaser, Checkpoint, Foe, Hazard, Pickup, Sign, Solid, Stage, Vine


class Builder:
    def __init__(self, key: str, name: str, theme: str, floor: str = "ground", step: str = "stone") -> None:
        self.stage = Stage(key, name, theme)
        self.floor, self.stone = floor, step
        self.x = self.y = self.z = 0.0           # the middle of the far edge of what was built last
        self.last: Solid | None = None
        self._turn = 1                           # to which side the next thing sways
        self.run(9, 8, bananas=0)

    # --- the way ---

    def _add(self, solid: Solid) -> Solid:
        self.stage.solids.append(solid)
        self.stage.route.append(solid)
        self.last = solid
        self.x, self.y, self.z = solid.x, solid.y, solid.front
        return solid

    def run(self, long: float, wide: float = 6.0, dx: float = 0.0, dy: float = 0.0, gap: float = 0.0, bananas: int = -1, kind: str = "") -> Solid:
        """Solid ground, with a line of bananas."""
        before = self.x, self.y, self.z
        s = self._add(Solid(self.x + dx, self.y + dy, self.z - gap - long / 2, wide, long, 5.0, kind or self.floor))
        if gap > 1.5:
            self.arc(before, (s.x, s.y, s.back), 3)
        count = max(0, int(long / 2.2) - 1) if bananas < 0 else bananas
        for i in range(count):
            t = (i + 1) / (count + 1)
            self.banana(s.x + math.sin(t * math.pi * 2) * min(1.6, wide / 2 - 1), s.y + 0.6, s.back - long * t)
        return s

    def hop(self, count: int, gap: float = 2.8, size: float = 2.4, sway: float = 1.4, rise: float = 0.0, kind: str = "") -> None:
        """Stones, now left and now right."""
        middle = self.x
        for i in range(count):
            before = self.x, self.y, self.z
            s = self._add(Solid(middle + sway * self._turn, self.y + rise, self.z - gap - size / 2, size, size, 0.8, kind or self.stone))
            self._turn = -self._turn
            self.arc(before, (s.x, s.y, s.back), 2 if i % 2 else 1)
            self.banana(s.x, s.y + 0.6, s.z)
        self.x = middle

    def ferry(self, count: int = 1, way=(3.0, 0.0, 0.0), period: float = 4.2, gap: float = 2.6, size: float = 3.0) -> None:
        """Things that move by themselves."""
        middle, height = self.x, self.y
        for i in range(count):
            self._add(Solid(middle, height, self.z - gap - abs(way[2]) - size / 2, size, size, 0.7, "move", way, period, i * 0.27))
            self.z -= abs(way[2])
            self.banana(self.last.x, height + 0.6 + max(0, way[1]) * 0.4, self.last.home[2])
        self.x, self.y = middle, height

    def vines(self, count: int = 1, apart: float = 7.4) -> None:
        for i in range(count):
            vine = Vine(self.x, self.y + 7.6, self.z - (4.4 if i == 0 else apart), 6.2, phase=i * 0.5)
            self.stage.vines.append(vine)
            self.stage.route.append(vine)
            self.z = vine.z
            for k in (-1, 0, 1):
                self.banana(vine.x, vine.y - 5.4 * math.cos(k * 0.5) - 0.2, vine.z - 5.4 * math.sin(k * 0.5))
        self.z -= 2.4                            # the run after it adds its own gap

    def spring(self, rise: float = 4.6) -> None:
        """Up in one go."""
        s = Solid(self.x, self.y + 0.3, self.z + 1.1, 1.7, 1.7, 0.3, "spring")
        self.stage.solids.append(s)
        self.stage.route.append(s)
        for i in range(3):
            self.banana(self.x, self.y + 2 + i * 1.3, self.z + 1.1)
        self.y += rise

    def wall(self, at: float = 0.5, high: float = 0.9, thick: float = 0.8) -> None:
        """A log or a rock right across the ground."""
        ground = self.last
        s = Solid(ground.x, ground.y + high, ground.back - ground.l * at, ground.w, thick, high, "wall")
        self.stage.solids.append(s)
        self.stage.route += [s, ground]
        self.arc((ground.x, ground.y, s.back + 1.2), (ground.x, ground.y, s.front - 1.2), 3, 1.9)

    # --- on the way ---

    def banana(self, x: float, y: float, z: float) -> None:
        self.stage.pickups.append(Pickup("banana", x, y, z))

    def arc(self, a, b, count: int, high: float = 1.7) -> None:
        """Bananas that show how to jump."""
        for i in range(count):
            t = (i + 1) / (count + 1)
            self.banana(*(u + (v - u) * t for u, v in zip(a, b)))
            self.stage.pickups[-1].y += 0.5 + high * 4 * t * (1 - t)

    def foe(self, kind: str, at: float = 0.5, side: float = 0.0, period: float = 3.6, phase: float = 0.0, along: bool = False) -> None:
        """An animal on the ground that was built last. along: it walks up and down the way instead of across it."""
        g, habit = self.last, SPECIES[kind].habit
        x, z = g.x + side, g.back - g.l * at
        room = g.w / 2 - 0.8
        if habit == "hunt":
            f = Foe(kind, x, g.y, z, bounds=(g.x - room, g.x + room, g.front + 0.7, g.back - 0.7))
        elif habit == "hang":
            f = Foe(kind, x, g.y + 1.9, z, (0.0, 1.7, 0.0), period, phase)
        else:
            way = (0.0, 0.0, min(3.5, g.l / 2 - 1)) if along else (room, 0.0, 0.0)
            f = Foe(kind, g.x, g.y + (1.0 if habit == "fly" else 0.0), z, way, period, phase)
        self.stage.foes.append(f)

    def flyer(self, kind: str, back: float = 0.0, high: float = 1.2, wide: float = 3.0, period: float = 3.2, phase: float = 0.0) -> None:
        """Over a gap: so many metres before the cursor."""
        self.stage.foes.append(Foe(kind, self.x, self.y + high, self.z + back, (wide, 0.0, 0.0), period, phase))

    def hazard(self, kind: str, at: float = 0.5, side: float = 0.0, phase: float = 0.0) -> None:
        g = self.last
        self.stage.hazards.append(Hazard(kind, g.x + side, g.y, g.back - g.l * at, phase=phase))

    def fence(self, kind: str, at: float, hole: float) -> None:
        """A row of hazards with one hole."""
        g = self.last
        x = -g.w / 2 + 0.6
        while x <= g.w / 2 - 0.5:
            if abs(x - hole) > 1.15:
                self.hazard(kind, at, x)
            x += 1.0

    def gold(self, side: int, far: float = 3.3, up: float = 0.8, at: float = 0.5) -> None:
        """A golden banana off the way."""
        g = self.last
        s = Solid(g.x + side * (g.w / 2 + far + 1.1), g.y + up, g.back - g.l * at, 2.2, 2.2, 0.8, self.stone)
        self.stage.solids.append(s)
        self.stage.pickups.append(Pickup("gold", s.x, s.y + 0.8, s.z))

    def heart(self, at: float = 0.5, side: float = 0.0) -> None:
        g = self.last
        self.stage.pickups.append(Pickup("heart", g.x + side, g.y + 0.7, g.back - g.l * at))

    def checkpoint(self) -> None:
        g = self.last
        self.stage.checkpoints.append(Checkpoint(g.x, g.y, g.z))

    def sign(self, text: str, pad: str = "") -> None:
        self.stage.signs.append(Sign(text, pad or text, self.z + (self.last.l if self.last else 0)))

    def chase(self, kind: str, pace: float = 6.1) -> None:
        """From here to the end."""
        self.stage.chaser = Chaser(kind, self.z + 1.0, 0.0, pace)

    def finish(self, par: float) -> Stage:
        if self.stage.chaser:
            self.stage.chaser.end = self.z - 1.0
        g = self.run(9, 8, bananas=0, gap=0 if self.last.kind in ("ground", "ice") else 2.4)
        self.stage.goal, self.stage.par = (g.x, g.y, g.front + 2.6), par
        # stage numbers in the order of the way, so that the nearest things are found quickly
        assert sum(p.kind == "gold" for p in self.stage.pickups) == 3, self.stage.key
        return self.stage
