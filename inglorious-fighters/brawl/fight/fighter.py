"""One fighter: what the player wants, what the body does."""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum, auto

from pygame import Vector3

from ..config import FRAME, RING_HEIGHT
from ..places import TEMPLE
from . import poses as p
from .events import FallEvent, StepEvent, SwingEvent
from .moves import MOVES, Level, Move
from .style import Style
from .skeleton import PLACES, UP, Body, Pose, along, blend, pose


@dataclass(frozen=True)
class Command:
    """What is held at the moment. x is 1 towards the opponent, y is 1 for up."""
    x: int = 0
    y: int = 0
    punch: bool = False
    kick: bool = False
    guard: bool = False
    near: int = 1        # 1 if the right hand side of the fighter is where "down" leads, else -1


class State(Enum):
    FREE = auto()        # stands, walks, crouches, guards
    DASH = auto()
    STEP = auto()        # to the side
    JUMP = auto()
    LAND = auto()
    ATTACK = auto()
    STUN = auto()
    BLOCK = auto()
    AIR = auto()         # thrown into the air
    DOWN = auto()
    RISE = auto()
    THROWS = auto()      # these two are led by the match
    THROWN = auto()
    CHEER = auto()


def ease(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Fighter:
    GRAVITY = 13.0
    BUFFER = 8                        # frames for which a pressed button is remembered
    TAP = 7                           # frames up to which a direction counts as tapped
    STEP_TIME, STEP_SPEED = 20, 3.3
    DASH_TIME, DASH_SPEED, HOP_SPEED = 18, 4.4, 4.0
    JUMP_SPEED, SQUAT = 4.5, 4
    LIES, RISES = 38, 26

    def __init__(self, style: Style, index: int, ring: float = TEMPLE.ring) -> None:
        self.style, self.index, self.ring = style, index, ring
        self.name, self.stance, self.HEALTH = style.name, style.stance, style.health
        self.FORWARD, self.BACKWARD = style.forward, style.backward      # metres per second
        self.events: list = []
        self.wins = 0
        self.reset(Vector3(-1.1 if index == 0 else 1.1, 0, 0), Vector3(1 if index == 0 else -1, 0, 0))

    def reset(self, place: Vector3, way: Vector3) -> None:
        self.place, self.way = Vector3(place), Vector3(way)
        self.velocity = Vector3()
        self.health = self.HEALTH
        self.pose: Pose = self.stance
        self.command = Command()
        self.is_out = False
        self.juggles = 0
        self.has_hit = False
        self._queue: list[str] = []      # the next moves of a combination
        self.move: Move | None = None
        self.phase = self.clock = 0.0
        self._buffer: dict[str, int] = {}
        self._since = {"forward": 99, "back": 99, "down": 99, "dash": 99}
        self._held = {"up": 0, "down": 0}
        self._tapped = 0             # 1 up, -1 down
        self._goal, self._rate = self.stance, 0.3
        self._air_move: str | None = None
        self.enter(State.FREE)
        self.remember()

    # --- what others ask ---

    @property
    def is_inside(self) -> bool:
        return max(abs(self.place.x), abs(self.place.z)) <= self.ring

    @property
    def is_ko(self) -> bool:
        return self.health <= 0

    @property
    def is_low(self) -> bool:
        """Below everything that is aimed high."""
        if self.state is State.ATTACK:
            return self.move.ends_low and self.time > 5
        return self.state in (State.FREE, State.BLOCK) and self._is_crouching

    @property
    def is_free(self) -> bool:
        return self.state is State.FREE

    @property
    def is_airborne(self) -> bool:
        return self.state in (State.AIR, State.JUMP) and self.place.y > 0.02

    @property
    def is_guarding(self) -> bool:
        return self.state is State.BLOCK or self.state is State.FREE and self.command.guard

    def can_guard(self, level: Level, way: Vector3) -> bool:
        if not self.is_guarding or self.way.dot(way) > -0.3 or level in (Level.THROW, Level.GROUND):
            return False
        return level is not Level.MID if self._is_crouching else level is not Level.LOW

    @property
    def strikes(self) -> Move | None:
        """The move that can hit in this very frame."""
        move = self.move
        if self.state in (State.ATTACK, State.JUMP) and move and not self.has_hit and move.startup <= self.time - self._began < move.startup + move.active:
            return move
        return None

    @property
    def left_over(self) -> int:
        """Frames until the current move is over."""
        return self.move.total - (self.time - self._began) if self.move else 0

    @property
    def body(self) -> Body:
        if self._body is None:
            self._body = Body(self.pose, self.place, self.way, self.style.build)
        return self._body

    def body_between(self, share: float) -> Body:
        """For screens that are faster than the fight."""
        before, place, way = self.before
        between = way.lerp(self.way, share)
        way = between.normalize() if between.length_squared() > 0.01 else self.way
        return Body(blend(before, self.pose, share), place.lerp(self.place, share), way, self.style.build)

    # --- changes ---

    def enter(self, state: State, length: int = 0) -> None:
        self.state, self.time, self.length = state, 0, length
        self._began = 0
        self._unwind()
        self._from = self.pose
        self._is_crouching = False
        self._body = None
        if state not in (State.ATTACK, State.JUMP):
            self.move = None

    def _unwind(self) -> None:
        """A full turn is no turn. The pose of the last frame is changed as well, or the picture in between would spin back."""
        turns = {name: 360 * round(self.pose[PLACES[name]][0] / 360) for name in ("yaw", "pitch", "pivot", "pivot2")}
        if any(turns.values()):
            back = [pose(old, **{name: old[PLACES[name]][0] - turn for name, turn in turns.items()}) for old in (self.pose, self.before[0])]
            self.pose, self.before = back[0], (back[1], *self.before[1:])

    def start(self, key: str) -> None:
        self.enter(State.ATTACK)
        self.move, self.has_hit, self._queue = MOVES[key], False, []
        self._last_pressed = set(self._buffer)
        self._short = 0.0, 0
        self.length = self.move.total
        self._buffer.clear()

    def remember(self) -> None:
        self.before = self.pose, Vector3(self.place), Vector3(self.way)
        self._body = None

    def update(self, command: Command, foe: "Fighter") -> None:
        self.remember()
        self._listen(command)
        self.clock += 1
        self.time += 1
        self._foe = foe
        self.ACTS[self.state](self, command)
        self._drift()

    def _listen(self, command: Command) -> None:
        last, self.command = self.command, command
        self._buffer = {button: age - 1 for button, age in self._buffer.items() if age > 1}
        self._pressed = {b for b in ("punch", "kick", "guard") if getattr(command, b) and not getattr(last, b)}
        for button in self._pressed:
            self._buffer[button] = self.BUFFER
        self._double = 0
        for name, sign in (("forward", 1), ("back", -1)):
            self._since[name] += 1
            if command.x == sign and last.x != sign:
                if self._since[name] < 14:
                    self._double = sign
                    if sign > 0:
                        self._since["dash"] = -1
                self._since[name] = 0
        self._since["dash"] += 1
        self._since["down"] = 0 if command.y < 0 else self._since["down"] + 1
        self._tapped = 0
        for name, sign in (("up", 1), ("down", -1)):
            if command.y == sign:
                self._held[name] += 1
            else:
                if 0 < self._held[name] <= self.TAP and command.y == 0 and self.is_free:
                    self._tapped = sign
                self._held[name] = 0

    def _drift(self) -> None:
        """Pushes fade out; the edge of the ring only stops those who move by themselves."""
        if self.state in (State.AIR, State.JUMP, State.THROWS, State.THROWN):
            return
        self.place += self.velocity * FRAME
        self.velocity *= 0.86
        if not self.is_inside and self.place.y >= 0 and not self.is_out:
            self.velocity = self.velocity * 1.5 + UP * 0.8
            self.enter(State.AIR)

    def _go(self, way: Vector3, speed: float) -> None:
        """Move on purpose: nobody walks out of the ring."""
        place = self.place + way * speed * FRAME
        limit = self.ring - 0.12
        for axis in (0, 2):
            if abs(place[axis]) > limit and abs(place[axis]) > abs(self.place[axis]):
                place[axis] = self.place[axis]
        self.place = place

    def _turn(self, most: float = 14) -> None:
        way = self._foe.place - self.place
        way.y = 0
        if way.length_squared() < 1e-6:
            return
        way.normalize_ip()
        angle = math.degrees(math.atan2(way.z, way.x) - math.atan2(self.way.z, self.way.x))
        angle = (angle + 180) % 360 - 180
        self.way = self.way.rotate(-max(-most, min(most, angle)), UP).normalize()

    def _pose_towards(self, goal: Pose, rate: float = 0.3) -> None:
        self.pose = blend(self.pose, goal, rate)

    # --- states ---

    def _free(self, command: Command) -> None:
        self._turn()
        if self._attack(command):
            return
        if self._tapped and not command.guard:
            self.enter(State.STEP)
            self._aside = -self._tapped * command.near
            return
        if command.y > 0 and (self._held["up"] > self.TAP or command.x):
            self._jump(command)
            return
        if self._double and command.y == 0 and not command.guard:
            self.enter(State.DASH)
            self._sign = self._double
            return
        self._is_crouching = command.y < 0
        if self._is_crouching:
            self._pose_towards(p.CROUCH_GUARD if command.guard else p.CROUCH, 0.32)
        elif command.guard:
            self._pose_towards(p.GUARD, 0.42)
        elif command.x and command.y == 0:
            speed = self.FORWARD if command.x > 0 else -self.BACKWARD
            self._go(self.way, speed)
            self._walk(speed)
        else:
            breath = math.sin(self.clock * self.style.bounce[0])
            deep = self.style.bounce[1]
            self._pose_towards(self._shifted(self.stance, hip=(0, breath * deep, 0), lh=(0, breath * deep * 1.4, 0), rh=(0, breath * deep * 1.1, 0)), 0.25)

    @staticmethod
    def _shifted(base: Pose, **changes: tuple) -> Pose:
        values = list(base)
        for name, change in changes.items():
            start = PLACES[name].start
            for i, value in enumerate(change):
                values[start + i] += value
        return tuple(values)

    def _walk(self, speed: float) -> None:
        before = self.phase
        self.phase += speed * FRAME * 8.5
        s, c = math.sin(self.phase), math.cos(self.phase)
        self._pose_towards(self._shifted(self.stance, hip=(0, abs(c) * 0.02 - 0.01, 0), lf=(s * 0.14, max(0.0, c) * 0.09, 0), rf=(-s * 0.14, max(0.0, -c) * 0.09, 0),
                                         lh=(-s * 0.03, 0, 0), rh=(s * 0.03, 0, 0)), 0.4)
        if math.floor(before / math.pi) != math.floor(self.phase / math.pi):
            self.events.append(StepEvent(Vector3(self.place)))

    def _attack(self, command: Command) -> bool:
        key = self._choose(command)
        if key:
            self.start(key)
        return bool(key)

    def _choose(self, command: Command) -> str | None:
        ready, can = self._buffer, self.style.commands
        button = "P" if "punch" in ready else "K" if "kick" in ready else ""
        if not button:
            return None
        if button == "P" and command.guard:
            return can.get("f+G+P", can["G+P"]) if command.x > 0 else can["G+P"]
        tries = [button]
        if command.y < 0:
            if button == "P" and self._foe.state is State.DOWN and (self._foe.place - self.place).length() < 1.9:
                return can["d+P, enemy down"]
            tries = ["d/f+" + button, "d+" + button] if command.x > 0 else ["d+" + button]
        elif command.x > 0:
            tries = ["f+" + button, button]
            if self._since["down"] < 12:
                tries.insert(0, "d > f+" + button)
            if self._since["dash"] < 16:
                tries.insert(0, "f > f+" + button)
        return next(can[key] for key in tries if key in can)

    def queue(self, button: str) -> None:
        """A button pressed during a move may continue a combination."""
        letter = {"punch": "P", "kick": "K"}.get(button)
        if letter and self.move:
            last = MOVES[self._queue[-1]] if self._queue else self.move
            towards = "f+" + letter if self.command.x > 0 and self.command.y == 0 else letter
            key = last.follow.get(towards) or last.follow.get(letter)
            if key:
                self._queue.append(key)

    def _attack_pose(self, move: Move, t: int, start: Pose, end: Pose) -> Pose:
        if move.before:
            back = move.total - move.startup
            last, last_foot = move.after[-1][1][3], move.after[-1][1][27]
            return along([(0, start), *((share * move.startup, step) for share, step in move.before), (move.startup, move.strike),
                          *((move.startup + share * back, step) for share, step in move.after), (move.total, pose(end, pitch=end[8] + round((move.after[-1][1][8] - end[8]) / 360) * 360, yaw=end[3] + round((last - end[3]) / 360) * 360, pivot=round(last_foot / 360) * 360, pivot2=round(last_foot / 360) * 360))], t)
        draw = max(1, round(move.startup * 0.5))
        if t <= draw:
            return blend(start, move.back, ease(t / draw))
        if t <= move.startup:
            return blend(move.back, move.strike, ((t - draw) / (move.startup - draw)) ** 1.4)
        swing = move.active + 4
        if t <= move.startup + swing:
            return move.strike
        return blend(move.strike, end, ease((t - move.startup - swing) / max(1, move.total - move.startup - swing)))

    def stop_short(self, deep: float) -> None:
        """The blow has landed: fist or foot stay on the surface, and the limb bends instead of going through."""
        if not self.move:
            return      # hit in the very same frame
        self._short = min(0.62, deep / self.style.build.size), self.time
        self.pose = self._stopped(self.pose)
        self._body = None

    def _stopped(self, base: Pose) -> Pose:
        deep, since = self._short
        deep *= 1 - ease((self.time - since) / 9)      # the other flies away, the limb follows
        if deep <= 0.001:
            return base
        side, _, limb = self.move.tip.partition(" ")
        tip = {"hand": "h", "foot": "f"}.get(limb)
        if base[PLACES["pitch"]][0]:
            names = "hip", "lh", "rh", "lf", "rf"
        else:
            names = (side[0] + tip,) if tip else ("hip", "lh", "rh")
        return self._shifted(base, **{name: (-deep,) for name in names})

    def _strike(self, command: Command) -> None:
        move, t = self.move, self.time
        if move.level is not Level.THROW and "punch" in self._last_pressed and t <= 4 and command.guard and "guard" in self._pressed:
            self.start(self.style.commands["f+G+P" if command.x > 0 and "f+G+P" in self.style.commands else "G+P"])      # both buttons are hardly ever pressed in the very same frame
            return
        if t <= 3:
            self._turn(8)
        if t <= move.startup:
            self._go(self.way, move.step / move.startup / FRAME)
        if t == max(1, move.startup - 3) and move.level is not Level.THROW:
            self.events.append(SwingEvent(move.is_heavy, self.index))
        for button in self._pressed:
            self.queue(button)
        if self._queue and t >= move.startup + move.active + 2:
            key, *later = self._queue
            self.start(key)
            self._queue = later
            return
        self.pose = self._attack_pose(move, t, self._from, p.LYING if move.ends_down else p.CROUCH if move.ends_low and command.y < 0 else self.stance)
        if self.has_hit:
            self.pose = self._stopped(self.pose)
        if t >= move.total and move.ends_down:
            self.enter(State.DOWN, 20)
        elif t >= move.total:
            self.enter(State.FREE)

    def _dash(self, command: Command) -> None:
        self._turn(5)
        if (self.time > 7 or self._sign > 0 and command.x > 0) and self._attack(command):
            return
        speed = self.DASH_SPEED if self._sign > 0 else -self.HOP_SPEED
        self._go(self.way, speed * math.sin(math.pi * min(1.0, (self.time + 3) / (self.DASH_TIME + 3))))
        self._pose_towards(p.DASH if self._sign > 0 else p.BACKSTEP, 0.35 if self.time < 11 else 0)
        if self.time >= 11:
            self._pose_towards(self.stance, 0.3)
        if self.time >= self.DASH_TIME or self.time > 9 and command.guard:
            self.events.append(StepEvent(Vector3(self.place)))
            self.enter(State.FREE)

    def _step(self, command: Command) -> None:
        self._turn()
        if (self.time < 5 or self.time > 13) and self._attack(command):
            return
        share = self.time / self.STEP_TIME
        self._go(self.way.cross(UP) * self._aside, self.STEP_SPEED * math.sin(math.pi * share))
        lift = math.sin(math.pi * share) * 0.10
        s = math.sin(math.tau * share) * 0.16 * self._aside
        self._pose_towards(self._shifted(self.stance, hip=(0, -0.05, 0), tilt=(9 * self._aside * math.sin(math.pi * share),), lf=(0, lift, s), rf=(0, 0.10 - lift, -s)), 0.4)
        if self.time >= self.STEP_TIME:
            self.events.append(StepEvent(Vector3(self.place)))
            self.enter(State.FREE)

    def _jump(self, command: Command) -> None:
        if self.state is not State.JUMP:
            self.enter(State.JUMP)
            self._leap = command.x
            self._air_move = None
        if self.time <= self.SQUAT:
            self._pose_towards(p.SQUAT, 0.45)
            if self.time == self.SQUAT:
                self.velocity = self.way * self._leap * 2.5 + UP * self.JUMP_SPEED
            return
        self._fly()
        if self.is_out:
            self.enter(State.AIR)
            return
        for button, key in (("punch", self.style.commands["jump, P"]), ("kick", self.style.commands["jump, K"])):
            if button in self._buffer and not self.move:
                self.move, self.has_hit, self._began, self._from = MOVES[key], False, self.time, self.pose
                self._short = 0.0, 0
                self.events.append(SwingEvent(True, self.index))
        if self.move:
            self.pose = self._attack_pose(self.move, self.time - self._began, self._from, p.JUMP)
            if self.has_hit:
                self.pose = self._stopped(self.pose)
        else:
            self._pose_towards(p.JUMP, 0.25)
        if self.place.y <= self._floor and self.velocity.y < 0:
            late = 12 if self.move else 5
            self.place.y = max(0.0, self._floor)
            self.velocity = Vector3()
            self.events.append(StepEvent(Vector3(self.place)))
            self.enter(State.LAND, late)

    def _land(self, command: Command) -> None:
        self._pose_towards(p.SQUAT if self.time < self.length * 0.6 else self.stance, 0.4)
        if self.time >= self.length:
            self.enter(State.FREE)

    def _stun(self, command: Command) -> None:
        self._pose_towards(self._goal if self.time < self.length * 0.55 else self.stance, 0.5 if self.time < self.length * 0.55 else 0.2)
        if self.time >= self.length:
            self.enter(State.FREE)

    def _block(self, command: Command) -> None:
        low = self._is_crouching
        self._pose_towards((p.CROUCH_GUARD_HIT if low else p.GUARD_HIT) if self.time < 6 else (p.CROUCH_GUARD if low else p.GUARD), 0.45)
        if self.time >= self.length:
            self.enter(State.FREE)
            self._is_crouching = low

    @property
    def _floor(self) -> float:
        return 0.0 if self.is_inside and not self.is_out else -RING_HEIGHT

    def _fly(self) -> None:
        self.velocity.y -= self.GRAVITY * FRAME
        self.place += self.velocity * FRAME
        if not self.is_inside and self.place.y < -0.08:
            self.is_out = True

    def _air(self, command: Command) -> None:
        self._fly()
        height = self.place.y - self._floor
        falling = self.velocity.y < 0 and height < 0.45
        self._pose_towards(p.LYING if falling else p.FLYING, 0.24 if falling else 0.16)
        if height <= 0 and self.velocity.y < 0:
            self.place.y = self._floor
            self.events.append(FallEvent(Vector3(self.place), self.velocity.y < -3))
            self.velocity = Vector3(self.velocity.x, 0, self.velocity.z) * 0.7
            self.enter(State.DOWN, self.LIES)
            self.juggles = 0

    def _down(self, command: Command) -> None:
        self._pose_towards(p.LYING, 0.4)
        if self.is_ko or self.is_out:
            return
        self.length -= 2 * len(self._pressed)    # hammering the buttons helps
        if self.time >= max(16, self.length):
            self.enter(State.RISE, self.RISES)

    def _rise(self, command: Command) -> None:
        self._turn(12)
        self._pose_towards(p.RISING if self.time < 13 else p.GUARD if command.guard else self.stance, 0.22)
        if self.time >= self.length:
            self.enter(State.FREE)

    def _throws(self, command: Command) -> None:
        """The match leads."""

    def _cheer(self, command: Command) -> None:
        self._pose_towards(p.CHEER_LOW if self.time < 26 else self._shifted(p.CHEER, rh=(0, math.sin(self.time * 0.2) * 0.03, 0)), 0.14)

    # --- being hit ---

    def take(self, move: Move, way: Vector3, height: float, left: int) -> tuple[int, bool]:
        """Returns the damage and whether it was a counter."""
        counter = self.state in (State.ATTACK, State.DASH) or self.state is State.JUMP and self.move is not None
        damage = move.damage * (1.4 if counter else 1.0)
        in_air = self.state in (State.AIR, State.JUMP)
        if self.state is State.AIR:
            self.juggles += 1
            damage *= max(0.35, 0.72 ** self.juggles)
        damage = max(1, round(damage))
        self.health = max(0, self.health - damage)
        if move.level is Level.GROUND:
            self.time = min(self.time, 8)
            self.pose = blend(self.pose, p.HIT_MID, 0.12)
        elif in_air or move.falls or self.is_ko:
            lift = max(1.4, min(move.lift or 3.0, 3.2) - 0.45 * self.juggles) if in_air else move.lift or 2.4
            self.velocity = way * move.push * (0.55 if in_air else 0.62) + UP * lift
            self.enter(State.AIR)
            self.pose = blend(self.pose, p.HIT_MID if height < 1.25 else p.TUMBLE, 0.4)
        else:
            self.velocity = way * move.push
            self._goal = p.HIT_HIGH if height > 1.25 else p.HIT_MID if height > 0.6 else p.HIT_LOW
            self.enter(State.STUN, max(6, left + move.on_hit + (6 if counter else 0)))
        return damage, counter

    def block(self, move: Move, way: Vector3, left: int) -> None:
        low = self._is_crouching
        self.velocity = way * move.push * 0.8
        self.enter(State.BLOCK, max(5, left + move.on_guard))
        self._is_crouching = low

    ACTS = {State.FREE: _free, State.DASH: _dash, State.STEP: _step, State.JUMP: _jump, State.LAND: _land, State.ATTACK: _strike, State.STUN: _stun, State.BLOCK: _block,
            State.AIR: _air, State.DOWN: _down, State.RISE: _rise, State.THROWS: _throws, State.THROWN: _throws, State.CHEER: _cheer}
