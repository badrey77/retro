"""The drums as their player sees them, the sticks, and the notes that come flying."""
from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

from ..game.lanes import CRASH, FLOOR, HAT, KICK, LANES, RIDE, SNARE, TOM, Lane
from .mesh import MeshBuilder
from .stage import Mesh, Stage, placed, rod, turned

CHROME, WOOD, SKIN = (205, 212, 224), (214, 168, 104), (226, 170, 134)


@dataclass(frozen=True)
class Pad:
    place: tuple[float, float, float]
    radius: float
    up: tuple[float, float, float]       # towards the player
    far: tuple[float, float, float]      # where its notes come from


PADS = {
    HAT: Pad((-0.80, 0.90, -0.42), 0.19, (0.10, 1, 0.16), (-3.35, 0.95, -5.6)),
    CRASH: Pad((-0.62, 1.30, -0.98), 0.27, (0.16, 1, 0.42), (-1.55, 2.15, -5.6)),
    SNARE: Pad((-0.31, 0.72, -0.26), 0.19, (0.02, 1, 0.12), (-0.85, 0.60, -5.6)),
    TOM: Pad((0.13, 0.90, -0.84), 0.17, (0.0, 1, 0.42), (0.16, 1.10, -5.6)),
    RIDE: Pad((0.74, 1.22, -0.92), 0.30, (-0.18, 1, 0.42), (1.65, 2.15, -5.6)),
    FLOOR: Pad((0.62, 0.70, -0.28), 0.225, (-0.05, 1, 0.12), (0.95, 0.45, -5.6)),
    KICK: Pad((0.145, 0.50, -0.50), 0.19, (0, 1, 0.5), (0.35, 0.15, -5.6)),
}


def _height(lane: Lane) -> float:
    """Of the target over the place of the pad; cymbals hang down at the edge."""
    return 0.02 - 0.12 * PADS[lane].radius if lane.is_cymbal else 0.012


def mixed(a, b, t: float) -> tuple[float, float, float]:
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t


def moved(a, way, far: float) -> tuple[float, float, float]:
    return a[0] + way[0] * far, a[1] + way[1] * far, a[2] + way[2] * far


def _drum(radius: float, depth: float) -> MeshBuilder:
    """Its skin is at a height of zero, the shell hangs below."""
    b, white, shell = MeshBuilder(), (158, 156, 152), (255, 255, 255)
    rim = radius + 0.012
    b.lathe([(0.01, -depth, white), (radius, -depth, white)], 40, shine=0.1)
    b.lathe([(radius, -depth, shell), (radius, 0.0, shell)], 40, tint=1.0, shine=0.9)
    for y in (-depth, -0.030):
        b.lathe([(rim, y, CHROME), (rim + 0.004, y + 0.017, CHROME), (rim, y + 0.034, CHROME), (radius - 0.006, y + 0.034, CHROME)], 40, shine=1.6)
    b.lathe([(radius - 0.006, 0.0, white), (radius * 0.55, 0.0, white), (radius * 0.52, 0.0005, (140, 138, 133)), (0.0, 0.0005, (134, 132, 127))], 40, shine=0.12)
    for i in range(8):
        a = i * math.tau / 8 + 0.2
        x, z = math.cos(a) * (radius + 0.012), math.sin(a) * (radius + 0.012)
        b.box((x - 0.009, -depth + 0.03, z - 0.009), (x + 0.009, 0.0, z + 0.009), CHROME, shine=1.4)
    return b


def _cymbal() -> MeshBuilder:
    """With a radius of one; the bell is at a height of zero."""
    b, rings = MeshBuilder(), []
    for i in range(27):
        r = 1.0 - i * 0.028
        color = (226, 172, 78) if i % 2 else (206, 150, 60)
        rings.append((r, -0.16 * r * r, color))
    b.lathe([*rings, (0.20, 0.0, (240, 190, 96)), (0.13, 0.06, (246, 200, 110)), (0.0, 0.085, (250, 210, 124))], 56, shine=1.5)
    return b


def _gem(is_cymbal: bool) -> MeshBuilder:
    """A note, with a radius of one."""
    b, full, pale = MeshBuilder(), (255, 255, 255), (520, 520, 520)
    if is_cymbal:         # a ring with a dot
        b.lathe([(1.0, -0.05, full), (1.0, 0.05, full), (0.90, 0.10, pale), (0.66, 0.10, full), (0.62, 0.0, full)], 32, 1.0, 1.0)
        b.lathe([(0.32, 0.0, full), (0.26, 0.16, pale), (0.0, 0.20, pale)], 20, 1.0, 1.0)
    else:                 # a puck
        b.lathe([(1.0, -0.12, (120, 120, 120)), (1.0, 0.08, full), (0.92, 0.14, pale), (0.78, 0.14, pale), (0.74, 0.10, (150, 150, 150)), (0.0, 0.12, (215, 215, 215))], 32, 1.0, 1.0)
    return b


class Kit:
    HOVER = 0.15

    def __init__(self, stage: Stage) -> None:
        self._stage = stage
        self._drums = {lane: Mesh(stage, _drum(PADS[lane].radius, depth)) for lane, depth in ((SNARE, 0.15), (TOM, 0.24), (FLOOR, 0.42))}
        self._bass = Mesh(stage, _drum(0.29, 0.40))
        self._cymbal = Mesh(stage, _cymbal())
        self._puck, self._ring = Mesh(stage, _gem(False)), Mesh(stage, _gem(True))
        self.rod, self.ball, self.box = self._basics(stage)
        flat = MeshBuilder()
        flat.lathe([(1.06, 0.0, (255, 255, 255)), (0.95, 0.0, (255, 255, 255))], 48, 1.0, 1.0)
        self._circle = Mesh(stage, flat)
        self._sticks = Sticks()
        self._random = Random(4)
        self._ago = dict.fromkeys(LANES, 9.0)       # seconds since each was struck
        self._waves: list[list] = []                # place, up, radius, colour, age
        self._sparks: list[list] = []               # place, speed, colour, age

    @staticmethod
    def _basics(stage: Stage) -> tuple[Mesh, Mesh, Mesh]:
        white = (255, 255, 255)
        rod_shape, ball, box = MeshBuilder(), MeshBuilder(), MeshBuilder()
        rod_shape.lathe([(0.0, 0.0, white), (1.0, 0.0, white), (1.0, 1.0, white), (0.0, 1.0, white)], 14, 1.0, shine=0.35)
        ball.ball(white, 1.0, shine=0.3)
        box.box((-0.5, 0, -0.5), (0.5, 1, 0.5), white, 1.0, shine=0.15)
        return Mesh(stage, rod_shape), Mesh(stage, ball), Mesh(stage, box)

    # --- what happens ---

    def strike(self, lane: Lane, is_note: bool, is_perfect: bool = False) -> None:
        """is_note: there was something to hit."""
        self._ago[lane] = 0.0
        self._sticks.strike(lane)
        if not is_note:
            return
        pad = PADS[lane]
        self._waves.append([pad.place, pad.up, pad.radius, lane.color, 0.0])
        for _ in range(12 if is_perfect else 4):
            speed = [self._random.uniform(-1.0, 1.0), self._random.uniform(0.9, 2.6), self._random.uniform(-0.8, 0.8)]
            self._sparks.append([list(pad.place), speed, lane.color, 0.0])

    def use_one_hand(self, is_single: bool) -> None:
        self._sticks.is_single = is_single

    def point_at(self, lane: Lane) -> None:
        """A wave of light, without a stroke."""
        pad = PADS[lane]
        self._waves.append([pad.place, pad.up, pad.radius, lane.color, 0.0])

    def update(self, dt: float, coming: list[Lane]) -> None:
        """coming: the next things to hit, the nearest first."""
        for lane in LANES:
            self._ago[lane] += dt
        self._sticks.update(dt, coming)
        for wave in self._waves:
            wave[4] += dt
        self._waves = [w for w in self._waves if w[4] < 0.35]
        for spark in self._sparks:
            spark[1][1] -= 6.5 * dt
            spark[0] = [p + s * dt for p, s in zip(spark[0], spark[1])]
            spark[3] += dt
        self._sparks = [s for s in self._sparks if s[3] < 0.55]

    @property
    def kick_shake(self) -> float:
        return math.exp(-self._ago[KICK] * 22)

    def _swing(self, lane: Lane) -> tuple[float, float, float]:
        """A cymbal that was struck rocks on its stand."""
        ago, up = self._ago[lane], PADS[lane].up
        far = {HAT: 0.03, CRASH: 0.38, RIDE: 0.10}[lane] * math.exp(-ago * 2.6) * math.sin(ago * 13 + 0.5) if ago < 3 else 0.0
        return up[0] + far * 0.5, up[1], up[2] + far

    # --- pictures ---

    def draw(self, shell: tuple[int, int, int]) -> None:
        rods, balls = [], []
        for lane, mesh in self._drums.items():
            pad = PADS[lane]
            sink = -0.006 * math.exp(-self._ago[lane] * 30)
            mesh.draw([turned(moved(pad.place, pad.up, sink), pad.up, color=shell)])
        self._bass.draw([turned((0.145, 0.32, -0.62), (0, 0.0001, 1), color=shell)])
        cymbals = []
        for lane in (HAT, CRASH, RIDE):
            pad, up = PADS[lane], self._swing(lane)
            r = pad.radius
            cymbals.append(turned(pad.place, up, (r, r, r)))
            foot = pad.place[0] * 1.02, 0.0, pad.place[2] - 0.10
            rods.append(rod(foot, moved(pad.place, pad.up, 0.05), 0.011, CHROME))
            balls.append(placed(moved(pad.place, pad.up, 0.05), 0.016, (30, 30, 34)))
            for k in range(3):
                a = k * math.tau / 3 + 0.4
                rods.append(rod((foot[0], 0.30, foot[2]), (foot[0] + 0.24 * math.cos(a), 0.01, foot[2] + 0.24 * math.sin(a)), 0.009, CHROME))
        hat = PADS[HAT]
        gap = 0.018 + 0.012 * math.exp(-self._ago[HAT] * 9)
        cymbals.append(turned(moved(hat.place, hat.up, -gap - 0.055), (-0.1, -1, -0.16), hat.radius))
        self._cymbal.draw(cymbals)
        tom, floor, snare = (PADS[l].place for l in (TOM, FLOOR, SNARE))
        rods.append(rod((0.145, 0.60, -0.86), (tom[0], tom[1] - 0.2, tom[2] - 0.05), 0.014, CHROME))
        for k in range(3):
            a = k * math.tau / 3 + 0.5
            x, z = math.cos(a), math.sin(a)
            rods.append(rod((floor[0] + 0.245 * x, 0.0, floor[2] + 0.245 * z), (floor[0] + 0.245 * x, floor[1] - 0.12, floor[2] + 0.245 * z), 0.009, CHROME))
            rods.append(rod((snare[0], 0.22, snare[2]), (snare[0] + 0.20 * x, 0.01, snare[2] + 0.20 * z), 0.009, CHROME))
        rods.append(rod((snare[0], 0.18, snare[2]), (snare[0], snare[1] - 0.15, snare[2]), 0.014, CHROME))
        self._sticks.add(rods, balls)
        self.rod.draw(rods)
        self.ball.draw(balls)

    def draw_notes(self, notes, time: float, approach: float, glory: float, lanes=LANES) -> None:
        """All that shines by itself: ways, targets, notes and sparks. notes: (lane, time), the furthest last. lanes: those that are in use."""
        stage = self._stage
        stage.translucent(is_light=True)
        targets, ways = [], []
        for lane in lanes:
            pad = PADS[lane]
            hot = math.exp(-self._ago[lane] * 9)
            if lane is KICK:
                self._bars([(pad.place, lane.color, 0.30 + 0.7 * hot, 1.0)], thin=True)
            else:
                targets.append(turned(moved(pad.place, pad.up, _height(lane)), pad.up, pad.radius * 0.80, lane.color, 0.42 + 0.58 * hot))
            for k in range(6):              # fading into the distance
                ways.append(rod(mixed(pad.place, pad.far, k / 6), mixed(pad.place, pad.far, (k + 1) / 6), 0.004 + 0.002 * k, lane.color, 0.17 * (1 - k / 7)))
        self._circle.draw(targets)
        self._glow_rods(ways)
        for place, up, radius, color, age in self._waves:
            t = age / 0.35
            self._circle.draw([turned(moved(place, up, 0.02 + 0.05 * t), up, radius * (0.8 + 0.75 * t), color, (1 - t) ** 2)])
        stage.translucent()
        pucks, rings, bars = [], [], []
        for lane, at in reversed(notes):
            ahead = (at - time) / approach
            if ahead > 1:
                continue
            pad = PADS[lane]
            place = mixed(pad.place, pad.far, ahead)
            seen = min(1.0, (1 - ahead) * 6) * (1.0 if ahead >= 0 else max(0.0, 1 + ahead * approach / 0.12))
            color = mixed(lane.color, (120, 240, 255), 0.12 * glory)
            size = pad.radius * 0.72
            if lane is KICK:
                bars.append((place, color, seen, 1.0))
            else:
                (rings if lane.is_cymbal else pucks).append(turned(moved(place, pad.up, _height(lane) + 0.01), pad.up, size, color, seen))
        stage.on_top()
        self._bars(bars)
        stage.on_top()          # the foot is under everything else
        self._puck.draw(pucks)
        self._ring.draw(rings)
        stage.translucent(is_light=True)
        self._glow_balls([placed(p, 0.007 * (1 - age / 0.55) + 0.002, color, 1.0) for p, _, color, age in self._sparks])
        stage.opaque()

    def _bars(self, bars, thin: bool = False) -> None:
        """The foot has no round notes but bars."""
        found, half = [], PADS[KICK].radius
        for (x, y, z), color, seen, _ in bars:
            found.append(rod((x - half, y, z), (x + half, y, z), 0.012 if thin else 0.030, color, seen))
        self._glow_rods(found)

    def _glow_rods(self, rods) -> None:
        if not hasattr(self, "_bright_rod"):
            shape = MeshBuilder()
            shape.lathe([(0.0, 0.0, (255,) * 3), (1.0, 0.0, (255,) * 3), (1.0, 1.0, (255,) * 3), (0.0, 1.0, (255,) * 3)], 10, 1.0, 1.0)
            self._bright_rod = Mesh(self._stage, shape)
        self._bright_rod.draw(rods)

    def _glow_balls(self, balls) -> None:
        if not hasattr(self, "_bright_ball"):
            shape = MeshBuilder()
            shape.ball((500, 500, 500), 1.0, 1.0, detail=4)
            self._bright_ball = Mesh(self._stage, shape)
        self._bright_ball.draw(balls)


class Sticks:
    """Two hands. They wait over what comes next, so that a stroke only has to fall."""

    LONG = 0.40

    def __init__(self) -> None:
        self._at = [list(moved(PADS[lane].place, PADS[lane].up, Kit.HOVER)) for lane in (SNARE, FLOOR)]
        self._goal = [SNARE, FLOOR]
        self._ago = [9.0, 9.0]
        self._last = 1
        self.is_single = False             # only the right one plays

    def _choose(self, lane: Lane) -> int:
        """The left hand takes what is on the left, unless it is busy."""
        if self.is_single:
            return 1
        if lane is self._goal[0] and lane is self._goal[1]:
            return 1 - self._last
        usual = 0 if lane in (HAT, CRASH, SNARE) else 1
        if self._ago[usual] < 0.13 and self._ago[1 - usual] > self._ago[usual]:
            return 1 - usual
        return usual

    def strike(self, lane: Lane) -> None:
        if lane is KICK:
            return
        hand = self._choose(lane)
        self._goal[hand], self._ago[hand], self._last = lane, 0.0, hand
        self._at[hand] = list(PADS[lane].place)

    def update(self, dt: float, coming: list[Lane]) -> None:
        taken = set()
        for lane in coming:
            if lane is KICK or len(taken) == 2:
                continue
            hand = 0 if lane in (HAT, CRASH, SNARE) and not self.is_single else 1
            if hand in taken:
                if lane is SNARE and not self.is_single and self._goal[hand] in (HAT, CRASH):      # the other hand helps
                    hand = 1 - hand
                if hand in taken:
                    continue
            taken.add(hand)
            if self._ago[hand] > 0.07:
                self._goal[hand] = lane
        for hand in (0, 1):
            self._ago[hand] += dt
            pad = PADS[self._goal[hand]]
            goal = moved(pad.place, pad.up, Kit.HOVER)
            if self._ago[hand] > 0.03:
                share = 1 - math.exp(-dt * 17)
                self._at[hand] = [a + (b - a) * share for a, b in zip(self._at[hand], goal)]

    def add(self, rods: list, balls: list) -> None:
        for hand, side in ((0, -1), (1, 1))[self.is_single:]:
            tip = self._at[hand]
            shoulder = side * 0.30, 1.02, 0.62
            way = shoulder[0] - tip[0], shoulder[1] - tip[1] - 0.10, shoulder[2] - tip[2]
            long = math.sqrt(sum(w * w for w in way))
            way = way[0] / long, way[1] / long, way[2] / long
            grip, end = moved(tip, way, self.LONG * 0.80), moved(tip, way, self.LONG)
            rods.append(rod(moved(tip, way, 0.05), end, 0.0080, WOOD))
            rods.append(rod(tip, moved(tip, way, 0.05), 0.0055, WOOD))
            balls.append(placed(tip, 0.0085, WOOD))
            balls.append(turned(grip, way, (0.036, 0.050, 0.036), SKIN))
            wrist = moved(grip, way, 0.05)
            elbow = side * 0.46, 0.86, 0.75
            rods.append(rod(wrist, mixed(wrist, elbow, 0.25), 0.030, (24, 24, 30)))       # a sweatband
            rods.append(rod(wrist, elbow, 0.027, SKIN))
