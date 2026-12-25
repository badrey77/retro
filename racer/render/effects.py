from __future__ import annotations

from dataclasses import dataclass
from random import Random

import pygame
from pygame import Surface, Vector2

from ..entities import Car
from ..events import CollisionEvent, EventBus, PowerUpUsedEvent
from ..entities.condition import PartState
from ..entities.status import Dashing, Nitro
from ..race.instant import Zap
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


@dataclass
class Ring:
    """An expanding circle that marks where an attack was set off."""
    position: Vector2
    color: tuple[int, int, int]
    age: float = 0.0

    LIFE, RADIUS = 0.55, 340

    def draw(self, target: Surface, camera: Camera) -> None:
        t = self.age / self.LIFE
        radius = int(self.RADIUS * (1 - (1 - t) ** 2))
        if radius > 4:
            pygame.draw.circle(target, self.color, camera.to_screen(self.position), radius, max(1, int(14 * (1 - t))))


@dataclass
class Arc:
    """A flash of lightning between two cars."""
    start: Car
    end: Car
    color: tuple[int, int, int]
    age: float = 0.0

    LIFE, JOINTS = 0.45, 9

    def draw(self, target: Surface, camera: Camera) -> None:
        rng = Random(int(self.age * 30))    # a new shape every few frames
        a, b = camera.to_screen(self.start.position), camera.to_screen(self.end.position)
        across = (b - a).rotate(90)
        across = across.normalize() if across.length() else Vector2(0, 1)
        points = [a.lerp(b, i / self.JOINTS) + across * (rng.uniform(-16, 16) if 0 < i < self.JOINTS else 0)
                  for i in range(self.JOINTS + 1)]
        pygame.draw.lines(target, self.color, False, points, 6)
        pygame.draw.lines(target, (255, 255, 255), False, points, 2)


class EffectsDirector:
    """Watches the cars and the event bus and turns them into marks, smoke, dust and sparks."""

    def __init__(self, cars: list[Car], ground: GroundRenderer, events: EventBus) -> None:
        self._cars = cars
        self._ground = ground
        self._particles = ParticleSystem()
        self._flashes: list[Ring | Arc] = []
        self._rng = Random()
        self._last_wheels: dict[Car, tuple[Vector2, Vector2]] = {}
        events.subscribe(CollisionEvent, self._on_collision)
        events.subscribe(PowerUpUsedEvent, self._on_power_up)

    def update(self, dt: float) -> None:
        for car in self._cars:
            if any(isinstance(status, (Dashing, Nitro)) for status in car.statuses):
                self._exhaust(car)
            self._show_damage(car)
            dusty = car.is_offroad and car.speed > 90
            if car.is_skidding or dusty:
                self._mark(car)
                if self._rng.random() < dt * 45:
                    self._puff(car, dusty)
            else:
                self._last_wheels.pop(car, None)
        self._particles.update(dt)
        for flash in self._flashes:
            flash.age += dt
        self._flashes = [flash for flash in self._flashes if flash.age < flash.LIFE]

    def draw(self, target: Surface, camera: Camera) -> None:
        self._particles.draw(target, camera)
        for flash in self._flashes:
            flash.draw(target, camera)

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

    def _show_damage(self, car: Car) -> None:
        """Smoke from a broken engine, a lighter steam from an overheating one."""
        if not car.condition or car.is_frozen:
            return
        engine = car.condition.engine
        broken = engine.state is PartState.DAMAGED
        if (broken or engine.is_overheating) and self._rng.random() < 0.3:
            color = (58, 58, 64) if broken else (232, 236, 240)
            nose = car.position + car.forward * car.spec.length * 0.3
            self._particles.emit(Particle(nose, car.velocity * 0.25 + self._scatter(20), color,
                                          self._rng.uniform(0.5, 0.9), 5, 17, 130))

    def _exhaust(self, car: Car) -> None:
        for wheel in car.rear_wheels():
            color = self._rng.choice(((255, 214, 110), (255, 150, 50), (240, 90, 40)))
            self._particles.emit(Particle(Vector2(wheel), car.velocity * 0.1 + self._scatter(40), color,
                                          self._rng.uniform(0.2, 0.4), 8, 2, 210))

    def _on_power_up(self, event: PowerUpUsedEvent) -> None:
        struck = event.hit + event.blocked
        if isinstance(event.power_up, Zap):
            self._flashes += [Arc(event.user, car, event.power_up.color) for car in struck]
        elif struck:
            self._flashes.append(Ring(Vector2(event.user.position), event.power_up.color))
        for _ in range(10):
            self._particles.emit(Particle(Vector2(event.user.position), event.user.velocity * 0.6 + self._scatter(170),
                                          event.power_up.color, self._rng.uniform(0.3, 0.6), 5, 1, 230))

    def _on_collision(self, event: CollisionEvent) -> None:
        for _ in range(min(14, int(event.impact / 25))):
            self._particles.emit(Particle(Vector2(event.position), self._scatter(event.impact), (255, 214, 110),
                                          self._rng.uniform(0.15, 0.4), 3, 1, 255))

    def _scatter(self, amount: float) -> Vector2:
        return Vector2(self._rng.uniform(-amount, amount), self._rng.uniform(-amount, amount))
