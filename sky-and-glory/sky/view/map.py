"""The map of the pilot. North is always at the top, on the small one and on the large one."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame
from pygame import Rect, Surface, Vector3

from ..flight import Aircraft, Battle, Site
from ..history import Chart, Side
from ..history.atlas import AIRFIELDS, DOCKS, RIVERS, SHAPES, TOWNS
from ..ui import INK, draw_text, font

SEA, LAND, COAST, BUILT = (158, 194, 212), (224, 216, 184), (112, 104, 80), (200, 172, 146)
DARK, FIELD = (30, 34, 42), (52, 92, 150)
ENEMY, FRIEND, GOLD, NORTH = (212, 44, 30), (28, 104, 200), (255, 206, 50), (255, 92, 72)
WINDS = "N", "NE", "E", "SE", "S", "SW", "W", "NW"
WIDE_NAMES = (("ENGLAND", 51.17, 0.42), ("FRANCE", 50.62, 1.95), ("Strait of Dover", 51.00, 1.47), ("English Channel", 50.55, 0.55),
              ("English Channel", 50.60, -0.55), ("Thames Estuary", 51.52, 0.98), ("North Sea", 51.65, 1.90))


def course(way: Vector3) -> float:
    """Degrees from north, clockwise."""
    return math.degrees(math.atan2(way.z, way.x)) % 360


def wind(degrees: float) -> str:
    return WINDS[round(degrees / 45) % 8]


def far(metres: float, side: Side) -> str:
    return f"{metres / 1609.34:.1f} mi" if side is Side.RAF else f"{metres / 1000:.1f} km"


class Sheet:
    """A square piece of the map: metres north and east become points of a picture."""

    def __init__(self, chart: Chart, north: float, east: float, span: float, pixels: int) -> None:
        self.chart, self.north, self.east, self.span, self.pixels = chart, north, east, span, pixels
        self.image = self._paint()

    def at(self, north: float, east: float, size: float | None = None) -> tuple[float, float]:
        size = size or self.pixels
        return ((east - self.east) / self.span + 0.5) * size, (0.5 - (north - self.north) / self.span) * size

    def _paint(self) -> Surface:
        n = self.pixels * 2    # drawn twice as large, for smooth edges
        scale, at = n / self.span, self.chart.at
        image = Surface((n, n))
        image.fill(SEA)
        def spots(points) -> list[tuple[float, float]]:
            return [self.at(*at(*p[:2]), n) for p in points]
        for shape in SHAPES:
            pygame.draw.polygon(image, LAND, spots(shape))
        for shape in SHAPES:
            pygame.draw.lines(image, COAST, True, spots(shape), 4)
        for town in TOWNS:
            pygame.draw.circle(image, BUILT, self.at(*at(town.latitude, town.longitude), n), max(5, town.radius * scale))
        for river in RIVERS:
            points = spots(river)
            for a, b, (_, _, width) in zip(points, points[1:], river):
                wide = max(3, round(width * scale))
                pygame.draw.line(image, SEA, a, b, wide)
                pygame.draw.circle(image, SEA, b, wide / 2)
        for dock in DOCKS:
            pygame.draw.polygon(image, SEA, spots(dock))
        for spot in AIRFIELDS.values():
            pygame.draw.circle(image, FIELD, self.at(*at(*spot), n), 11, 4)
        return pygame.transform.smoothscale(image, (self.pixels, self.pixels))


@lru_cache(maxsize=4)
def wide_sheet(latitude: float, longitude: float) -> Sheet:
    """Everything around a battle, for the small map."""
    return Sheet(Chart(latitude, longitude), 0, 0, 1250 * MiniMap.SCALE, 1250)


def draw_craft(target: Surface, x: float, y: float, forward: Vector3, r: float, color) -> None:
    length = math.hypot(forward.x, forward.z) or 1.0
    ex, ey = (forward.z / length, -forward.x / length) if length > 1e-6 else (0.0, -1.0)
    points = [(x + ex * a * r - ey * b * r, y + ey * a * r + ex * b * r) for a, b in ((1.3, 0), (-0.9, 0.85), (-0.4, 0), (-0.9, -0.85))]
    pygame.draw.polygon(target, color, points)
    pygame.draw.polygon(target, DARK, points, 1)


def draw_goal(target: Surface, x: float, y: float, r: float = 8) -> None:
    points = (x, y - r), (x + r, y), (x, y + r), (x - r, y)
    pygame.draw.polygon(target, GOLD, points)
    pygame.draw.polygon(target, DARK, points, 2)


def draw_site(target: Surface, x: float, y: float, r: float, color) -> None:
    box = Rect(round(x - r), round(y - r), round(2 * r), round(2 * r))
    pygame.draw.rect(target, color, box)
    pygame.draw.rect(target, DARK, box, 1)


def draw_north(target: Surface, x: float, y: float, r: float) -> None:
    """A needle that points up, with the letter above it."""
    pygame.draw.polygon(target, NORTH, ((x, y - r), (x + r * 0.42, y + r * 0.7), (x, y + r * 0.35)))
    pygame.draw.polygon(target, INK, ((x, y - r), (x - r * 0.42, y + r * 0.7), (x, y + r * 0.35)))
    pygame.draw.polygon(target, DARK, ((x, y - r), (x + r * 0.42, y + r * 0.7), (x, y + r * 0.35), (x - r * 0.42, y + r * 0.7)), 2)
    draw_text(target, "N", (x, y - r - 2), max(20, round(r * 0.95)), NORTH, "midbottom", bold=True, shadow=True)


class Marks:
    """What the pilot knows about: fighters that are near, bombers and targets everywhere."""

    def __init__(self, battle: Battle, sees: float) -> None:
        player = battle.player
        near = [a for a in battle.aircraft if a.is_flying and a is not player and (a in battle.protected or a.place.distance_to(player.place) < sees)]
        self.aircraft: list[tuple[Aircraft, tuple]] = [(a, self._color(battle, a)) for a in near]
        self.sites: list[tuple[Site, tuple]] = [(s, self._color(battle, s)) for s in battle.sites if s.is_flying]

    @staticmethod
    def _color(battle: Battle, thing: Aircraft | Site) -> tuple[int, int, int]:
        return FRIEND if thing.side is battle.player.side else ENEMY


class MiniMap:
    """A round window that moves with the aircraft."""

    SCALE = 80.0      # metres in a pixel
    RADIUS = 92
    CENTRE = 1150, 236

    def __init__(self, battle: Battle, is_open: bool = True) -> None:
        self._battle, self.is_open = battle, is_open
        self._sheet = wide_sheet(*battle.mission.target)
        size = 2 * self.RADIUS
        self._mask = Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(self._mask, (255, 255, 255, 225), (self.RADIUS, self.RADIUS), self.RADIUS)

    def toggle(self) -> bool:
        self.is_open = not self.is_open
        return self.is_open

    def draw(self, target: Surface, key: str, sees: float, aimed: Aircraft | Site | None) -> None:
        if not self.is_open:
            draw_text(target, f"{key}: map", (1256, 120), 15, INK, "topright", bold=True, shadow=True)
            return
        battle, player, r = self._battle, self._battle.player, self.RADIUS
        image = Surface((2 * r, 2 * r), pygame.SRCALPHA)
        image.fill(SEA)
        x, y = self._sheet.at(player.place.x, player.place.z)
        image.blit(self._sheet.image, (round(r - x), round(r - y)))
        image.blit(self._mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        cx, cy = self.CENTRE
        target.blit(image, (cx - r, cy - r))
        pygame.draw.circle(target, DARK, (cx, cy), r + 3, 5)
        pygame.draw.circle(target, INK, (cx, cy), r + 1, 1)
        marks = Marks(battle, sees)
        for site, color in marks.sites:
            dx, dy, is_inside = self._spot(site.place)
            if is_inside:
                draw_site(target, cx + dx, cy + dy, 3, color)
        nearest = min((a for a in battle.protected if a.is_flying), key=lambda a: a.place.distance_to(player.place), default=None)
        for craft, color in marks.aircraft:
            dx, dy, is_inside = self._spot(craft.place)
            if is_inside or craft is nearest:    # the way to the bombers stays visible at the edge
                draw_craft(target, cx + dx, cy + dy, craft.forward, 7 if craft.plane.is_bomber else 5.5, color)
        if battle.mission.goal.kind != "shoot" or battle.protected:
            dx, dy, _ = self._spot(battle.target)
            draw_goal(target, cx + dx, cy + dy, 7)
        if aimed and aimed.is_flying:
            dx, dy, is_inside = self._spot(aimed.place)
            if is_inside:
                pygame.draw.circle(target, DARK, (cx + dx, cy + dy), 11, 2)
        draw_craft(target, cx, cy, player.forward, 10, GOLD)
        for name, dx, dy in (("E", 1, 0), ("S", 0, 1), ("W", -1, 0)):
            pygame.draw.circle(target, DARK, (cx + dx * (r + 1), cy + dy * (r + 1)), 10)
            draw_text(target, name, (cx + dx * (r + 1), cy + dy * (r + 1)), 14, INK, "center", bold=True)
        pygame.draw.circle(target, NORTH, (cx, cy - r - 1), 13)
        pygame.draw.circle(target, DARK, (cx, cy - r - 1), 13, 2)
        draw_text(target, "N", (cx, cy - r - 1), 19, (255, 255, 255), "center", bold=True)
        draw_text(target, f"{key}: large map", (cx, cy + r + 14), 14, INK, "midtop", shadow=True)

    def _spot(self, place: Vector3) -> tuple[float, float, bool]:
        """From the middle of the window; at its edge if the place is farther away."""
        player = self._battle.player
        dx, dy = (place.z - player.place.z) / self.SCALE, (player.place.x - place.x) / self.SCALE
        away, most = math.hypot(dx, dy), self.RADIUS - 9
        return (dx, dy, True) if away <= most else (dx / away * most, dy / away * most, False)


class LargeMap:
    """The whole battle as it was when the pilot unfolded the map."""

    PIXELS = 620

    def __init__(self, battle: Battle, sees: float) -> None:
        self.battle = battle
        player, goal = battle.player.place, battle.target
        places = [player, goal] + [a.place for a in battle.protected if a.is_flying]
        norths, easts = [p.x for p in places], [p.z for p in places]
        span = max(46_000.0, 1.5 * max(max(norths) - min(norths), max(easts) - min(easts)))
        self.sheet = Sheet(battle.chart, (max(norths) + min(norths)) / 2, (max(easts) + min(easts)) / 2, span, self.PIXELS)
        self.image = self.sheet.image
        self._taken: list[Rect] = []
        self._draw_marks(sees)
        self._draw_names()

    # --- in words ---

    @property
    def to_goal(self) -> tuple[float, float]:
        """Distance in metres and course in degrees."""
        way = self.battle.target - self.battle.player.place
        return math.hypot(way.x, way.z), course(way)

    @property
    def turn(self) -> float:
        """Degrees to the target, to the right if positive."""
        return (self.to_goal[1] - course(self.battle.player.forward) + 180) % 360 - 180

    @property
    def whereabouts(self) -> str:
        """In relation to the nearest town."""
        battle, place = self.battle, self.battle.player.place
        def way(town) -> Vector3:
            north, east = battle.chart.at(town.latitude, town.longitude)
            return Vector3(place.x - north, 0, place.z - east)
        town = min(TOWNS, key=lambda t: way(t).length())
        distance = way(town).length()
        return f"over {town.name}" if distance < town.radius + 600 else f"{far(distance, battle.player.side)} {wind(course(way(town)))} of {town.name}"

    # --- on paper ---

    def _draw_marks(self, sees: float) -> None:
        battle, player, image = self.battle, self.battle.player, self.image
        at = lambda place: self.sheet.at(place.x, place.z)
        a, b = Vector3(*at(player.place), 0), Vector3(*at(battle.target), 0)
        length = (b - a).length()
        for i in range(int(length / 14)):    # the way to the target
            p, q = a.lerp(b, i * 14 / length), a.lerp(b, (i * 14 + 7) / length)
            pygame.draw.line(image, DARK, p.xy, q.xy, 2)
        marks = Marks(battle, sees)
        for site, color in marks.sites:
            draw_site(image, *at(site.place), 4, color)
        for craft, color in marks.aircraft:
            draw_craft(image, *at(craft.place), craft.forward, 9 if craft.plane.is_bomber else 7, color)
        draw_goal(image, *b.xy, 10)
        draw_craft(image, *a.xy, player.forward, 15, GOLD)
        for spot in (a, b):
            self._taken.append(Rect(0, 0, 36, 36).move(round(spot.x) - 18, round(spot.y) - 18))
        n = self.PIXELS
        self._taken += [Rect(n - 90, 0, 90, 118), Rect(0, n - 58, 210, 58)]    # needle and scale
        self._name("You", a.x, a.y, 17, DARK, 18, True)
        name = battle.mission.target_name.removeprefix("the ")
        self._name(name[0].upper() + name[1:], b.x, b.y, 17, DARK, 19, True)
        pygame.draw.circle(image, (*DARK,), (n - 46, 62), 40)
        draw_north(image, n - 46, 74, 24)
        self._draw_scale()

    def _draw_scale(self) -> None:
        is_raf, n = self.battle.player.side is Side.RAF, self.PIXELS
        unit = 1609.34 if is_raf else 1000.0
        count = next(c for c in (20, 10, 5, 2, 1) if c * unit / self.sheet.span * n < 185)
        wide = count * unit / self.sheet.span * n
        pygame.draw.rect(self.image, DARK, (16, n - 22, wide, 6))
        pygame.draw.rect(self.image, INK, (16 + wide / 2, n - 20, wide / 2 - 2, 2))
        draw_text(self.image, f"{count} {'miles' if is_raf else 'km'}", (16, n - 44), 16, DARK, bold=True)

    def _draw_names(self) -> None:
        at = self.battle.chart.at
        for town in sorted(TOWNS, key=lambda t: -t.radius):
            x, y = self.sheet.at(*at(town.latitude, town.longitude))
            self._name(town.name, x, y, 15 if town.radius < 1600 else 17, DARK, 6)
        for name, spot in AIRFIELDS.items():
            if "airfield" not in name:
                self._name(name, *self.sheet.at(*at(*spot)), 14, FIELD, 8)
        for name, *spot in WIDE_NAMES:
            x, y = self.sheet.at(*at(*spot))
            is_land = name.isupper()
            wide, high = font(22, is_land, not is_land).size(name)
            rect = Rect(round(x - wide / 2), round(y - high / 2), wide, high)
            if self._is_free(rect):
                self._taken.append(rect)
                draw_text(self.image, name, rect.topleft, 22, (146, 134, 100) if is_land else (74, 118, 146), bold=is_land, italic=not is_land)

    def _is_free(self, rect: Rect) -> bool:
        return self.image.get_rect().inflate(-8, -8).contains(rect) and rect.collidelist(self._taken) < 0

    def _name(self, text: str, x: float, y: float, size: int, color, gap: float, is_bold: bool = False) -> None:
        """Beside the spot, where there is room; nowhere if there is none."""
        if not (0 < x < self.PIXELS and 0 < y < self.PIXELS):
            return
        wide, high = font(size, is_bold).size(text)
        for left, top in ((x + gap, y - high / 2), (x - gap - wide, y - high / 2), (x - wide / 2, y - gap - high), (x - wide / 2, y + gap)):
            rect = Rect(round(left), round(top), wide, high)
            if self._is_free(rect):
                self._taken.append(rect)
                draw_text(self.image, text, rect.topleft, size, color, bold=is_bold)
                return
