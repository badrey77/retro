from __future__ import annotations

import math

import pygame
from pygame import Rect, Surface, Vector2

from ..entities.condition import CarCondition, Engine, PartState
from .color import mix, shade
from .ui import INK, MUTED, draw_text

STATE_COLORS = {PartState.GOOD: (78, 214, 146), PartState.WORN: (255, 176, 58), PartState.DAMAGED: (255, 74, 62)}
TRACK = (52, 59, 72)    # the empty part of a bar


def smooth(points, steps: int = 8) -> list[Vector2]:
    """A closed curve through all points."""
    points, curve = [Vector2(p) for p in points], []
    for i, b in enumerate(points):
        a, c, d = points[i - 1], points[(i + 1) % len(points)], points[(i + 2) % len(points)]
        for k in range(steps):
            t = k / steps
            curve.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return curve


class CarXRay:
    """The car from above with its technology showing. Painted large, then scaled down for clean edges."""

    SIZE = (112, 206)
    SCALE = 4
    SHELL = ((56, 9), (74, 12), (84, 24), (87, 46), (85, 70), (82, 98), (85, 126), (87, 152), (85, 182), (76, 195), (56, 197))
    AXLES = (48, 156)

    def paint(self, states: tuple[PartState, ...]) -> tuple[Surface, Surface]:
        """The car, and the glow of its damaged parts."""
        engine, tyres, brakes, suspension, bodywork = states
        self._art = Surface([v * self.SCALE for v in self.SIZE], pygame.SRCALPHA)
        self._shell(STATE_COLORS[bodywork])
        self._chassis()
        self._suspension(STATE_COLORS[suspension])
        self._engine(STATE_COLORS[engine])
        self._cabin()
        for y in self.AXLES:
            for x in (13, 99):
                self._tyre(x, y, STATE_COLORS[tyres])
            for x in (25, 87):
                self._brake(x, y, STATE_COLORS[brakes])
        return pygame.transform.smoothscale(self._art, self.SIZE), self._glow(states)

    # --- drawing in units of the final picture ---

    def _polygon(self, points, color, width: float = 0) -> None:
        points = [Vector2(p) * self.SCALE for p in points]
        if not width:
            pygame.draw.polygon(self._art, color, points)
            return
        for a, b in zip(points, points[1:] + points[:1]):
            pygame.draw.line(self._art, color, a, b, int(width * self.SCALE))
            pygame.draw.circle(self._art, color, a, width * self.SCALE / 2)

    def _line(self, a, b, color, width: float) -> None:
        self._polygon((a, b), color, width)

    def _box(self, centre, size, color, radius: float = 0) -> None:
        box = Rect(0, 0, size[0] * self.SCALE, size[1] * self.SCALE)
        box.center = Vector2(centre) * self.SCALE
        pygame.draw.rect(self._art, color, box, border_radius=int(radius * self.SCALE))

    @staticmethod
    def _mirrored(points) -> list[tuple[float, float]]:
        return [*points, *((112 - x, y) for x, y in reversed(points) if x != 56)]

    # --- parts ---

    def _shell(self, color) -> None:
        outline = smooth(self._mirrored(self.SHELL))
        self._polygon(outline, mix((30, 36, 46), color, 0.13))
        inner = [Vector2(56, 103) + (p - Vector2(56, 103)).elementwise() * Vector2(0.90, 0.945) for p in outline]
        self._polygon(inner, mix((38, 45, 57), color, 0.10))
        self._polygon(outline, color, 2)
        for side in (-1, 1):
            lamp = [(56 + side * x, y) for x, y in ((14, 14), (25, 19), (28, 27), (17, 20))]
            self._polygon(lamp, (255, 244, 206))
            self._line((56 + side * 11, 192), (56 + side * 25, 189), (255, 92, 84), 3)

    def _chassis(self) -> None:
        for side in (-1, 1):
            self._line((56 + side * 13, 30), (56 + side * 13, 180), (74, 84, 102), 2.2)
        self._line((56, 76), (56, 156), (98, 108, 128), 3)       # drive shaft
        self._box((56, 156), (13, 12), (98, 108, 128), 5)

    def _suspension(self, color) -> None:
        for y in self.AXLES:
            for side in (-1, 1):
                hub, frame = 56 + side * 33, 56 + side * 14
                for end in (-11, 11):                            # wishbone
                    self._line((hub, y), (frame, y + end), color, 2.4)
                spring = [(56 + side * (16 + i * 2.4), y + (3.2 if i % 2 else -3.2)) for i in range(7)]
                for a, b in zip(spring, spring[1:]):
                    self._line(a, b, shade(color, 1.15), 1.5)

    def _engine(self, color) -> None:
        self._box((56, 52), (32, 40), shade(color, 0.42), 6)
        self._box((56, 52), (28, 36), color, 5)
        self._box((56, 52), (5, 32), shade(color, 0.6), 2)
        for row in range(3):
            for side in (-1, 1):
                self._box((56 + side * 8.5, 41 + row * 11), (8.6, 8.6), shade(color, 0.42), 4.3)
                self._box((56 + side * 8.5, 41 + row * 11), (4.6, 4.6), shade(color, 1.25), 2.3)

    def _cabin(self) -> None:
        glass, roof = (112, 142, 176), (24, 29, 38)
        self._polygon(self._mirrored(((56, 80), (74, 84), (78, 90), (75, 134), (71, 142), (56, 144))), roof)
        self._polygon(self._mirrored(((56, 82), (73, 86), (69, 99), (56, 97))), glass)
        self._polygon(self._mirrored(((56, 142), (70, 139), (67, 130), (56, 131))), shade(glass, 0.7))
        self._polygon(((45, 85), (51, 83.5), (47, 97), (43, 97.6)), shade(glass, 1.3))
        for side in (-1, 1):
            self._polygon([(56 + side * x, y) for x, y in ((21, 93), (17, 102), (17, 126), (20, 132))], shade(glass, 0.55))

    def _tyre(self, x: float, y: float, color) -> None:
        self._box((x, y), (17, 37), shade(color, 0.42), 5.5)
        self._box((x, y), (13, 33), color, 4)
        for i in range(-2, 3):                                   # tread
            for side in (-1, 1):
                self._line((x, y + i * 6 + 1.6), (x + side * 5.6, y + i * 6 - 1.6), shade(color, 0.55), 1.4)

    def _brake(self, x: float, y: float, color) -> None:
        self._box((x, y), (5, 23), shade(color, 0.5), 2.4)
        self._box((x, y), (3, 21), color, 1.5)
        self._box((x, y - 5), (7.4, 8), shade(color, 0.8), 2)    # calliper

    def _glow(self, states: tuple[PartState, ...]) -> Surface:
        engine, tyres, brakes, suspension, bodywork = (state is PartState.DAMAGED for state in states)
        spots = [((56, 52), 40)] if engine else []
        if tyres or brakes or suspension:
            spots += [((x, y), 30) for x in (16, 96) for y in self.AXLES]
        if bodywork:
            spots += [((56, 14), 34), ((56, 192), 34)]
        glow = Surface(self.SIZE, pygame.SRCALPHA)
        for y in range(0, self.SIZE[1], 2):
            for x in range(0, self.SIZE[0], 2):
                strength = max((1 - math.dist((x, y), spot) / reach for spot, reach in spots), default=0)
                if strength > 0:
                    glow.fill((*STATE_COLORS[PartState.DAMAGED], int(150 * strength ** 1.5)), (x, y, 2, 2))
        return glow


class CarDiagram:
    """The X-ray beside a list of the parts, over a gauge for the heat of the engine."""

    SIZE = (280, 262)
    BEAT = 0.9    # seconds between two pulses of a damaged part

    def __init__(self) -> None:
        self._pictures: dict[tuple[PartState, ...], tuple[Surface, Surface]] = {}
        self._panel = self._smooth_box(self.SIZE, 14, (18, 22, 30, 224), (84, 96, 118, 150))
        self._ends: dict[tuple, Surface] = {}

    @staticmethod
    def _smooth_box(size, radius: int, color, edge=None) -> Surface:
        big = Surface((size[0] * 4, size[1] * 4), pygame.SRCALPHA)
        pygame.draw.rect(big, edge or color, big.get_rect(), border_radius=radius * 4)
        if edge:
            pygame.draw.rect(big, color, big.get_rect().inflate(-10, -10), border_radius=radius * 4 - 5)
        return pygame.transform.smoothscale(big, size)

    def draw(self, target: Surface, topleft: tuple[int, int], condition: CarCondition) -> None:
        panel = Rect(topleft, self.SIZE)
        target.blit(self._panel, panel)
        self._draw_car(target, (panel.x + 14, panel.y + 9), condition)
        for i, part in enumerate(condition.parts):
            row = Rect(panel.x + 142, panel.y + 18 + i * 37, 122, 28)
            color = STATE_COLORS[part.state]
            draw_text(target, part.label, row.topleft, 16, INK if part.state is PartState.GOOD else color)
            draw_text(target, f"{math.ceil(part.health * 100)}", row.topright, 16, color, "topright", True)
            self._draw_bar(target, Rect(row.x, row.y + 21, row.w, 6), part.health, color)
        self._draw_heat(target, Rect(panel.x + 16, panel.bottom - 22, panel.w - 32, 8), condition.engine)

    def _draw_car(self, target: Surface, place: tuple[int, int], condition: CarCondition) -> None:
        states = tuple(part.state for part in condition.parts)
        if states not in self._pictures:
            self._pictures[states] = CarXRay().paint(states)
        car, glow = self._pictures[states]
        beat = 0.5 + 0.5 * math.sin(pygame.time.get_ticks() / 1000 * math.tau / self.BEAT)
        glow.set_alpha(int(90 + 165 * beat))
        target.blit(glow, place)
        target.blit(car, place)

    def _draw_bar(self, target: Surface, bar: Rect, share: float, color) -> None:
        for width, paint in ((bar.w, TRACK), (max(bar.h, int(bar.w * min(1.0, share))), color)):
            key = (width, bar.h, paint)
            if key not in self._ends:
                self._ends[key] = self._smooth_box((width, bar.h), bar.h // 2, paint)
            target.blit(self._ends[key], bar)

    def _draw_heat(self, target: Surface, bar: Rect, engine: Engine) -> None:
        """Warmer colours the further it goes; the notch is where the engine starts to suffer."""
        limit, heat = engine.OVERHEATS_AT, min(1.0, engine.temperature)
        cool, warm, hot = (74, 168, 236), STATE_COLORS[PartState.WORN], STATE_COLORS[PartState.DAMAGED]
        color = hot if engine.is_overheating else mix(cool, warm, max(0.0, (heat - 0.45) / (limit - 0.45)))
        label = "Overheating, lift off!" if engine.is_overheating else "Engine heat"
        draw_text(target, label, (bar.x, bar.y - 20), 15, hot if engine.is_overheating else MUTED)
        self._draw_bar(target, bar, heat, tuple(c // 6 * 6 for c in color))
        mark = bar.x + int(bar.w * limit)
        pygame.draw.rect(target, INK, (mark - 1, bar.y - 4, 3, bar.h + 8), border_radius=1)
