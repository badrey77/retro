"""Boxes that tumble. Only for show: nothing in here feeds back into the race."""
from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import product
from typing import Protocol

from pygame import Vector3


UP = Vector3(0, 1, 0)


class Ground(Protocol):
    def height(self, x: float, z: float) -> float: ...


@dataclass(frozen=True)
class Contact:
    place: Vector3
    force: float     # change of speed it caused
    is_below: bool   # the underside touched


class RigidBody:
    """A box with weight and spin that lands on its corners."""

    GRAVITY = 98.0
    SPIN_LOSS = 0.12
    CLEARANCE = 1.5              # the road lies a little above the relief
    BOUNCES_ABOVE = 14.0         # slower contacts do not bounce, or it would never rest
    CORNERS = tuple(product((-1, 1), repeat=3))

    def __init__(self, place: Vector3, axes, velocity: Vector3, spin: Vector3, half: tuple[float, float, float],
                 mass: float = 1.0, friction: float = 0.4, bounce: float = 0.35) -> None:
        self.place, self.velocity, self.spin = Vector3(place), Vector3(velocity), Vector3(spin)
        self.forward, self.up, self.right = (Vector3(axis) for axis in axes)
        self.half, self.mass = half, mass
        self._friction, self._bounce = friction, bounce
        x, y, z = half
        self._inertia = tuple(mass / 3 * i for i in (y * y + z * z, x * x + z * z, x * x + y * y))
        self.turned = 0.0        # radians, in any direction
        self.is_resting = False
        self._still_for = 0.0

    @property
    def axes(self) -> tuple[Vector3, Vector3, Vector3]:
        return self.forward, self.up, self.right

    def to_world(self, local) -> Vector3:
        return self.place + self.forward * local[0] + self.up * local[1] + self.right * local[2]

    def to_local(self, point: Vector3) -> Vector3:
        arm = point - self.place
        return Vector3(arm.dot(self.forward), arm.dot(self.up), arm.dot(self.right))

    def velocity_at(self, point: Vector3) -> Vector3:
        return self.velocity + self.spin.cross(point - self.place)

    def _twist(self, torque: Vector3) -> Vector3:
        a, b, c = self._inertia
        return (self.forward * (self.forward.dot(torque) / a) + self.up * (self.up.dot(torque) / b)
                + self.right * (self.right.dot(torque) / c))

    def push(self, point: Vector3, impulse: Vector3) -> None:
        self.velocity += impulse / self.mass
        self.spin += self._twist((point - self.place).cross(impulse))
        self.is_resting = False

    def _yield(self, arm: Vector3, direction: Vector3) -> float:
        """How easily the body gives way there."""
        return 1 / self.mass + direction.dot(self._twist(arm.cross(direction)).cross(arm))

    def step(self, dt: float, ground: "Ground") -> list[Contact]:
        if self.is_resting:
            return []
        self.velocity.y -= self.GRAVITY * dt
        self.place += self.velocity * dt
        self.spin *= math.exp(-self.SPIN_LOSS * dt)
        self._rotate(dt)
        contacts, deepest = [], 0.0
        for corner in self.CORNERS:
            point = self.to_world([c * h for c, h in zip(corner, self.half)])
            depth = ground.height(point.x, point.z) + self.CLEARANCE - point.y
            if depth > 0:
                deepest = max(deepest, depth)
                contact = self._touch(point, corner[1] < 0)
                if contact:
                    contacts.append(contact)
        self.place.y += deepest * 0.5
        self._fall_asleep(dt, bool(deepest))
        return contacts

    def _rotate(self, dt: float) -> None:
        rate = self.spin.length()
        if rate * dt > 1e-6:
            self.turned += rate * dt
            axis = self.spin / rate
            self.forward.rotate_rad_ip(rate * dt, axis)
            self.up.rotate_rad_ip(rate * dt, axis)
            self.forward.normalize_ip()
            self.right = self.forward.cross(self.up).normalize()
            self.up = self.right.cross(self.forward)

    def _touch(self, point: Vector3, is_below: bool) -> Contact | None:
        arm, speed = point - self.place, self.velocity_at(point)
        if speed.y >= 0:
            return None
        bounce = self._bounce if speed.y < -self.BOUNCES_ABOVE else 0.0
        force = -(1 + bounce) * speed.y / self._yield(arm, UP)
        self.push(point, UP * force)
        sliding = Vector3(speed.x, 0, speed.z)
        if sliding.length() > 0.5:
            direction = sliding.normalize()
            self.push(point, direction * -min(self._friction * force, sliding.length() / self._yield(arm, direction)))
        return Contact(point, force / self.mass, is_below)

    def _fall_asleep(self, dt: float, touches: bool) -> None:
        is_slow = touches and self.velocity.length() < 9 and self.spin.length() < 0.9
        self._still_for = self._still_for + dt if is_slow else 0.0
        self.is_resting = self._still_for > 0.4
