"""The rules: running, jumping, swinging, and what happens when somebody meets somebody. Knows nothing about pictures or sound."""
from __future__ import annotations

import math
from dataclasses import dataclass

from .things import Solid, Stage, Vine, turned_to


@dataclass
class Controls:
    """What the player wants. x to the right, ahead along the way, both from -1 to 1."""
    x: float = 0.0
    ahead: float = 0.0
    jump: bool = False            # was pressed since the last step
    holds_jump: bool = False
    spin: bool = False


@dataclass(frozen=True)
class Event:
    kind: str
    place: tuple[float, float, float]
    what: str = ""


@dataclass(frozen=True)
class Difficulty:
    name: str
    hearts: int
    chase: float                  # how fast the chasers are


DIFFICULTIES = Difficulty("Relaxed", 5, 0.88), Difficulty("Normal", 3, 1.0)


class Player:
    HALF, HIGH = 0.30, 1.15       # half its width, and its height
    PACE = 7.0
    JUMP, SECOND = 10.6, 9.6
    COYOTE, BUFFER = 0.11, 0.13   # seconds after the edge, and before the ground, in which a jump still counts
    SPIN, SPIN_REST = 0.42, 0.25

    def __init__(self) -> None:
        self.x = self.y = self.z = 0.0
        self.vx = self.vy = self.vz = 0.0
        self.heading = 0.0
        self.ground: Solid | None = None
        self.vine: Vine | None = None
        self.down = 0.0           # how far down the vine
        self.can_double = True
        self.since_ground = self.since_vine = 9.0
        self.wants_jump = 0.0
        self.spin = self.spin_rest = 0.0
        self.safe_time = 0.0      # nothing can hurt for so long
        self.stride = 0.0         # metres run

    @property
    def place(self) -> tuple[float, float, float]:
        return self.x, self.y, self.z

    @property
    def is_spinning(self) -> bool:
        return self.spin > 0


class World:
    STEP = 1 / 120
    FALL = 9.0                    # metres under the way
    HEART = 25                    # so many bananas heal one

    def __init__(self, stage: Stage, difficulty: Difficulty = DIFFICULTIES[1], is_god: bool = False) -> None:
        """is_god: nothing hurts, for the machine that plays behind the menu."""
        self.stage, self.difficulty, self.is_god = stage, difficulty, is_god
        self.player = Player()
        self.time = self.clock = 0.0          # of the moving things; and of the run, which begins with the first step
        self.hearts = difficulty.hearts
        self.bananas = self.golds = self.falls = self.beaten = 0
        self.is_done = False
        self.events: list[Event] = []
        self.home = self.safe = (0.0, stage.route[0].y, stage.route[0].back - 2.0)
        self.checkpoint = -1
        self._left = 0.0
        self._put(self.home)
        for solid in stage.solids:
            solid.update(0.0, 0.0)
        for vine in stage.vines:
            vine.update(0.0)
        self._near = list(stage.solids)

    # --- time ---

    def update(self, dt: float, controls: Controls) -> None:
        self._left += dt
        self._near = [s for s in self.stage.solids if abs(s.z - self.player.z) < s.l / 2 + 9]
        while self._left >= self.STEP:
            self._left -= self.STEP
            self.step(controls)
            controls.jump = controls.spin = False

    def step(self, controls: Controls) -> None:
        dt, p = self.STEP, self.player
        self.time += dt
        if (self.clock or controls.x or controls.ahead or controls.jump) and not self.is_done:
            self.clock += dt
        for solid in self.stage.solids:
            solid.update(self.time, dt)
        for vine in self.stage.vines:
            vine.update(self.time)
        if self.is_done:
            controls = Controls()
        p.safe_time = max(0.0, p.safe_time - dt)
        p.since_vine += dt
        self._act(controls)
        if p.vine:
            self._swing()
        else:
            self._run(controls, dt)
            self._move(dt)
            self._grab()
        self._meet(dt)

    def _tell(self, kind: str, what: str = "", place=None) -> None:
        self.events.append(Event(kind, place or self.player.place, what))

    # --- the monkey ---

    def _act(self, controls: Controls) -> None:
        p, dt = self.player, self.STEP
        p.wants_jump = Player.BUFFER if controls.jump else max(0.0, p.wants_jump - dt)
        p.spin_rest = max(0.0, p.spin_rest - dt) if p.spin <= 0 else p.spin_rest
        p.spin = max(0.0, p.spin - dt)
        if controls.spin and p.spin <= 0 and p.spin_rest <= 0 and not p.vine:
            p.spin, p.spin_rest = Player.SPIN, Player.SPIN_REST
            p.vy = max(p.vy, 2.5) if not p.ground else p.vy          # a short flight
            self._tell("spin")
        if not p.wants_jump:
            return
        if p.vine:
            v = p.vine
            along = v.speed * p.down
            p.vz = -max(6.0, min(9.0, along * 1.15 + 3.0))
            p.vx, p.vy = 0.0, 8.6
            p.vine, p.since_vine, p.can_double = None, 0.0, True
            self._tell("jump")
        elif p.ground or p.since_ground < Player.COYOTE:
            p.vy = Player.JUMP
            p.ground, p.since_ground = None, 9.0
            self._tell("jump")
        elif p.can_double:
            p.vy, p.can_double = Player.SECOND, False
            self._tell("double")
        else:
            return
        p.wants_jump = 0.0

    def _run(self, controls: Controls, dt: float) -> None:
        p = self.player
        x, ahead = controls.x, controls.ahead
        long = math.hypot(x, ahead)
        if long > 1:
            x, ahead = x / long, ahead / long
        goal = x * Player.PACE, -ahead * Player.PACE
        kind = p.ground.kind if p.ground else ""
        grip = (14.0 if kind == "ice" else 62.0) if p.ground else 34.0
        dx, dz = goal[0] - p.vx, goal[1] - p.vz
        far = math.hypot(dx, dz)
        share = min(1.0, grip * dt / far) if far else 1.0
        p.vx, p.vz = p.vx + dx * share, p.vz + dz * share
        if long > 0.1:
            p.heading = turned_to(p.heading, math.atan2(x, ahead), dt * 13)
        fall = 24.0 if p.vy > 0 and controls.holds_jump else 46.0 if p.vy > 0 else 31.0
        p.vy = max(-19.0, p.vy - fall * dt)
        if p.ground:
            p.stride += math.hypot(p.vx, p.vz) * dt

    def _over(self, s: Solid) -> bool:
        p, h = self.player, Player.HALF
        return s.is_there and abs(p.x - s.x) < s.w / 2 + h and abs(p.z - s.z) < s.l / 2 + h

    def _move(self, dt: float) -> None:
        p = self.player
        if p.ground:                          # carried along
            p.x += p.ground.push[0]
            p.y += p.ground.push[1]
            p.z += p.ground.push[2]
        for axis in ("x", "z"):
            speed = p.vx if axis == "x" else p.vz
            setattr(p, axis, getattr(p, axis) + speed * dt)
            for s in self._near:
                if not self._over(s) or p.y >= s.y - 0.02 or p.y + Player.HIGH <= s.y - s.h:
                    continue
                if s.y - p.y <= 0.32 and p.vy <= 0:          # a small step
                    p.y = s.y
                    continue
                half = (s.w if axis == "x" else s.l) / 2 + Player.HALF
                middle = getattr(s, axis)
                side = 1 if getattr(p, axis) > middle else -1
                if abs(getattr(p, axis) - middle) < half - 0.45:
                    continue                                 # it is stuck inside: let it out upwards or downwards
                setattr(p, axis, middle + side * half)
                if speed * side < 0:
                    setattr(p, "v" + axis, 0.0)
        before, was_on = p.y, p.ground
        p.y += p.vy * dt
        p.ground = None
        for s in self._near:
            if not self._over(s):
                continue
            top = s.y - min(0.0, s.push[1])                  # it may have come up in the meantime
            if p.vy <= 0 and p.y <= s.y + 0.02 and before >= min(top, s.y) - abs(s.push[1]) - 0.12:
                if p.ground is None or s.y > p.ground.y:
                    p.ground = s
            elif p.vy > 0 and before + Player.HIGH <= s.y - s.h + 0.05 < p.y + Player.HIGH and s.kind != "spring":
                p.vy = 0.0
        if p.ground:
            self._land(p.ground, was_on)
        else:
            p.since_ground = 0.0 if was_on and p.vy <= 0 else p.since_ground + dt

    def _land(self, s: Solid, was_on: Solid | None) -> None:
        p = self.player
        p.y, p.can_double = s.y, True
        if s.kind == "spring":
            p.vy, p.ground = 16.8, None
            p.since_ground = 9.0
            self._tell("spring")
            return
        if not was_on and p.vy < -5:
            self._tell("land", s.kind)
        p.vy, p.since_ground = 0.0, 0.0
        if s.kind == "crumble" and not s.timer:
            self._tell("crack", place=(s.x, s.y, s.z))
        s.is_loaded = True
        if s.kind in ("ground", "ice", "stone") and not any(s.way) and p.safe_time <= 0:
            x = min(s.x + s.w / 2 - 0.7, max(s.x - s.w / 2 + 0.7, p.x)) if s.w > 1.4 else s.x
            z = min(s.back - 0.7, max(s.front + 0.7, p.z)) if s.l > 1.4 else s.z
            self.safe = x, s.y, z

    def _grab(self) -> None:
        p = self.player
        if p.ground or p.since_vine < 0.45:
            return
        for vine in self.stage.vines:
            if abs(vine.z - p.z) > 6:
                continue
            down = min(vine.long, max(1.2, vine.y - p.y - 1.0))
            x, y, z = vine.point(down)
            if math.hypot(p.x - x, p.z - z) < 0.75 and abs(p.y + 1.0 - y) < 0.6:
                p.vine, p.down, p.can_double = vine, down, True
                p.vx = p.vy = p.vz = 0.0
                p.spin = 0.0
                self._tell("grab")
                return

    def _swing(self) -> None:
        p = self.player
        x, y, z = p.vine.point(p.down)
        p.x, p.y, p.z = x, y - 1.0, z
        p.heading = turned_to(p.heading, 0.0, self.STEP * 8)

    # --- meetings ---

    def _meet(self, dt: float) -> None:
        p, stage = self.player, self.stage
        for item in stage.pickups:
            if not item.is_taken and abs(item.z - p.z) < 0.95 and abs(item.x - p.x) < 0.95 and -0.6 < item.y - p.y < 1.7:
                self._take(item)
        for foe in stage.foes:
            if abs(foe.z - p.z) > 40:
                continue
            if foe.update(self.time, dt, p):
                self._tell("growl", foe.kind, (foe.x, foe.y, foe.z))
            if foe.state != "gone":
                self._touch(foe)
        for hazard in stage.hazards:
            if abs(hazard.z - p.z) > 20:
                continue
            if hazard.update(self.time, dt, p):
                self._tell("shatter", place=(hazard.x, hazard.y, hazard.z))
            if hazard.hurts(self.time, p):
                self._hurt((hazard.x, hazard.z), hazard.kind)
        for number, point in enumerate(stage.checkpoints):
            if not point.is_reached and p.z < point.z + 0.5 and abs(p.y - point.y) < 4:
                point.is_reached = True
                if number > self.checkpoint:
                    self.checkpoint, self.home = number, (point.x, point.y, point.z)
                    self.hearts = min(self.difficulty.hearts, self.hearts + 1)
                    self._tell("checkpoint", place=self.home)
        if stage.chaser:
            self._chase(dt)
        x, y, z = stage.goal
        if not self.is_done and math.hypot(p.x - x, p.z - z) < 1.6 and abs(p.y - y) < 3 and p.ground:
            self.is_done = True
            p.heading = math.pi
            self._tell("done")
        if p.y < stage.way_at(p.z)[1] - self.FALL:
            self._fall()

    def _take(self, item) -> None:
        item.is_taken = True
        if item.kind == "banana":
            self.bananas += 1
            if self.bananas % self.HEART == 0 and self.hearts < self.difficulty.hearts:
                self.hearts += 1
                self._tell("heal")
        elif item.kind == "gold":
            self.golds += 1
        else:
            self.hearts = min(self.difficulty.hearts, self.hearts + 1)
        self._tell(item.kind, place=(item.x, item.y, item.z))

    def _touch(self, foe) -> None:
        p, kind = self.player, foe.species
        above = p.y - foe.y
        reach = kind.radius + 0.28 + (0.65 if p.is_spinning and kind.can_spin else 0.0)
        if math.hypot(foe.x - p.x, foe.z - p.z) > reach or not -Player.HIGH < above < kind.height:
            return
        if kind.can_spin and p.is_spinning:
            self._beat(foe)
        elif kind.can_stomp and p.vy < 0 and above > kind.height * 0.35 and not p.ground:
            self._beat(foe)
            p.vy, p.can_double = 9.5, True
        else:
            self._hurt((foe.x, foe.z), foe.kind)

    def _beat(self, foe) -> None:
        foe.state, foe.timer = "gone", 0.0
        self.beaten += 1
        self._tell("beat", foe.kind, (foe.x, foe.y, foe.z))

    def _hurt(self, place, what: str) -> None:
        p = self.player
        if p.safe_time > 0 or self.is_god or self.is_done:
            return
        dx, dz = p.x - place[0], p.z - place[1]
        far = math.hypot(dx, dz) or 1.0
        p.vx, p.vz, p.vy = dx / far * 6, dz / far * 6 + 1.5, 6.5
        p.ground, p.vine, p.since_vine = None, None, 0.0
        p.safe_time = 1.6
        self._lose_heart(what)

    def _lose_heart(self, what: str) -> None:
        self.hearts -= 1
        self._tell("hurt", what)
        if self.hearts <= 0:
            self._restart()

    def _fall(self) -> None:
        self._tell("splash", self.stage.theme)
        if self.is_god:
            self._put(self.safe)
            return
        chaser = self.stage.chaser
        if chaser and chaser.state == "awake":
            self._restart()
            return
        self._lose_heart("fall")
        self._put(self.safe)          # after the last heart this is the checkpoint
        self.player.safe_time = 1.6

    def _restart(self) -> None:
        """Back to the last checkpoint, with all hearts."""
        self.falls += 1
        self.hearts = self.difficulty.hearts
        self._tell("lost")
        self._put(self.home)
        self.safe = self.home
        self.player.safe_time = 1.6
        for foe in self.stage.foes:
            if foe.home[2] < self.home[2]:
                foe.reset()
        if self.stage.chaser:
            self.stage.chaser.state = "asleep"

    def _put(self, place) -> None:
        p = self.player
        p.x, p.y, p.z = place
        p.vx = p.vy = p.vz = 0.0
        p.ground = p.vine = None
        p.heading = 0.0
        p.can_double, p.spin = True, 0.0

    # --- the chase ---

    FIRST_GAP, WAKE = 9.0, 0.9

    def _chase(self, dt: float) -> None:
        c, p = self.stage.chaser, self.player
        c.timer += dt
        if c.state == "asleep":
            if c.end < p.z < c.start:
                c.state, c.timer, c.z, c.x = "awake", 0.0, p.z + self.FIRST_GAP, p.x
                self._tell("roar", c.kind)
            return
        if c.state == "awake":
            gap = c.z - p.z
            pace = c.pace * self.difficulty.chase + max(0.0, gap - 7.5) * 0.9       # it never falls far behind
            if c.timer > self.WAKE and not self.is_done:
                c.z -= pace * dt
            if p.z < c.end or self.is_done:
                c.state, c.timer = "tired", 0.0
                self._tell("roar", c.kind)
            elif gap < 1.3 and p.y - c.y < 3.2:
                if self.is_god:
                    c.z = p.z + 1.4
                else:
                    self._tell("caught", c.kind)
                    self._restart()
                    return
        x, y = self.stage.way_at(c.z)
        c.x += ((x + p.x) / 2 - c.x) * min(1.0, dt * 3)
        c.y += (y - c.y) * min(1.0, dt * 9)
