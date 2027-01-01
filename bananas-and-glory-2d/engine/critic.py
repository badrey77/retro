"""Reads a level like an experienced designer: what is impossible, what is unfair, and what is dull."""
from __future__ import annotations

from dataclasses import dataclass

from .level import ANIMALS, CRUMBLE, LEDGE, SOLID, Level
from .runner import Runner
from .solver import Report, solve

WRONG, CAREFUL = "WRONG", "careful"
NAMES = {"s": "snake", "B": "boar", "j": "frog", "k": "snail"}        # those who stand on the ground


@dataclass(frozen=True)
class Note:
    weight: str                   # WRONG: has to be mended; careful: look at it, and decide
    text: str
    column: int = 0


def judge(level: Level, report: Report | None = None) -> tuple[Report, list[Note]]:
    report = report or solve(level)
    notes: list[Note] = []
    where = lambda c: f"column {int(c)} ({level.section(c)})"

    def say(weight: str, text: str, column: float = 0) -> None:
        notes.append(Note(weight, text, int(column)))

    if not report.is_solved:
        cells = [p for p in report.places if p[0] != "raft"]
        far = max(cells, key=lambda p: p[1])
        say(WRONG, f"the goal cannot be reached; the farthest place is {where(far[1])}, row {far[2]}", far[1])
    for t in report.missed("GC"):
        say(WRONG, f"{'golden banana' if t.kind == 'G' else 'checkpoint'} at {where(t.x)}, row {int(t.y)}, cannot be reached", t.x)
    missed = report.missed("bh")
    if missed:
        say(CAREFUL, f"{len(missed)} bananas or hearts cannot be reached, the first at {where(missed[0].x)}, row {int(missed[0].y)}", missed[0].x)
    if len(level.of("G")) != 3:
        say(WRONG, f"there are {len(level.of('G'))} golden bananas; every level has three")
    if report.is_solved and report.stuck:
        pits = sorted(p for p in report.stuck if p[0] == "cell")
        if pits:
            say(WRONG, f"no way back from {len(pits)} places, the first at {where(pits[0][1])}, row {pits[0][2]}: make it deadly, or give it a way out", pits[0][1])
    if level.height < 13:
        say(CAREFUL, f"only {level.height} rows; the screen shows 13, so the level floats above or below nothing")
    # where the player has to look
    stands = {(p[1], p[2]) for p in report.places if p[0] == "cell"}
    start = level.start[0]
    safe_spots = [(t.x, t.y, "checkpoint") for t in level.of("C")] + [(*level.start, "start")]
    for t in level.things:
        if t.kind in "sBtjwk":
            for x, y, what in safe_spots:
                if abs(t.x - x) < 5 and abs(t.y - y) < 3:
                    say(CAREFUL, f"an animal {abs(t.x - x):.0f} tiles from the {what} at {where(x)}: whoever comes back there is bitten at once", t.x)
        if t.kind in "sBjk":
            floor = level.cell(int(t.x), int(t.y) - 1)
            if floor not in (SOLID, LEDGE):
                say(WRONG, f"the {NAMES[t.kind]} at {where(t.x)} has no ground under it", t.x)
            else:
                room = _room(level, int(t.x), int(t.y))
                least = {"s": 4, "B": 8, "j": 1, "k": 3}[t.kind]
                if room < least:
                    say(CAREFUL, f"the {NAMES[t.kind]} at {where(t.x)} has {room} tiles; it wants {least}", t.x)
        if t.kind == "w":
            high = next((n for n in range(1, 12) if level.cell(int(t.x), int(t.y) - n)), 12)
            if high < 4:
                say(CAREFUL, f"the spider at {where(t.x)} hangs {high - 1} above the floor; below 3 nobody gets past it", t.x)
            if not any(level.cell(int(t.x), int(t.y) + n) == SOLID for n in range(1, 4)):
                say(CAREFUL, f"the spider at {where(t.x)} has no ceiling within 3 tiles to hang from", t.x)
    if level.dark > 0.3:
        bright = sorted([start, *(t.x for t in level.things if t.kind in "*CGF")])
        for a, b in zip(bright, bright[1:]):
            if b - a > 18:
                say(CAREFUL, f"{b - a:.0f} tiles without a light from {where(a)}; a lamp shows 5 to each side", a)
    for c, r in sorted(level.thorns):
        if (c - 1, r) not in level.thorns:
            n = 1
            while (c + n, r) in level.thorns:
                n += 1
            if n > 5 and not any((k, r + j) in stands for k in range(c, c + n) for j in range(1, 5)):
                say(CAREFUL, f"{n} thorns in a row at {where(c)}: a single jump covers 5", c)
    # the way from start to goal
    if report.is_solved:
        route = report.route()
        marks = [(start, "start")] + [(t.x, "checkpoint") for t in sorted(level.of("C"), key=lambda t: t.x)] + [(level.of("F")[0].x, "goal")]
        for (a, _), (b, what) in zip(marks, marks[1:]):
            if b - a > 75:
                say(CAREFUL, f"{b - a:.0f} tiles without a checkpoint before the {what} at {where(b)}; 40 to 70 are good", b)
        # dull: nothing but a floor
        busy = {int(t.x) for t in level.things if t.kind not in "PF*"} | {c for c, _ in level.thorns | level.springs | level.vines | level.water} | {int(t.ax) for t in level.tracks}
        busy |= {c for c in range(1, level.width) if _floor(level, c) != _floor(level, c - 1)}
        last = int(start)
        for c in [*sorted(busy), int(level.of("F")[0].x)]:
            if c - last > 12:
                say(CAREFUL, f"{c - last} tiles in which nothing happens, from {where(last)}", last)
            last = max(last, c)
        for _, jump in route:
            if jump.plan and jump.path[-1][1] < jump.path[0][1] - 7:
                say(CAREFUL, f"a fall of {jump.path[0][1] - jump.path[-1][1]:.0f} tiles at {where(jump.path[0][0])}: nobody sees where they land", jump.path[0][0])
    notes.sort(key=lambda n: (n.weight != WRONG, n.column))
    return report, notes


def _room(level: Level, c: int, r: int) -> int:
    n = 1
    for way in (-1, 1):
        k = c + way
        while level.cell(k, r - 1) in (SOLID, LEDGE) and level.cell(k, r) not in (SOLID, CRUMBLE) and (k, r) not in level.thorns and abs(k - c) < 20:
            n += 1
            k += way
    return n


def _floor(level: Level, c: int) -> int:
    return next((r for r in range(level.height - 1, -1, -1) if level.cell(c, r)), -1)


def rhythm(level: Level, report: Report) -> list[tuple[str, int, int, int, int, int]]:
    """For every section: first column, width, jumps that are needed, dangers, bananas."""
    jumps = [jump.path[0][0] for _, jump in report.route() if jump.plan] if report.is_solved else []
    out = []
    for name, first, wide in level.sections:
        inside = lambda x: first <= x < first + wide
        dangers = sum(t.kind in ANIMALS and inside(t.x) for t in level.things) + len({c for c, r in level.thorns if inside(c) and (c - 1, r) not in level.thorns})
        out.append((name, first, wide, sum(map(inside, jumps)), dangers, sum(t.kind == "b" and inside(t.x) for t in level.things)))
    return out
