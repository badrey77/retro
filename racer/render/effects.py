from __future__ import annotations

from dataclasses import dataclass
from random import Random

import pygame
from pygame import Surface, Vector2

from ..entities import Car
from ..events import CollisionEvent, EventBus
from .camera import Camera
from .ground import GroundRenderer


@dataclass
class Particle:
    position: Vector2
    velocity: Vector2
    color: tuple[int, int, int]
    life: float
    start_radius: float
    end_radius: float
    opacity: int
    age: float = 0.0


class ParticleSystem:
    LIMIT = 260
    FADE_STEPS = 6

    def __init__(self) -> None:
        self._particles: list[Particle] = []
        self._images: dict[tuple, Surface] = {}

    def emit(self, particle: Particle) -> None:
        if len(self._particles) < self.LIMIT:
            self._particles.append(particle)

    def update(self, dt: float) -> None:
        for p in self._particles:
            p.age += dt
            p.position += p.velocity * dt
            p.velocity *= max(0.0, 1 - 2.5 * dt)
        self._particles = [p for p in self._particles if p.age < p.life]

    def draw(self, target: Surface, camera: Camera) -> None:
        visible = camera.view.inflate(60, 60)
        for p in self._particles:
            if visible.collidepoint(p.position):
                t = p.age / p.life
                radius = round(p.start_radius + (p.end_radius - p.start_radius) * t)
                image = self._image(p.color, max(1, radius), p.opacity, int((1 - t) * self.FADE_STEPS))
                target.blit(image, image.get_rect(center=camera.to_screen(p.position)))

    def _image(self, color, radius: int, opacity: int, fade: int) -> Surface:
        key = (color, radius, opacity, fade)
        if key not in self._images:
            image = Surface((radius * 2 + 2, radius * 2 + 2), pygame.SRCALPHA)
            alpha = opacity * (fade + 1) // (self.FADE_STEPS + 1)
            pygame.draw.circle(image, (*color, alpha), (radius + 1, radius + 1), radius)
            self._images[key] = image
        return self._images[key]


class EffectsDirector:
    """Watches the cars and the event bus and turns them into marks, smoke, dust and sparks."""

    def __init__(self, cars: list[Car], ground: GroundRenderer, events: EventBus) -> None:
        self._cars = cars
        self._ground = ground
        self._particles = ParticleSystem()
        self._rng = Random()
        self._last_wheels: dict[Car, tuple[Vector2, Vector2]] = {}
        events.subscribe(CollisionEvent, self._on_collision)

    def update(self, dt: float) -> None:
        for car in self._cars:
            dusty = car.is_offroad and car.speed > 90
            if car.is_skidding or dusty:
                self._mark(car)
                if self._rng.random() < dt * 45:
                    self._puff(car, dusty)
            else:
                self._last_wheels.pop(car, None)
        self._particles.update(dt)

    def draw(self, target: Surface, camera: Camera) -> None:
        self._particles.draw(target, camera)

    def _mark(self, car: Car) -> None:
        wheels = car.rear_wheels()
        previous = self._last_wheels.get(car)
        if previous is None or previous[0].distance_squared_to(wheels[0]) > 80 ** 2:   # new mark or teleport
            self._last_wheels[car] = wheels
        elif previous[0].distance_squared_to(wheels[0]) > 7 ** 2:
            for start, end in zip(previous, wheels):
                self._ground.stamp_skid(start, end)
            self._last_wheels[car] = wheels

    def _puff(self, car: Car, dusty: bool) -> None:
        color = car.track.theme.dust if dusty else (225, 225, 228)
        drift = car.velocity * 0.15 + self._scatter(18)
        self._particles.emit(Particle(Vector2(self._rng.choice(car.rear_wheels())), drift, color,
                                      self._rng.uniform(0.5, 0.9), 5, 20, 120 if dusty else 85))

    def _on_collision(self, event: CollisionEvent) -> None:
        for _ in range(min(14, int(event.impact / 25))):
            self._particles.emit(Particle(Vector2(event.position), self._scatter(event.impact), (255, 214, 110),
                                          self._rng.uniform(0.15, 0.4), 3, 1, 255))

    def _scatter(self, amount: float) -> Vector2:
        return Vector2(self._rng.uniform(-amount, amount), self._rng.uniform(-amount, amount))
