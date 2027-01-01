"""Outlines. Every function returns points in an array of shape (n, 2), ready for Pen.shape."""
from __future__ import annotations

import math
from collections.abc import Sequence
from random import Random

import numpy as np

Point = tuple[float, float]


def smooth(points: Sequence[Point], closed: bool = True, fine: int = 8) -> np.ndarray:
    """A soft curve through all points (Catmull-Rom)."""
    p = np.array(points, float)
    n = len(p)
    if n < 3:
        return p
    t = np.linspace(0, 1, fine, endpoint=False)[:, None]
    pieces = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (p[(i + k) % n] if closed else p[min(n - 1, max(0, i + k))] for k in (-1, 0, 1, 2))
        pieces.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(pieces if closed else pieces + [p[-1:]])


def blob(*points: Point) -> np.ndarray:
    """The most useful shape: a closed soft outline through some points, in order."""
    return smooth(points)


def ellipse(x: float, y: float, rx: float, ry: float, turn: float = 0.0) -> np.ndarray:
    n = max(16, min(72, int((rx + ry) * 1.2)))
    a = np.arange(n) * math.tau / n
    return moved(turned(np.stack((np.cos(a) * rx, np.sin(a) * ry), 1), turn), x, y)


def circle(x: float, y: float, r: float) -> np.ndarray:
    return ellipse(x, y, r, r)


def box(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    return np.array(((x0, y0), (x1, y0), (x1, y1), (x0, y1)), float)


def rounded(points, radius: float) -> np.ndarray:
    """Cut the corners of a polygon round."""
    p, out = np.array(points, float), []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
        u, v = a - b, c - b
        r = min(radius, np.linalg.norm(u) / 2, np.linalg.norm(v) / 2)
        start, end = b + u / (np.linalg.norm(u) or 1) * r, b + v / (np.linalg.norm(v) or 1) * r
        t = np.linspace(0, 1, 6)[:, None]
        out.append((1 - t) ** 2 * start + 2 * t * (1 - t) * b + t ** 2 * end)
    return np.concatenate(out)


def capsule(a: Point, b: Point, ra: float, rb: float | None = None) -> np.ndarray:
    """A limb: from a to b, with a round end at both sides. It may get thinner."""
    rb = ra if rb is None else rb
    way = math.atan2(b[1] - a[1], b[0] - a[0])
    t = np.linspace(0, math.pi, 12)
    first = np.stack((a[0] + ra * np.cos(way + math.pi / 2 + t), a[1] + ra * np.sin(way + math.pi / 2 + t)), 1)
    second = np.stack((b[0] + rb * np.cos(way - math.pi / 2 + t), b[1] + rb * np.sin(way - math.pi / 2 + t)), 1)
    return np.concatenate((first, second))


def ribbon(points: Sequence[Point], width: float | Sequence[float], is_smooth: bool = True) -> np.ndarray:
    """A brush stroke along points. width: one number, or several spread along the way: (0, 6, 0) is thin at both ends."""
    p = smooth(points, closed=False) if is_smooth and len(points) > 2 else np.array(points, float)
    w = np.atleast_1d(np.array(width, float))
    w = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(w)), w) if len(w) > 1 else np.full(len(p), w[0])
    way = np.gradient(p, axis=0)
    way /= np.maximum(1e-9, np.linalg.norm(way, axis=1))[:, None]
    side = np.stack((-way[:, 1], way[:, 0]), 1) * w[:, None] / 2
    return np.concatenate((p + side, (p - side)[::-1]))


def leaf(a: Point, b: Point, width: float, bend: float = 0.0) -> np.ndarray:
    """Pointed at both ends, widest near the first. bend: how far its middle is pushed to the left."""
    a, b = np.array(a, float), np.array(b, float)
    side = np.array((-(b - a)[1], (b - a)[0])) / (np.linalg.norm(b - a) or 1)
    spine = smooth((a, a + (b - a) * 0.5 + side * bend, b), closed=False, fine=10)
    t = np.linspace(0, 1, len(spine))
    return ribbon(spine, width * np.sin(np.pi * t ** 0.75), is_smooth=False)


def drop(x: float, y: float, r: float, long: float, turn: float = 0.0) -> np.ndarray:
    """Round below, with a tip above."""
    return moved(turned(smooth(((0, -r), (r * 0.95, 0), (r * 0.35, long * 0.6), (0, long), (-r * 0.35, long * 0.6), (-r * 0.95, 0))), turn), x, y)


def star(x: float, y: float, r: float, tips: int = 5, inner: float = 0.45, turn: float = 0.0) -> np.ndarray:
    a = np.arange(tips * 2) * math.pi / tips + math.pi / 2 + math.radians(turn)
    far = np.where(np.arange(tips * 2) % 2, r * inner, r)
    return np.stack((x + np.cos(a) * far, y + np.sin(a) * far), 1)


def spikes(points: Sequence[Point], count: int, high: float, lean: float = 0.0) -> np.ndarray:
    """A closed shape whose upper edge is a row of tips along the points: fur, grass, a crest."""
    p = smooth(points, closed=False)
    t = np.linspace(0, len(p) - 1, count * 2 + 1)
    edge = np.stack([np.interp(t, np.arange(len(p)), p[:, k]) for k in (0, 1)], 1)
    way = np.gradient(edge, axis=0)
    way /= np.maximum(1e-9, np.linalg.norm(way, axis=1))[:, None]
    edge[1::2] += np.stack((-way[:, 1], way[:, 0]), 1)[1::2] * high + way[1::2] * lean
    return np.concatenate((edge, p[::-4]))


# --- changing shapes ---

def moved(path, x: float, y: float) -> np.ndarray:
    return np.asarray(path, float) + (x, y)


def scaled(path, x: float, y: float | None = None) -> np.ndarray:
    return np.asarray(path, float) * (x, x if y is None else y)


def flipped(path) -> np.ndarray:
    return scaled(path, -1, 1)


def turned(path, degrees: float, x: float = 0.0, y: float = 0.0) -> np.ndarray:
    """Counter-clockwise, around a point."""
    s, c = math.sin(math.radians(degrees)), math.cos(math.radians(degrees))
    p = np.asarray(path, float) - (x, y)
    return np.stack((p[:, 0] * c - p[:, 1] * s + x, p[:, 0] * s + p[:, 1] * c + y), 1)


def bent(path, degrees: float, long: float) -> np.ndarray:
    """Bend something upright: y = 0 stays, and at y = long it is turned by so many degrees."""
    p = np.asarray(path, float)
    k = math.radians(degrees) / long
    if abs(k) < 1e-9:
        return p
    a = p[:, 1] * k
    return np.stack((p[:, 0] * np.cos(a) - (1 - np.cos(a)) / k, p[:, 0] * np.sin(a) + np.sin(a) / k), 1)


def wobbly(path, much: float, seed: int = 0) -> np.ndarray:
    """Less perfect, as if drawn by hand."""
    p, r = np.asarray(path, float), Random(seed)
    a = np.linspace(0, math.tau, len(p), endpoint=False)
    shift = [sum(r.uniform(0.3, 1) / k * np.sin(a * k + r.uniform(0, 6)) for k in (2, 3, 5, 7)) for _ in range(2)]
    return p + np.stack(shift, 1) * much * 0.6
