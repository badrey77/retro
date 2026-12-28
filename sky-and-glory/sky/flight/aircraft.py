"""How an aircraft flies: it goes where its nose points, and turning, climbing and diving trade speed."""
from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

from pygame import Vector3

from ..config import GRAVITY
from ..history import PlaneType, Side

UP = Vector3(0, 1, 0)


def clamp(value: float, low: float = -1.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


@dataclass
class Controls:
    pitch: float = 0.0     # 1 pulls the nose up
    roll: float = 0.0      # 1 rolls to the right
    yaw: float = 0.0
    throttle: float = 1.0
    fire: bool = False
    spares_engine: bool = False    # easy flying: a carburettor does not starve


class Aircraft:
    MOST_G, LEAST_G = 6.5, -2.5
    STARVES_BELOW = -0.1             # g
    CUT = 1.3                        # seconds until the engine catches again
    SMOKES, BURNS = 0.62, 0.32       # shares of the health
    _numbers = 0

    def __init__(self, plane: PlaneType, unit: str, place: Vector3, forward: Vector3, rng: Random) -> None:
        Aircraft._numbers += 1
        self.id = Aircraft._numbers
        self.unit, self._rng = unit, rng
        self.place = Vector3(place)
        self.forward = Vector3(forward).normalize()
        self.right = self.forward.cross(UP).normalize()
        self.up = self.right.cross(self.forward)
        self.refit(plane)
        self.speed = plane.cruise * (1.0 if plane.is_bomber else 1.25)
        self.throttle = 1.0
        self.load = 1.0                # g
        self.load_left = 0             # bombs or rockets
        self.starved = 0.0             # seconds until the engine runs again
        self.is_player = False
        self.pilot = None
        self.is_down = False           # shot down, still falling
        self.is_gone = False
        self.is_away = False           # at home, for new ammunition
        self.has_left = False          # turned for home
        self.lost_wing = 0             # -1 left, 1 right
        self.fall_time = 0.0
        self.hunter: Aircraft | None = None     # who hit it last
        self.kills = 0
        self.shots = self.hits = 0
        self.has_bombs = plane.is_bomber
        self._spin = 0.0

    def refit(self, plane: PlaneType) -> None:
        """Become an aircraft of a type, whole and with full magazines."""
        self.plane = plane
        self.health = plane.toughness
        self.rounds = [gun.rounds for gun in plane.guns]
        self.waits = [self._rng.uniform(0, 0.05) for _ in plane.guns]
        self._power = GRAVITY * plane.climb * 1.12 + 26

    @property
    def side(self) -> Side:
        return self.plane.side

    @property
    def velocity(self) -> Vector3:
        return self.forward * self.speed

    @property
    def condition(self) -> float:
        return max(0.0, self.health / self.plane.toughness)

    @property
    def is_flying(self) -> bool:
        return not self.is_down and not self.is_gone and not self.is_away

    @property
    def top_speed(self) -> float:
        """At the present height."""
        return self.plane.top_speed * (self.plane.low_share + (1 - self.plane.low_share) * clamp(self.place.y / self.plane.best_height, 0, 1))

    @property
    def most_g(self) -> float:
        return min(self.MOST_G, (self.speed / self.plane.stall) ** 2)

    def turn_rate(self, load: float) -> float:
        """Radians per second that the nose moves up, as seen by the pilot, at a load."""
        return (load - self.up.y) * GRAVITY / max(self.speed, 25.0)

    @property
    def sideslip(self) -> float:
        """Radians per second that gravity bends the path towards the lower wing."""
        return -self.right.y * GRAVITY / max(self.speed, 25.0)

    @property
    def bank(self) -> float:
        """Positive with the right wing down."""
        return math.atan2(-self.right.y, self.up.y)

    @property
    def rise(self) -> float:
        """The angle of the nose above the horizon."""
        return math.asin(clamp(self.forward.y))

    def tilt(self, pitch: float, roll: float, yaw: float) -> None:
        """Turn by small angles around its own axes."""
        forward = self.forward + self.up * pitch + self.right * yaw
        up = self.up - self.forward * pitch + self.right * roll
        self.forward = forward.normalize()
        self.right = self.forward.cross(up).normalize()
        self.up = self.right.cross(self.forward)

    def step(self, dt: float, controls: Controls) -> None:
        if self.is_down:
            self._fall(dt)
            return
        self.throttle += clamp(controls.throttle - self.throttle, -dt * 1.5, dt * 1.5)
        pitch = clamp(controls.pitch)
        most, least = self.most_g, max(self.LEAST_G, -self.most_g)
        rate = self.turn_rate(most) * pitch if pitch >= 0 else self.turn_rate(least) * -pitch
        if pitch > 0:
            rate = max(rate, 0.0)
        rate = clamp(rate, -0.75, 0.95)
        self.load = rate * self.speed / GRAVITY + self.up.y
        grip = clamp((self.speed - self.plane.stall * 0.6) / (self.plane.stall * 1.2), 0.15, 1.0)
        health = 0.7 + 0.3 * self.condition
        self.tilt(rate * dt, math.radians(self.plane.roll) * clamp(controls.roll) * grip * health * dt, (clamp(controls.yaw) * 0.16 * grip + self.sideslip) * dt)
        self._breathe(dt, pitch < -0.05 and not controls.spares_engine)
        self._change_speed(dt)
        self.place += self.velocity * dt

    def _breathe(self, dt: float, is_pushing: bool) -> None:
        self.starved = max(0.0, self.starved - dt)
        if self.plane.has_carburettor and is_pushing and self.load < self.STARVES_BELOW:
            self.starved = self.CUT

    def _change_speed(self, dt: float) -> None:
        v, top = self.speed, self.top_speed
        power = self._power * (0.0 if self.starved else self.throttle) * (1.0 if self.condition > self.BURNS else 0.72)
        drag = (self._power / top - self.plane.drag_in_turns / top ** 2) * (v / top) ** 2    # all in balance at top speed
        turning = self.plane.drag_in_turns * (self.load * self.load) / (v * v)
        change = power / max(v, 55.0) - drag - turning - GRAVITY * self.forward.y
        if v > self.plane.safe_dive:
            change -= (v - self.plane.safe_dive) * 0.8
        self.speed = max(18.0, v + change * dt)
        if self.speed < self.plane.stall * 1.05:    # the nose drops by itself
            sink = (1.05 - self.speed / self.plane.stall) * 2.4 + 0.12
            down = Vector3(0, -1, 0)
            self.tilt(self.up.dot(down) * sink * dt, 0.0, self.right.dot(down) * sink * dt)

    def hurt(self, damage: float, by: "Aircraft | None") -> bool:
        """Returns whether this shot brought it down."""
        if self.is_down or self.is_gone:
            return False
        self.health -= damage
        self.hunter = by or self.hunter
        if self.health > 0:
            return False
        self.go_down()
        return True

    def go_down(self) -> None:
        self.is_down, self.health = True, 0.0
        self.lost_wing = self._rng.choice((-1, 1)) if self._rng.random() < 0.4 else 0
        self._spin = self._rng.choice((-1, 1)) * self._rng.uniform(0.5, 1.6)
        if self.lost_wing:
            self._spin = self.lost_wing * self._rng.uniform(4.0, 6.0)

    def _fall(self, dt: float) -> None:
        self.fall_time += dt
        down = Vector3(0, -1, 0)
        self.tilt(self.up.dot(down) * 0.45 * dt, self._spin * dt, self.right.dot(down) * 0.45 * dt)
        self.speed = clamp(self.speed - (GRAVITY * self.forward.y + 1.5) * dt, 45, 185)
        self.place += self.velocity * dt + Vector3(0, -1, 0) * min(30.0, self.fall_time * 8) * dt
