"""Bandits, who shoot, and citizens, who should not be shot."""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum, auto

from pygame import Vector3

from . import poses as p
from .skeleton import Body, Build, Pose, along, blend
from .space import flat, gap_to_line

At = tuple[float, float, float]


class State(Enum):
    WAITS = auto()
    COMES = auto()
    AIMS = auto()
    SHOT = auto()        # has just fired
    HIDES = auto()
    FALLS = auto()
    GIVES_UP = auto()
    LEAVES = auto()
    GONE = auto()


@dataclass(frozen=True)
class Role:
    """What somebody does in a scene.

    how: "run" from start to place, "rise" from behind something, "step" out sideways and back, "stand" there all the time, "ride" a horse,
    "torch" or "charge": run or ride at the player and do harm on arrival, "drive" a machine, "appear" out of nothing, "glass": a mirror image."""
    outfit: str
    place: At
    start: At | None = None
    how: str = "run"
    after: float = 0.0        # seconds since the wave began
    aim: float = 2.6          # seconds until the shot
    kneels: bool = False
    on_roof: bool = False     # falls down over the edge
    holds: bool = False       # a hostage
    is_friend: bool = False
    leave: At | None = None   # where a citizen runs to
    calm: bool = False        # stands there as if nothing were wrong
    wanted: bool = False      # the one on the poster: draws only after a while
    health: int = 1
    spots: tuple[At, ...] = ()   # where a boss goes after a hit
    gatling: bool = False
    out: int = 0              # to which side somebody falls from a roof, -1 west, 1 east; 0 is away from the houses
    name: str = ""
    mount: str = "horse"      # or "cart", "canoe", for those who ride
    throws: str = ""          # a missile instead of a bullet
    sly: bool = False         # sits there like everybody else, and draws only after a while
    under: str = ""           # the outfit under a sheet, seen after the first hit
    glass: bool = False       # only a mirror image
    size: float = 1.0


class Horse:
    """Gallops along, also without its rider."""

    def __init__(self, place: Vector3, color: int, kind: str = "horse") -> None:
        self.gait, self.way = 1.0, None               # 0 stands still; the way only if it is not to the north
        self.kind, self.runs_on = kind, False         # with the ground standing still, a horse runs by
        self.place, self.color, self.phase, self.alone = Vector3(place), color, place.x * 0.37 % 1.0, 0.0

    @property
    def lift(self) -> float:
        return 0.07 * self.gait * math.sin(self.phase * math.tau) if self.kind == "horse" else 0.42 if self.kind == "cart" else 0.10 + 0.03 * math.sin(self.phase * 3)

    def update(self, dt: float, rider: "Person | None") -> None:
        self.phase = (self.phase + dt * 2.1) % 1.0
        if rider and rider.role.how == "charge":
            self.runs_on = True
        if rider:
            self.place = Vector3(rider.place.x, 0, rider.place.z)
        elif self.kind != "horse":
            self.alone += dt
            self.place.z += (4 + 9 * min(1.0, self.alone)) * dt
        elif self.runs_on:
            self.alone += dt
            self.place += Vector3((1 if self.place.x > 0 else -1) * 4.0, 0, -10) * dt
        else:
            self.alone += dt
            self.place += Vector3((1 if self.place.x > 0 else -1) * 3.2, 0, 2.5 if self.alone < 0.8 else 9) * dt


class Person:
    RUN, RIDE = 4.4, 11.0
    COMES_FROM = 20.0              # metres away, for riders
    AHEAD = Vector3(0, 0, -1)      # where horses run
    DRAWS = 0.70                   # share of the time after which somebody wanted reaches for the gun
    HEAD, BODY, HAND, HAT = "head", "body", "hand", "hat"

    def __init__(self, role: Role, build: Build | None = None) -> None:
        self._left = Vector3(role.start or role.place)
        self.role, self.build = role, build or Build(role.size)
        self.push = 0.0                # metres that a machine is still thrown back
        self.is_smashed = False        # a mirror image that is broken
        self.passes = 0.0              # seconds since a rider went by
        self.place = Vector3(role.start or role.place)
        self.way = Vector3(0, 0, 1)
        self.goal, self.back = Vector3(role.place), Vector3(role.start or role.place)
        self.health, self._spot = role.health, 0
        if role.how == "ride" and (self.place - self.goal).length() > self.COMES_FROM:
            self.place = self.goal + (self.place - self.goal).normalize() * self.COMES_FROM
        self.flow = Vector3()          # how the ground moves under a train or a horse
        self.horse = Horse(self.place, len(role.outfit) + int(abs(role.place[0]) * 2), role.mount) if role.how in ("ride", "charge") else None
        self.point = Vector3(0, 0, 1)  # where the gun is turned to
        self.pose: Pose = p.CROUCH if role.how == "rise" else p.SADDLE if self.horse else p.STAND
        self.state, self.time, self.age = State.WAITS, 0.0, 0.0
        self.has_hat = self.has_gun = True
        self.speed = Vector3()
        self.shots = 0
        self._from: Pose = self.pose
        if self.horse and role.how == "charge":
            self.horse.phase = role.start[0] * 0.37 % 1.0
        self._floor = role.place[1]
        self._run = 0.0

    # --- what others ask ---

    @property
    def is_friend(self) -> bool:
        return self.role.is_friend

    @property
    def is_active(self) -> bool:
        """Can be hit."""
        if self.role.how == "appear" and self.state is State.HIDES or self.is_smashed:
            return False
        return self.state in (State.COMES, State.AIMS, State.SHOT, State.HIDES, State.LEAVES)

    @property
    def is_danger(self) -> bool:
        return not self.is_friend and not self.role.glass and (self.is_active or self.state in (State.WAITS, State.HIDES))

    @property
    def is_rushing(self) -> bool:
        """Does harm on arrival, not with a shot."""
        return self.role.how in ("torch", "charge")

    @property
    def is_target(self) -> bool:
        """Somebody the player has to care about right now."""
        return not self.is_friend and (self.state is State.AIMS or self.is_rushing and self.state is State.COMES)

    @property
    def is_sly(self) -> bool:
        return self.role.wanted or self.role.sly

    @property
    def outfit(self) -> str:
        return self.role.under if self.role.under and self.health < self.role.health else self.role.outfit

    @property
    def mark(self) -> Vector3:
        """Where a shot counts; the ring closes around it."""
        if self.role.how == "drive":
            return self.valve
        joints = self.body.joints
        return joints["neck"].lerp(joints["hip"], 0.3)

    VALVES = (-1.05, 1.25, 1.15), (1.05, 1.25, 1.15), (0.0, 2.25, 0.75), (-0.75, 0.62, 1.25), (0.75, 0.62, 1.25)

    @property
    def valve(self) -> Vector3:
        """The one that is open."""
        return self.place + Vector3(self.VALVES[self._spot % len(self.VALVES)])

    @property
    def share(self) -> float:
        """How soon the shot falls: 0 has just begun to aim, 1 fires."""
        if self.is_rushing and self.state is State.COMES:
            return min(1.0, self.time / self.aim)
        if self.role.how == "drive":
            whole = (self.goal - self.back).length()
            return max(0.0, min(1.0, 1 - (self.goal - self.place).length() / whole)) if self.state is State.AIMS else 0.0
        return min(1.0, self.time / self.aim) if self.state is State.AIMS else 0.0

    @property
    def shows_gun(self) -> bool:
        if self.role.how in ("torch", "drive"):
            return False
        return self.has_gun and not self.is_friend and not self.role.throws and (not self.is_sly or self.state not in (State.WAITS, State.COMES, State.AIMS) or self.share > self.DRAWS)

    @property
    def is_down(self) -> bool:
        return self.role.on_roof or self.horse is not None

    @property
    def body(self) -> Body:
        lift = self.horse.lift if self.horse and not self.horse.alone else 0.0
        if self.role.how == "drive":
            lift = 1.25
        return Body(self.pose, self.place + Vector3(0, lift, 0) if lift else self.place, self.way, self.build, self.role.glass)

    @property
    def gun(self) -> Vector3:
        """The muzzle."""
        body = self.body
        return body.joints["right hand"] + self.point * 0.30

    def touched(self, start: Vector3, way: Vector3, extra: float = 0.0) -> tuple[float, str] | None:
        """Where a bullet hits: how far away and which part."""
        if not self.is_active:
            return None
        if self.role.how == "drive":        # iron all around
            t, gap = gap_to_line(start, way, self.valve, self.valve + Vector3(0, 0.01, 0))
            return (t - 0.2, self.BODY) if gap < 0.26 + extra else None
        body, found = self.body, []
        joints, size = body.joints, body.size
        parts = [(self.BODY, joints[a], joints[b], r) for a, b, r in (("neck", "hip", 0.20), ("hip", "left knee", 0.11), ("hip", "right knee", 0.11), ("left knee", "left foot", 0.09), ("right knee", "right foot", 0.09),
                                                                      ("left shoulder", "left elbow", 0.07), ("right shoulder", "right elbow", 0.07))]
        parts.append((self.HEAD, joints["head"] + (joints["head"] - joints["neck"]) * 0.3, joints["head"].lerp(joints["neck"], 0.35), 0.125))
        if self.shows_gun and self.state is not State.COMES:
            hand = joints["right hand"]
            parts.append((self.HAND, hand, hand + self.point * 0.24, 0.10))
        for part, a, b, thick in parts:
            t, gap = gap_to_line(start, way, a, b)
            if gap < thick * size + extra * (0.6 if part == self.HAND else 1.0):
                found.append((t - thick, part))
        if self.has_hat and not found:
            top = joints["head"] + (joints["head"] - joints["neck"]).normalize() * 0.20
            t, gap = gap_to_line(start, way, top - self.way * 0.12, top + self.way * 0.12)
            if gap < 0.11 + extra * 0.5:
                found.append((t, self.HAT))
        for part in (self.HAND, self.HEAD):       # the rarer hit counts if several are met
            for t, name in found:
                if name == part:
                    return t, name
        return min(found) if found else None

    # --- what happens to them ---

    def enter(self, state: State) -> None:
        self.state, self.time, self._from = state, 0.0, self.pose

    def fall(self, way: Vector3) -> None:
        """Shot from this direction."""
        self.enter(State.FALLS)
        self.speed = flat(way) * 1.0 + Vector3(0, 0.6, 0)
        if self.horse:
            self.horse.alone = 0.01
            out = 1 if self.place.x > 0 else -1
            self.way = Vector3(out, 0, 0.6).normalize()
            self.place.y, self.speed, self._floor = 0.78, Vector3(out * 1.6, 2.4, 0) + self.flow * 0.35, 0.0
            if self.horse.kind == "canoe":
                self._floor = -1.4           # under water
        elif self.role.on_roof:
            out = self.role.out or (1 if self.place.x < 0 else -1)
            self.way = Vector3(out, 0, 0.25).normalize()
            self.speed, self._floor = Vector3(out * 1.9, 1.9, 0), 0.0
        else:
            self.way = -flat(way)

    def stagger(self) -> None:
        """A hit that is not enough: away, and to another place."""
        self.shots = 0
        if self.role.how == "drive":
            self.push, self._spot = 5.0, self._spot + 1
            return
        self.enter(State.HIDES)
        self._move_on()

    def _move_on(self) -> None:
        if self.role.spots:
            self._spot = (self._spot + 1) % (len(self.role.spots) + 1)
            self.goal = Vector3((self.role.place, *self.role.spots)[self._spot])

    def disarm(self) -> None:
        self.has_gun = False
        self.enter(State.GIVES_UP)

    @property
    def aim(self) -> float:
        return self.role.aim * self.patience * (1.0 if not self.shots else 0.8)

    patience = 1.0        # depends on the skill level

    # --- every frame ---

    def update(self, dt: float, eye: Vector3) -> bool:
        """Returns True in the moment of a shot at the player."""
        self.time += dt
        self.age += dt
        self.point = flat(eye - self.place)
        if self.horse and self.state is not State.WAITS:
            self.horse.update(dt, None if self.horse.alone else self)
        return bool(getattr(self, "_" + self.state.name.lower())(dt, eye))

    def _toward(self, pose: Pose, seconds: float) -> bool:
        t = min(1.0, self.time / seconds)
        self.pose = blend(self._from, pose, t * t * (3 - 2 * t))
        return t >= 1

    def _look(self, eye: Vector3, dt: float) -> None:
        goal = flat(eye - self.place)
        self.way = self.way.lerp(goal, min(1.0, 10 * dt)) if self.way.dot(goal) > -0.95 else self.way + goal.cross(Vector3(0, 0.2, 0)) + goal * 0.1
        self.way = flat(self.way)

    @property
    def _ready(self) -> Pose:
        if self.role.calm or self.role.sly and self.share <= self.DRAWS:
            return p.CARDS if self.role.how == "sit" else p.CALM
        if self.is_friend:
            return p.SIT if self.role.how == "sit" else p.HELD if self.role.how == "stand" else p.HANDS_UP
        if self.is_sly:
            return p.AIM if self.share > self.DRAWS else p.CALM
        if self.role.throws == "dynamite":
            return p.THROW
        return p.HOLDS if self.role.holds else p.KNEEL_AIM if self.role.kneels else p.AIM

    def _waits(self, dt: float, eye: Vector3) -> None:
        if self.role.start:
            self.way = self.AHEAD if self.horse else flat(self.goal - self.place)
        else:
            self.way = flat(eye - self.place)
        if self.time >= self.role.after:
            self.enter(State.COMES)

    def _comes(self, dt: float, eye: Vector3) -> bool | None:
        how = self.role.how
        if self.is_rushing:
            return self._rush(eye)
        if how in ("drive", "appear"):
            self.place = Vector3(self.goal if how == "appear" else self.place)
            self.way = flat(eye - self.place)
            self.pose = p.DRIVES if how == "drive" else p.STAND
            self.enter(State.AIMS)
        elif how == "ride":
            if self._ride_to(dt, eye):
                self.enter(State.AIMS)
        elif how == "run":
            if self._run_to(Vector3(self.goal), dt):
                self.enter(State.AIMS)
        elif how == "step":
            goal, start = self.goal, self.back
            t = min(1.0, self.time / 0.45)
            self.place = start.lerp(goal, t * t * (3 - 2 * t))
            self._look(eye, dt)
            if self._toward(self._ready, 0.45):
                self.enter(State.AIMS)
        else:
            self._look(eye, dt)
            if self._toward(self._ready, 0.42):
                self.enter(State.AIMS)

    def _rush(self, eye: Vector3) -> bool:
        """The whole way takes as long as others need to aim."""
        t = self.share
        before = Vector3(self.place)
        self.place = self.back.lerp(self.goal, t)
        self.way = flat(self.goal - self.back)
        if self.horse:
            self.pose = self._in_saddle(eye) if t > 0.45 else p.SADDLE
        else:
            self._run += (self.place - before).length() / 3.0
            self.pose = p.pose(p.run(self._run % 1.0, False), rh=(0.26, 1.52, 0.34))
        if t >= 1:
            self.enter(State.SHOT)
            return True
        return False

    def _ride_to(self, dt: float, eye: Vector3) -> bool:
        way = self.goal - self.place
        self.way = self.AHEAD
        self.pose = blend(self._from, p.SADDLE if self.horse.kind == "horse" else p.CROUCH, min(1.0, self.time / 0.3))
        if way.length() < 0.15:
            return True
        self.place += way.normalize() * min(way.length(), self.RIDE * min(1.0, 0.25 + way.length() / 5) * dt)
        return False

    def reflect(self, other: "Person | None") -> None:
        """Do what somebody does, on the other side of the glass."""
        if not other or not other.is_danger or other.goal == self.goal:
            self.state = State.GONE
            return
        self.state, self.time, self.pose, self.way, self.point = other.state, other.time, other.pose, other.way, other.point
        self.shots, self.patience = other.shots, other.patience       # the rings close together
        if self.state is State.HIDES:
            self.state = State.GONE

    def _in_saddle(self, eye: Vector3) -> Pose:
        """Turned to the player as far as a rider can."""
        if self.horse.kind != "horse":
            self.way = flat(eye - self.place)
            return p.AIM
        to, right = flat(eye - self.place), self.way.cross(Vector3(0, 1, 0))
        return p.turned_aim(max(-125, min(125, math.degrees(math.atan2(to.dot(right), to.dot(self.way))))))

    def _run_to(self, goal: Vector3, dt: float) -> bool:
        way = goal - self.place
        level = Vector3(way.x, 0, way.z)
        if level.length() < 0.12:
            self.place = goal
            return True
        self.way = flat(self.way.lerp(level.normalize(), min(1.0, 9 * dt)))
        step = min(self.RUN * dt, level.length())
        self.place += level.normalize() * step
        self.place.y += (goal.y - self.place.y) * min(1.0, step / max(0.01, level.length()) * 1.5)
        self._run += dt * 1.45
        self.pose = blend(self._from, p.run(self._run % 1.0, not self.is_friend), min(1.0, self.time / 0.15))
        return False

    def _aims(self, dt: float, eye: Vector3) -> bool:
        if self.role.how == "drive":
            return self._drive(dt)
        if self.horse:
            self.way = self.AHEAD
            self._toward(self._in_saddle(eye), 0.3)
            self.place.x += 0.25 * math.cos(self.age * 1.7) * dt
        else:
            self._look(eye, dt)
            if self.is_sly and self.share > self.DRAWS:
                self.pose = blend(self.pose, p.AIM, min(1.0, 9 * dt))
            else:
                self._toward(self._ready, 0.28)
        if self.is_friend:
            if self.role.how not in ("stand", "sit") and self.time > 1.5:
                self.enter(State.LEAVES)
            return False
        if self.time >= self.aim:
            self.shots += 1
            self.enter(State.SHOT)
            return True
        return False

    def _drive(self, dt: float) -> bool:
        way = self.goal - self.back
        if self.push > 0:
            step = min(self.push, 14 * dt)
            self.push -= step
            self.place -= way.normalize() * step
            if (self.place - self.back).dot(way) < 0:
                self.place = Vector3(self.back)
        else:
            self.place += way / self.aim * dt
        if (self.goal - self.place).dot(way) <= 0:
            self.push = way.length() * 0.45
            return True
        return False

    def _shot(self, dt: float, eye: Vector3) -> None:
        if self.is_rushing:          # past the player, or away in the dark
            self.passes += dt
            if self.horse:
                self.place += self.way * 14 * dt
            if self.passes > 0.7:
                self.enter(State.GONE)
            return
        if self.role.throws == "dynamite":
            self._toward(p.THROWN, 0.12)
            if self.time > 0.75:
                self.enter(State.HIDES if self.role.how in ("rise", "step") else State.AIMS)
            return
        if self.role.how == "appear" and self.time > 0.75:
            self.enter(State.HIDES)
            self._move_on()
            return
        if self.horse:
            self.pose = self._in_saddle(eye)
        else:
            kick = p.KICK if not self.role.kneels else p.KNEEL_AIM
            self.pose = along([(0.0, self._ready), (0.07, kick), (0.40, self._ready)], self.time)
        if self.time > (1.1 if self.role.gatling else 0.75):
            self.enter(State.HIDES if self.role.how in ("rise", "step") else State.AIMS)

    def _hides(self, dt: float, eye: Vector3) -> None:
        if self.horse:
            self.pose = blend(self._from, p.pose(p.SADDLE, lean=38) if self.horse.kind == "horse" else p.CROUCH, min(1.0, self.time / 0.2) * max(0.0, min(1.0, (1.0 - self.time) / 0.3)))
        elif self.role.how in ("run", "sit"):
            self._toward(p.OUCH, 0.15)
        elif self.role.how == "step" and self.role.start:
            if self.time <= 0.5:
                self.place = self._left.lerp(self.back, self.time / 0.5) if self.time > dt else self._leave()
            self._toward(p.STAND, 0.4)
        else:
            self._toward(p.CROUCH, 0.35)
        if self.time > 1.3:
            self.enter(State.COMES)

    def _leaves(self, dt: float, eye: Vector3) -> None:
        if self._run_to(Vector3(self.role.leave or self.role.start or self.role.place), dt):
            self.enter(State.GONE)

    def _leave(self) -> Vector3:
        self._left = Vector3(self.place)
        return self.place

    def _gives_up(self, dt: float, eye: Vector3) -> None:
        if self.horse:            # falls back
            self.pose = blend(self._from, p.SADDLE_UP if self.horse.kind == "horse" else p.HANDS_UP, min(1.0, self.time / 0.3))
            self.place += Vector3(0, 0, 1) * min(9.0, 6 * self.time) * dt
            if self.time > 6:
                self.enter(State.GONE)
            return
        self._look(eye, dt)
        self.pose = along([(0.0, self._from), (0.14, p.OUCH), (0.55, p.OUCH), (0.95, p.HANDS_UP), (1.5, p.SURRENDER)], self.time)

    def _falls(self, dt: float, eye: Vector3) -> None:
        if self.is_down:
            self.place += self.speed * dt
            self.speed.y -= 9.8 * dt
            if self.place.y <= self._floor:
                self.place.y = self._floor
                self.speed = Vector3(self.flow) if self.place.y < 0.05 else Vector3()
                self._landed = getattr(self, "_landed", 0.0) + dt
                self.pose = blend(p.TUMBLE, p.FACE_DOWN, min(1.0, self._landed / 0.12))
            else:
                self.pose = blend(self._from, p.TUMBLE, min(1.0, self.time / 0.45))
            return
        self.pose = along([(0.0, self._from), (0.12, p.HIT), (0.42, p.FALLING), (0.66, p.LYING)], self.time)
        self.place += Vector3(self.speed.x, 0, self.speed.z) * dt * max(0.0, 1 - self.time / 0.7)

    def _gone(self, dt: float, eye: Vector3) -> None:
        pass

    @property
    def has_landed(self) -> bool:
        return self.state is State.FALLS and self.time > 0.6 and (not self.is_down or self.place.y <= 0.01)
