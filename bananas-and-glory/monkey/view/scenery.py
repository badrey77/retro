"""What never moves: the ground, and the world around the way. Built once for every stage."""
from __future__ import annotations

import math
from random import Random

import numpy as np

from ..game import Stage
from .stage import placed, rod, spun, turned
from .themes import Theme

STILL = "ground", "ice", "wall", "stone", "wood"


def shade(color, k: float) -> tuple[int, int, int]:
    return tuple(min(255, int(c * k)) for c in color)


class Scenery:
    """Lists of instances for each mesh, ordered along the way."""

    def __init__(self, stage: Stage, theme: Theme) -> None:
        self.stage, self.theme, self._random = stage, theme, Random(stage.key)
        self.out: dict[str, list] = {}
        self.lamps: list[tuple] = []              # place, reach, colour
        self.end = stage.goal[2] - 80
        for solid in stage.solids:
            if solid.kind in STILL and not any(solid.way):
                self._solid(solid)
        getattr(self, "_" + stage.theme)()
        self._data = {}
        for name, rows in self.out.items():
            data = np.array(rows, "f4")
            self._data[name] = data[np.argsort(-data[:, 11])]

    def add(self, mesh: str, instance: tuple) -> None:
        self.out.setdefault(mesh, []).append(instance)

    def seen(self, near: float, far: float) -> dict[str, np.ndarray]:
        """What lies between two places of the way."""
        return {name: d[np.searchsorted(-d[:, 11], -near):np.searchsorted(-d[:, 11], -far)] for name, d in self._data.items()}

    # --- the ground ---

    def _solid(self, s) -> None:
        t, r = self.theme, self._random
        x, y, z = s.home
        if s.kind == "wall":
            if self.stage.theme == "jungle":
                radius = s.h / 2
                self.add("trunk", rod((x - s.w / 2, y - radius, z), (x + s.w / 2, y - radius, z), radius, t.wall))
                for side in (-1, 1):
                    self.add("rod", rod((x + side * s.w / 2, y - radius, z), (x + side * (s.w / 2 + 0.02), y - radius, z), radius * 0.82, (226, 184, 124)))
            else:
                n = max(2, round(s.w / 1.4))
                for i in range(n):
                    w = s.w / n
                    self.add("block", placed((x - s.w / 2 + (i + 0.5) * w, y - s.h, z), (w * 0.97, s.h * r.uniform(0.94, 1.0), s.l), shade(t.wall, r.uniform(0.85, 1.1))))
            return
        if s.kind == "wood":
            n = max(3, round(s.l / 0.6))
            for i in range(n):
                d = s.l / n
                self.add("block", placed((x + r.uniform(-0.05, 0.05), y - 0.2, z - s.l / 2 + (i + 0.5) * d), (s.w, 0.2, d * 0.9), shade(t.stone, r.uniform(0.85, 1.12))))
            for side in (-1, 1):
                self.add("trunk", rod((x + side * s.w * 0.32, t.level - 1, z), (x + side * s.w * 0.32, y - 0.18, z), 0.13, shade(t.stone, 0.7)))
            return
        if s.kind == "stone":
            self.add("block", placed((x, y - 0.25, z), (s.w, 0.25, s.l), t.stone))
            self.add("block", placed((x, y - s.h, z), (s.w * 0.86, s.h - 0.25, s.l * 0.86), shade(t.stone, 0.75)))
            self.add("spike", rod((x, y - s.h, z), (x, y - s.h - 2.6, z), s.w * 0.52, shade(t.stone, 0.6)))
            return
        top = (176, 222, 252) if s.kind == "ice" else t.top
        self.add("ice" if s.kind == "ice" else "block", placed((x, y - 0.38, z), (s.w, 0.38, s.l), top))
        self.add("block", placed((x, y - s.h, z), (s.w - 0.3, s.h - 0.38, s.l - 0.3), t.side))
        for i in range(int(s.l / 1.6)):           # rocks in the slope
            side = r.choice((-1, 1))
            q = r.uniform(0.5, 1.2)
            self.add("rock", placed((x + side * (s.w / 2 - 0.35), y - r.uniform(1.4, 4.5), z + r.uniform(-0.5, 0.5) * (s.l - 1.5)), (q, q * 0.8, q), shade(t.side, r.uniform(0.8, 1.15))))
        for i in range(int(s.l * 1.3)):
            side = r.choice((-1, 1))
            place = x + side * (s.w / 2 - r.uniform(0.05, 0.5)), y - 0.02, z + r.uniform(-0.48, 0.48) * s.l
            if self.stage.theme == "jungle":
                for k in range(3):
                    lean = r.uniform(-0.25, 0.25), 1, r.uniform(-0.25, 0.25)
                    self.add("spike", turned(place, lean, (0.045, r.uniform(0.25, 0.5), 0.045), shade(t.top, r.uniform(0.8, 1.3))))
                if r.random() < 0.18:
                    color = r.choice(((255, 90, 130), (255, 220, 70), (240, 240, 255), (190, 110, 255)))
                    self.add("rod", rod(place, (place[0], place[1] + 0.35, place[2]), 0.015, (70, 140, 50)))
                    self.add("ball", placed((place[0], place[1] + 0.38, place[2]), (0.09, 0.05, 0.09), color))
            elif r.random() < 0.35:
                q = r.uniform(0.08, 0.24)
                self.add("rock", placed(place, (q, q * 0.7, q), shade(t.side if self.stage.theme != "pole" else t.top, r.uniform(0.9, 1.3))))

    # --- around it ---

    def _beside(self, step: float, near: float, far: float):
        """Places to the left and right of the way, up to the horizon."""
        z, r = 22.0, self._random
        while z > self.end:
            x, y = self.stage.way_at(z)
            for side in (-1, 1):
                yield x + side * r.uniform(near, far), y, z + r.uniform(-0.5, 0.5) * step
            z -= step

    def _tree(self, x: float, z: float, top: float) -> None:
        r, foot = self._random, self.theme.level - 1
        lean = r.uniform(-0.8, 0.8)
        self.add("trunk", rod((x, foot, z), (x + lean, top, z), r.uniform(0.32, 0.55), shade((112, 80, 54), r.uniform(0.8, 1.15))))
        for _ in range(r.randint(5, 7)):
            q = r.uniform(1.3, 2.5)
            self.add("rock", placed((x + lean + r.uniform(-2.1, 2.1), top + r.uniform(-0.7, 1.6), z + r.uniform(-2.1, 2.1)), (q, q * 0.68, q), shade((56, 146, 52), r.uniform(0.7, 1.35))))
        if r.random() < 0.6:
            a = x + lean + r.uniform(-1.5, 1.5)
            self.add("rod", rod((a, top, z + 0.8), (a, top - r.uniform(2.5, 6), z + 0.8), 0.045, (72, 124, 48)))

    def _palm(self, x: float, z: float, top: float, foot: float) -> None:
        r, bend = self._random, self._random.uniform(-1.6, 1.6)
        points = [(x + bend * (i / 5) ** 2, foot + (top - foot) * i / 5, z) for i in range(6)]
        for i in range(5):
            self.add("trunk", rod(points[i], points[i + 1], 0.26 - i * 0.025, (150, 112, 72)))
        turn = r.uniform(0, 6)
        for i in range(9):
            self.add("frond", spun(points[-1], turn + i * math.tau / 9, r.uniform(0.85, 1.15), shade((70, 168, 62), r.uniform(0.8, 1.2))))
        for i in range(3):
            self.add("ball", placed((points[-1][0] + 0.25 * math.cos(i * 2.1), top - 0.2, z + 0.25 * math.sin(i * 2.1)), 0.17, (116, 74, 40)))

    def _jungle(self) -> None:
        r = self._random
        for x, y, z in self._beside(3.6, 9.5, 17):
            if r.random() < 0.72:
                self._tree(x, z, y + r.uniform(3.5, 8.0))
            else:
                self._palm(x, z, y + r.uniform(2.0, 5.0), self.theme.level - 1)
        for x, y, z in self._beside(5.0, 19, 38):
            self._tree(x, z, y + r.uniform(6, 12))
        for x, y, z in self._beside(2.4, 6.2, 11):
            q = r.uniform(0.8, 1.9)
            self.add("rock", placed((x, self.theme.level + 0.1, z), (q, q * 0.8, q), shade((64, 132, 58), r.uniform(0.7, 1.2))))
        for x, y, z in self._beside(24, 48, 80):
            q = r.uniform(16, 26)
            self.add("rock", placed((x, self.theme.level - 4, z), (q, q * r.uniform(0.7, 1.2), q), shade((76, 150, 92), r.uniform(0.8, 1.1))))

    def _cave(self) -> None:
        r, t = self._random, self.theme
        for x, y, z in self._beside(3.0, 10, 14):
            q = r.uniform(2.6, 4.6)
            self.add("rock", placed((x + (2.5 if x > 0 else -2.5), y + r.uniform(-5, 9), z), (q, q * r.uniform(0.8, 1.6), q), shade(t.side, r.uniform(0.7, 1.2))))
        for x, y, z in self._beside(2.6, 1.0, 12):
            long = r.uniform(1.5, 5.0)
            self.add("spike", rod((x, y + 13.5, z), (x, y + 13.5 - long, z), r.uniform(0.3, 0.9), shade(t.side, r.uniform(0.8, 1.2))))
        for x, y, z in self._beside(4.0, 6.5, 12):
            self.add("spike", rod((x, t.level - 0.5, z), (x, t.level + r.uniform(2, 6), z), r.uniform(0.5, 1.1), shade(t.side, r.uniform(0.8, 1.2))))
        for x, y, z in self._beside(9.0, 6.0, 9.5):
            color = r.choice(((90, 220, 255), (255, 110, 230), (120, 255, 170), (170, 130, 255)))
            foot = y + r.uniform(-2.5, 0.5)
            self.add("rock", placed((x, foot - 0.4, z), (1.3, 0.8, 1.3), t.side))
            for _ in range(5):
                lean = r.uniform(-0.6, 0.6), 1, r.uniform(-0.6, 0.6)
                self.add("crystal", turned((x + r.uniform(-0.4, 0.4), foot, z + r.uniform(-0.4, 0.4)), lean, (r.uniform(0.13, 0.26), r.uniform(0.8, 1.9), r.uniform(0.13, 0.26)), color))
            self.lamps.append(((x * 0.94, foot + 1.6, z), 3.6, tuple(c / 255 * 1.5 for c in color)))

    def _desert(self) -> None:
        r, t = self._random, self.theme
        for x, y, z in self._beside(6.0, 13, 34):
            q = r.uniform(5, 10)
            self.add("rock", placed((x, t.level - 1.0, z), (q, r.uniform(1.4, 3.6), q), shade(t.deep, r.uniform(0.92, 1.08))))
        for x, y, z in self._beside(5.5, 7.5, 15):
            foot = t.level + 0.2
            if r.random() < 0.45:
                high, green = r.uniform(3, 6.5), shade((84, 150, 74), r.uniform(0.85, 1.15))
                self.add("rod", rod((x, foot - 1, z), (x, foot + high, z), 0.36, green))
                self.add("ball", placed((x, foot + high, z), 0.36, green))
                for side in (-1, 1):
                    h = foot + high * r.uniform(0.4, 0.65)
                    self.add("rod", rod((x, h, z), (x + side * 0.95, h + 0.1, z), 0.22, green))
                    self.add("rod", rod((x + side * 0.95, h + 0.1, z), (x + side * 0.95, h + 1.3, z), 0.22, green))
                    self.add("ball", placed((x + side * 0.95, h + 1.3, z), 0.22, green))
            elif r.random() < 0.5:
                for i in range(4):                  # a pillar of an old temple
                    self.add("block", placed((x, foot - 0.5 + i * 1.7, z), (1.3, 1.66, 1.3), shade(t.wall, r.uniform(0.85, 1.05))))
                self.add("block", placed((x, foot - 0.5 + 6.8, z), (1.8, 0.5, 1.8), t.wall))
            else:
                self._palm(x, z, foot + r.uniform(4, 6), foot - 1)
        for i, (x, y, z) in enumerate(self._beside(34, 50, 85)):
            q = r.uniform(20, 34)
            if i % 3:
                self.add("pyramid", placed((x, t.level - 1, z), (q, q * 0.72, q), shade((226, 178, 112), r.uniform(0.9, 1.05))))
            else:
                self.add("block", placed((x, t.level - 1, z), (q * 0.7, q * 0.6, q * 0.5), shade((206, 126, 78), r.uniform(0.9, 1.05))))

    def _pole(self) -> None:
        r, t = self._random, self.theme
        for x, y, z in self._beside(4.4, 8.5, 18):
            foot = t.level
            q = r.uniform(1.6, 3.2)
            self.add("rock", placed((x, foot, z), (q * 1.4, q * 0.7, q * 1.4), t.top))
            if r.random() < 0.6:
                high = r.uniform(4.5, 8)
                self.add("trunk", rod((x, foot, z), (x, foot + high * 0.5, z), 0.22, (96, 74, 66)))
                for i in range(4):
                    h, w = foot + 1.6 + i * high * 0.19, (1.9 - i * 0.4)
                    self.add("spike", rod((x, h, z), (x, h + 2.2, z), w, (46, 92, 96)))
                    self.add("spike", rod((x, h + 0.75, z), (x, h + 2.35, z), w * 0.72, (232, 242, 255)))
            else:
                for _ in range(4):
                    lean = r.uniform(-0.5, 0.5), 1, r.uniform(-0.5, 0.5)
                    self.add("ice", turned((x + r.uniform(-1, 1), foot, z + r.uniform(-1, 1)), lean, (0.5, r.uniform(2, 5.5), 0.5), (150, 210, 255)))
        for x, y, z in self._beside(20, 30, 70):
            q = r.uniform(8, 18)
            self.add("pyramid", spun((x, t.level - 1, z), r.uniform(0, 1.5), (q, q * r.uniform(0.6, 1.1), q), shade((206, 224, 250), r.uniform(0.8, 1.0))))

    def _volcano(self) -> None:
        r, t = self._random, self.theme
        for x, y, z in self._beside(3.8, 8.5, 17):
            foot, high = t.level - 1, r.uniform(3, 12)
            self.add("spike", rod((x, foot, z), (x + r.uniform(-1, 1), foot + high, z), r.uniform(1.0, 2.2), shade(t.side, r.uniform(0.8, 1.3))))
            if r.random() < 0.5:
                q = r.uniform(0.8, 2.0)
                self.add("rock", placed((x * 0.8, foot + 1, z + 1.5), (q, q * 0.7, q), shade(t.side, r.uniform(0.8, 1.2))))
        for i, (x, y, z) in enumerate(self._beside(30, 46, 80)):
            q = r.uniform(18, 28)
            self.add("spike", rod((x, t.level - 2, z), (x, t.level + q * 0.9, z), q, shade((86, 60, 62), r.uniform(0.8, 1.1))))
        for x, y, z in self._beside(11.0, 6.5, 8.5):
            self.lamps.append(((x, t.level + 1.5, z), 4.5, (1.5, 0.5, 0.12)))
