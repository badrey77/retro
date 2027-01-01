"""Figures with joints. Every part is baked once and then turned by the graphics card, so movement is always smooth."""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from .pen import Pen, Sprite

REST = (0.0, 0.0, 0.0, 1.0)


@dataclass
class _Bone:
    parent: str | None
    x: float
    y: float
    turn: float


@dataclass
class _Part:
    bone: str
    sprite: Sprite
    group: int
    only: frozenset | None


@dataclass
class _Clip:
    seconds: float
    keys: Callable | list
    loops: bool


class Rig:
    """Facing right. Bones hang on each other; parts are drawn relative to their bone, whose joint is (0, 0).
    A pose says for some bones: degrees, or (degrees, x, y, stretch). Everything else stays at rest."""

    def __init__(self, density: float = 2.0) -> None:
        self.density = density
        self.bones: dict[str, _Bone] = {}
        self.parts: list[_Part] = []
        self.clips: dict[str, _Clip] = {}

    def bone(self, name: str, parent: str | None, x: float, y: float, turn: float = 0.0) -> None:
        """x, y: where its joint is, seen from the joint of the parent. Define parents first."""
        if parent is not None and parent not in self.bones:
            raise ValueError(f"{name}: the bone {parent} is not defined yet")
        self.bones[name] = _Bone(parent, x, y, turn)

    def part(self, bone: str, pen: Pen, group: int = 0, only: tuple[str, ...] = ()) -> None:
        """Parts are drawn in the order of their groups. Within one group the ink lies behind all bodies, so that they grow together;
        between groups there is a line. only: the clips in which it can be seen, for faces."""
        if bone not in self.bones:
            raise ValueError(f"there is no bone {bone}")
        self.parts.append(_Part(bone, pen.bake(self.density), group, frozenset(only) or None))
        self.parts.sort(key=lambda p: p.group)

    def clip(self, name: str, seconds: float, keys: Callable[[float], dict] | dict[float, dict], loops: bool = True) -> None:
        """keys: poses by time from 0 to 1, with soft ways in between; or a function from time to pose."""
        self.clips[name] = _Clip(seconds, keys if callable(keys) else sorted(keys.items()), loops)

    @property
    def sprites(self) -> list[Sprite]:
        return [p.sprite for p in self.parts]

    # --- poses ---

    def pose(self, name: str, time: float) -> dict[str, tuple]:
        clip = self.clips[name]
        t = time / clip.seconds
        t = t % 1 if clip.loops else min(1.0, t)
        if callable(clip.keys):
            return {k: _full(v) for k, v in clip.keys(t).items()}
        keys = clip.keys
        if t < keys[0][0] or t >= keys[-1][0]:
            a, b = keys[-1], keys[0]
            long = b[0] + 1 - a[0]
            share = ((t - a[0]) % 1) / long if clip.loops and long > 0 else 0.0
            a = a if clip.loops or t >= keys[-1][0] else b
        else:
            i = next(i for i in range(len(keys) - 1) if keys[i][0] <= t < keys[i + 1][0])
            a, b = keys[i], keys[i + 1]
            share = (t - a[0]) / (b[0] - a[0])
        return blend({k: _full(v) for k, v in a[1].items()}, {k: _full(v) for k, v in b[1].items()}, share * share * (3 - 2 * share))

    def draw(self, screen, x: float, y: float, pose: dict[str, tuple], clip: str = "", flip: bool = False, size: float = 1.0, turn: float = 0.0, **look) -> None:
        """look goes to screen.sprite: tint, wash."""
        side = -size if flip else size
        s, c = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        places = {None: (c * side, -s * size, s * side, c * size, x, y)}
        for name, bone in self.bones.items():
            a, b, d, e, px, py = places[bone.parent]
            angle, dx, dy, stretch = pose.get(name, REST)
            bx, by = bone.x + dx, bone.y + dy
            r = math.radians(bone.turn + angle)
            s, c, wide = math.sin(r), math.cos(r), 1 / stretch
            places[name] = ((a * c + b * s) * wide, (b * c - a * s) * stretch, (d * c + e * s) * wide, (e * c - d * s) * stretch, a * bx + b * by + px, d * bx + e * by + py)
        seen = [p for p in self.parts if p.only is None or clip in p.only]
        for group in sorted({p.group for p in seen}):
            for is_ink in (True, False):
                for p in seen:
                    if p.group == group:
                        screen.placed(p.sprite, places[p.bone], is_ink=is_ink, **look)


def _full(value) -> tuple:
    return (*value, *REST[len(value):]) if isinstance(value, tuple) else (value, 0.0, 0.0, 1.0)


def blend(a: dict, b: dict, share: float) -> dict[str, tuple]:
    if share <= 0:
        return a
    return {k: tuple(u + (v - u) * share for u, v in zip(a.get(k, REST), b.get(k, REST))) for k in a.keys() | b.keys()}


class Animator:
    """Plays clips of a rig, and passes softly from one to the next."""

    def __init__(self, rig: Rig, clip: str) -> None:
        self.rig, self.clip, self.time = rig, clip, 0.0
        self._before: dict | None = None
        self._since, self._soft = 0.0, 0.1

    def play(self, clip: str, soft: float = 0.1, again: bool = False) -> None:
        if clip != self.clip or again:
            self._before, self._since, self._soft = self.pose(), 0.0, max(1e-6, soft)
            self.clip, self.time = clip, 0.0

    def update(self, dt: float, pace: float = 1.0) -> None:
        self.time += dt * pace
        self._since += dt

    def pose(self) -> dict[str, tuple]:
        now = self.rig.pose(self.clip, self.time)
        share = min(1.0, self._since / self._soft)
        return now if self._before is None or share >= 1 else blend(self._before, now, share)
