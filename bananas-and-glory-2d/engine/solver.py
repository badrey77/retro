"""Plays a level with the real physics in every way it can think of, and finds out which places can be reached.
What it reaches can truly be reached. What it does not reach is at least too hard to ask of a player."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field

from .level import CRUMBLE, LEDGE, SOLID, Level, Thing
from .runner import STEP, Controls, Raft, Runner

PHASES = 6                        # moments of a raft's way from which jumps are tried


@dataclass(frozen=True)
class Plan:
    """One way to jump. Times are seconds after take-off."""
    way: int                      # -1, 0, 1
    hold: float                   # how long the button is held
    second: float | None          # when the second jump comes
    stop: float                   # when the direction is let go
    jumps: bool = True


def _plans() -> list[Plan]:
    plans = [Plan(0, 1, None, 9), Plan(0, 1, 0.38, 9)]
    for way in (-1, 1):
        plans += [Plan(way, 0, None, 9, False), Plan(way, 0, None, 0.12, False), Plan(way, 0, 0.12, 9, False), Plan(way, 0, None, 9), Plan(way, 1, None, 9), Plan(way, 1, None, 0.3),
                  Plan(way, 1, None, 0.5), Plan(way, 1, 0.38, 9), Plan(way, 1, 0.38, 0.55), Plan(way, 1, 0.38, 0.8), Plan(way, 1, 0.62, 9), Plan(way, 1, 0.55, 0.75)]
    return plans


PLANS = _plans()


@dataclass
class Jump:
    """How the solver came from one place to another."""
    plan: Plan | None             # None: it walked, climbed or rode
    path: list[tuple[float, float]]


@dataclass
class Report:
    level: Level
    places: set = field(default_factory=set)           # ("cell", column, row) to stand on, ("vine", column, row), ("raft", number)
    touched: set = field(default_factory=set)          # things that were touched
    came: dict = field(default_factory=dict)           # place -> (place before, Jump)
    goal: object = None
    stuck: set = field(default_factory=set)            # places from which there is no way to the goal

    @property
    def is_solved(self) -> bool:
        return self.goal is not None

    def missed(self, kinds: str) -> list[Thing]:
        return [t for t in self.level.things if t.kind in kinds and t not in self.touched]

    def route(self) -> list[tuple[object, Jump]]:
        """From the start to the goal."""
        out, place = [], self.goal
        while place is not None and self.came[place][0] is not None:
            before, jump = self.came[place]
            out.append((place, jump))
            place = before
        return out[::-1]


class _Still:
    """The level as the runner sees it, with crumbling ground that holds while one jumps."""

    def __init__(self, level: Level) -> None:
        self.cell, self.vines, self.springs = level.cell, level.vines, level.springs


class Solver:
    LONGEST = 3.2                 # seconds in the air

    def __init__(self, level: Level) -> None:
        self.level, self.still = level, _Still(level)
        self.report = Report(level)
        self._edges: dict = defaultdict(set)
        self._things: dict[tuple[int, int], list[Thing]] = defaultdict(list)
        for t in level.things:
            if t.kind in "bGhCF":
                self._things[int(t.x), int(t.y)].append(t)
        self._moving = [(min(t.ax, t.bx) - 16, max(t.ax, t.bx) + 16) for t in level.tracks]

    def solve(self) -> Report:
        report, level = self.report, self.level
        x, y = level.start
        row = int(y)
        while row > 0 and not self._stands(int(x), row):
            row -= 1
        first = ("cell", int(x), row)
        report.places.add(first)
        report.came[first] = (None, None)
        todo = deque([first])
        while todo:
            place = todo.popleft()
            for after, jump in self._ways(place):
                self._edges[after].add(place)
                if after not in report.places:
                    report.places.add(after)
                    report.came[after] = (place, jump)
                    todo.append(after)
        goal = level.of("F")[0]
        spot = ("cell", int(goal.x), int(goal.y))
        if spot in report.places:
            report.goal = spot
            good, todo = {spot}, deque([spot])
            while todo:
                for before in self._edges[todo.popleft()]:
                    if before not in good:
                        good.add(before)
                        todo.append(before)
            report.stuck = report.places - good
        return report

    # --- where one can be ---

    def _stands(self, c: int, r: int) -> bool:
        cell = self.level.cell
        return bool(cell(c, r - 1)) and cell(c, r) not in (SOLID, CRUMBLE) and cell(c, r + 1) not in (SOLID, CRUMBLE) and (c, r) not in self.level.thorns and (c, r) not in self.level.water

    def _place(self, runner: Runner, rafts) -> tuple | None:
        if runner.raft:
            return "raft", rafts.index(runner.raft)
        r = int(runner.y + 0.5)
        for c in sorted({int(runner.x), *(u[0] for u in runner.under)}, key=lambda c: abs(c + 0.5 - runner.x)):
            if self._stands(c, r):
                return "cell", c, r
        return None

    def _touch(self, x: float, y: float) -> None:
        for c in (int(x - 0.45), int(x + 0.45)):
            for r in range(int(y - 0.1), int(y + 1.3) + 1):
                for t in self._things.get((c, r), ()):
                    if abs(t.x - x) < 0.7 and -0.35 < t.y + 0.5 - y < 1.55:
                        self.report.touched.add(t)

    def _ways(self, place):
        kind = place[0]
        if kind == "cell":
            _, c, r = place
            self._touch(c + 0.5, r)
            for way in (-1, 1):
                if self._stands(c + way, r) and (c + way, r) not in self.level.springs:
                    yield ("cell", c + way, r), Jump(None, [(c + 0.5, r), (c + way + 0.5, r)])
            if (c, r) in self.level.vines:
                yield ("vine", c, r), Jump(None, [(c + 0.5, r)])
            row = r - 1
            if self.level.cell(c, row) == LEDGE and (c, row) in self.level.vines:
                yield ("vine", c, row), Jump(None, [(c + 0.5, r)])
            if self.level.cell(c, row) == CRUMBLE:
                yield from self._drop(c, row)
            # from the middle of a long floor nothing new can be reached
            inside = all(self._stands(c + k, r) for k in (-3, -2, -1, 1, 2, 3)) and c % 3
            if inside and not any(a < c < b for a, b in self._moving) and not any((c, r + k) in self.level.vines for k in range(1, 4)):
                return
            times = [0.0]
            if any(a < c < b for a, b in self._moving):
                longest = max(t.period for t, (a, b) in zip(self.level.tracks, self._moving) if a < c < b)
                times = [longest * i / PHASES for i in range(PHASES)]
            for plan in PLANS:
                runs = plan.way and self._stands(c - plan.way, r)
                x = c + 0.5 + plan.way * (0.0 if plan.jumps else 0.45)
                for time in times:
                    yield from self._fly(x, r, plan.way * Runner.PACE if runs else 0.0, plan, time)
        elif kind == "vine":
            _, c, r = place
            self._touch(c + 0.5, r)
            for way in (-1, 1):
                if (c, r + way) in self.level.vines:
                    yield ("vine", c, r + way), Jump(None, [(c + 0.5, r), (c + 0.5, r + way)])
            if self._stands(c, r):
                yield ("cell", c, r), Jump(None, [(c + 0.5, r)])
            for plan in PLANS:
                if plan.jumps:
                    yield from self._fly(c + 0.5, r, 0.0, plan, 0.0, climbs=True)
        else:
            track = self.level.tracks[place[1]]
            for i in range(PHASES * 2):
                time = track.period * i / (PHASES * 2)
                x, y = track.place(time)
                self._touch(x, y)
                for plan in PLANS:
                    yield from self._fly(x + plan.way * (0.5 if plan.jumps else 1.0), y, plan.way * Runner.PACE * 0.9, plan, time, raft=place[1])

    def _drop(self, c: int, row: int):
        """Waiting on crumbling ground until it gives way."""
        level, top = self.level, row + 1
        while row >= 0 and level.cell(c, row) in (0, CRUMBLE) and (c, row) not in level.water and (c, row) not in level.thorns:
            row -= 1
        if row >= 0 and self._stands(c, row + 1):
            for r in range(row + 1, top):
                self._touch(c + 0.5, r)
            yield ("cell", c, row + 1), Jump(None, [(c + 0.5, top), (c + 0.5, row + 1)])

    def _fly(self, x: float, y: float, vx: float, plan: Plan, time: float, climbs: bool = False, raft: int | None = None):
        rafts = [Raft(t) for t, (a, b) in zip(self.level.tracks, self._moving)]
        near = [q for q, (a, b) in zip(rafts, self._moving) if a < x < b]
        for q in near:
            q.update(time)
        r = Runner(x, y)
        r.vx, r.climbs = vx, climbs
        r.ground = not climbs
        c, t, path, level = Controls(), 0.0, [(x, y)], self.level
        c.jump = plan.jumps
        while t < self.LONGEST:
            c.x = plan.way if t < plan.stop else 0.0
            c.holds = t < plan.hold or plan.second is not None and t >= plan.second
            if plan.second is not None and plan.second <= t < plan.second + STEP:
                c.jump = True
            for q in near:
                q.update(time + t)
            r.step(self.still, near, c)
            c.jump = False
            t += STEP
            path.append((r.x, r.y))
            if (int(r.x), int(r.y + 0.5)) in level.water or r.y < -1 or self._pricks(r):
                return
            self._touch(r.x, r.y)
            spot = int(r.x), int(r.y + 0.6)
            if spot in level.vines and t > 0.25:
                yield ("vine", *spot), Jump(plan, path[:])
            if r.ground and (t > 0.05 or not plan.jumps):
                place = self._place(r, rafts)
                if place and (place != ("raft", raft)):
                    if place[0] == "cell" or t > 0.1:
                        yield place, Jump(plan, path)
                if t > 0.15 or not place:
                    return

    def _pricks(self, r: Runner) -> bool:
        if not self.level.thorns:
            return False
        for c in (int(r.x - r.HALF + 0.12), int(r.x + r.HALF - 0.12)):
            for row in range(int(r.y + 0.05), int(r.y + r.HIGH - 0.2) + 1):
                if (c, row) in self.level.thorns:
                    hangs = not self.level.cell(c, row - 1) and self.level.cell(c, row + 1) == SOLID
                    if (r.y + r.HIGH > row + 0.45) if hangs else (r.y < row + 0.55):
                        return True
        return False


def solve(level: Level) -> Report:
    return Solver(level).solve()
