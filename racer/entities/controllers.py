"""Strategies that turn a situation into pedal and steering input."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import pygame

from ..track.geometry import clamp, wrap_angle
from .car import CarControls

if TYPE_CHECKING:
    from .car import Car


class Controller(ABC):
    @abstractmethod
    def decide(self, car: "Car", cars: list["Car"], dt: float) -> CarControls:
        """Return the input for this physics step."""


class KeyboardController(Controller):
    THROTTLE = (pygame.K_UP, pygame.K_w)
    BRAKE = (pygame.K_DOWN, pygame.K_s)
    LEFT = (pygame.K_LEFT, pygame.K_a)
    RIGHT = (pygame.K_RIGHT, pygame.K_d)
    HANDBRAKE = (pygame.K_SPACE,)

    def decide(self, car: "Car", cars: list["Car"], dt: float) -> CarControls:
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

    def decide(self, car: "Car", cars: list["Car"], dt: float) -> CarControls:
        error = self._steering_error(car, cars, dt)
        if self._is_reversing(car, dt):
            return CarControls(brake=1.0, steer=-clamp(error * 2, -1, 1))
        steer = clamp(error * 3.2, -1, 1)
        speeds = car.track.racing_line.speeds_for(car.spec)
        target = speeds[(car.sample.index + 2) % len(speeds)] * self.skill
        if abs(error) > 0.9:
            target = min(target, 170)
        speed = car.velocity.dot(car.forward)
        if speed > target * 1.04:
            return CarControls(brake=clamp((speed - target) / 60, 0.2, 1), steer=steer)
        return CarControls(throttle=clamp((target - speed) / 25, 0, 1), steer=steer)

    def _steering_error(self, car: "Car", cars: list["Car"], dt: float) -> float:
        track = car.track
        steps = int((55 + car.speed * 0.24) / track.config.spacing)
        i = (car.sample.index + steps) % len(track.path)
        self._dodge += (self._wanted_dodge(car, cars) - self._dodge) * min(1.0, 3 * dt)
        lateral = (track.racing_line.points[i] - track.path.points[i]).dot(track.path.normals[i])
        limit = track.half_width - car.spec.width
        target = track.path.points[i] + track.path.normals[i] * clamp(lateral + self._dodge, -limit, limit)
        to_target = target - car.position
        return wrap_angle(math.atan2(to_target.y, to_target.x) - car.heading)

    @staticmethod
    def _wanted_dodge(car: "Car", cars: list["Car"]) -> float:
        for other in cars:
            if other is car:
                continue
            gap = other.position - car.position
            ahead, side = gap.dot(car.forward), gap.dot(car.right)
            closing = car.speed - other.speed
            if 0 < ahead < 90 + max(0.0, closing) * 0.8 and abs(side) < car.spec.width * 1.7:
                return -math.copysign(car.spec.width * 2.4, side)
        return 0.0

    def _is_reversing(self, car: "Car", dt: float) -> bool:
        if self._reverse_time > 0:
            self._reverse_time -= dt
            return True
        self._stuck_time = self._stuck_time + dt if car.speed < 25 else 0.0
        if self._stuck_time > self.STUCK_AFTER:
            self._stuck_time, self._reverse_time = 0.0, self.REVERSE_FOR
        return False
