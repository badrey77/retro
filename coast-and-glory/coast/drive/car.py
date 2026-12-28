"""The player's car. It lives on the road: how far along, how far aside, and how much it slides."""
from __future__ import annotations

import math

from ..road import Road, Spot
from .controls import Controls
from .garage import STELLA, Model
from .skills import Dash, Leap


def approach(value: float, target: float, rate: float, dt: float) -> float:
    return value + (target - value) * (1 - math.exp(-rate * dt))


class Drift:
    """A slide with the tail out. Steering changes its angle, countersteering ends it."""

    NEUTRAL, SPAN, WIDEST = 0.30, 0.26, 0.56    # radians
    MIN_SPEED = 270.0

    def __init__(self, side: int) -> None:
        self.side = side
        self.angle = 0.0
        self.time = 0.0

    def step(self, steer: float, dt: float) -> None:
        self.time += dt
        into = steer * self.side
        wanted = self.NEUTRAL + self.SPAN * into if into > -0.3 else -0.1
        self.angle = approach(self.angle, wanted, 5.0, dt)

    def is_over(self, speed: float) -> bool:
        return speed < self.MIN_SPEED or self.time > 0.25 and self.angle < 0.06


class Car:
    """The numbers in capitals are those of an ordinary car; some models have their own."""

    TOP_SPEED, FLOW_SPEED = 690.0, 810.0
    ACCELERATION, BRAKING, COASTING = 300.0, 620.0, 0.16
    SIDEWAYS = 285.0             # fastest change of lane
    PUSH = 0.42                  # how much bends press outwards
    DRIFT_PUSH = 0.13
    DRIFT_FROM = 330.0
    HILLS = 150.0                # pull of a slope
    GRAVITY = 260.0
    ROUGH_SPEED = 250.0          # beside the road
    START = 900.0                # there has to be some road behind it
    LIMIT = 270.0                # from the edge of the road

    FLOW_EXTRA, TOW_EXTRA, DASH_EXTRA = 120.0, 95.0, 260.0    # added to the top speed

    def __init__(self, road: Road, model: Model = STELLA) -> None:
        self.model = model
        self.TOP_SPEED, self.FLOW_SPEED = model.top, model.top + self.FLOW_EXTRA
        self.ACCELERATION, self.SIDEWAYS, self.PUSH, self.ROUGH_SPEED = model.acceleration, model.sideways, model.push, model.rough
        self.skill = model.skill() if model.skill else None
        self.is_towed = False    # in a slipstream, if that helps this model
        self.spot = Spot(road, self.START)
        self.vehicle = model.vehicle
        self.speed = 0.0
        self.sideways = 0.0
        self.drift: Drift | None = None
        self.controls = Controls()
        self.turned = 0.0        # of the body, against the road
        self.steer = 0.0
        self.roll = 0.0          # of the wheels
        self.lean = self.dive = 0.0
        self.jump = 0.0          # height above the road
        self.climb = 0.0
        self.landing = 0.0       # speed of the last touchdown, for one step
        self._was_braking = False

    @property
    def is_flying(self) -> bool:
        return self.jump > 0.0

    @property
    def is_dashing(self) -> bool:
        return isinstance(self.skill, Dash) and self.skill.is_active

    @property
    def is_off_road(self) -> bool:
        return self.spot.edge > 8

    @property
    def push(self) -> float:
        """How fast the bend carries the car outwards; negative to the left."""
        return -self.spot.road.curvature_at(self.spot.distance) * self.speed ** 2 * self.PUSH

    def agility(self) -> float:
        return self.SIDEWAYS * min(1.0, self.speed / 300)

    def bump(self, speed: float, sideways: float) -> None:
        self.speed, self.sideways, self.drift = max(0.0, speed), sideways, None

    def restart(self, speed: float) -> None:
        """Back in the middle of the own half of the road."""
        road, lateral = self.spot.road, self.spot.lateral
        spare = road.half_width(self.spot.distance) - road.HALF
        self.spot = Spot(road, self.spot.distance, math.copysign(spare, lateral))
        self.speed, self.sideways, self.drift, self.jump, self.climb = speed, 0.0, None, 0.0, 0.0

    def step(self, controls: Controls, dt: float, in_flow: bool = False) -> None:
        self.controls = controls
        self.steer = approach(self.steer, controls.steer, 9, dt)
        top, power = (self.FLOW_SPEED, 1.7) if in_flow else (self.TOP_SPEED, 1.0)
        if self.is_towed:
            top, power = top + self.TOW_EXTRA, power + 0.35
        if self.is_dashing:
            top, power = self.TOP_SPEED + self.DASH_EXTRA, 3.2
        self._drive(controls, dt, top, power)
        self._slide(controls, dt)
        before = self.spot
        road, bend = before.road, before.road.curvature_at(before.distance)
        self.spot = before.moved(self.speed * dt / max(0.5, 1 - before.lateral * bend), self.sideways * dt)
        limit = self.spot.road.half_width(self.spot.distance) + self.LIMIT
        if abs(self.spot.lateral) > limit:
            self.spot = Spot(self.spot.road, self.spot.distance, math.copysign(limit, self.spot.lateral))
            self.sideways = 0.0
        self._fly(road.slope_at(before.distance), dt)
        self._pose(controls, dt)

    def _drive(self, controls: Controls, dt: float, top: float, power: float) -> None:
        if self.is_flying:
            return
        slope = self.spot.road.slope_at(self.spot.distance)
        if controls.brake:
            force = -self.BRAKING * controls.brake * (0.35 if self.drift else 1.0)
        else:
            force = controls.throttle * self.ACCELERATION * power * (1 - (self.speed / top) ** 2.2)
            force -= self.COASTING * self.speed * (1 - controls.throttle)
        if self.drift and not self.model.keeps_speed:
            force -= 30 + 95 * self.drift.angle
        force -= slope * self.HILLS
        if self.is_off_road and self.speed > self.ROUGH_SPEED:
            force -= (self.speed - self.ROUGH_SPEED) * 2.0
        self.speed = max(0.0, self.speed + force * dt)

    def _slide(self, controls: Controls, dt: float) -> None:
        braking = controls.slide or controls.brake > 0.3
        if (braking and not self._was_braking and not self.drift and abs(controls.steer) > 0.35
                and self.speed > self.DRIFT_FROM and not self.is_flying):
            self.drift = Drift(1 if controls.steer > 0 else -1)
        self._was_braking = braking
        if self.drift:
            self.drift.step(controls.steer, dt)
            if self.drift.is_over(self.speed):
                self.drift = None
        if self.is_flying:
            if isinstance(self.skill, Leap):    # its fins are good for something
                self.sideways = approach(self.sideways, controls.steer * self.agility() * 0.8, 3, dt)
            return
        if self.drift:
            wanted = self.drift.side * self.drift.angle / Drift.WIDEST * self.SIDEWAYS * 1.1
            wanted += self.push * self.DRIFT_PUSH / self.PUSH
            self.sideways = approach(self.sideways, wanted, 3.5, dt)
        else:
            self.sideways = approach(self.sideways, controls.steer * self.agility() + self.push, 6.5, dt)

    def _fly(self, slope_before: float, dt: float) -> None:
        """Over a crest the road can fall away faster than the car does."""
        slope = self.spot.road.slope_at(self.spot.distance)
        self.landing = 0.0
        if self.is_flying:
            self.climb -= self.GRAVITY * dt
            self.jump += (self.climb - slope * self.speed) * dt
            if self.jump <= 0:
                self.landing = max(0.0, slope * self.speed - self.climb)
                self.jump, self.climb = 0.0, 0.0
        elif (slope_before - slope) * self.speed > self.GRAVITY * dt and self.speed > 350:
            self.climb = slope_before * self.speed
            self.jump = 0.01

    def _pose(self, controls: Controls, dt: float) -> None:
        nose = math.atan2(self.sideways - self.push * 0.6, max(150.0, self.speed)) * 0.75
        if self.drift:
            nose = self.drift.side * self.drift.angle
        self.turned = approach(self.turned, nose, 9, dt)
        self.roll += self.speed * dt / 3.7
        self.lean = approach(self.lean, (self.push - self.sideways * 0.5) / 5200, 5, dt)
        self.dive = approach(self.dive, 0.012 * controls.throttle * (1 - self.speed / 900) - 0.03 * controls.brake + (0.05 if self.is_flying else 0), 6, dt)
