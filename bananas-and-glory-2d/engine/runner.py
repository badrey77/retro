"""How the monkey moves. The solver uses exactly the same code, so what it proves is true in the game."""
from __future__ import annotations

from dataclasses import dataclass

from .level import CRUMBLE, LEDGE, SOLID, Track

STEP = 1 / 60                     # seconds


@dataclass
class Controls:
    x: float = 0.0                # -1 to 1
    up: float = 0.0
    jump: bool = False            # was pressed just now
    holds: bool = False           # is held
    spin: bool = False


class Raft:
    def __init__(self, track: Track) -> None:
        self.track = track
        self.x, self.y = track.place(0.0)
        self.dx = self.dy = 0.0
        self.half = track.WIDTH / 2

    def update(self, time: float) -> None:
        x, y = self.track.place(time)
        self.dx, self.dy = x - self.x, y - self.y
        self.x, self.y = x, y


class Runner:
    """x is the middle, y the feet."""

    HALF, HIGH = 0.27, 1.2
    PACE, GRIP, AIR = 7.4, 70.0, 48.0
    JUMP, SECOND, SPRING = 15.4, 13.2, 22.5
    RISE, CUT, FALL, MOST = 37.0, 85.0, 47.0, 18.0      # gravity: while holding, after letting go, and falling; the highest speed
    COYOTE, BUFFER = 0.10, 0.13   # seconds after the edge, and before the ground, in which a jump still counts
    CLIMB = 4.6
    SPIN, SPIN_REST = 0.38, 0.22

    __slots__ = ("x", "y", "vx", "vy", "ground", "raft", "climbs", "can_double", "since_ground", "wants_jump", "spin", "spin_rest", "side", "since_vine", "told", "under")

    def __init__(self, x: float, y: float) -> None:
        self.put(x, y)
        self.side = 1

    def put(self, x: float, y: float) -> None:
        self.x, self.y, self.vx, self.vy = x, y, 0.0, 0.0
        self.ground, self.raft, self.climbs, self.can_double = False, None, False, True
        self.since_ground = self.since_vine = 9.0
        self.wants_jump = self.spin = self.spin_rest = 0.0
        self.told: list[str] = []                # what happened in the last step
        self.under: list[tuple[int, int]] = []   # cells it stands on

    def step(self, level, rafts, c: Controls) -> None:
        """level needs cell(column, row), vines and springs."""
        dt, told = STEP, self.told
        told.clear()
        self.spin_rest = max(0.0, self.spin_rest - dt) if self.spin <= 0 else self.spin_rest
        self.spin = max(0.0, self.spin - dt)
        if c.spin and self.spin <= 0 and self.spin_rest <= 0 and not self.climbs:
            self.spin, self.spin_rest = self.SPIN, self.SPIN_REST
            told.append("spin")
        self.wants_jump = self.BUFFER if c.jump else max(0.0, self.wants_jump - dt)
        self.since_vine += dt
        if c.x:
            self.side = 1 if c.x > 0 else -1
        on_vine = (int(self.x), int(self.y + 0.6)) in level.vines
        if on_vine and not self.climbs and abs(c.up) > 0.5 and self.since_vine > 0.25 and not (self.ground and c.up < 0):
            self.climbs, self.can_double = True, True
            self.ground, self.raft = False, None
            told.append("grab")
        elif self.climbs and not on_vine:
            self.climbs = False
        if self.wants_jump:
            self._jump()
        if self.climbs:
            self.vx = 0.0
            self.x += (int(self.x) + 0.5 - self.x) * min(1.0, dt * 14)
            self.vy = c.up * self.CLIMB
            if c.up > 0 and (int(self.x), int(self.y + 0.6 + self.vy * dt)) not in level.vines:
                self.vy = 0.0                    # the upper end
        else:
            goal = c.x * self.PACE
            most = (self.GRIP if self.ground else self.AIR) * dt
            self.vx += max(-most, min(most, goal - self.vx))
            g = self.RISE if self.vy > 0 and (c.holds or self.since_ground > 90) else self.CUT if self.vy > 0 else self.FALL
            self.vy = max(-self.MOST, self.vy - g * dt)
        self._move(level, rafts, dt)

    def _jump(self) -> None:
        if self.climbs:
            self.climbs, self.since_vine, self.vy, self.can_double = False, 0.0, self.JUMP * 0.9, True
            self.told.append("jump")
        elif self.ground or self.since_ground < self.COYOTE:
            self.vy = self.JUMP
            self.told.append("jump")
        elif self.can_double:
            self.vy, self.can_double = self.SECOND, False
            self.told.append("double")
        else:
            return
        self.ground, self.raft, self.since_ground, self.wants_jump = False, None, 9.0, 0.0

    def _move(self, level, rafts, dt: float) -> None:
        cell, half = level.cell, self.HALF
        if self.raft:
            self.x += self.raft.dx
            self.y += self.raft.dy
        # sideways
        x = self.x + self.vx * dt
        edge = int((x + half) // 1) if self.vx > 0 else int((x - half) // 1)
        for row in range(int((self.y + 0.02) // 1), int((self.y + self.HIGH - 0.02) // 1) + 1):
            if cell(edge, row) in (SOLID, CRUMBLE):
                x = edge - half - 1e-4 if self.vx > 0 else edge + 1 + half + 1e-4
                self.vx = 0.0
                break
        self.x = x
        # up and down
        y, was_ground = self.y + self.vy * dt, self.ground
        left, right = int((x - half) // 1), int((x + half) // 1)
        self.ground, raft_before, self.raft = False, self.raft, None
        self.under.clear()
        if self.vy > 0:
            row = int((y + self.HIGH) // 1)
            blocked = [k for k in range(left, right + 1) if cell(k, row) in (SOLID, CRUMBLE)]
            if blocked:
                # only a corner: slip past it
                if len(blocked) == 1 and left != right:
                    k = blocked[0]
                    over = x + half - k if k == right else k + 1 - (x - half)
                    if over < 0.22:
                        self.x += -over - 1e-4 if k == right else over + 1e-4
                        blocked = []
                if blocked:
                    y, self.vy = row - self.HIGH - 1e-4, 0.0
        else:
            row = int(y // 1)
            top = row + 1
            if y < top and self.y >= top - 1e-3:
                for k in range(left, right + 1):
                    kind = cell(k, row)
                    if kind and not (kind == LEDGE and self.climbs):
                        self.under.append((k, row))
                if self.under:
                    y = float(top)
                    self._land(level, was_ground)
            if not self.ground and not self.climbs:
                for raft in rafts:
                    if abs(x - raft.x) < raft.half + half and y <= raft.y + 1e-3 and self.y >= raft.y - max(0.0, raft.dy) - (0.02 if raft is raft_before else 1e-3) - abs(raft.dy):
                        y, self.raft = raft.y, raft
                        self._land(level, was_ground)
                        break
        self.y = y
        if self.ground:
            self.since_ground, self.can_double = 0.0, True
        else:
            self.since_ground += dt
        if (int(x // 1), int((y + 0.05) // 1)) in level.springs and self.vy <= 0 and y - y // 1 < 0.45:
            self.vy, self.ground, self.raft, self.since_ground, self.can_double = self.SPRING, False, None, 99.0, True
            self.climbs = False
            self.told.append("spring")

    def _land(self, level, was_ground: bool) -> None:
        if not was_ground and self.vy < -4:
            self.told.append("land")
        self.ground, self.climbs, self.vy = True, False, 0.0
