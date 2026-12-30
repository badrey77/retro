"""From a pose to a body. A pose says where hips, hands and feet are; elbows and knees follow from that.

In the space of a fighter x points at the opponent, y up and z to the right. Angles are degrees."""
from __future__ import annotations

import math
from dataclasses import dataclass

from pygame import Vector3

UP = Vector3(0, 1, 0)
UPPER_ARM, FOREARM, THIGH, SHIN = 0.30, 0.27, 0.45, 0.44
SHOULDER, HIP = (0.44, 0.21), (-0.04, 0.115)      # above the hips, and to the side
NECK, HEAD = 0.53, 0.68
FLOOR = 0.09                                       # height of an ankle

FIELDS = ("hip", 3), ("yaw", 1), ("lean", 1), ("tilt", 1), ("twist", 1), ("nod", 1), ("pitch", 1), ("lh", 3), ("rh", 3), ("lf", 3), ("rf", 3), ("le", 3), ("re", 3), ("pivot", 1), ("pivot2", 1)
PLACES: dict[str, slice] = {}
_at = 0
for _name, _size in FIELDS:
    PLACES[_name] = slice(_at, _at + _size)
    _at += _size
Pose = tuple    # of all fields in a row


def pose(base: Pose | None = None, **fields) -> Pose:
    """yaw: body turned to the right. lean: towards the opponent. tilt: to the right. twist: chest against hips.
    pitch: the whole body turned over, -90 lies on the back. le, re: where the elbows point.
    pivot, pivot2: the left and the right foot turned to the right, for kicks that turn on them."""
    values = list(base) if base else [0.0] * _at
    for name, value in fields.items():
        place = PLACES[name]
        values[place] = value if isinstance(value, tuple) else (value,)
    assert len(values) == _at
    return tuple(values)


def blend(a: Pose, b: Pose, t: float) -> Pose:
    return a if t <= 0 else b if t >= 1 else tuple([x + (y - x) * t for x, y in zip(a, b)])


def along(track: list[tuple[float, Pose]], t: float) -> Pose:
    """Through all poses of a track at their times, without stopping at any of them."""
    if t <= track[0][0]:
        return track[0][1]
    if t >= track[-1][0]:
        return track[-1][1]
    i = next(i for i, (time, _) in enumerate(track) if t <= time)
    (t0, a), (t1, b) = track[i - 1], track[i]
    before, after = track[max(0, i - 2)], track[min(len(track) - 1, i + 1)]
    length = t1 - t0
    s = (t - t0) / length
    out = length / (t1 - before[0]) if i > 1 else 0.0                    # at rest at both ends
    into = length / (after[0] - t0) if i < len(track) - 1 else 0.0
    h1, h2, h3 = s * s * (3 - 2 * s), s * (1 - s) ** 2, s * s * (s - 1)
    return tuple([x + (y - x) * h1 + (y - w) * out * h2 + (z - x) * into * h3 for w, x, y, z in zip(before[1], a, b, after[1])])


def _lean(v: Vector3, c: float, s: float) -> Vector3:
    return Vector3(v.x * c + v.y * s, v.y * c - v.x * s, v.z)


def _tilt(v: Vector3, c: float, s: float) -> Vector3:
    return Vector3(v.x, v.y * c - v.z * s, v.z * c + v.y * s)


def _bend(start: Vector3, goal: Vector3, first: float, second: float, pole: Vector3) -> tuple[Vector3, Vector3]:
    """Where the joint in the middle and the end of a limb are. The end stays on the way to the goal if that is too far."""
    way = goal - start
    distance = max(way.length(), 1e-4)
    way /= distance
    distance = min(max(distance, abs(first - second) + 0.03), (first + second) * 0.998)
    along = (first * first - second * second + distance * distance) / (2 * distance)
    out = pole - way * pole.dot(way)
    out = out.normalize() if out.length_squared() > 1e-6 else way.cross(Vector3(0, 0, 1)).normalize()
    return start + way * along + out * math.sqrt(max(0.0, first * first - along * along)), start + way * distance


def _look_back(yaw: float) -> float:
    """How far the head turns on the neck to keep the eyes on the opponent. With the back to the opponent
    it looks straight ahead, and then comes round over the other shoulder before the body does."""
    away = (yaw + 180) % 360 - 180
    return -0.75 * away if abs(away) <= 90 else -0.75 * math.copysign(180 - abs(away), away)


@dataclass(frozen=True)
class Build:
    size: float = 1.0
    broad: float = 1.0      # the shoulders


@dataclass(frozen=True)
class Bone:
    """A part of the body in the world: where it begins, and its own axes."""
    part: str
    place: Vector3
    forward: Vector3
    up: Vector3
    right: Vector3


class Body:
    """Joints and bones of a pose at a place in the world."""

    def __init__(self, pose_: Pose, place: Vector3, way: Vector3, build: Build = Build(), is_mirrored: bool = False) -> None:
        self.size = build.size
        self._way, self._side = way, way.cross(UP) * (-1 if is_mirrored else 1)
        hx, hy, hz, yaw, lean, tilt, twist, nod, pitch = pose_[:9]
        hip = Vector3(hx, hy, hz)
        self._hip, self._origin = hip, place
        angle = math.radians(pitch)
        self._turn = (math.cos(angle), math.sin(angle)) if pitch else None
        cl, sl = math.cos(math.radians(lean)), math.sin(math.radians(lean))
        ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

        def axes(yaw_: float, share: float = 1.0) -> tuple[Vector3, Vector3, Vector3]:
            a = math.radians(yaw_)
            f, u, r = Vector3(math.cos(a), 0, math.sin(a)), Vector3(0, 1, 0), Vector3(-math.sin(a), 0, math.cos(a))
            if share == 1.0:
                return tuple(_tilt(_lean(v, cl, sl), ct, st) for v in (f, u, r))
            b = math.radians(lean * share)
            return tuple(_lean(v, math.cos(b), math.sin(b)) for v in (f, u, r))

        chest, pelvis = axes(yaw + twist), axes(yaw, 0.35)
        self.joints: dict[str, Vector3] = {}
        self.bones: list[Bone] = []
        put = self._put
        put("pelvis", hip, *pelvis)
        put("chest", hip + chest[1] * 0.10, *chest)
        neck = hip + chest[1] * NECK
        head = axes(yaw + _look_back(yaw) + twist * 0.5, 0.45)
        c, s = math.cos(math.radians(nod)), math.sin(math.radians(nod))
        put("head", neck, *(_lean(v, c, s) for v in head))
        self.joints["neck"], self.joints["head"] = self._world(neck), self._world(neck + _lean(head[1], c, s) * (HEAD - NECK))
        self.joints["hip"] = self._world(hip)
        for side, name, hand, foot, elbow in ((-1, "left", pose_[9:12], pose_[15:18], pose_[21:24]), (1, "right", pose_[12:15], pose_[18:21], pose_[24:27])):
            shoulder = hip + chest[1] * SHOULDER[0] + chest[2] * side * SHOULDER[1] * build.broad
            out = Vector3(elbow) if any(elbow) else Vector3(-0.35, -1, side * 0.75)
            joint, wrist = _bend(shoulder, Vector3(hand), UPPER_ARM, FOREARM, out)
            self._limb("upper_arm", shoulder, joint, out)
            self._limb("forearm", joint, wrist, out)
            way_ = (wrist - joint).normalize()
            put("hand", wrist, *self._along(way_, out))
            self.joints[f"{name} elbow"], self.joints[f"{name} hand"] = self._world(joint), self._world(wrist + way_ * 0.08)
            self.joints[f"{name} shoulder"] = self._world(shoulder)
            thigh = hip + pelvis[1] * HIP[0] + pelvis[2] * side * HIP[1]
            bend = pelvis[0] + Vector3(0.55, 0.25, side * 0.18)
            knee, ankle = _bend(thigh, Vector3(foot), THIGH, SHIN, bend)
            self._limb("thigh", thigh, knee, -bend)
            self._limb("shin", knee, ankle, -bend)
            self._foot(ankle, knee, bend, 8 + pose_[27] if side < 0 else 48 + pose_[28])
            self.joints[f"{name} knee"], self.joints[f"{name} foot"] = self._world(knee), self._world(ankle + (ankle - knee).normalize() * 0.05)

    def _world(self, p: Vector3) -> Vector3:
        if self._turn:
            p = self._hip + _lean(p - self._hip, *self._turn)
        return self._origin + (self._way * p.x + UP * p.y + self._side * p.z) * self.size

    def _direction(self, v: Vector3) -> Vector3:
        if self._turn:
            v = _lean(v, *self._turn)
        return self._way * v.x + UP * v.y + self._side * v.z

    def _put(self, part: str, place: Vector3, forward: Vector3, up: Vector3, right: Vector3) -> None:
        self.bones.append(Bone(part, self._world(place), self._direction(forward), self._direction(up), self._direction(right)))

    @staticmethod
    def _along(way: Vector3, back: Vector3) -> tuple[Vector3, Vector3, Vector3]:
        """Axes of a limb: its own down is the way to its end."""
        up = -way
        forward = -back - up * (-back).dot(up)
        forward = forward.normalize() if forward.length_squared() > 1e-6 else up.cross(Vector3(0, 0, 1)).normalize()
        return forward, up, forward.cross(up)

    def _limb(self, part: str, start: Vector3, end: Vector3, back: Vector3) -> None:
        self._put(part, start, *self._along((end - start).normalize(), back))

    def _foot(self, ankle: Vector3, knee: Vector3, bend: Vector3, yaw: float) -> None:
        """Flat on the floor; in the air it stretches along the leg."""
        a = math.radians(yaw)
        flat = Vector3(math.cos(a), 0, math.sin(a))
        lift = min(1.0, max(0.0, (ankle.y - FLOOR - 0.04) / 0.22))
        down = (ankle - knee).normalize()
        toes = bend - down * bend.dot(down)
        toes = toes.normalize() + down * 0.55 if toes.length_squared() > 1e-6 else flat
        forward = (flat * (1 - lift) + toes.normalize() * lift).normalize()
        up = UP * (1 - lift) - down * lift
        up = (up - forward * up.dot(forward)).normalize()
        self._put("foot", ankle, forward, up, forward.cross(up))

    @property
    def targets(self) -> list[tuple[Vector3, Vector3, float]]:
        """What can be hit: thick lines from one place to another."""
        j = self.joints
        lines = ("head", "neck", 0.15), ("neck", "hip", 0.21), ("hip", "left knee", 0.13), ("hip", "right knee", 0.13), ("left knee", "left foot", 0.10), ("right knee", "right foot", 0.10)
        return [(j[a], j[b], thick * self.size) for a, b, thick in lines]


def distance_to_line(p: Vector3, a: Vector3, b: Vector3) -> float:
    way = b - a
    t = max(0.0, min(1.0, (p - a).dot(way) / max(1e-9, way.length_squared())))
    return (p - a - way * t).length()
