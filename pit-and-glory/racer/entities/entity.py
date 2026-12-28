from __future__ import annotations

from abc import ABC, abstractmethod

from pygame import Vector2

from ..track.geometry import wrap_angle


class Entity(ABC):
    """A moving object. Keeps its previous pose so rendering can interpolate between physics steps."""

    def __init__(self, position: Vector2, heading: float) -> None:
        self.velocity = Vector2()
        self.teleport(position, heading)

    def teleport(self, position: Vector2, heading: float) -> None:
        self.position = Vector2(position)
        self.heading = heading
        self.velocity.update(0, 0)
        self._remember_pose()

    def _remember_pose(self) -> None:
        self._previous_position = Vector2(self.position)
        self._previous_heading = self.heading

    def step(self, dt: float) -> None:
        self._remember_pose()
        self._simulate(dt)

    @abstractmethod
    def _simulate(self, dt: float) -> None:
        """Advance the entity by one physics step."""

    def pose(self, alpha: float) -> tuple[Vector2, float]:
        turn = wrap_angle(self.heading - self._previous_heading)
        return self._previous_position.lerp(self.position, alpha), self._previous_heading + turn * alpha
