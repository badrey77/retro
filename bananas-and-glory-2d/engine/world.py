"""A level in motion: animals, bananas, hearts. Tells in `events` what happens, for pictures and sounds."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .level import CRUMBLE, LEDGE, SOLID, Level, Thing
from .runner import STEP, Controls, Raft, Runner

HEARTS = 3


@dataclass(frozen=True)
class Event:
    kind: str
    x: float
    y: float
    what: str = ""


@dataclass(eq=False)
class Pickup:
    kind: str                     # b, G, h
    x: float
    y: float                      # its middle
    is_taken: bool = False


class Foe:
    """Habits by letter: s walks, B charges, f flies up and down, t flies to and fro, j leaps, w drops on a thread, k creeps. x is the middle, y the feet."""

    SIZE = {"s": (0.42, 0.5), "B": (0.55, 0.9), "f": (0.38, 0.6), "t": (0.42, 0.6), "j": (0.42, 0.7), "w": (0.42, 0.75), "k": (0.5, 0.8)}      # half its width, and its height
    WALK, CHARGE, SIGHT = 1.6, 6.2, 7.0
    SHARP = "k"                   # whoever jumps on these is sorry

    def __init__(self, thing: Thing, level: Level) -> None:
        self.kind, self.x, self.y = thing.kind, thing.x, thing.y
        self.home = thing.x, thing.y
        self.half, self.high = self.SIZE[thing.kind]
        self.side, self.mood, self.timer = -1, "calm", 0.0      # calm, angry, tired, gone
        # the spider: where its thread is fixed, and how far down it gets
        c, row = int(thing.x), int(thing.y)
        self.top = next((r for r in range(row + 1, level.height) if level.cell(c, r) == SOLID), level.height)
        self.bottom = next((r + 1 for r in range(row - 1, max(-1, row - 10), -1) if level.cell(c, r) or (c, r) in level.water), max(0, row - 9)) + 0.15
        # how far it can walk without falling or running into something
        self.low, self.most = thing.x, thing.x
        row = int(thing.y)
        for way in (-1, 1):
            c = int(thing.x)
            while level.cell(c + way, row) not in (SOLID, CRUMBLE) and level.cell(c + way, row - 1) in (SOLID, LEDGE) and (c + way, row) not in level.thorns and abs(c + way - thing.x) < 9:
                c += way
            if way < 0:
                self.low = c + self.half
            else:
                self.most = c + 1 - self.half

    def update(self, time: float, runner: Runner) -> str:
        dt = STEP
        self.timer += dt
        if self.mood == "gone":
            return ""
        if self.kind in "ft":
            s = math.sin(time * 1.9 + self.home[0])
            if self.kind == "f":
                self.y, self.side = self.home[1] + 1.4 * s, 1 if runner.x > self.x else -1
            else:
                x = self.home[0] + 2.6 * s
                self.side, self.x = 1 if x > self.x else -1, x
                self.y = self.home[1] + 0.2 * math.sin(time * 5)
            return ""
        if self.kind == "j":                     # angry is in the air, tired has just landed
            t = (time + self.home[0] * 0.37) % 2.4 - 1.5
            self.y = self.home[1] + max(0.0, 3.0 * (1 - (t / 0.45 - 1) ** 2)) if t > 0 else self.home[1]
            self.mood = "angry" if t > 0 else "tired" if t < -1.2 else "calm"
            self.side = 1 if runner.x > self.x else -1
            return ""
        if self.kind == "w":
            return self._hunt(runner)
        told = ""
        pace = self.WALK * (0.45 if self.kind == "k" else 1)
        if self.kind == "B":
            off = runner.x - self.x
            sees = abs(off) < self.SIGHT and abs(runner.y - self.y) < 1.6 and self.low - 1 < runner.x < self.most + 1
            if self.mood == "calm" and sees:
                self.mood, self.timer, self.side, told = "angry", 0.0, 1 if off > 0 else -1, "growl"
            if self.mood == "angry":
                pace = 0.0 if self.timer < 0.5 else self.CHARGE      # it scrapes its hoof first: time to jump
                if self.timer > 2.2:
                    self.mood, self.timer = "tired", 0.0
            elif self.mood == "tired":
                pace = 0.0
                if self.timer > 0.9:
                    self.mood = "calm"
        self.x += self.side * pace * dt
        if not self.low < self.x < self.most:
            self.x = min(self.most, max(self.low, self.x))
            self.side = -self.side
            if self.mood == "angry" and self.timer > 0.5:
                self.mood, self.timer = "tired", 0.0
        return told

    def _hunt(self, runner: Runner) -> str:
        """The spider. High above, one can run through below it; where the ceiling is low, one has to wait."""
        off, told = runner.x - self.x, ""
        self.side = 1 if off > 0 else -1
        if self.mood == "calm":
            self.y = min(self.home[1], self.y + 2.6 * STEP)
            if self.y == self.home[1] and abs(off) < 4.5 and -1 < self.y - runner.y < 10:
                self.mood, self.timer, told = "angry", 0.0, "growl"
        elif self.mood == "angry" and self.timer > 0.3:      # it trembles first
            self.y = max(self.bottom, self.y - 14 * STEP)
            if self.y == self.bottom:
                self.mood, self.timer = "tired", 0.0
        elif self.mood == "tired" and self.timer > 0.7:
            self.mood = "calm"
        return told


class World:
    CRACK, GONE = 0.5, 2.6        # seconds until crumbling ground breaks, and until it is back

    def __init__(self, level: Level, hearts: int = HEARTS, is_god: bool = False) -> None:
        self.level, self.is_god = level, is_god
        self.time = self.clock = 0.0
        self.runner = Runner(*level.start)
        self.most_hearts = self.hearts = hearts
        self.pickups = [Pickup(t.kind, t.x, t.y + 0.5) for t in level.things if t.kind in "bGh"]
        self.foes = [Foe(t, level) for t in level.things if t.kind in Foe.SIZE]
        self.rafts = [Raft(t) for t in level.tracks]
        self.broken: dict[tuple[int, int], float] = {}      # crumbling cells, and since when
        self.home = self.safe = level.start
        self.reached: set[Thing] = set()
        self.safe_time = self.hurt_time = 0.0
        self.is_done, self.lost = False, 0
        self.events: list[Event] = []
        self._left = 0.0
        self.before = self.runner.x, self.runner.y
        self.vines, self.springs = level.vines, level.springs

    @property
    def bananas(self) -> int:
        return sum(p.is_taken for p in self.pickups if p.kind == "b")

    @property
    def golds(self) -> list[bool]:
        return [p.is_taken for p in self.pickups if p.kind == "G"]

    def cell(self, column: int, row: int) -> int:
        kind = self.level.cell(column, row)
        return 0 if kind == CRUMBLE and self.broken.get((column, row), 0.0) > self.CRACK else kind

    def update(self, dt: float, controls: Controls) -> float:
        """Returns how far it is from the last step to the next, from 0 to 1, to draw things in between."""
        self._left = min(self._left + dt, 0.1)
        while self._left >= STEP:
            self._left -= STEP
            self.step(controls)
            controls.jump = controls.spin = False
        return self._left / STEP

    def step(self, c: Controls) -> None:
        r = self.runner
        self.before = r.x, r.y
        self.time += STEP
        if not self.is_done and (self.clock or c.x or c.jump or c.up):
            self.clock += STEP
        if self.is_done or self.hurt_time > 0:
            c = Controls()
        self.safe_time, self.hurt_time = max(0.0, self.safe_time - STEP), max(0.0, self.hurt_time - STEP)
        for raft in self.rafts:
            raft.update(self.time)
        for spot in list(self.broken):
            self.broken[spot] += STEP
            if self.broken[spot] > self.GONE and not (abs(r.x - spot[0] - 0.5) < 0.9 and -r.HIGH - 0.1 < r.y - spot[1] < 1):
                del self.broken[spot]
        r.step(self, self.rafts, c)
        for kind in r.told:
            self._tell(kind)
        for spot in r.under:
            if self.level.cell(*spot) == CRUMBLE and spot not in self.broken:
                self.broken[spot] = 0.0
                self._tell("crack", spot[0] + 0.5, spot[1] + 1.0)
        if r.ground and not r.raft and self.safe_time <= 0 and len(r.under) and all(self.level.cell(*u) in (SOLID, LEDGE) for u in r.under):
            k = int(r.x)
            if all(self.level.cell(k + i, r.under[0][1]) in (SOLID, LEDGE) and (k + i, r.under[0][1] + 1) not in self.level.thorns for i in (-1, 0, 1)):
                self.safe = k + 0.5, r.y
        self._meet()

    def _tell(self, kind: str, x: float | None = None, y: float | None = None, what: str = "") -> None:
        self.events.append(Event(kind, self.runner.x if x is None else x, self.runner.y if y is None else y, what))

    def _meet(self) -> None:
        r, level = self.runner, self.level
        for p in self.pickups:
            if not p.is_taken and abs(p.x - r.x) < 0.7 and -0.35 < p.y - r.y < 1.55:
                p.is_taken = True
                if p.kind == "h":
                    self.hearts = min(self.most_hearts, self.hearts + 1)
                self._tell({"b": "banana", "G": "gold", "h": "heart"}[p.kind], p.x, p.y)
        for foe in self.foes:
            told = foe.update(self.time, r)
            if told:
                self._tell(told, foe.x, foe.y, foe.kind)
            if foe.mood != "gone":
                self._touch(foe)
        for c in range(int(r.x - r.HALF + 0.12), int(r.x + r.HALF - 0.12) + 1):
            for row in range(int(r.y + 0.05), int(r.y + r.HIGH - 0.2) + 1):
                if (c, row) in level.thorns:
                    hangs = level.cell(c, row - 1) not in (SOLID, LEDGE, CRUMBLE) and level.cell(c, row + 1) == SOLID
                    if (r.y + r.HIGH > row + 0.45) if hangs else (r.y < row + 0.55):
                        self._hurt(c + 0.5, "thorns")
        for thing in level.things:
            if thing.kind == "C" and thing not in self.reached and abs(thing.x - r.x) < 0.8 and -1 < r.y - thing.y < 3:
                self.reached.add(thing)
                self.home = thing.x, thing.y
                self._tell("checkpoint", thing.x, thing.y)
            elif thing.kind == "F" and not self.is_done and abs(thing.x - r.x) < 0.8 and abs(thing.y - r.y) < 2 and r.ground:
                self.is_done = True
                self._tell("done")
        if (int(r.x), int(r.y + 0.5)) in level.water or r.y < -2:
            self._tell("splash" if r.y >= -1 else "fell")
            self._lose("water")
            r.put(*self.safe)
            self.safe_time = 1.4

    def _touch(self, foe: Foe) -> None:
        r = self.runner
        reach = 0.75 if r.spin > 0 else 0.0
        if abs(foe.x - r.x) > foe.half + r.HALF - 0.08 + reach or not -r.HIGH + 0.15 < r.y - foe.y < foe.high:
            return
        if r.spin > 0 or foe.kind not in foe.SHARP and r.vy < -1 and r.y - foe.y > foe.high * 0.35:
            foe.mood, foe.timer = "gone", 0.0
            if r.spin <= 0:
                r.vy, r.can_double, r.since_ground = r.JUMP * 0.8, True, 99.0
            self._tell("beat", foe.x, foe.y, foe.kind)
        else:
            self._hurt(foe.x, foe.kind)

    def _hurt(self, x: float, what: str) -> None:
        r = self.runner
        if self.safe_time > 0 or self.is_god or self.is_done:
            return
        r.climbs, r.ground, r.raft = False, False, None
        r.vx, r.vy = (6.0 if r.x > x else -6.0), 9.0
        self.safe_time, self.hurt_time = 1.5, 0.35
        self._lose(what)

    def _lose(self, what: str) -> None:
        if self.is_god:
            return
        self.hearts -= 1
        self._tell("hurt", what=what)
        if self.hearts <= 0:
            self.hearts, self.lost, self.safe = self.most_hearts, self.lost + 1, self.home
            self.runner.put(*self.home)
            self._tell("lost")
