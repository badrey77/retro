from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random

from pygame import Vector2, Vector3

from ..entities import Car
from ..entities.condition import PartState
from ..entities.status import Dashing, Nitro
from ..events import CollisionEvent, EventBus, PowerUpUsedEvent
from ..race.instant import Zap
from .mesh import MeshBuilder
from .relief import Relief
from .stage import Mesh, Stage, flatten, placed


@dataclass
class Particle:
    place: Vector3
    velocity: Vector3
    color: tuple[int, int, int]
    life: float
    start_radius: float
    end_radius: float
    opacity: float
    glows: bool = False
    age: float = 0.0

    def instance(self) -> tuple:
        t = self.age / self.life
        r = self.start_radius + (self.end_radius - self.start_radius) * t
        return placed(self.place, (r, 0, 0), (0, r, 0), (0, 0, r), self.color, self.opacity * (1 - t))


@dataclass
class Flash:
    """A ring that runs outwards, or lightning if there is a target."""
    source: Car
    target: Car | None
    color: tuple[int, int, int]
    age: float = 0.0

    LIFE, RADIUS, JOINTS = 0.55, 340, 9


class EffectsDirector:
    """Watches the cars and the event bus and turns them into marks, smoke, dust and sparks."""

    LIMIT, MARKS = 380, 1400
    FIRE = ((255, 214, 110), (255, 150, 50), (240, 90, 40))

    def __init__(self, cars: list[Car], relief: Relief, events: EventBus, stage: Stage) -> None:
        self._cars, self._relief, self._rng = cars, relief, Random()
        self._particles: list[Particle] = []
        self._flashes: list[Flash] = []
        self._marks: list[tuple] = []
        self._marks_changed = False
        self._last_wheels: dict[Car, tuple[Vector2, Vector2]] = {}
        smoke, spark, strip, bolt = (MeshBuilder() for _ in range(4))
        smoke.blob((0, 0, 0), 1, (255, 255, 255), 1, 0.55)
        spark.blob((0, 0, 0), 1, (255, 255, 255), 1, 1, detail=0)
        strip.face([(0, 0, -1), (1, 0, -1), (1, 0, 1), (0, 0, 1)], (255, 255, 255), 1, 1)
        bolt.box((0, -1, -1), (1, 1, 1), (255, 255, 255), 1, 1)
        self._smoke, self._spark, self._strip, self._bolt = (Mesh(stage, shape) for shape in (smoke, spark, strip, bolt))
        self._ring = Mesh(stage, strip)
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
        for p in self._particles:
            p.age += dt
            p.place += p.velocity * dt
            p.velocity *= max(0.0, 1 - 2.5 * dt)
        self._particles = [p for p in self._particles if p.age < p.life]
        for flash in self._flashes:
            flash.age += dt
        self._flashes = [flash for flash in self._flashes if flash.age < flash.LIFE]

    def draw_marks(self) -> None:
        if self._marks_changed:
            self._strip.place(flatten(self._marks))
            self._marks_changed = False
        self._strip.draw()

    def draw(self) -> None:
        self._smoke.draw_at(flatten(p.instance() for p in self._particles if not p.glows))
        self._spark.draw_at(flatten(p.instance() for p in self._particles if p.glows))
        bolts, rings = [], []
        for flash in self._flashes:
            if flash.target:
                bolts += self._lightning(flash)
            else:
                rings += self._shock(flash)
        self._bolt.draw_at(flatten(bolts))
        self._ring.draw_at(flatten(rings))

    def _lightning(self, flash: Flash) -> list[tuple]:
        rng = Random(int(flash.age * 30))    # a new shape every few frames
        a, b = (self._relief.on(car.position, 8) for car in (flash.source, flash.target))
        points = [a.lerp(b, i / flash.JOINTS) + (Vector3(rng.uniform(-9, 9), rng.uniform(-3, 14), rng.uniform(-9, 9))
                                                 if 0 < i < flash.JOINTS else Vector3()) for i in range(flash.JOINTS + 1)]
        result = []
        for p, q in zip(points, points[1:]):
            along = q - p
            side = along.cross(Vector3(0, 1, 0))
            if side.length_squared() > 0.01:
                side = side.normalize()
                up = side.cross(along).normalize()
                for size, color, opacity in ((1.6, flash.color, 0.7), (0.6, (255, 255, 255), 1.0)):
                    result.append(placed(p, along, up * size, side * size, color, opacity))
        return result

    def _shock(self, flash: Flash) -> list[tuple]:
        t, pieces = flash.age / flash.LIFE, 36
        radius = flash.RADIUS * (1 - (1 - t) ** 2)
        spots = [self._relief.on(flash.source.position + Vector2(radius, 0).rotate(i * 360 / pieces), 5) for i in range(pieces)]
        middle = self._relief.on(flash.source.position, 5)
        return [placed(p, spots[(i + 1) % pieces] - p, right=(p - middle).normalize() * (3 + 13 * (1 - t)), color=flash.color, opacity=0.85 * (1 - t))
                for i, p in enumerate(spots) if p != middle]

    def emit(self, particle: Particle) -> None:
        if len(self._particles) < self.LIMIT:
            self._particles.append(particle)

    def _scatter(self, amount: float, upwards: float = 0.0) -> Vector3:
        return Vector3(self._rng.uniform(-amount, amount), self._rng.uniform(upwards * 0.4, upwards), self._rng.uniform(-amount, amount))

    @staticmethod
    def _drift(car: Car, share: float) -> Vector3:
        return Vector3(car.velocity.x, 0, car.velocity.y) * share

    def _mark(self, car: Car) -> None:
        wheels, previous = car.rear_wheels(), self._last_wheels.get(car)
        if previous is None or previous[0].distance_squared_to(wheels[0]) > 80 ** 2:   # new mark or put elsewhere
            self._last_wheels[car] = wheels
        elif previous[0].distance_squared_to(wheels[0]) > 9 ** 2:
            for start, end in zip(previous, wheels):
                a, b = self._relief.on(start, 2.4), self._relief.on(end, 2.4)
                side = (b - a).cross(Vector3(0, 1, 0)).normalize() * 2.0
                self._marks.append(placed(a, b - a, right=side, color=(16, 16, 18), opacity=0.34))
            del self._marks[:-self.MARKS]
            self._marks_changed = True
            self._last_wheels[car] = wheels

    def _puff(self, car: Car, dusty: bool) -> None:
        color = car.track.theme.dust if dusty else (232, 232, 236)
        self.emit(Particle(self._relief.on(self._rng.choice(car.rear_wheels()), 4), self._drift(car, 0.25) + self._scatter(16, 26),
                            color, self._rng.uniform(0.5, 0.9), 3, 13, 0.50 if dusty else 0.36))

    def _show_damage(self, car: Car) -> None:
        """Smoke from a broken engine, a lighter steam from an overheating one."""
        if not car.condition or car.is_frozen:
            return
        engine = car.condition.engine
        broken = engine.state is PartState.DAMAGED
        if (broken or engine.is_overheating) and self._rng.random() < 0.3:
            nose = self._relief.on(car.position + car.forward * car.spec.length * 0.3, 8)
            self.emit(Particle(nose, self._drift(car, 0.45) + self._scatter(12, 40), (58, 58, 64) if broken else (232, 236, 240),
                                self._rng.uniform(0.5, 0.9), 3, 11, 0.5))

    def _exhaust(self, car: Car) -> None:
        axle = car.position - car.forward * car.spec.length * 0.52
        for side in (-5, 5):
            self.emit(Particle(self._relief.on(axle + car.right * side, 4), self._drift(car, 0.72) + self._scatter(16, 12),
                                self._rng.choice(self.FIRE), self._rng.uniform(0.10, 0.22), 2.8, 0.6, 0.9, True))

    def _on_power_up(self, event: PowerUpUsedEvent) -> None:
        struck = event.hit + event.blocked
        if isinstance(event.power_up, Zap):
            self._flashes += [Flash(event.user, car, event.power_up.color) for car in struck]
        elif struck:
            self._flashes.append(Flash(event.user, None, event.power_up.color))
        for _ in range(12):
            self.emit(Particle(self._relief.on(event.user.position, 9), self._drift(event.user, 0.8) + self._scatter(90, 90),
                                event.power_up.color, self._rng.uniform(0.3, 0.6), 2.2, 0.4, 0.95, True))

    def _on_collision(self, event: CollisionEvent) -> None:
        for _ in range(min(16, int(event.impact / 22))):
            self.emit(Particle(self._relief.on(event.position, 6), self._scatter(event.impact * 0.6, 120), (255, 214, 110),
                                self._rng.uniform(0.15, 0.4), 1.3, 0.4, 1, True))
