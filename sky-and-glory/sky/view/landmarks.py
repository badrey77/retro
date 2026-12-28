"""What stands on the ground and floats on the sea."""
from __future__ import annotations

import math
from random import Random

from pygame import Vector3

from ..history.atlas import CLIFFS
from ..flight import Battle, Site
from .chart import Ground
from .mesh import MeshBuilder
from .stage import HOME, Mesh, Stage, flatten, placed

BLACK_STEEL = (48, 50, 56)
BRICK, SLATE, CREAM, STEEL, CHALK = (150, 92, 74), (86, 90, 100), (206, 196, 172), (92, 98, 106), (240, 240, 232)


def ship_mesh() -> MeshBuilder:
    m = MeshBuilder()
    m.prism([(-24, -1, -5), (18, -1, -5), (30, -1, 0), (18, -1, 5), (-24, -1, 5)], [(-26, 5, -5.5), (20, 5, -5.5), (34, 6, 0), (20, 5, 5.5), (-26, 5, 5.5)], (62, 60, 66), top_color=(140, 110, 82))
    m.box((-12, 5, -4), (0, 10, 4), CREAM)
    m.box((-9, 10, -3), (-2, 13, 3), (150, 116, 80))
    m.cone((-6, 12, 0), (-6.5, 20, 0), 1.7, 1.5, (40, 40, 44), sides=8)
    for x in (-19, 10):
        m.cone((x, 5, 0), (x, 21, 0), 0.4, 0.25, (120, 92, 64), sides=5)
    m.box((3, 5, -3), (8, 6.4, 3), STEEL)
    m.box((12, 5, -3), (17, 6.4, 3), STEEL)
    return m


def warship_mesh(length: float, turrets: tuple[float, ...], has_big_guns: bool) -> MeshBuilder:
    """Low, long and grey; one unit of the drawing is one metre."""
    m, half, wide, k = MeshBuilder(), length / 2, length * 0.062, length / 100
    hull, deck, tower = (112, 120, 126), (134, 124, 108), (136, 144, 150)
    foot = [(-half, -1, -wide), (half * 0.45, -1, -wide), (half * 0.95, -1, 0), (half * 0.45, -1, wide), (-half, -1, wide)]
    top = [(-half * 1.02, 4 + k * 2, -wide), (half * 0.45, 4 + k * 2, -wide), (half * 1.05, 6 + k * 3, 0), (half * 0.45, 4 + k * 2, wide), (-half * 1.02, 4 + k * 2, wide)]
    m.prism(foot, top, hull, top_color=deck)
    y = 4 + k * 2
    m.box((-half * 0.25, y, -wide * 0.6), (half * 0.30, y + 4 + k * 2, wide * 0.6), tower)
    m.box((half * 0.12, y + 4 + k * 2, -wide * 0.4), (half * 0.27, y + 8 + k * 7, wide * 0.4), tower, narrower=0.4 * k)
    m.cone((half * 0.17, y + 8 + k * 7, 0), (half * 0.17, y + 14 + k * 11, 0), 0.5 * k, 0.2 * k, hull, sides=5)
    for x in ((-0.08,) if has_big_guns else (-0.02, -0.20)):
        m.cone((half * x, y + 4, 0), (half * x - 1.5 * k, y + 9 + k * 5, 0), 2.4 + k * 1.2, 2.0 + k, (92, 98, 104), sides=9)
    for x in turrets:
        way = 1 if x > 0 else -1
        r = wide * (0.62 if has_big_guns else 0.42)
        m.cone((half * x, y, 0), (half * x, y + 2.2 + k * 1.2, 0), r, r * 0.9, tower, sides=8)
        for z in (-0.3, 0, 0.3) if has_big_guns else (0,):
            m.cone((half * x + way * r * 0.7, y + 1.4 + k * 0.7, z * r), (half * x + way * r * 2.4, y + 2 + k * 0.9, z * r), 0.35 + 0.15 * k, 0.3 + 0.1 * k, hull, sides=5)
    return m


def landing_mesh() -> MeshBuilder:
    m = MeshBuilder()
    grey = (120, 130, 138)
    m.prism([(-13, -1, -3), (12, -1, -3), (12, -1, 3), (-13, -1, 3)], [(-13, 3, -3.4), (13, 3, -3.4), (13, 3, 3.4), (-13, 3, 3.4)], grey, top_color=(92, 84, 72))
    m.box((-12, 3, -3), (-6, 5.5, 3), (140, 148, 154))
    m.prism([(12, 0, -3), (12.5, 0, -3), (12.5, 0, 3), (12, 0, 3)], [(14, 4.4, -3), (14.5, 4.4, -3), (14.5, 4.4, 3), (14, 4.4, 3)], grey)
    for x in (-3, 2, 7):
        m.box((x - 1.4, 3, -1.6), (x + 1.4, 4.4, 1.6), (92, 104, 72))
    return m


def hut_mesh() -> MeshBuilder:
    m = MeshBuilder()
    m.box((-14, 0, -7), (14, 6, 7), (156, 148, 132))
    m.prism([(-15, 6, -8), (15, 6, -8), (15, 6, 8), (-15, 6, 8)], [(-15, 9.5, -0.3), (15, 9.5, -0.3), (15, 9.5, 0.3), (-15, 9.5, 0.3)], (92, 100, 78))
    for x in (-9, 0, 9):
        m.box((x - 1.6, 2, -7.2), (x + 1.6, 4.4, 7.2), (60, 66, 72))
    return m


def dish_mesh() -> MeshBuilder:
    """A Wuerzburg-Riese: a lattice bowl of seven and a half metres."""
    m = MeshBuilder()
    m.cone((0, 0, 0), (0, 4, 0), 2.6, 1.8, (128, 124, 112), sides=8)
    ring = [(math.cos(i * math.tau / 14), math.sin(i * math.tau / 14)) for i in range(14)]
    for r0, x0, r1, x1 in ((0.4, 0.2, 2.6, 0.7), (2.6, 0.7, 3.9, 1.7)):
        for (ay, az), (by, bz) in zip(ring, ring[1:] + ring[:1]):
            m.face([(x0, 7 + ay * r0, az * r0), (x0, 7 + by * r0, bz * r0), (x1, 7 + by * r1, bz * r1), (x1, 7 + ay * r1, az * r1)], (150, 156, 160), inside=(6, 7, 0))
            m.face([(x0 - 0.1, 7 + ay * r0, az * r0), (x0 - 0.1, 7 + by * r0, bz * r0), (x1 - 0.1, 7 + by * r1, bz * r1), (x1 - 0.1, 7 + ay * r1, az * r1)], (108, 114, 120), inside=(-6, 7, 0))
    m.cone((0.3, 7, 0), (2.4, 7, 0), 0.12, 0.10, STEEL, sides=5)
    m.box((-2.4, 4, -1.2), (0, 7.2, 1.2), (118, 122, 118))
    return m


def gun_mesh() -> MeshBuilder:
    m = MeshBuilder()
    for i in range(10):    # sandbags around it
        a = i * math.tau / 10
        x, z = math.cos(a) * 4.6, math.sin(a) * 4.6
        m.box((x - 1.4, 0, z - 1.4), (x + 1.4, 1.5, z + 1.4), (172, 152, 112))
    m.cone((0, 0, 0), (0, 1.6, 0), 1.2, 0.8, STEEL, sides=7)
    for z in (-0.6, 0.6):
        m.cone((0, 1.6, z), (3.2, 4.4, z), 0.16, 0.12, BLACK_STEEL, sides=5)
    return m


SITES = {"hut": hut_mesh, "mast": lambda: mast_mesh(), "dish": dish_mesh, "flak": gun_mesh, "landing": landing_mesh, "freighter": lambda: ship_mesh(),
         "destroyer": lambda: warship_mesh(98, (0.72, 0.52, -0.55, -0.78), False), "capital": lambda: warship_mesh(232, (0.62, 0.42, -0.62), True)}


def wake_mesh() -> MeshBuilder:
    m = MeshBuilder()
    m.face([(32, 0.3, 0), (-24, 0.3, -9), (-130, 0.3, -22), (-150, 0.3, 0), (-130, 0.3, 22), (-24, 0.3, 9)], (255, 255, 255), 1, 0.4)
    return m


def hangar_mesh() -> MeshBuilder:
    m = MeshBuilder()
    m.box((-34, 0, -22), (34, 9, 22), BRICK)
    ring = [(9 + 7 * math.sin(a), 22 * math.cos(a)) for a in (i * math.pi / 6 for i in range(7))]
    for (y0, z0), (y1, z1) in zip(ring, ring[1:]):
        m.face([(-34, y0, z0), (34, y0, z0), (34, y1, z1), (-34, y1, z1)], (82, 98, 72))
    for x in (-34.2, 34.2):
        m.face([(x, y, z) for y, z in ring], (70, 84, 64), inside=(0, 5, 0))
        m.face([(x * 1.002, 0, -17), (x * 1.002, 0, 17), (x * 1.002, 9, 17), (x * 1.002, 9, -17)], (52, 54, 60), inside=(0, 4, 0))
    return m


def house_mesh() -> MeshBuilder:
    """One unit long, wide and high."""
    m = MeshBuilder()
    m.box((-0.5, 0, -0.5), (0.5, 0.75, 0.5), (255, 255, 255), 1)
    m.prism([(-0.5, 0.75, -0.5), (0.5, 0.75, -0.5), (0.5, 0.75, 0.5), (-0.5, 0.75, 0.5)], [(-0.5, 1.0, -0.02), (0.5, 1.0, -0.02), (0.5, 1.0, 0.02), (-0.5, 1.0, 0.02)], SLATE)
    return m


def mast_mesh() -> MeshBuilder:
    """A steel tower of the Chain Home radar, about 110 metres high."""
    m = MeshBuilder()
    for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        m.cone((x * 7, 0, z * 7), (x * 1.5, 110, z * 1.5), 0.8, 0.5, STEEL, sides=4)
    for i, y in enumerate((18, 36, 54, 72, 90)):
        w = 7 - 5.5 * y / 110
        m.box((-w, y, -w), (w, y + 1.2, w), STEEL)
    for y in (40, 72, 104):
        m.box((-0.8, y, -11), (0.8, y + 1.2, 11), STEEL)
    return m


def balloon_mesh() -> MeshBuilder:
    m = MeshBuilder()
    m.blob((0, 0, 0), 6, (186, 192, 198), squash=1.0)
    m.cone((0, 0, 0), (-15, 1, 0), 5.8, 1.5, (176, 182, 190), sides=9)
    m.blob((4, 0, 0), 5.4, (192, 198, 204))
    for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6):
        y, z = math.sin(a), math.cos(a)
        m.prism([(-8, y * 4 + 0.3, z * 4 - 0.3), (-17, y * 8 + 0.3, z * 8 - 0.3), (-15, y * 2 + 0.3, z * 2 - 0.3)], [(-8, y * 4 - 0.3, z * 4 + 0.3), (-17, y * 8 - 0.3, z * 8 + 0.3), (-15, y * 2 - 0.3, z * 2 + 0.3)], (168, 174, 182))
    return m


def bridge_mesh() -> MeshBuilder:
    """Tower Bridge, across the river along z."""
    m = MeshBuilder()
    for z in (-40, 40):
        m.box((-10, 0, z - 10), (10, 52, z + 10), CREAM)
        m.prism([(-10, 52, z - 10), (10, 52, z - 10), (10, 52, z + 10), (-10, 52, z + 10)], [(-1, 72, z - 1), (1, 72, z - 1), (1, 72, z + 1), (-1, 72, z + 1)], SLATE)
        for x in (-9, 9):
            for w in (-9, 9):
                m.cone((x, 48, z + w), (x, 63, z + w), 2, 0, SLATE, sides=6)
    m.box((-6, 8, -150), (6, 11, 150), (110, 130, 150))
    for x in (-6, 5):
        m.box((x, 42, -32), (x + 1.5, 46, 32), (120, 144, 166))
    return m


def cathedral_mesh() -> MeshBuilder:
    """St Paul's."""
    m = MeshBuilder()
    m.box((-18, 0, -78), (18, 30, 78), CREAM)
    m.box((-38, 0, -14), (38, 30, 14), CREAM)
    m.cone((0, 30, 0), (0, 64, 0), 18, 17, CREAM, sides=14)
    m.blob((0, 64, 0), 17, (128, 142, 146), detail=1)
    m.cone((0, 78, 0), (0, 108, 0), 3.2, 0.4, CREAM, sides=6)
    for x in (-15, 15):
        m.cone((x, 30, -72), (x, 66, -72), 5, 1, CREAM, sides=8)
    return m


def clock_mesh() -> MeshBuilder:
    """The Palace of Westminster with its clock tower."""
    m = MeshBuilder()
    m.box((-120, 0, -20), (110, 24, 20), CREAM)
    m.box((112, 0, -7), (126, 74, 7), CREAM)
    m.prism([(112, 74, -7), (126, 74, -7), (126, 74, 7), (112, 74, 7)], [(118, 96, -1), (120, 96, -1), (120, 96, 1), (118, 96, 1)], SLATE)
    m.box((-122, 0, -12), (-98, 82, 12), CREAM)
    return m


def cliff_mesh(battle: Battle) -> MeshBuilder:
    """The white cliffs: chalk towards the sea, a slope of grass towards the land."""
    m, rng = MeshBuilder(), Random(4)
    for line in CLIFFS:
        spots = [Vector3(x, 0, z) for x, z in (battle.chart.at(*p) for p in line)]
        if max(spots[0].x, spots[0].z, key=abs) > 60000:
            continue
        points = []
        for a, b in zip(spots, spots[1:]):
            steps = max(2, int(a.distance_to(b) / 170))
            points += [a + (b - a) * (i / steps) + Vector3(rng.uniform(-25, 25), 0, rng.uniform(-25, 25)) for i in range(steps)]
        points.append(spots[-1])
        way = (points[-1] - points[0]).normalize()
        inland = way.cross(Vector3(0, 1, 0)) * -1
        if inland.x < 0 and line[0][1] < 1.5 or inland.z < 0 < line[0][1] - 1.5:
            inland = -inland
        heights = [rng.uniform(62, 105) * min(1.0, 0.25 + 1.6 * math.sin(math.pi * i / (len(points) - 1))) for i in range(len(points))]
        for a, b, ha, hb in zip(points, points[1:], heights, heights[1:]):
            up_a, up_b = Vector3(0, ha, 0), Vector3(0, hb, 0)
            m.face([a, b, b + up_b + inland * 14, a + up_a + inland * 14], CHALK, inside=(a + b) / 2 + inland * 400)
            m.face([a + up_a + inland * 14, b + up_b + inland * 14, b + inland * 850, a + inland * 850], (126, 158, 84))
    return m


class Landmarks:
    """Everything on the ground of one battle."""

    def __init__(self, battle: Battle, stage: Stage, ground: Ground) -> None:
        self._battle, rng, at = battle, Random(11), battle.chart.at
        self._still: list[Mesh] = []
        self.ships: list[Vector3] = []
        self._wakes = self._fleet = None
        self._ship_way = Vector3(0.45, 0, 0.9).normalize() * -1

        def put(builder: MeshBuilder, instances: list[tuple]) -> None:
            if instances:
                mesh = Mesh(stage, builder)
                mesh.place(flatten(instances))
                self._still.append(mesh)

        kind = battle.mission.target_kind
        cliffs = cliff_mesh(battle)
        if cliffs.count:
            mesh = Mesh(stage, cliffs)
            mesh.place(HOME)
            self._still.append(mesh)
        fields = [spot for name, spot in battle.chart.airfields().items()]
        put(hangar_mesh(), [turned(Vector3(x - 330, 0, z + i * 75 - 110), 0.0) for x, z in fields for i in range(4)])
        put(house_mesh(), [turned(Vector3(x - 420 + rng.uniform(-40, 40), 0, z + rng.uniform(-220, 220)), rng.choice((0, 1.57)), (rng.uniform(16, 40), 8, 11), CREAM)
                           for x, z in fields for _ in range(12)])
        self._sites = {name: Mesh(stage, SITES[name]()) for name in {site.kind_name for site in battle.sites}}
        self._site_wakes = Mesh(stage, wake_mesh())
        radar = [at(50.829, -0.500), at(51.128, 1.335), at(50.948, 0.700)]    # Poling, Swingate near Dover and Rye
        put(mast_mesh(), [turned(Vector3(x, 0, z + i * 62), 0.3) for x, z in radar if max(abs(x), abs(z)) < 40000 and not (battle.sites and math.hypot(x, z) < 900) for i in range(4)])
        if kind == "convoy":
            across = self._ship_way.cross(Vector3(0, 1, 0))
            self.ships = [self._ship_way * ((i // 2 - 6) * -270 + rng.uniform(-40, 40)) + across * ((i % 2 - 0.5) * 420 + rng.uniform(-30, 30)) for i in range(25)]
            self._fleet, self._wakes = Mesh(stage, ship_mesh()), Mesh(stage, wake_mesh())
        else:
            houses = []
            for town, (x, z) in battle.chart.towns():
                if math.hypot(x, z) > 11000:
                    continue
                for _ in range(620 if town.name == "London" else 130):
                    spread = 3300 if town.name == "London" else town.radius * 0.8
                    hx, hz = (rng.gauss(0, spread), rng.gauss(0, spread)) if town.name == "London" else (x + rng.gauss(0, spread), z + rng.gauss(0, spread))
                    if battle.sites and math.hypot(hx, hz) < 600:
                        continue
                    if ground.is_land(hx, hz) and ground.is_land(hx + 40, hz) and ground.is_land(hx, hz + 40):
                        size = rng.uniform(26, 80), rng.uniform(12, 24), rng.uniform(16, 32)
                        houses.append(turned(Vector3(hx, 0, hz), -0.35 + rng.choice((0, 1.57)), size, rng.choice(((168, 112, 90), (150, 104, 86), (178, 160, 136), (134, 126, 120)))))
            put(house_mesh(), houses)
        if kind == "docks":
            for builder, spot, angle in ((bridge_mesh(), (51.5055, -0.0754), 1.75), (cathedral_mesh(), (51.5138, -0.0984), 0.0), (clock_mesh(), (51.4995, -0.1246), 0.0)):
                x, z = at(*spot)
                put(builder, [turned(Vector3(x, 0, z), angle, (1.6, 1.6, 1.6))])
            put(balloon_mesh(), [turned(Vector3(rng.uniform(-3500, 3500), rng.uniform(900, 1500), rng.uniform(-5200, 3200)), 0.8, (1.6, 1.6, 1.6)) for _ in range(34)])

    @staticmethod
    def _site_place(site: Site) -> tuple:
        """Ships that are hit roll over and sink, masts fall, and buildings are flattened."""
        t, moves = site.since, site.velocity.length_squared() > 0
        angle = math.atan2(site.velocity.z, site.velocity.x) if moves else 0.35
        if t <= 0:
            return turned(site.place, angle)
        if site.kind.is_ship:
            roll, down = min(1.15, t * 0.09), t * 0.55
            c, s = math.cos(angle), math.sin(angle)
            forward = Vector3(c, -min(0.30, t * 0.022), s).normalize()
            side = Vector3(-s, 0, c)
            right = (side * math.cos(roll) + Vector3(0, -math.sin(roll), 0)).normalize()
            up = right.cross(forward)
            return placed(site.place - Vector3(0, down, 0), forward, up, up.cross(forward) * -1)
        if site.kind_name == "mast":
            fall = min(1.5, 0.5 * t * t)
            return placed(site.place, (math.cos(fall), -math.sin(fall), 0), (math.sin(fall), math.cos(fall), 0), (0, 0, 1))
        return turned(site.place, angle, (1.05, 0.22, 1.05))

    def draw(self) -> None:
        for name, mesh in self._sites.items():
            mesh.draw_at(flatten(self._site_place(s) for s in self._battle.sites if s.kind_name == name and not (s.kind.is_ship and s.since > 45)))
        for mesh in self._still:
            mesh.draw()
        if self._fleet:
            moved = self._ship_way * self._battle.time * 4.0
            self._fleet.draw_at(flatten(turned(ship + moved, math.atan2(self._ship_way.z, self._ship_way.x)) for ship in self.ships))

    def draw_wakes(self) -> None:
        sizes = {"landing": 0.45, "freighter": 0.8, "destroyer": 1.6, "capital": 3.4}
        self._site_wakes.draw_at(flatten(turned(s.place, math.atan2(s.velocity.z, s.velocity.x), (n := sizes[s.kind_name], 1, n), (255, 255, 255), 0.35)
                                         for s in self._battle.sites if s.kind.is_ship and s.is_flying))
        if self._wakes:
            moved = self._ship_way * self._battle.time * 4.0
            angle = math.atan2(self._ship_way.z, self._ship_way.x)
            self._wakes.draw_at(flatten(turned(ship + moved, angle, (1, 1, 1), (255, 255, 255), 0.35) for ship in self.ships))

    def nearest_ship(self, place: Vector3) -> Vector3 | None:
        moved = self._ship_way * self._battle.time * 4.0
        near = [ship + moved for ship in self.ships if (ship + moved).distance_to(place) < 75]
        return near[0] if near else None


def turned(place: Vector3, angle: float, size: tuple[float, float, float] = (1, 1, 1), color=(255, 255, 255), opacity: float = 1.0) -> tuple:
    c, s = math.cos(angle), math.sin(angle)
    return placed(place, (c * size[0], 0, s * size[0]), (0, size[1], 0), (-s * size[2], 0, c * size[2]), color, opacity)
