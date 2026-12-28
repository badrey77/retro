"""Strategies that turn a situation into pedal and steering input."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, replace
from random import Random
from typing import TYPE_CHECKING

import pygame

from ..config import CarSpec
from ..track.geometry import clamp, wrap_angle
from .car import CarControls

if TYPE_CHECKING:
    from ..race.pickups import Pickup
    from .car import Car


@dataclass(frozen=True)
class Surroundings:
    """What a driver can see."""
    cars: list["Car"]
    pickups: list["Pickup"]


class Controller(ABC):
    @abstractmethod
    def decide(self, car: "Car", surroundings: "Surroundings", dt: float) -> CarControls:
        """Return the input for this physics step."""


class KeyboardController(Controller):
    THROTTLE = (pygame.K_UP, pygame.K_w)
    BRAKE = (pygame.K_DOWN, pygame.K_s)
    LEFT = (pygame.K_LEFT, pygame.K_a)
    RIGHT = (pygame.K_RIGHT, pygame.K_d)
    HANDBRAKE = (pygame.K_SPACE,)

    def decide(self, car: "Car", surroundings: "Surroundings", dt: float) -> CarControls:
        keys = pygame.key.get_pressed()

        def held(options: tuple[int, ...]) -> bool:
            return any(keys[k] for k in options)

        return CarControls(float(held(self.THROTTLE)), float(held(self.BRAKE)),
                           float(held(self.RIGHT)) - float(held(self.LEFT)), held(self.HANDBRAKE))


class AIController(Controller):
    """Chases a point ahead on the racing line, brakes for corners and steps around slower cars."""

    STUCK_AFTER = 1.2
    REVERSE_FOR = 0.9

    def __init__(self, skill: float) -> None:
        self.skill = skill
        self._dodge = 0.0
        self._stuck_time = 0.0
        self._reverse_time = 0.0
        self._pitting = False

    def decide(self, car: "Car", surroundings: "Surroundings", dt: float) -> CarControls:
        self._plan_pit_stop(car)
        error = self._steering_error(car, surroundings, dt)
        if self._is_reversing(car, dt):
            return CarControls(brake=1.0, steer=-clamp(error * 2, -1, 1))
        steer = clamp(error * 3.2, -1, 1)
        target = self.target_speed(car)
        if self._pitting:
            target = min(target, self._pit_speed(car))
        if abs(error) > 0.9:
            target = min(target, 170)
        speed = car.velocity.dot(car.forward)
        if speed > target * 1.04:
            return CarControls(brake=clamp((speed - target) / 60, 0.2, 1), steer=steer)
        return CarControls(throttle=min(clamp((target - speed) / 25, 0, 1), self._throttle_limit(car)), steer=steer)

    @staticmethod
    def _throttle_limit(car: "Car") -> float:
        """Give a hot engine a rest."""
        return 0.7 if car.condition and car.condition.engine.temperature > 0.9 else 1.0

    def _plan_pit_stop(self, car: "Car") -> None:
        """Decide shortly before the entry, then stick to it until the lane is behind."""
        lane = car.track.pit_lane
        if lane and car.condition and lane.position_of(car.sample.index) is None:
            self._pitting = lane.distance_to_entry(car.sample.distance) < 900 and car.condition.wants_pit

    @staticmethod
    def _pit_speed(car: "Car") -> float:
        lane = car.track.pit_lane
        if lane.is_past_boxes(car.sample.index):
            return lane.SPEED_LIMIT if car.is_in_pit else car.spec.max_speed
        if lane.position_of(car.sample.index) is not None:
            return lane.SPEED_LIMIT
        braking = car.spec.braking * 0.6
        return math.sqrt(lane.SPEED_LIMIT ** 2 + 2 * braking * lane.distance_to_entry(car.sample.distance))

    def target_speed(self, car: "Car") -> float:
        """How fast to go here, given the corners ahead."""
        speeds = car.track.racing_line.speeds_for(self._planned_spec(car))
        return speeds[(car.sample.index + 2) % len(speeds)] * self.skill

    def _planned_spec(self, car: "Car") -> CarSpec:
        return car.spec

    def _steering_error(self, car: "Car", surroundings: "Surroundings", dt: float) -> float:
        track = car.track
        steps = int((55 + car.speed * 0.24) / track.config.spacing)
        i = (car.sample.index + steps) % len(track.path)
        lateral = (track.racing_line.points[i] - track.path.points[i]).dot(track.path.normals[i])
        wanted = self._wanted_dodge(car, surroundings.cars) or self._wanted_detour(car, lateral, surroundings.pickups)
        self._dodge += (wanted - self._dodge) * min(1.0, 3 * dt)
        limit = track.half_width - car.spec.width
        lateral = clamp(lateral + self._dodge, -limit, limit)
        if self._pitting:
            lateral = track.pit_lane.lateral_at(i) or 0.0
        target = track.path.points[i] + track.path.normals[i] * lateral
        to_target = target - car.position
        return wrap_angle(math.atan2(to_target.y, to_target.x) - car.heading)

    def _wanted_dodge(self, car: "Car", cars: list["Car"]) -> float:
        for other in cars:
            if other is car or other.is_intangible or car.is_intangible:
                continue
            gap = other.position - car.position
            ahead, side = gap.dot(car.forward), gap.dot(car.right)
            closing = car.speed - other.speed
            if 0 < ahead < 90 + max(0.0, closing) * 0.8 and abs(side) < car.spec.width * 1.7:
                return -math.copysign(car.spec.width * 2.4, side)
        return 0.0

    @staticmethod
    def _wanted_detour(car: "Car", lateral: float, pickups: list["Pickup"]) -> float:
        """Leave the racing line a little for a power-up close to it, but not while one is still active."""
        if car.statuses:
            return 0.0
        for pickup in pickups:
            gap = pickup.position - car.position
            if 30 < gap.dot(car.forward) < 420 and abs(gap.dot(car.right)) < 110:
                detour = pickup.lateral - lateral
                if abs(detour) < car.spec.width * 2.2:
                    return detour
        return 0.0

    def _is_reversing(self, car: "Car", dt: float) -> bool:
        if self._reverse_time > 0:
            self._reverse_time -= dt
            return True
        self._stuck_time = self._stuck_time + dt if car.speed < 25 else 0.0
        if self._stuck_time > self.STUCK_AFTER:
            self._stuck_time, self._reverse_time = 0.0, self.REVERSE_FOR
        return False


class AggressiveController(AIController):
    """Drives into others now and then instead of around them."""

    MOODS = 7.0           # seconds until it makes up its mind again
    REACH = 210.0
    SHOVE = 1.6           # how far beyond the other car it aims when side by side, in car widths

    def __init__(self, skill: float, temper: float, rng: Random) -> None:
        super().__init__(skill)
        self._temper, self._rng = temper, rng    # temper: how much of the time it is angry
        self._mood_time = rng.uniform(0, self.MOODS)
        self._is_angry = False

    def decide(self, car: "Car", surroundings: "Surroundings", dt: float) -> CarControls:
        self._mood_time -= dt
        if self._mood_time <= 0:
            self._mood_time = self.MOODS * self._rng.uniform(0.6, 1.4)
            self._is_angry = self._rng.random() < self._temper
        return super().decide(car, surroundings, dt)

    def _wanted_dodge(self, car: "Car", cars: list["Car"]) -> float:
        prey = self._prey(car, cars) if self._is_angry and not car.is_intangible else None
        if prey is None:
            return super()._wanted_dodge(car, cars)
        gap = prey.position - car.position
        side = gap.dot(car.right)
        if abs(gap.dot(car.forward)) < car.spec.length:
            side += math.copysign(car.spec.width * self.SHOVE, side)
        return side or 0.01

    def _prey(self, car: "Car", cars: list["Car"]) -> "Car | None":
        def is_near(other: "Car") -> bool:
            gap = other.position - car.position
            return (other is not car and not other.is_intangible and -20 < gap.dot(car.forward) < self.REACH
                    and abs(gap.dot(car.right)) < car.spec.width * 3)

        return min(filter(is_near, cars), key=lambda other: other.position.distance_squared_to(car.position), default=None)


class DashAutopilot(AIController):
    """A flawless driver that plans for the higher top speed of a dash."""

    TOP_SPEED = 1.4    # relative to the car's own maximum

    def __init__(self) -> None:
        super().__init__(skill=1.0)

    def _planned_spec(self, car: "Car") -> CarSpec:
        return replace(car.spec, max_speed=car.spec.max_speed * self.TOP_SPEED)


class PitAutopilot(AIController):
    """Follows the pit lane from wherever it takes over, all the way back to the road."""

    def __init__(self) -> None:
        super().__init__(skill=0.95)

    def _plan_pit_stop(self, car: "Car") -> None:
        self._pitting = True
