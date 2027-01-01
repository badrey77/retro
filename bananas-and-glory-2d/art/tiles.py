"""Makes the ground out of a texture: pieces for every kind of edge, which fit together without seams."""
from __future__ import annotations

from collections.abc import Callable

import numpy as np

from .pen import TILE, Pen, Sprite, _Sheet, blur

UP, RIGHT, DOWN, LEFT = 1, 2, 4, 8            # neighbours that are ground too
ACROSS = 4                                     # tiles until the texture repeats


class Tileset:
    def __init__(self, fill: Pen, cap: Callable[[int, bool, bool], Pen], ink, density: float = 1.75, line: float = 3.0) -> None:
        """fill: a pen with wrap=(4 * TILE, 4 * TILE), the inside of the ground.
        cap: draws what grows on top of a tile, from (0, 0) at its upper left corner to (TILE, 0); gets a number for variety,
        and whether the ground ends at the left and at the right."""
        texture = fill.bake(density).flat().body
        n = round(TILE * density)
        self.bodies: dict[tuple[int, int, int], Sprite] = {}
        self.inks: dict[int, Sprite] = {}
        for around in range(16):
            mask, edge, ring = self._edges(around, density, n, line)
            color = np.array(ink, np.float32) / 255
            self.inks[around] = Sprite(ring[..., None] * np.array((*color, 1), np.float32), None, -EDGE, -EDGE, density)
            for i in range(ACROSS):
                for j in range(ACROSS):
                    top = texture.shape[0] - (j + 1) * n
                    part = texture[top:top + n, i * n:(i + 1) * n]
                    body = np.dstack((part[..., :3] * edge[..., None], np.ones((n, n), np.float32))) * mask[..., None]
                    self.bodies[around, i, j] = Sprite(body.astype(np.float32), None, 0, 0, density, True)
        self.caps = {(k, a, b): cap(k, a, b).bake(density) for k in range(3) for a in (False, True) for b in (False, True)}

    @staticmethod
    def _edges(around: int, density: float, n: int, line: float):
        has = lambda bit: bool(around & bit)
        t, low, high, r = np.linspace(0, 1, 9), -TILE, 2 * TILE, 13.0
        wave = np.sin(t * np.pi * 2) * 2.2
        left = [(-TILE, 0), (-TILE, TILE)] if has(LEFT) else [(2.5 + w, v * TILE) for v, w in zip(t, wave)]
        right = [(high, TILE), (high, 0)] if has(RIGHT) else [(TILE - 2.5 + w, v * TILE) for v, w in zip(t[::-1], wave)]
        # every open corner is round
        points = []
        for side, x, is_open in ((left, 1, not has(LEFT)), (right, -1, not has(RIGHT))):
            bottom_up = side if x == 1 else side[::-1]
            if is_open:
                bottom_up = [(px + x * r * max(0, 1 - py / r) ** 2 * (not has(DOWN)) + x * r * max(0, 1 - (TILE - py) / r) ** 2 * (not has(UP)), py) for px, py in bottom_up]
            bottom_up = ([(bottom_up[0][0], low)] if has(DOWN) else []) + bottom_up + ([(bottom_up[-1][0], high)] if has(UP) else [])
            points += bottom_up if x == 1 else bottom_up[::-1]
        if not has(DOWN):                        # the lower edge is not straight either
            a, b = (r if not has(LEFT) else 0.0), TILE - (r if not has(RIGHT) else 0.0)
            points += [(x, 2.0 * abs(np.sin(x / TILE * np.pi * 2)) + 1.6 * np.sin(x / TILE * np.pi * 4)) for x in np.linspace(b, a, 11)]
        path = np.array(points, float)
        e = round(EDGE * density)
        sheet = _Sheet((n + 2 * e, n + 2 * e), -EDGE, -EDGE, density)
        window = 0, 0, n + 2 * e, n + 2 * e
        mask, ring = sheet.mask(path, window=window)[1], sheet.mask(path, line, window=window)[1]
        for bit, where in ((UP, np.s_[:e, :]), (DOWN, np.s_[n + e:, :]), (LEFT, np.s_[:, :e]), (RIGHT, np.s_[:, n + e:])):
            if has(bit):                         # no line towards a neighbour
                ring[where] = 0
        soft = blur(np.pad(mask, n, mode="edge"), 11 * density)[n:-n, n:-n]      # far enough that the emptiness outside is not felt
        slope_y, slope_x = np.gradient(soft)
        bright = 1 + np.clip((slope_x * 0.7 + slope_y * 0.4) * density * 13, -0.34, 0.30) - np.clip(1 - soft, 0, 0.5) * 0.25
        inner = np.s_[e:e + n, e:e + n]
        return mask[inner], bright[inner], ring

    @property
    def sprites(self) -> list[Sprite]:
        return [*self.bodies.values(), *self.inks.values(), *self.caps.values()]


EDGE = 5
