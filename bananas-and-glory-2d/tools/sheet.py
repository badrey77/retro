"""Puts a drawing on a page, to judge it: python -m tools.sheet monkey
Without a name it shows everything small. --out chooses the file. Figures are shown large, in the size of the game, as a silhouette, and with all clips."""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame

from art import Pen, Rig, Sprite
from engine.screen import Screen

LIGHT, DARK = (150, 206, 190), (54, 84, 84)
BIG = "hills", "undergrowth", "soil", "shafts", "rock", "walls", "pillars", "boulders"      # pictures as wide as the screen
GAME = 720 / 13.5 / 64            # pixels per unit in a window of 1280 x 720


def _put(screen: Screen, what, x: float, y: float, size: float, clip: str = "", time: float = 0.0, **look) -> None:
    if isinstance(what, Rig):
        clip = clip or next(iter(what.clips))
        what.draw(screen, x, y, what.pose(clip, time), clip, size=size, **look)
    else:
        screen.sprite(what, x, y, size, **look)


def _bounds(what) -> tuple[float, float, float, float]:
    if isinstance(what, Sprite):
        return what.x, what.y, what.x + what.size[0], what.y + what.size[1]

    class Probe:
        def __init__(self) -> None:
            self.points: list = []

        def placed(self, sprite, axes, is_ink=False, **_) -> None:
            a, b, c, d, x, y = axes
            for u in (sprite.x, sprite.x + sprite.size[0]):
                for v in (sprite.y, sprite.y + sprite.size[1]):
                    self.points.append((a * u + b * v + x, c * u + d * v + y))
    probe = Probe()
    for name, clip in what.clips.items():
        for i in range(4):
            what.draw(probe, 0, 0, what.pose(name, clip.seconds * i / 4), name)
    xs, ys = zip(*probe.points)
    return min(xs), min(ys), max(xs), max(ys)


def _words(screen: Screen, text: str, x: float, y: float, size: int = 18) -> None:
    screen.canvas.blit(pygame.font.SysFont("segoeui,dejavusans,arial", size).render(text, True, (20, 30, 34)), (x, y))


def one(screen: Screen, name: str, what) -> None:
    sprites = what.sprites if isinstance(what, Rig) else [what]
    screen.load(sprites)
    w, h = screen.size
    px = screen.rows * 64 / h                    # units per pixel of the page
    screen.begin()
    screen.look(w / 2 * px, h / 2 * px)
    at = lambda x, y: (x * px, (h - y) * px)     # pixels from the upper left corner
    box = lambda x0, y0, x1, y1, color: screen.rect(*at(x0, y1), *at(x1, y0), color)
    box(0, 0, w, h, (226, 232, 224))
    x0, y0, x1, y1 = _bounds(what)
    large = min(4.0, 400 / max(1, x1 - x0), 330 / max(1, y1 - y0))
    for left, color in ((20, LIGHT), (460, DARK)):
        box(left, 50, left + 430, 410, color)
        _put(screen, what, *at(left + 215 - (x0 + x1) / 2 * large, 230 + (y0 + y1) / 2 * large), large * px)
    box(900, 50, 1260, 220, LIGHT)
    box(900, 240, 1260, 410, (236, 236, 236))
    _put(screen, what, *at(1080 - (x0 + x1) / 2 * GAME, 135 + (y0 + y1) / 2 * GAME), GAME * px)
    k = min(1.4, 150 / max(1, y1 - y0), 330 / max(1, x1 - x0))
    _put(screen, what, *at(1080 - (x0 + x1) / 2 * k, 325 + (y0 + y1) / 2 * k), k * px, tint=(0, 0, 0, 1))
    _words(screen, f"{name}: {x1 - x0:.0f} x {y1 - y0:.0f} units, {(x1 - x0) / 64:.1f} x {(y1 - y0) / 64:.1f} tiles", 20, 16)
    for text, x, y in (("game size", 906, 52), ("silhouette", 906, 242)):
        _words(screen, text, x, y, 14)
    if isinstance(what, Rig):
        k, many = min(1.0, 125 / (y1 - y0)), len(what.clips)
        columns = max(1, min(many, 4))
        for i, (clip, c) in enumerate(what.clips.items()):
            left, top = 20 + i % columns * 1240 / columns, 425 + i // columns * 146
            wide = 1240 / columns - 10
            box(left, top, left + wide, top + 138, LIGHT)
            n = max(3, int(wide / ((x1 - x0) * k * 0.8)))
            for j in range(n):
                _put(screen, what, *at(left + wide * (j + 0.5) / n - (x0 + x1) / 2 * k, top + 132 + y0 * k), k * px, clip, c.seconds * j / n)
            _words(screen, f"{clip} {c.seconds:g} s", left + 5, top + 2, 14)
    screen.end()


def everything(screen: Screen, drawings: dict) -> None:
    baked = {k: _ready(v, 1.5) for k, v in drawings.items() if k not in BIG}
    screen.load([s for v in baked.values() for s in (v.sprites if isinstance(v, Rig) else [v])])
    w, h = screen.size
    px, columns = screen.rows * 64 / h, math.ceil(math.sqrt(len(baked) * 1.7))
    rows = math.ceil(len(baked) / columns)
    screen.begin()
    screen.look(w / 2 * px, h / 2 * px)
    screen.rect(0, 0, w * px, h * px, LIGHT)
    for i, (name, what) in enumerate(baked.items()):
        cw, ch = w / columns, h / rows
        x, y = (i % columns + 0.5) * cw, (i // columns + 0.5) * ch
        x0, y0, x1, y1 = _bounds(what)
        k = min(1.3, cw * 0.86 / (x1 - x0), ch * 0.74 / (y1 - y0))
        _put(screen, what, (x - (x0 + x1) / 2 * k) * px, (h - y - (y0 + y1) / 2 * k) * px, k * px)
        _words(screen, name, x - cw / 2 + 4, y + ch / 2 - 20, 14)
    screen.end()


def _ready(make, density: float):
    what = make()
    return what.bake(density) if isinstance(what, Pen) else what


def main() -> None:
    from gallery import DRAWINGS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help=", ".join(DRAWINGS))
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    pygame.init()
    folder = Path(__file__).resolve().parent.parent / "pictures"
    folder.mkdir(exist_ok=True)
    unknown = [name for name in args.names if name not in DRAWINGS]
    if unknown:
        sys.exit(f"There is no drawing '{unknown[0]}'. There are: {', '.join(DRAWINGS)}")
    if args.out and len(args.names) > 1:         # all of them on one page
        screen = Screen()
        everything(screen, {name: DRAWINGS[name] for name in args.names})
        pygame.image.save(screen.snapshot(), args.out)
        print(args.out)
        return
    for name in args.names or ["all"]:
        screen = Screen()
        if name == "all":
            everything(screen, DRAWINGS)
        else:
            one(screen, name, _ready(DRAWINGS[name], 1.0 if name in BIG else 2.0))
        path = Path(args.out) if args.out else folder / f"{name}.png"
        pygame.image.save(screen.snapshot(), path)
        print(path)


if __name__ == "__main__":
    main()
