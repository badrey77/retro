"""Checks a level and draws it: python -m tools.level jungle-1
The picture shows the whole level in strips. Green dots: can be stood on. White: one way from the start to the goal.
  --plain     without the marks
  --at 40     how it looks in the game around column 40"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pygame

from engine.critic import WRONG, judge, rhythm
from engine.level import ANIMALS, Level, LevelError, keys, load
from engine.solver import Report


def tell(level: Level, report: Report, notes) -> bool:
    jumps = sum(1 for _, j in report.route() if j.plan) if report.is_solved else 0
    print(f"{level.key}: {level.name}, {level.width} x {level.height} tiles, {len(level.of('b'))} bananas, {len([t for t in level.things if t.kind in ANIMALS])} animals, {len(level.of('C'))} checkpoints, "
          + (f"can be finished with {jumps} jumps" if report.is_solved else "CANNOT BE FINISHED"))
    print(f"  {'section':24} {'from':>4} {'wide':>4} {'jumps':>5} {'danger':>6} {'bananas':>7}")
    for name, first, wide, j, d, b in rhythm(level, report):
        print(f"  {name[:24]:24} {first:4} {wide:4} {j:5} {d:6} {b:7}")
    for n in notes:
        print(f"  {n.weight}: {n.text}")
    if not notes:
        print("  nothing to complain about")
    return not any(n.weight == WRONG for n in notes)


def _view(level: Level, zoom: float):
    from engine.screen import Screen
    from engine.view import View
    from engine.world import World
    from gallery import make_cast, make_theme
    screen = Screen()
    view = View(screen, make_theme(level.theme), make_cast())
    world = World(level, is_god=True)
    view.begin(world, zoom)
    return screen, view, world


def picture(level: Level, report: Report, path: Path, is_plain: bool) -> None:
    """Strips of about 48 tiles."""
    zoom = min(0.5, 13.5 / (level.height + 1))
    screen, view, world = _view(level, zoom)
    w, h = screen.size
    wide = screen.span[0] / 64 / zoom
    high = round(min(h, (level.height + 1) * 64 * zoom * h / screen.span[1]))
    count = max(1, -(-level.width // int(wide)))
    page = pygame.Surface((w, count * (high + 20)))
    small = pygame.font.SysFont("segoeui,dejavusans,arial", 13)
    for i in range(count):
        cam = view.camera
        cam.x, cam.y = (i + 0.5) * int(wide) * 64, level.height * 32
        view._at = level.start
        screen.begin()
        view.draw()
        screen.end()
        strip = screen.snapshot()
        k = h / screen.span[1] * zoom
        at = lambda x, y: (round(w / 2 + (x * 64 - cam.x) * k), round(h / 2 - (y * 64 - cam.y) * k))
        if not is_plain:
            for place in report.places:
                if place[0] != "raft":
                    pygame.draw.circle(strip, (255, 70, 70) if place in report.stuck else (70, 255, 110), at(place[1] + 0.5, place[2] + 0.12), 3)
            for _, jump in (report.route() if report.is_solved else []):
                if len(jump.path) > 1:
                    pygame.draw.lines(strip, (255, 255, 255), False, [at(x, y + 0.3) for x, y in jump.path], 2)
            for t in report.missed("bGhC"):
                pygame.draw.circle(strip, (255, 40, 40), at(t.x, t.y + 0.5), 12, 3)
            for name, first, _ in level.sections:
                x = at(first, 0)[0]
                pygame.draw.line(strip, (20, 30, 40), (x, 0), (x, h), 1)
        y = i * (high + 20)
        page.blit(strip, (0, y + 20), (0, (h - high) // 2, w, high))
        pygame.draw.rect(page, (24, 30, 36), (0, y, w, 20))
        for c in range(0, level.width, 10):
            page.blit(small.render(str(c), True, (190, 200, 200)), (at(c, 0)[0], y + 1))
        for name, first, _ in level.sections:
            page.blit(small.render(f"   {name}", True, (255, 214, 90)), (at(first, 0)[0] + 16, y + 1))
    pygame.image.save(page, path)


def close_up(level: Level, column: float, path: Path) -> None:
    from engine.runner import Controls
    screen, view, world = _view(level, 1.0)
    row = next((r for r in range(level.height) if level.cell(int(column), r) and not level.cell(int(column), r + 1)), 2) + 1
    world.runner.put(column + 0.5, row)
    view.camera.jump_to(world.runner)
    for _ in range(20):
        world.update(1 / 60, Controls())
        view.update(1 / 60)
    screen.begin()
    view.draw()
    screen.end()
    pygame.image.save(screen.snapshot(), path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("names", nargs="*", help=f"a level ({', '.join(keys())}) or a path to a .txt file; nothing means all")
    parser.add_argument("--plain", action="store_true")
    parser.add_argument("--at", type=float)
    parser.add_argument("--no-picture", action="store_true")
    args = parser.parse_args()
    pygame.init()
    folder = Path(__file__).resolve().parent.parent / "pictures"
    folder.mkdir(exist_ok=True)
    is_good = True
    for name in args.names or keys():
        try:
            level = load(name)
        except (LevelError, OSError) as problem:
            print(f"{name}: {problem}")
            is_good = False
            continue
        report, notes = judge(level)
        is_good &= tell(level, report, notes)
        if args.at is not None:
            path = folder / f"{level.key}-at-{args.at:g}.png"
            close_up(level, args.at, path)
            print(f"  {path}")
        elif not args.no_picture:
            path = folder / f"{level.key}.png"
            picture(level, report, path, args.plain)
            print(f"  {path}")
    sys.exit(0 if is_good else 1)


if __name__ == "__main__":
    main()
