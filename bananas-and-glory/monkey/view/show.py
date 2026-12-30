"""The whole picture of a stage, and the camera."""
from __future__ import annotations

import math
from random import Random

import numpy as np

from ..game import World
from . import creatures
from .mesh import MeshBuilder
from .scenery import STILL, Scenery, shade
from .stage import Eye, Mesh, Stage, placed, rod, spun, turned
from .themes import THEMES

WHITE = (255, 255, 255)
YELLOW, GOLD = (255, 220, 50), (255, 200, 60)


def _meshes(stage: Stage) -> dict[str, Mesh]:
    """All shapes. Those without shine are rough, like stone or leaves."""
    found = {}

    def lathe(name: str, profile, sides: int, **look) -> None:
        b = MeshBuilder()
        b.lathe(profile, sides, 1.0, **look)
        found[name] = Mesh(stage, b)

    rod_ = [(0, 0, WHITE), (1, 0, WHITE), (1, 1, WHITE), (0, 1, WHITE)]
    for name, detail, look in (("ball", 9, dict(shine=0.22)), ("spark", 4, dict(glow=1.0))):
        b = MeshBuilder()
        b.ball(WHITE, 1.0, detail=detail, **look)
        found[name] = Mesh(stage, b)
    lathe("rock", [(math.sin(i * math.pi / 6), -math.cos(i * math.pi / 6), WHITE) for i in range(7)], 11, shine=0.0)
    lathe("rod", rod_, 10, shine=0.2)
    lathe("trunk", rod_, 12, shine=0.0)
    lathe("cone", [(0, 0, WHITE), (1, 0, WHITE), (0.0, 1, WHITE)], 10, shine=0.2)
    lathe("spike", [(0, 0, WHITE), (1, 0, WHITE), (0.55, 0.5, WHITE), (0.0, 1, WHITE)], 9, shine=0.0)
    lathe("pyramid", [(0.72, 0, WHITE), (0.0, 1, WHITE)], 4, shine=0.0)
    lathe("crystal", [(0.7, 0, (150,) * 3), (1.0, 0.65, (260,) * 3), (0.0, 1, (420,) * 3)], 6, glow=0.75, shine=1.0)
    lathe("flame", [(0.6, 0, (420,) * 3), (1.0, 0.25, (360,) * 3), (0.0, 1, (200,) * 3)], 9, glow=1.0)
    lathe("disc", [(1.0, 0, WHITE), (0.0, 0.001, WHITE)], 24, glow=1.0)
    for name, shine in (("block", 0.0), ("ice", 1.0)):
        b = MeshBuilder()
        b.box((-0.5, 0, -0.5), (0.5, 1, 0.5), WHITE, 1.0, shine=shine)
        found[name] = Mesh(stage, b)
    b = MeshBuilder()
    b.box((-200, -0.1, -200), (200, 0, 200), WHITE, 1.0, shine=2.0)
    found["liquid"] = Mesh(stage, b)
    b = MeshBuilder()
    points = [(0.55 * i, 0.75 * math.sin(i * 0.52) - 0.02 * i * i, 0) for i in range(7)]
    b.sheet(points, [0.10, 0.42, 0.50, 0.46, 0.36, 0.22, 0.0], WHITE)
    found["frond"] = Mesh(stage, b)
    for name, color, tip in (("banana", YELLOW, (110, 78, 30)), ("gold", (330, 235, 90), (255, 250, 210))):
        b, bend = MeshBuilder(), [(-1.15 + i * 0.23) for i in range(11)]
        b.tube([(0.30 * math.sin(a), 0.30 - 0.42 * math.cos(a), 0) for a in bend], [0.018, 0.028, 0.060, 0.082, 0.092, 0.095, 0.092, 0.080, 0.058, 0.030, 0.012],
               [tip, tip, color, color, color, color, color, color, color, tip, tip], 9, glow=0.10 if name == "banana" else 0.35, shine=0.7 if name == "banana" else 1.4)
        found[name] = Mesh(stage, b)
    return found


class Show:
    def __init__(self, stage: Stage) -> None:
        self.stage, self._meshes = stage, _meshes(stage)
        self._kept: dict[str, Scenery] = {}
        self._random = Random(3)
        self.time = 0.0

    def begin(self, world: World) -> None:
        self.world, self.theme = world, THEMES[world.stage.theme]
        key = world.stage.key
        if key not in self._kept:
            self._kept = {**dict(list(self._kept.items())[-2:]), key: Scenery(world.stage, self.theme)}
        self.scenery = self._kept[key]
        self._bits: list[list] = []              # place, speed, colour, age, life, size, glows
        self._moved = 0.0
        self._shake = 0.0
        self._hurt = 9.0
        self._since_done = 0.0
        p = world.player
        self._camera = [p.x * 0.7, p.y, p.z]
        self._height, self._chase = p.y, 0.0
        self._last_chaser = 0.0

    # --- what happens ---

    def tell(self, event) -> None:
        kind, place = event.kind, event.place
        t = self.theme
        if kind == "banana":
            self._burst(place, YELLOW, 5, 1.8, 0.35, 0.045, True)
        elif kind == "gold":
            self._burst(place, GOLD, 26, 4.5, 0.8, 0.07, True)
        elif kind == "heart":
            self._burst(place, (255, 90, 110), 14, 3, 0.6, 0.06, True)
        elif kind in ("jump", "land"):
            self._burst(place, shade(t.top, 1.1), 6 if kind == "land" else 4, 1.6, 0.35, 0.09)
        elif kind in ("double", "spring"):
            self._burst(place, WHITE, 9, 2.2, 0.35, 0.06, True)
        elif kind == "beat":
            self._burst(place, (255, 240, 180), 16, 4.5, 0.5, 0.08, True)
        elif kind == "hurt":
            self._hurt, self._shake = 0.0, 0.5
            self._burst(place, (255, 80, 60), 10, 3.5, 0.5, 0.06, True)
        elif kind == "crack":
            self._burst(place, t.stone, 8, 1.5, 0.6, 0.10)
        elif kind == "shatter":
            self._burst(place, (190, 230, 255), 16, 3.5, 0.6, 0.10)
        elif kind == "splash":
            deep = place[0], t.level, place[2]
            self._burst(deep, (255, 140, 40) if t.floor == 1 else shade(t.deep, 1.5), 24, 7, 0.9, 0.13, t.floor == 1)
        elif kind == "roar":
            self._shake = 0.9
        elif kind in ("checkpoint", "done"):
            for color in ((255, 90, 110), YELLOW, (90, 210, 255), (130, 240, 130)):
                self._burst((place[0], place[1] + 1.4, place[2]), color, 12, 5, 1.1, 0.07, True)
        if kind in ("lost", "splash", "caught"):
            p = self.world.player
            self._camera, self._height = [p.x * 0.7, p.y, p.z], p.y

    def _burst(self, place, color, count: int, speed: float, life: float, size: float, glows: bool = False) -> None:
        r = self._random
        for _ in range(count):
            a, up = r.uniform(0, math.tau), r.uniform(0.1, 1.0)
            out = speed * r.uniform(0.3, 1.0)
            self._bits.append([list(place), [math.cos(a) * out, up * speed, math.sin(a) * out], color, 0.0, life * r.uniform(0.7, 1.2), size, glows])

    def update(self, dt: float) -> None:
        self.time += dt
        self._hurt += dt
        self._since_done += dt if self.world.is_done else 0.0
        self._shake = max(0.0, self._shake - dt)
        for bit in self._bits:
            bit[1][1] -= 9 * dt
            bit[0] = [a + v * dt for a, v in zip(bit[0], bit[1])]
            bit[3] += dt
        self._bits = [b for b in self._bits if b[3] < b[4]]
        world, p = self.world, self.world.player
        chaser = world.stage.chaser
        is_chased = chaser is not None and chaser.state == "awake"
        self._chase += (is_chased - self._chase) * min(1, dt * 2.5)
        if chaser:
            self._moved += max(0.0, self._last_chaser - chaser.z)
            self._last_chaser = chaser.z
        way = world.stage.way_at(p.z)
        self._camera[0] += (way[0] * 0.45 + p.x * 0.55 - self._camera[0]) * min(1, dt * 5)
        self._camera[2] += (p.z - self._camera[2]) * min(1, dt * 14)
        goal = p.y if p.ground or p.vine or p.y < self._height else max(self._height, p.y - 1.8)
        self._height += (max(goal, way[1] - 2.5) - self._height) * min(1, dt * (5 if p.ground or p.vine else 3.2))

    def eye(self) -> Eye:
        x, _, z = self._camera
        y, c = self._height, self._chase
        if self.world.is_done:
            a = self.time * 0.35
            aside = 3.1 * min(1.0, max(0.0, self._since_done - 2.2))        # makes room for the result
            return Eye((x + 1.2 * math.sin(a) - aside, y + 2.1, z + 5.0), (x - aside, y + 1.0, z), 52)
        k = 0.10 * self._shake
        jx, jy = k * math.sin(self.time * 61), k * math.sin(self.time * 47)
        # in a chase it looks past the hunter: from higher up, and from the side
        return Eye((x + 3.4 * c + jx, y + 3.9 + 2.6 * c + jy, z + 7.4 + 3.6 * c), (x + 0.3 * c + jx, y + 0.8 - 0.3 * c, z - 3.4), 56)

    # --- pictures ---

    def draw(self) -> None:
        stage, world, theme, p, t = self.stage, self.world, self.theme, self.world.player, self.time
        out: dict[str, list] = {name: [] for name in self._meshes}
        glow: list = []
        self._solids(out)
        self._things(out, glow)
        self._player(out)
        still = self.scenery.seen(p.z + 16, p.z - 120)
        for name, mesh in self._meshes.items():
            if name in ("disc", "liquid"):
                continue
            rows = np.array(out[name], "f4").reshape(-1, 16)
            mesh.fill(np.concatenate((still[name], rows)) if name in still else rows)
        solid = [m for name, m in self._meshes.items() if name not in ("disc", "liquid", "spark", "flame")]
        eye = self.eye()
        stage.cast_shadows(theme.sun, (p.x, p.y, p.z - 7), lambda: [m.show_shadow() for m in solid])
        stage.look(eye, theme, t, self._lamps())
        for mesh in solid:
            mesh.show()
        self._meshes["flame"].show()
        self._meshes["spark"].show()
        self._meshes["liquid"].draw([placed((p.x, theme.level, p.z - 90), 1.0, theme.deep)])
        stage.translucent()
        self._meshes["disc"].draw(self._blobs())
        stage.translucent(is_light=True)
        self._meshes["spark"].draw(glow)
        stage.opaque()
        stage.flash = 0.0
        if self._hurt < 0.3:
            stage.dim = 0.75 + 0.25 * self._hurt / 0.3

    def _lamps(self) -> list:
        p, theme = self.world.player, self.theme
        near = sorted(self.scenery.lamps, key=lambda lamp: abs(lamp[0][2] - p.z + 6))[:6]
        if theme.is_dark:
            near = [((p.x, p.y + 2.4, p.z + 1.0), 4.4, (1.55, 1.30, 0.95)), *near]
        return near

    def _solids(self, out) -> None:
        theme, p, t = self.theme, self.world.player, self.time
        for s in self.world.stage.solids:
            if s.kind in STILL and not any(s.way) or not p.z - 90 < s.z < p.z + 14:
                continue
            x, y, z = s.x, s.y, s.z
            if s.kind == "crumble":
                if not s.is_there:
                    if s.timer < 1.6:                  # it falls
                        y -= 11 * (s.timer - s.CRACK) ** 2
                    else:
                        continue
                shake = 0.05 * math.sin(t * 60) if 0 < s.timer < s.CRACK else 0.0
                q = s.w / 2
                for i, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
                    out["block"].append(placed((x + a * q / 2 + shake, y - 0.35 - 0.02 * i, z + b * q / 2 - shake), (q * 0.93, 0.35, q * 0.93), shade(theme.stone, 0.72 + 0.12 * ((i * 7) % 4) / 3)))
                    out["spike"].append(rod((x + a * q / 2, y - 0.33, z + b * q / 2), (x + a * q / 2, y - 1.0, z + b * q / 2), q * 0.42, shade(theme.stone, 0.5)))
            elif s.kind == "spring":
                squeeze = 0.06 * math.sin(t * 5)
                out["rod"].append(rod((x, y - 0.5, z), (x, y - 0.02, z), 0.28, (240, 226, 200)))
                out["ball"].append(placed((x, y - 0.10, z), (0.95 + squeeze, 0.34 - squeeze, 0.95 + squeeze), (232, 48, 60)))
                for i in range(6):
                    a = i * math.tau / 6
                    out["ball"].append(placed((x + 0.58 * math.cos(a), y + 0.13, z + 0.58 * math.sin(a)), (0.15, 0.07, 0.15), WHITE))
                out["ball"].append(placed((x, y + 0.23 - squeeze, z), (0.2, 0.05, 0.2), WHITE))
            elif s.kind == "sink":
                if self.world.stage.theme == "pole":
                    out["ice"].append(placed((x, y - 0.4, z), (s.w, 0.4, s.l), (190, 226, 255)))
                else:
                    out["block"].append(placed((x, y - 0.3, z), (s.w, 0.3, s.l), theme.top))
                    out["block"].append(placed((x, y - 1.2, z), (s.w * 0.8, 0.9, s.l * 0.8), theme.side))
                out["trunk"].append(rod((x, theme.level - 1, z), (x, y - 0.35, z), 0.2, shade(theme.side, 0.8)))
            else:                                      # move
                out["block"].append(placed((x, y - 0.28, z), (s.w, 0.28, s.l), shade(theme.stone, 1.12)))
                out["block"].append(placed((x, y - 0.55, z), (s.w * 0.72, 0.28, s.l * 0.72), shade(theme.stone, 0.7)))
                for a in (-1, 1):
                    for b in (-1, 1):
                        out["flame"].append(placed((x + a * s.w * 0.42, y - 0.30, z + b * s.l * 0.42), (0.09, 0.14, 0.09), (90, 210, 255)))

    def _things(self, out, glow) -> None:
        world, p, t = self.world, self.world.player, self.time
        stage = world.stage
        for item in stage.pickups:
            if item.is_taken or not p.z - 70 < item.z < p.z + 9:
                continue
            place = item.x, item.y + 0.08 * math.sin(t * 3 + item.z), item.z
            turn = t * 2.4 + item.z * 0.3
            if item.kind == "banana":
                out["banana"].append(spun(place, turn, 1.0))
            elif item.kind == "gold":
                out["gold"].append(spun(place, turn, 2.1))
                for i in range(5):
                    a = t * 1.5 + i * math.tau / 5
                    glow.append(placed((place[0] + 0.75 * math.cos(a), place[1] + 0.2 * math.sin(t * 3 + i), place[2] + 0.75 * math.sin(a)), 0.045, GOLD))
            else:
                beat = 1 + 0.12 * math.sin(t * 6)
                for side in (-1, 1):
                    out["ball"].append(placed((place[0] + side * 0.13 * beat, place[1] + 0.12, place[2]), 0.19 * beat, (255, 60, 84)))
                out["cone"].append(rod((place[0], place[1] + 0.06, place[2]), (place[0], place[1] - 0.32 * beat, place[2]), 0.30 * beat, (255, 60, 84)))
        for vine in stage.vines:
            if p.z - 90 < vine.z < p.z + 12:
                rope = (88, 146, 54) if stage.theme == "jungle" else (168, 128, 84)
                points = [vine.point(vine.long * i / 6) for i in range(7)]
                out["rod"].append(rod((vine.x, vine.y, vine.z), (vine.x, vine.y + 9, vine.z), 0.06, rope))
                for a, b in zip(points, points[1:]):
                    out["rod"].append(rod(a, b, 0.065, rope))
                out["ball"].append(placed(points[-1], 0.15, (255, 214, 80)))
                if stage.theme == "jungle":
                    for i in range(1, 6):
                        out["frond"].append(spun(points[i], i * 2.0, 0.16, (96, 190, 70)))
        for f in stage.foes:
            if p.z - 60 < f.z < p.z + 9:
                creatures.foe(out, f, t if f.state == "gone" else world.time)
        for h in stage.hazards:
            if p.z - 70 < h.z < p.z + 9:
                self._hazard(out, h)
        for point in stage.checkpoints:
            if p.z - 80 < point.z < p.z + 12:
                for side in (-1, 1):
                    x = point.x + side * 2.5
                    for i, color in enumerate(((214, 84, 60), (240, 190, 70), (70, 160, 150))):
                        out["trunk"].append(rod((x, point.y + i * 0.55, point.z), (x, point.y + i * 0.55 + 0.5, point.z), 0.30, color))
                        for k in (-1, 1):
                            out["ball"].append(placed((x + k * 0.11, point.y + i * 0.55 + 0.32, point.z + 0.28), 0.07, WHITE))
                    if point.is_reached:
                        out["flame"].append(rod((x, point.y + 1.6, point.z), (x, point.y + 2.4 + 0.15 * math.sin(t * 12 + side), point.z), 0.22, (255, 170, 60)))
        x, y, z = stage.goal
        if z > p.z - 110:
            for side in (-1, 1):
                out["trunk"].append(rod((x + side * 2.6, y, z - 1.4), (x + side * 2.3, y + 3.6, z - 1.4), 0.24, (150, 104, 62)))
            out["trunk"].append(rod((x - 2.9, y + 3.6, z - 1.4), (x + 2.9, y + 3.6, z - 1.4), 0.22, (150, 104, 62)))
            for i in range(9):
                a = -2.4 + i * 0.6
                out["banana"].append(spun((x + a, y + 3.05 + 0.08 * math.sin(t * 2 + i), z - 1.4), 0.3 * math.sin(t + i), 1.7))
            out["gold"].append(spun((x, y + 4.6, z - 1.4), t * 1.5, 4.0))
        if stage.chaser and stage.chaser.state == "awake" and world.time:
            creatures.chaser(out, stage.chaser, t, self._moved)
        for (px, py, pz), _, color, age, life, size, glows in self._bits:
            q = size * (1 - age / life) + 0.005
            (glow if glows else out["rock"]).append(placed((px, py, pz), q, color))

    def _hazard(self, out, h) -> None:
        t, theme = self.time, self.world.stage.theme
        if h.kind == "thorns":
            color = {"jungle": (112, 60, 110), "cave": (170, 160, 200), "desert": (74, 138, 66), "pole": (150, 210, 255), "volcano": (56, 44, 50)}[theme]
            mesh = "ice" if theme == "pole" else "spike"
            for i in range(6):
                a = i * 2.4
                lean = 0.55 * math.cos(a) * (i > 0), 1.0, 0.55 * math.sin(a) * (i > 0)
                size = (0.15, 0.80 - 0.06 * i, 0.15)
                out[mesh].append(turned((h.x + 0.12 * math.cos(a), h.y - 0.05, h.z + 0.12 * math.sin(a)), lean, size, shade(color, 0.85 + 0.07 * i)))
                if mesh == "spike":
                    out["cone"].append(turned((h.x + 0.12 * math.cos(a) + lean[0] * 0.35, h.y + 0.40, h.z + 0.12 * math.sin(a) + lean[2] * 0.35), lean, (0.07, 0.36, 0.07), (255, 120, 110)))
        elif h.kind == "jet":
            level = h.level(self.world.time)
            out["block"].append(placed((h.x, h.y - 0.02, h.z), (0.95, 0.06, 0.95), (40, 28, 28)))
            out["flame"].append(placed((h.x, h.y - 0.05, h.z), (0.34, 0.12 + 0.05 * math.sin(t * 20), 0.34), (255, 110, 30)))
            if level > 0:
                for i in range(5):
                    q = 0.42 - 0.04 * i
                    y = h.y + (t * 5 + i * 0.7) % 3.2 * level
                    out["flame"].append(placed((h.x + 0.08 * math.sin(t * 30 + i), y, h.z), (q, 0.9 * level + 0.05, q), (255, 150 + 14 * i, 40)))
        elif h.kind == "icicle":
            y = h.y + h.bottom()
            if y > h.y:
                shake = 0.05 * math.sin(t * 50) if 0 <= h.timer < 0.55 else 0.0
                for i, (a, b) in enumerate(((0, 0), (0.24, 0.1), (-0.2, 0.18))):
                    out["cone"].append(rod((h.x + a + shake, y + 1.5, h.z + b), (h.x + a + shake, y + 0.25 * i, h.z + b), 0.20, (170, 224, 255)))
                if h.timer < 0.55:
                    out["rock"].append(placed((h.x, y + 1.7, h.z), (0.8, 0.3, 0.8), (228, 240, 255)))

    def _player(self, out) -> None:
        world, p, t = self.world, self.world.player, self.time
        if p.safe_time > 0 and not world.is_done and int(t * 14) % 2:
            return
        speed = math.hypot(p.vx, p.vz)
        pose = "dance" if world.is_done else "swing" if p.vine else "hurt" if self._hurt < 0.45 else ("run" if speed > 0.8 else "stand") if p.ground else "jump" if p.vy > 0 else "fall"
        place = p.place
        if p.vine:
            place = p.x, p.y - 0.02, p.z + 0.14
        spin = 1 - p.spin / p.SPIN if p.is_spinning else 0.0
        creatures.monkey(out, place, p.heading, pose, t, p.stride, speed, max(spin, 0.001) if p.is_spinning else 0.0)

    def _blobs(self) -> list:
        """A dark spot under everybody, to see where one will land."""
        world, p = self.world, self.world.player
        found = []

        def under(x: float, y: float, z: float, size: float, deep: float) -> None:
            tops = [s.y for s in world.stage.solids if s.is_there and abs(x - s.x) < s.w / 2 + 0.1 and abs(z - s.z) < s.l / 2 + 0.1 and s.y < y + 0.4]
            if tops:
                far = y - max(tops)
                found.append(placed((x, max(tops) + 0.025, z), (size, 1, size), (0, 0, 0), max(0.12, deep - far * 0.04)))

        under(p.x, p.y, p.z, 0.36, 0.50)
        for f in world.stage.foes:
            if f.state != "gone" and p.z - 30 < f.z < p.z + 8:
                under(f.x, f.y, f.z, f.species.radius * 0.8, 0.32)
        return found
