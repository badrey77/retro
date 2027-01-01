"""The pen: takes shapes and paints, and bakes them into a picture with light, grain and an ink line."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pygame

from .paint import Paint, paint_of, shaded
from .shapes import moved, scaled, turned

TILE = 64                     # units
EDGE = 48                     # units of spare room around repeating pictures while they are made
FINE = 4                      # samples per pixel and direction, for soft edges
LIGHT = np.array((-0.50, 0.72, 0.48))      # from the upper left, a little from the front
LIGHT /= np.linalg.norm(LIGHT)
SHADOW = np.array((0.58, 0.50, 0.74))      # shadows are violet, never grey


@dataclass(eq=False)
class Sprite:
    """A baked picture: body and ink line are kept apart, so that the line of a whole figure can lie behind all its parts."""
    body: np.ndarray              # height, width, RGBA; 0 to 1, colours multiplied by alpha
    ink: np.ndarray | None
    x: float                      # lower left corner, in units
    y: float
    density: float
    is_seamless: bool = False     # lies edge to edge with others

    @property
    def size(self) -> tuple[float, float]:
        return self.body.shape[1] / self.density, self.body.shape[0] / self.density

    def flat(self) -> "Sprite":
        """Line and body in one picture."""
        if self.ink is None:
            return self
        return Sprite(self.body + self.ink * (1 - self.body[..., 3:]), None, self.x, self.y, self.density, self.is_seamless)


@dataclass
class _Mark:
    path: np.ndarray
    paint: Paint
    line: float
    ink: tuple | None
    soft: float
    opacity: float
    inside: bool


class Pen:
    def __init__(self, line: float = 2.6, wrap: float | tuple[float, float] = 0.0, lit: bool = True) -> None:
        """line: how wide the ink line around everything is. wrap: the picture repeats after so many units, for backgrounds;
        two numbers let it repeat upwards too, for the inside of the ground.
        lit: whether shapes get light and shadow."""
        self.line, self.lit = line, lit
        self.wrap = wrap if isinstance(wrap, tuple) else (wrap, 0.0)
        self._marks: list[_Mark] = []

    def shape(self, path, paint, *, inside: bool = False, line: float | None = None, ink=None, soft: float = 0.0, opacity: float = 1.0) -> "Pen":
        """Fill an outline. inside: a marking on the shape before it, cut off at its edge and lit together with it.
        line: another width of the ink line, 0 for none. soft: blurs the edge."""
        if inside and not self._marks:
            raise ValueError("there is no shape yet that this could lie inside of")
        width = 0.0 if inside or soft else self.line if line is None else line
        self._marks.append(_Mark(np.asarray(path, float), paint_of(paint), width, ink, soft, opacity, inside))
        return self

    def add(self, other: "Pen", x: float = 0.0, y: float = 0.0, size: float = 1.0, turn: float = 0.0, flip: bool = False) -> "Pen":
        """Another drawing, as part of this one."""
        for m in other._marks:
            path = moved(turned(scaled(m.path, -size if flip else size, size), turn), x, y)
            self._marks.append(_Mark(path, m.paint, m.line, m.ink, m.soft * size, m.opacity, m.inside))
        return self

    # --- baking ---

    def bake(self, density: float = 2.0) -> Sprite:
        marks = self._wrapped()
        room = max([m.line + m.soft * 2.5 for m in marks if not m.inside] + [0]) + 2 / density
        points = np.concatenate([m.path for m in marks if not m.inside])
        (x0, y0), (x1, y1) = points.min(0) - room, points.max(0) + room
        across, up = self.wrap
        if across:                # a little more than needed, so that the light knows what comes next
            x0, x1 = -EDGE, across + EDGE
        if up:
            y0, y1 = -EDGE, up + EDGE
        x0, y0 = math.floor(x0 * density) / density, math.floor(y0 * density) / density
        size = math.ceil((x1 - x0) * density - 1e-6), math.ceil((y1 - y0) * density - 1e-6)
        sheet = _Sheet(size, x0, y0, density, self.wrap)
        body, ink = np.zeros((size[1], size[0], 4), np.float32), None
        i = 0
        while i < len(marks):
            j = i + 1
            while j < len(marks) and marks[j].inside:
                j += 1
            base = marks[i]
            found = sheet.group(base, marks[i + 1:j], self.lit)
            if found:
                (top, left), color, mask = found
                part = body[top:top + mask.shape[0], left:left + mask.shape[1]]
                part *= 1 - mask[..., None]
                part[..., :3] += color * mask[..., None]
                part[..., 3] += mask
            if base.line > 0:
                found = sheet.mask(base.path, base.line)
                if found:
                    (top, left), mask = found
                    if ink is None:
                        ink = np.zeros_like(body)
                    color = np.array(base.ink or shaded(base.paint.color, -0.78), np.float32) / 255
                    part = ink[top:top + mask.shape[0], left:left + mask.shape[1]]
                    part *= 1 - mask[..., None]
                    part += np.array((*color, 1), np.float32) * mask[..., None]
            i = j
        if across or up:
            e, (h, w) = round(EDGE * density), body.shape[:2]
            rows = slice(h - e - round(up * density), h - e) if up else slice(None)
            columns = slice(e, e + round(across * density)) if across else slice(None)
            body, ink = body[rows, columns], None if ink is None else ink[rows, columns]
            x0, y0 = 0.0 if across else x0, 0.0 if up else y0
        return Sprite(body, ink, x0, y0, density, bool(across))

    def _wrapped(self) -> list[_Mark]:
        across, up = self.wrap
        if not across and not up:
            return self._marks
        out, i = [], 0
        while i < len(self._marks):
            j = i + 1
            while j < len(self._marks) and self._marks[j].inside:
                j += 1
            group, room = self._marks[i:j], self._marks[i].soft * 2.5 + self._marks[i].line
            low, high = group[0].path.min(0) - room - EDGE, group[0].path.max(0) + room + EDGE
            for k in range(-2, 3) if across else (0,):
                for n in range(-2, 3) if up else (0,):
                    x, y = k * across, n * up
                    if (not across or high[0] + x > 0 and low[0] + x < across) and (not up or high[1] + y > 0 and low[1] + y < up):
                        out += [_Mark(moved(m.path, x, y), m.paint, m.line, m.ink, m.soft, m.opacity, m.inside) for m in group]
            i = j
        return out


class _Sheet:
    """Turns outlines into pixels. Rows count from above."""

    def __init__(self, size: tuple[int, int], x0: float, y0: float, density: float, wrap=(0.0, 0.0)) -> None:
        self.wrap = wrap
        self.size, self.x0, self.y0, self.density = size, x0, y0, density

    def mask(self, path: np.ndarray, grow: float = 0.0, room: float = 0.0, window=None):
        """How much of each pixel is covered, in the smallest window around the shape."""
        d = self.density
        p = np.stack(((path[:, 0] - self.x0) * d, self.size[1] - (path[:, 1] - self.y0) * d), 1)
        if window is None:
            edge = (grow + room) * d + 1.5
            left, top = (max(0, math.floor(v)) for v in p.min(0) - edge)
            right, bottom = (min(s, math.ceil(v)) for s, v in zip(self.size, p.max(0) + edge))
        else:
            left, top, right, bottom = window
        w, h = right - left, bottom - top
        if w <= 0 or h <= 0:
            return None
        image = pygame.Surface((w * FINE, h * FINE), 0, 8)
        image.set_palette([(i, i, i) for i in range(256)])
        q = (p - (left, top)) * FINE
        pygame.draw.polygon(image, 1, q)
        if grow:
            r = grow * d * FINE
            for a, b in zip(q, np.roll(q, -1, 0)):
                long = math.hypot(*(b - a))
                if long > 1.5:
                    s = np.array((-(b - a)[1], (b - a)[0])) / long * r
                    pygame.draw.polygon(image, 1, (a + s, b + s, b - s, a - s))
                pygame.draw.circle(image, 1, a, r)
        raw = np.frombuffer(image.get_buffer().raw, np.uint8).reshape(h * FINE, image.get_pitch())[:, :w * FINE]
        return (top, left), raw.reshape(h, FINE, w, FINE).sum((1, 3), dtype=np.uint16).astype(np.float32) / FINE ** 2

    def group(self, base: _Mark, markings: list[_Mark], lit: bool):
        """A shape with everything that lies on it."""
        found = self.mask(base.path, room=base.soft * 2.5)
        if not found:
            return None
        (top, left), cover = found
        h, w = cover.shape
        window = left, top, left + w, top + h
        color = self._fill(base.paint, base.path, window)
        glow = np.full((h, w), base.paint.glow, np.float32)
        for m in markings:
            part = self.mask(m.path, window=window)
            if part is None:
                continue
            m_cover = blur(part[1], m.soft * self.density) if m.soft else part[1]
            m_cover = (m_cover * m.opacity)[..., None]
            color = color * (1 - m_cover) + self._fill(m.paint, m.path, window) * m_cover
            glow = glow * (1 - m_cover[..., 0]) + m.paint.glow * m_cover[..., 0]
        if lit and base.paint.volume > 0:
            color = self._light(color, cover, glow, base)
        if base.soft:
            cover = blur(cover, base.soft * self.density)
        return (top, left), np.clip(color, 0, 1), cover * base.opacity

    def _fill(self, paint: Paint, path: np.ndarray, window) -> np.ndarray:
        left, top, right, bottom = window
        h, w = bottom - top, right - left
        color = np.broadcast_to(np.array(paint.color, np.float32) / 255, (h, w, 3)).copy()
        y = self.y0 + (self.size[1] - np.arange(top, bottom) - 0.5) / self.density
        if paint.bottom:
            low, high = path[:, 1].min(), path[:, 1].max()
            share = np.clip((high - y) / max(1e-6, high - low), 0, 1)[:, None, None]
            color = color * (1 - share) + np.array(paint.bottom, np.float32) / 255 * share
        if paint.grain:
            gw, gh, strength = paint.grain
            x = self.x0 + (np.arange(left, right) + 0.5) / self.density
            n = 0
            for fine, share in ((1, 0.65), (2, 0.35)):
                # whole numbers of grains in a repeating picture, so that there is no seam
                px, py = (min(64, max(1, round(all_ * fine / g))) if all_ else 64 for all_, g in zip(self.wrap, (gw, gh)))
                kx, ky = (p / all_ if all_ else fine / g for p, all_, g in zip((px, py), self.wrap, (gw, gh)))
                n = n + noise(x * kx, y * ky, px, py) * share
            color *= (1 + strength * (n * 2 - 1))[..., None]
        return color

    def _light(self, color, cover, glow, base: _Mark) -> np.ndarray:
        """Blow the shape up like a balloon, and let the light fall on it."""
        size = base.path.max(0) - base.path.min(0)
        reach = max(1.5, min(float(min(size)), 90) * 0.24) * self.density
        room = int(reach) + 2
        high = blur(np.pad(cover, room), reach)
        slope_y, slope_x = np.gradient(high)
        k = base.paint.volume * reach * 2.3
        nx, ny = (-slope_x * k)[room:-room, room:-room], (slope_y * k)[room:-room, room:-room]
        bright = (nx * LIGHT[0] + ny * LIGHT[1] + LIGHT[2]) / np.sqrt(nx ** 2 + ny ** 2 + 1)
        lit = _step(0.06, 0.52, bright)                          # two tones with a soft border, as in a cartoon
        shine = _step(0.80, 1.0, bright) * 0.30 * min(1.0, base.paint.volume)
        tone = SHADOW + (1 - SHADOW) * lit[..., None]
        full = color * tone + (1 - color) * shine[..., None] * np.array((1.0, 0.94, 0.72))
        return (full + (color - full) * glow[..., None]).astype(np.float32)


def _step(a: float, b: float, v: np.ndarray) -> np.ndarray:
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(image: np.ndarray, radius: float) -> np.ndarray:
    """Three times the average of the neighbours, which is nearly a gaussian."""
    r = max(1, round(radius * 0.55))
    for axis in (0, 1):
        for _ in range(3):
            p = np.pad(image, [(r + 1, r) if a == axis else (0, 0) for a in (0, 1)])
            s = np.cumsum(p, axis, dtype=np.float64)
            n = image.shape[axis]
            high, low = (s.take(range(k, k + n), axis) for k in (2 * r + 1, 0))
            image = ((high - low) / (2 * r + 1)).astype(np.float32)
    return image


_TABLE = np.random.default_rng(7).random((64, 64)).astype(np.float32)


def noise(x: np.ndarray, y: np.ndarray, period_x: int = 64, period_y: int = 64) -> np.ndarray:
    """Smooth and random, between 0 and 1, for all x and y; repeats after 64 or less."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - i, (y - j)[:, None]
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    at = lambda a, b: _TABLE[(j + b)[:, None] % period_y, (i + a) % period_x]
    return ((at(0, 0) * (1 - fx) + at(1, 0) * fx) * (1 - fy) + (at(0, 1) * (1 - fx) + at(1, 1) * fx) * fy).astype(np.float32)
