"""Full-screen illustrations: the home screen, the starting grid and the finish."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass
from random import Random

import pygame
from pygame import Rect, Surface, Vector2

from ..track.theme import PlantKind, Theme
from .icons import draw_icon
from .portraits import HelmetStyle, paint_helmet
from .sprites import shade
from .ui import font

SIZE = (1280, 720)
WHITE, GOLD, NIGHT = (248, 248, 244), (255, 200, 60), (20, 22, 34)


def mix(a, b, t: float) -> tuple[int, int, int]:
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


class Canvas:
    """Drawing in screen coordinates on a surface of twice the size, for smooth edges."""

    SCALE = 2

    def __init__(self) -> None:
        self.surface = Surface((SIZE[0] * self.SCALE, SIZE[1] * self.SCALE))

    def finish(self) -> Surface:
        return pygame.transform.smoothscale(self.surface, SIZE)

    def _points(self, points) -> list[Vector2]:
        return [Vector2(p) * self.SCALE for p in points]

    def polygon(self, color, points, opacity: int = 255) -> None:
        points = self._points(points)
        if opacity == 255:
            pygame.draw.polygon(self.surface, color, points)
            return
        xs, ys = [p.x for p in points], [p.y for p in points]
        box = Rect(min(xs), min(ys), max(xs) - min(xs) + 2, max(ys) - min(ys) + 2).clip(self.surface.get_rect())
        if box.w > 0 and box.h > 0:
            layer = Surface(box.size, pygame.SRCALPHA)
            pygame.draw.polygon(layer, (*color, opacity), [p - box.topleft for p in points])
            self.surface.blit(layer, box)

    def ellipse(self, color, centre, rx: float, ry: float, opacity: int = 255) -> None:
        self.polygon(color, [(centre[0] + rx * math.cos(a * math.tau / 48), centre[1] + ry * math.sin(a * math.tau / 48))
                             for a in range(48)], opacity)

    def disc(self, color, centre, radius: float, opacity: int = 255) -> None:
        self.ellipse(color, centre, radius, radius, opacity)

    def line(self, color, a, b, width: float, opacity: int = 255) -> None:
        a, b = Vector2(a), Vector2(b)
        if a != b:
            side = (b - a).normalize().rotate(90) * width / 2
            self.polygon(color, (a - side, b - side, b + side, a + side), opacity)

    def rect(self, color, x, y, w, h, radius: float = 0) -> None:
        s = self.SCALE
        pygame.draw.rect(self.surface, color, (x * s, y * s, w * s, h * s), border_radius=int(radius * s))

    def sky(self, stops, bottom: float = SIZE[1]) -> None:
        """A vertical gradient through evenly spaced colours."""
        height = int(bottom * self.SCALE)
        for y in range(height):
            at = y / height * (len(stops) - 1)
            i = min(int(at), len(stops) - 2)
            pygame.draw.line(self.surface, mix(stops[i], stops[i + 1], at - i), (0, y), (self.surface.get_width(), y))

    def glow(self, color, centre, radius: float, opacity: int = 26, rings: int = 9) -> None:
        for i in range(rings, 0, -1):
            self.disc(color, centre, radius * i / rings, opacity)

    def image(self, image: Surface, centre, width: float, angle: float = 0) -> None:
        factor = width * self.SCALE / image.get_width()
        turned = pygame.transform.rotozoom(image, angle, factor)
        self.surface.blit(turned, turned.get_rect(center=Vector2(centre) * self.SCALE))

    def icon(self, name: str, centre, size: float) -> None:
        box = Rect(0, 0, int(size * self.SCALE), int(size * self.SCALE))
        box.center = Vector2(centre) * self.SCALE
        draw_icon(self.surface, name, box)

    def text(self, text: str, centre, size: int, color) -> None:
        image = font(size * self.SCALE, True).render(text, True, color)
        self.surface.blit(image, image.get_rect(center=Vector2(centre) * self.SCALE))


class CarPortrait:
    """A sports car seen head-on or from behind. Shapes are fractions of its width, measured up from the road."""

    def __init__(self, canvas: Canvas, centre: float, ground: float, width: float, color) -> None:
        self._canvas, self._x, self._y, self._w, self._color = canvas, centre, ground, width, color

    def _at(self, points) -> list[tuple[float, float]]:
        return [(self._x + x * self._w, self._y - y * self._w) for x, y in points]

    def _shape(self, color, *points, opacity: int = 255) -> None:
        self._canvas.polygon(color, self._at(points), opacity)

    def _both(self, color, *points, opacity: int = 255) -> None:
        """The same shape on the left and on the right."""
        for side in (-1, 1):
            self._shape(color, *((x * side, y) for x, y in points), opacity=opacity)

    def _tapered(self, color, *half) -> None:
        """A symmetrical shape, given its right side from bottom to top."""
        self._shape(color, *half, *((-x, y) for x, y in reversed(half)))

    def _base(self) -> None:
        self._canvas.ellipse((0, 0, 0), (self._x, self._y), self._w * 0.56, self._w * 0.055, 110)
        self._both((18, 18, 22), (0.33, 0.0), (0.485, 0.0), (0.495, 0.03), (0.495, 0.20), (0.33, 0.20))
        self._both((44, 46, 54), (0.33, 0.0), (0.35, 0.0), (0.35, 0.18), (0.33, 0.18))

    def _wing(self, y: float) -> None:
        dark = shade(self._color, 0.55)
        self._both(dark, (0.24, y - 0.13), (0.27, y - 0.13), (0.27, y), (0.24, y))
        self._tapered(shade(self._color, 0.75), (0.43, y - 0.005), (0.44, y + 0.035))
        self._tapered(shade(self._color, 1.15), (0.44, y + 0.022), (0.44, y + 0.035))
        self._both(dark, (0.43, y - 0.04), (0.455, y - 0.04), (0.455, y + 0.05), (0.43, y + 0.05))

    def front(self, lights: bool = True) -> None:
        color = self._color
        self._base()
        self._wing(0.40)
        self._tapered(shade(color, 0.62), (0.30, 0.25), (0.265, 0.31), (0.20, 0.415), (0.17, 0.43))
        self._tapered((26, 34, 48), (0.262, 0.27), (0.235, 0.315), (0.185, 0.40))
        self._shape((70, 92, 120), (-0.20, 0.28), (-0.15, 0.395), (-0.07, 0.395), (-0.12, 0.28))
        self._both(shade(color, 0.8), (0.29, 0.30), (0.355, 0.305), (0.36, 0.345), (0.31, 0.345))
        self._tapered(shade(color, 0.70), (0.47, 0.05), (0.505, 0.09), (0.50, 0.20), (0.455, 0.262), (0.36, 0.29), (0.25, 0.30))
        self._tapered(color, (0.49, 0.14), (0.485, 0.20), (0.445, 0.25), (0.35, 0.28), (0.25, 0.29))
        self._both(shade(color, 1.18), (0.36, 0.215), (0.46, 0.215), (0.43, 0.248), (0.36, 0.268))
        self._tapered(shade(color, 1.10), (0.30, 0.15), (0.25, 0.288))
        self._tapered(shade(color, 1.25), (0.255, 0.27), (0.25, 0.288))
        self._both(WHITE, (0.035, 0.15), (0.095, 0.15), (0.078, 0.288), (0.028, 0.288))
        self._both(WHITE, (0.03, 0.415), (0.075, 0.415), (0.07, 0.43), (0.028, 0.43))
        self._tapered(shade(color, 0.42), (0.44, 0.03), (0.49, 0.075), (0.47, 0.13), (0.30, 0.15))
        self._tapered((22, 24, 30), (0.21, 0.048), (0.235, 0.09), (0.20, 0.135))
        self._both((22, 24, 30), (0.28, 0.055), (0.42, 0.065), (0.43, 0.11), (0.30, 0.125))
        for y in (0.07, 0.092, 0.114):
            self._tapered((74, 78, 90), (0.21, y), (0.21, y + 0.005))
        self._tapered(shade(color, 0.85), (0.47, 0.022), (0.49, 0.04))
        lamp = ((0.30, 0.170), (0.455, 0.178), (0.47, 0.215), (0.35, 0.222))
        self._both((36, 40, 50), *lamp)
        self._both((255, 246, 206) if lights else (190, 200, 212), (0.325, 0.180), (0.445, 0.186), (0.455, 0.208), (0.355, 0.212))
        if lights:
            for side in (-1, 1):
                self._canvas.glow((255, 240, 190), (self._x + side * 0.39 * self._w, self._y - 0.196 * self._w), self._w * 0.12, 11)

    def rear(self) -> None:
        color = self._color
        self._base()
        self._tapered(shade(color, 0.62), (0.30, 0.27), (0.25, 0.33), (0.19, 0.42), (0.16, 0.435))
        self._tapered((26, 34, 48), (0.255, 0.285), (0.225, 0.33), (0.175, 0.405))
        self._shape((66, 86, 112), (-0.19, 0.30), (-0.145, 0.395), (-0.09, 0.395), (-0.13, 0.30))
        self._tapered(shade(color, 0.72), (0.47, 0.06), (0.505, 0.10), (0.50, 0.23), (0.45, 0.285), (0.27, 0.305))
        self._tapered(color, (0.485, 0.15), (0.485, 0.225), (0.44, 0.272), (0.27, 0.295))
        self._tapered(shade(color, 1.18), (0.45, 0.262), (0.27, 0.295))
        self._both(WHITE, (0.03, 0.15), (0.09, 0.15), (0.08, 0.295), (0.028, 0.295))
        self._tapered((40, 26, 32), (0.465, 0.185), (0.465, 0.235))
        self._both((255, 62, 52), (0.24, 0.195), (0.455, 0.195), (0.455, 0.226), (0.26, 0.226))
        self._both((255, 170, 150), (0.27, 0.206), (0.44, 0.206), (0.44, 0.214), (0.28, 0.214))
        self._tapered((30, 32, 40), (0.40, 0.035), (0.46, 0.07), (0.44, 0.13), (0.30, 0.145))
        for x in (-0.18, -0.06, 0.06, 0.18):
            self._shape((60, 64, 76), (x - 0.006, 0.035), (x + 0.006, 0.035), (x + 0.004, 0.10), (x - 0.004, 0.10))
        for side in (-1, 1):
            for x in (0.27, 0.34):
                centre = (self._x + side * x * self._w, self._y - 0.085 * self._w)
                self._canvas.disc((150, 156, 168), centre, self._w * 0.027)
                self._canvas.disc((16, 16, 20), centre, self._w * 0.019)
        self._shape(WHITE, (-0.10, 0.10), (0.10, 0.10), (0.10, 0.15), (-0.10, 0.15))
        self._wing(0.40)
        for side in (-1, 1):
            self._canvas.glow((255, 60, 50), (self._x + side * 0.36 * self._w, self._y - 0.21 * self._w), self._w * 0.10, 8)


class Illustration(ABC):
    def paint(self) -> Surface:
        self.canvas = Canvas()
        self.compose()
        return self.canvas.finish()

    @abstractmethod
    def compose(self) -> None: ...

    def ridge(self, color, base: float, height: float, seed: str, step: int = 80, sharp: bool = True) -> None:
        """A skyline of mountains or hills, filled down to the base."""
        rng = Random(seed)
        points = [(x, base - height * rng.uniform(0.25, 1.0)) for x in range(-step, SIZE[0] + 2 * step, step)]
        if not sharp:
            points = [(x, base - height * (0.55 + 0.3 * math.sin(x / 150 + len(seed)) + 0.15 * math.sin(x / 61)))
                      for x in range(-20, SIZE[0] + 40, 20)]
        self.canvas.polygon(color, [(-step, base), *points, (SIZE[0] + step, base)])

    def road(self, vanish: tuple[float, float], bottom: tuple[float, float], theme_colors, kerbs) -> None:
        """A straight road to the horizon. bottom holds its left and right edge at the foot of the picture."""
        asphalt, line = theme_colors
        horizon = vanish[1]
        left, right = bottom

        def at(edge: float, depth: float) -> tuple[float, float]:
            """depth 0 is the foot of the picture, 1 the horizon."""
            foot = left + (right - left) * edge
            return foot + (vanish[0] - foot) * depth, SIZE[1] + (horizon - SIZE[1]) * depth

        def quad(color, a: float, b: float, near: float, far: float) -> None:
            self.canvas.polygon(color, (at(a, near), at(b, near), at(b, far), at(a, far)))

        depths = [1 - 1 / (1 + 0.22 * i) for i in range(60)] + [1.0]
        for i, (near, far) in enumerate(zip(depths, depths[1:])):
            for a, b in ((-0.06, 0.0), (1.0, 1.06)):
                quad(kerbs[i % 2], a, b, near, far)
        quad(asphalt, 0, 1, 0, 1)
        for a in (0.015, 0.97):
            quad(line, a, a + 0.015, 0, 1)
        for near, far in zip(depths[::2], depths[1::2]):
            quad(line, 0.493, 0.507, near, far)


class AppIcon(Illustration):
    """The red car in front of the sun, cut out as a square with round corners."""

    SIDE = 512

    def paint(self) -> Surface:
        whole = super().paint()
        icon = Surface((self.SIDE, self.SIDE), pygame.SRCALPHA)
        pygame.draw.rect(icon, (255, 255, 255), icon.get_rect(), border_radius=96)
        icon.blit(whole, (0, 0), (0, 0, self.SIDE, self.SIDE), pygame.BLEND_RGBA_MULT)
        return icon

    def compose(self) -> None:
        self.canvas.sky(((60, 34, 96), (226, 84, 92), (255, 170, 84)), 330)
        self.canvas.disc((255, 226, 130), (256, 236), 172)
        self.canvas.rect((44, 36, 60), 0, 330, self.SIDE, 200)
        CarPortrait(self.canvas, 256, 440, 470, (222, 44, 50)).front()


class HomeArt(Illustration):
    """Dusk, a low sun and a car that is coming straight at you, with coins in the air."""

    def compose(self) -> None:
        canvas, rng = self.canvas, Random("home")
        horizon = 430
        canvas.sky(((34, 26, 74), (104, 44, 116), (226, 84, 92), (255, 170, 84)), horizon)
        for _ in range(70):
            canvas.disc(WHITE, (rng.uniform(0, 1280), rng.uniform(0, 170)), rng.uniform(0.5, 1.5), 150)
        canvas.glow((255, 190, 100), (880, 380), 330, 15)
        canvas.disc((255, 226, 130), (880, 380), 165)
        for i in range(6):                                                    # the sun sinks behind bands of haze
            canvas.rect(mix((226, 84, 92), (255, 170, 84), 0.35 + i * 0.1), 700, 318 + i * 21, 360, 2 + i * 1.8)
        self.ridge((122, 52, 110), horizon, 170, "far", 96)
        self.ridge((82, 38, 92), horizon, 110, "middle", 70)
        self.ridge((48, 28, 68), horizon + 4, 56, "near", 44)
        canvas.rect((38, 28, 54), 0, horizon, 1280, 300)
        for i in range(9):
            canvas.rect(mix((38, 28, 54), (74, 40, 72), i / 9), 0, horizon + 34 - i * 4, 1280, 4)
        self.road((850, horizon - 6), (330, 1500), ((52, 48, 66), (236, 214, 200)), ((236, 72, 70), (240, 226, 214)))
        for _ in range(38):                                                   # streaks of speed
            y = rng.uniform(horizon + 40, 715)
            reach = (y - horizon) / 290
            x = rng.choice((rng.uniform(-60, 330), rng.uniform(1160, 1280)))
            canvas.line((255, 196, 140), (x, y), (x + rng.uniform(60, 200) * (0.4 + reach), y), 1 + 2 * reach, 70)
        for x, ground, width, color in ((776, 462, 62, (54, 168, 106)), (914, 474, 82, (240, 240, 240)),
                                        (694, 506, 138, (52, 128, 214)), (1078, 530, 190, (236, 180, 40))):
            CarPortrait(canvas, x, ground, width, color).front()
        for side in (-1, 1):
            canvas.polygon((255, 240, 190), ((880 + side * 170, 566), (880 + side * 60, 720), (880 + side * 420, 720)), 34)
        CarPortrait(canvas, 880, 684, 500, (222, 44, 50)).front()
        for x, y, size in ((560, 560, 54), (470, 640, 74), (1196, 420, 46), (1222, 628, 82), (596, 452, 30),
                           (1130, 356, 28), (366, 556, 36)):
            canvas.glow(GOLD, (x, y), size * 0.95, 12)
            canvas.icon("gold", (x, y), size)
        self._logo(Vector2(66, 62))

    def _logo(self, corner: Vector2) -> None:
        self._slanted("PIT", corner, 150, (WHITE, (206, 214, 230)))
        self.canvas.glow(GOLD, corner + Vector2(332, 92), 96, 12)
        self._slanted("&", corner + Vector2(270, 0), 150, ((255, 236, 150), (240, 160, 40)))
        self._slanted("GLORY", corner + Vector2(-14, 136), 176, ((255, 240, 160), (242, 150, 36)))

    def _slanted(self, text: str, corner: Vector2, size: int, colors) -> None:
        """Leaning letters with a colour gradient and a solid shadow."""
        scale = Canvas.SCALE
        plain = font(size * scale, True).render(text, True, (255, 255, 255)).convert_alpha()
        width, height = plain.get_size()
        lean = 0.2
        letters = Surface((width + int(height * lean), height), pygame.SRCALPHA)
        for y in range(height):
            letters.blit(plain, (int((height - y) * lean), y), (0, y, width, 1))
        shadow = letters.copy()
        shadow.fill((*NIGHT, 255), special_flags=pygame.BLEND_RGBA_MULT)
        for y in range(height):
            tint = mix(colors[0], colors[1], max(0.0, min(1.0, (y / height - 0.25) / 0.5)))
            letters.fill((*tint, 255), (0, y, letters.get_width(), 1), special_flags=pygame.BLEND_RGBA_MULT)
        place = corner * scale
        for depth in range(9 * scale, 0, -2):
            self.canvas.surface.blit(shadow, place + Vector2(depth, depth))
        self.canvas.surface.blit(letters, place)


# sky from top to horizon, far silhouette, near silhouette
SCENES = {
    "Meadow": (((70, 140, 214), (150, 204, 240), (226, 240, 244)), (120, 164, 150), (84, 138, 92)),
    "Desert": (((66, 128, 190), (240, 196, 140), (255, 224, 170)), (206, 146, 100), (186, 126, 82)),
    "Winter": (((116, 150, 190), (186, 208, 226), (238, 242, 246)), (172, 190, 212), (196, 210, 224)),
    "Mountain": (((58, 104, 158), (140, 180, 208), (222, 228, 226)), (118, 132, 154), (86, 104, 108)),
    "Forest": (((98, 120, 160), (232, 180, 130), (250, 220, 170)), (150, 104, 84), (128, 78, 46)),
    "Beach": (((30, 136, 208), (112, 204, 232), (230, 246, 240)), (90, 170, 160), (66, 150, 110)),
    "City": (((14, 16, 42), (48, 36, 92), (150, 66, 122)), (38, 36, 74), (24, 26, 52)),
    "Volcano": (((30, 16, 26), (104, 32, 34), (236, 98, 44)), (58, 34, 40), (40, 28, 34)),
}


class LandscapeArt(Illustration):
    """The backdrop shared by the pictures that are set on a particular track."""

    HORIZON = 330

    def __init__(self, theme: Theme) -> None:
        self._theme = theme

    def backdrop(self) -> None:
        canvas, theme, horizon = self.canvas, self._theme, self.HORIZON
        sky, far, near = SCENES[theme.name]
        canvas.sky(sky, horizon)
        kinds = theme.plants
        if theme.name == "Volcano":
            canvas.polygon(far, ((840, horizon), (1112, 104), (1196, 104), (1400, horizon)))
            canvas.glow((255, 120, 40), (1154, 100), 150, 26)
            for x, y in ((1122, 190), (1160, 250), (1204, 200)):
                canvas.line((255, 120, 44), (1154, 106), (x, y), 7)
        elif theme.name == "City":
            self._skyline(far, 210, "far", False)
            self._skyline(near, 130, "near", True)
        elif theme.name == "Beach":
            canvas.rect((36, 140, 178), 0, horizon - 46, 1280, 46)
            for i in range(24):
                canvas.line(WHITE, (i * 57 % 1280, horizon - 6 - i % 6 * 7), (i * 57 % 1280 + 34, horizon - 6 - i % 6 * 7), 1.6, 120)
        else:
            sharp = theme.name in ("Mountain", "Winter")
            self.ridge(far, horizon, 210 if sharp else 110, theme.name, 104, sharp)
            self.ridge(near, horizon, 70, theme.name + "near", 60, sharp)
        canvas.rect(theme.ground, 0, horizon, 1280, 400)
        for i, y in enumerate((horizon + 14, horizon + 40, horizon + 86, horizon + 164, horizon + 290)):
            canvas.rect(theme.ground_alt, 0, y, 1280, 8 + i * 13)
        self.road((640, horizon - 8), (60, 1220), (theme.asphalt, (228, 228, 222)), theme.kerb)
        rng = Random(theme.name)
        for i in range(7):                       # far to near, so that near ones cover far ones
            depth = (i + 1) / 7
            for side in (-1, 1):
                x = 640 + side * (110 + 660 * depth ** 1.5 + rng.uniform(0, 60))
                self._plant(rng.choice(kinds), rng.choice(theme.foliage), x, horizon + 8 + 210 * depth ** 1.7, 40 + 210 * depth ** 1.3)

    def _skyline(self, color, height: float, seed: str, lit: bool) -> None:
        rng, x = Random(seed), 0
        while x < 1280:
            width, tall = rng.randrange(44, 96), height * rng.uniform(0.35, 1)
            self.canvas.rect(color, x, self.HORIZON - tall, width, tall)
            for wx in range(8, width - 10, 13):
                for wy in range(10, int(tall) - 6, 17):
                    if lit and rng.random() < 0.45:
                        self.canvas.rect(rng.choice(((255, 214, 110), (110, 220, 230), (250, 130, 170))),
                                         x + wx, self.HORIZON - tall + wy, 5, 7)
            x += width + rng.randrange(0, 12)

    def _plant(self, kind: PlantKind, color, x: float, ground: float, size: float) -> None:
        canvas, dark, light = self.canvas, shade(color, 0.72), shade(color, 1.18)
        canvas.ellipse((0, 0, 0), (x, ground), size * 0.34, size * 0.05, 60)
        if kind is PlantKind.ROCK:
            gray = mix(color, (120, 118, 116), 0.5)
            canvas.polygon(gray, [(x + a * size, ground - b * size) for a, b in ((-.4, 0), (-.32, .24), (-.06, .4), (.22, .32), (.42, 0))])
            canvas.polygon(shade(gray, 1.2), [(x + a * size, ground - b * size) for a, b in ((-.32, .24), (-.06, .4), (.04, .2), (-.2, .1))])
            return
        if kind is PlantKind.BUILDING:
            canvas.rect(dark, x - size * 0.34, ground - size * 1.25, size * 0.68, size * 1.25)
            for row in range(7):
                for column in range(4):
                    lit = (row * 3 + column * 5 + int(x)) % 4 < 2
                    canvas.rect((255, 214, 110) if lit else shade(color, 0.5), x + size * (-0.27 + column * 0.15),
                                ground - size * (1.15 - row * 0.155), size * 0.09, size * 0.09)
            return
        if kind is PlantKind.CACTUS:
            for a, b in (((0, 0), (0, .72)), ((-.2, .3), (-.2, .52)), ((-.2, .3), (0, .3)), ((.2, .4), (.2, .62)), ((.2, .4), (0, .4))):
                start, end = (x + a[0] * size, ground - a[1] * size), (x + b[0] * size, ground - b[1] * size)
                canvas.line(color, start, end, size * 0.12)
                canvas.disc(color, start, size * 0.06)
                canvas.disc(color, end, size * 0.06)
            return
        trunk = (92, 66, 48) if kind is not PlantKind.BARE else color
        if kind is PlantKind.PALM:
            top = (x + size * 0.12, ground - size * 0.85)
            canvas.line(trunk, (x, ground), top, size * 0.06)
            for angle in (-200, -165, -120, -70, -20, 15):
                tip = Vector2(top) + Vector2(size * 0.42, 0).rotate(angle)
                bend = Vector2(top) + Vector2(size * 0.26, 0).rotate(angle) - Vector2(0, size * 0.10)
                canvas.polygon(light if angle in (-120, -20) else color, (top, bend, tip + Vector2(0, size * 0.10), Vector2(top) + (0, size * 0.05)))
            return
        canvas.line(trunk, (x, ground), (x, ground - size * 0.5), size * 0.08)
        if kind is PlantKind.PINE:
            for level, width in ((0.16, 0.36), (0.42, 0.28), (0.68, 0.19)):
                canvas.polygon(dark, ((x - size * width, ground - size * level), (x + size * width, ground - size * level), (x, ground - size * (level + 0.46))))
                canvas.polygon(color, ((x - size * width, ground - size * level), (x + size * width * 0.2, ground - size * level), (x, ground - size * (level + 0.46))))
        elif kind is PlantKind.BARE:
            for a, b in (((0, .4), (-.24, .8)), ((0, .4), (.2, .86)), ((-.12, .6), (-.3, .62)), ((.1, .63), (.3, .72)), ((0, .4), (.02, .9))):
                canvas.line(trunk, (x + a[0] * size, ground - a[1] * size), (x + b[0] * size, ground - b[1] * size), size * 0.035)
        else:
            for a, b, radius in ((-.17, .55, .21), (.18, .55, .21), (0, .74, .24), (0, .54, .23)):
                canvas.disc(dark, (x + a * size, ground - b * size), size * radius)
            for a, b, radius in ((-.17, .60, .16), (.10, .60, .16), (-.04, .78, .18)):
                canvas.disc(color, (x + a * size, ground - b * size), size * radius)


class StartArt(LandscapeArt):
    """The grid seen from behind the player's car, with the lights above the road."""

    LAMPS = tuple((640 + (i - 2) * 62, 128) for i in range(5))
    LAMP_RADIUS = 21
    SPOTS = ((560, 372, 92), (722, 384, 108), (520, 412, 134), (776, 436, 160), (440, 480, 200), (872, 516, 232), (330, 590, 280))

    def __init__(self, theme: Theme, title: str, player_color, rival_colors) -> None:
        super().__init__(theme)
        self._title, self._player, self._rivals = title, player_color, rival_colors

    def compose(self) -> None:
        canvas = self.canvas
        self.backdrop()
        for x in (250, 1030):                                                 # the gantry
            canvas.rect((44, 48, 60), x - 13, 70, 26, 470)
            for y in range(84, 530, 34):
                canvas.line((96, 102, 118), (x - 12, y), (x + 12, y + 32), 4)
        canvas.rect((30, 33, 43), 230, 62, 820, 116, 10)
        canvas.rect((70, 76, 92), 230, 62, 820, 5)
        for i in range(60):
            for row in range(2):
                canvas.rect(WHITE if (i + row) % 2 else (24, 26, 32), 240 + i * 13.34, 180 + row * 11, 13.4, 11)
        canvas.rect((16, 18, 24), 474, 94, 332, 68, 34)
        for lamp in self.LAMPS:
            canvas.disc((58, 26, 30), lamp, self.LAMP_RADIUS)
        for x, words in ((352, "PIT & GLORY"), (928, self._title)):
            canvas.text(words, (x, 120), 27 if len(words) < 13 else 19, WHITE)
        for (x, ground, width), color in zip(self.SPOTS[-len(self._rivals):] if self._rivals else (), self._rivals):
            CarPortrait(canvas, x, ground, width, color).rear()
        CarPortrait(canvas, 640, 676, 390, self._player).rear()


@dataclass(frozen=True)
class Finisher:
    """Somebody on the podium."""
    name: str
    color: tuple[int, int, int]
    helmet: HelmetStyle


class PodiumArt(Illustration):
    """The first three under the spotlights. The right half stays calm: the results go there."""

    STEPS = ((320, 410, 150), (165, 476, 130), (475, 516, 130))    # centre, height on the screen, width

    def __init__(self, finishers: list[Finisher]) -> None:
        self._finishers = finishers

    def compose(self) -> None:
        canvas, rng = self.canvas, Random("podium")
        canvas.sky(((18, 20, 48), (44, 34, 88), (98, 48, 104)))
        for x, tilt in ((-40, 330), (320, 320), (700, 300)):
            canvas.polygon((255, 236, 190), ((x, -20), (tilt - 190, 600), (tilt + 190, 600)), 24)
        for row in range(4):                                                  # the crowd
            for i in range(68):
                x, y = i * 20 + row % 2 * 10 + rng.uniform(-3, 3), 500 + row * 24 + rng.uniform(-4, 4)
                tone = mix((40, 32, 72), (92, 60, 110), rng.random())
                canvas.disc(tone, (x, y), 10)
                if rng.random() < 0.2:
                    canvas.line(tone, (x + 6, y), (x + 12, y - 24), 5)
        canvas.rect((30, 26, 54), 0, 596, 1280, 124)
        canvas.ellipse((52, 42, 84), (320, 652), 340, 44)
        for place in (2, 1, 0):
            self._draw_step(place)
        for _ in range(230):
            x, y, size = rng.uniform(0, 1280), rng.uniform(0, 640), rng.uniform(4, 9)
            color = rng.choice((GOLD, (255, 92, 72), (90, 190, 255), (112, 214, 128), WHITE, (236, 110, 160)))
            turn = rng.uniform(0, 180)
            corners = [Vector2(x, y) + Vector2(a * size, b * size * 0.5).rotate(turn) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            canvas.polygon(color, corners, 255 if x < 640 else 120)

    def _draw_step(self, place: int) -> None:
        canvas = self.canvas
        x, top, width = self.STEPS[place]
        metal = (GOLD, (200, 208, 220), (206, 138, 84))[place]
        canvas.rect((226, 228, 236), x - width / 2, top, width, 652 - top)
        canvas.rect((190, 194, 208), x + width / 2 - 22, top, 22, 652 - top)
        canvas.rect(metal, x - width / 2, top, width, 13)
        canvas.disc(metal, (x - 6, top + 62), 31)
        canvas.text(str(place + 1), (x - 6, top + 62), 38, NIGHT)
        if place < len(self._finishers):
            self._draw_driver(self._finishers[place], x - 4, top, place == 0)

    def _draw_driver(self, who: Finisher, x: float, floor: float, is_winner: bool) -> None:
        canvas, suit, dark = self.canvas, who.color, shade(who.color, 0.68)
        for side in (-1, 1):
            canvas.polygon(dark, ((x + side * 4, floor - 62), (x + side * 27, floor - 62), (x + side * 25, floor), (x + side * 6, floor)))
            canvas.rect((30, 32, 40), x + side * 16 - 13, floor - 9, 26, 9, 4)
        canvas.polygon(suit, ((x - 33, floor - 138), (x + 33, floor - 138), (x + 27, floor - 56), (x - 27, floor - 56)))
        canvas.rect(WHITE, x - 5, floor - 138, 10, 82)
        canvas.rect(dark, x - 28, floor - 68, 56, 9)
        for side in (-1, 1):
            hand = (x + side * (24 if is_winner else 58), floor - (246 if is_winner else 196))
            elbow = (x + side * 56, floor - (176 if is_winner else 142))
            for a, b in (((x + side * 28, floor - 128), elbow), (elbow, hand)):
                canvas.line(dark, a, b, 19)
                canvas.disc(dark, b, 9.5)
            canvas.disc((34, 36, 46), hand, 10)
        canvas.image(paint_helmet(who.helmet), (x, floor - 172), 98)
        if is_winner:
            self._draw_trophy(x, floor - 238)

    def _draw_trophy(self, x: float, base: float) -> None:
        canvas, dark, light = self.canvas, (206, 138, 30), (255, 236, 150)
        canvas.glow(GOLD, (x, base - 46), 92, 14)
        for side in (-1, 1):
            canvas.disc(dark, (x + side * 33, base - 66), 17)
            canvas.disc((74, 48, 92), (x + side * 33, base - 66), 10)
        canvas.polygon(GOLD, ((x - 38, base - 94), (x + 38, base - 94), (x + 31, base - 54), (x + 11, base - 30), (x - 11, base - 30), (x - 31, base - 54)))
        canvas.polygon(light, ((x - 28, base - 90), (x - 14, base - 90), (x - 12, base - 46), (x - 23, base - 58)))
        canvas.rect(dark, x - 42, base - 99, 84, 9, 4)
        canvas.rect(dark, x - 6, base - 32, 12, 18)
        canvas.rect((60, 44, 40), x - 26, base - 15, 52, 17, 3)


class FinishArt(LandscapeArt):
    """Home at last: the player's car on the line, under the chequered flag."""

    def __init__(self, theme: Theme, player_color) -> None:
        super().__init__(theme)
        self._player = player_color

    def compose(self) -> None:
        canvas = self.canvas
        self.backdrop()
        top = self.HORIZON - 8
        for row in range(4):
            near, far = 556 + (row + 1) * 19, 556 + row * 19

            def across(i: int, y: float) -> tuple[float, float]:
                return 640 + (i / 20 - 0.5) * 1160 * (y - top) / (SIZE[1] - top), y

            for i in range(20):
                canvas.polygon(WHITE if (i + row) % 2 else (24, 26, 32), (across(i, near), across(i + 1, near), across(i + 1, far), across(i, far)))
        CarPortrait(canvas, 300, 660, 430, self._player).front()
        self._flag(Vector2(84, 420), -10)
        for i in range(24):                                                   # calmer towards the results
            canvas.polygon(NIGHT, ((420 + i * 14, 0), (1280, 0), (1280, 720), (420 + i * 14, 720)), 7)

    def _flag(self, foot: Vector2, lean: float) -> None:
        up, along = Vector2(0, -1).rotate(lean), Vector2(1, 0).rotate(lean)
        self.canvas.line((226, 228, 236), foot, foot + up * 330, 8)
        cell, columns, rows = 34, 8, 5

        def corner(column: int, row: int) -> Vector2:
            wave = up * 13 * math.sin(column * 0.85) * column / columns
            return foot + up * (326 - row * cell) + along * column * cell + wave

        for column in range(columns):
            for row in range(rows):
                color = WHITE if (column + row) % 2 else (24, 26, 32)
                color = shade(color, 0.86 + 0.14 * math.cos(column * 0.85))
                self.canvas.polygon(color, (corner(column, row), corner(column + 1, row), corner(column + 1, row + 1), corner(column, row + 1)))
