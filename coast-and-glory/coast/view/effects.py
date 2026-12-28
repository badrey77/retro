"""Smoke, dust, sparks, flames and tyre marks."""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

from pygame import Vector3

from ..drive import Run
from ..events import BumpEvent, LandingEvent, ShotEvent, SkillEvent, SmashEvent
from ..road import Spot
from .mesh import MeshBuilder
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


class Effects:
    LIMIT, MARKS = 420, 900
    FIRE = ((150, 236, 255), (96, 180, 255), (255, 236, 170))
    RUBBER = (238, 236, 240)

    def __init__(self, run: Run, stage: Stage) -> None:
        self._run, self._rng = run, Random()
        self._particles: list[Particle] = []
        self._marks: list[tuple] = []
        self._next_rocket = 0.0
        self._marks_changed = False
        self._last_wheels: tuple[Vector3, Vector3] | None = None
        smoke, spark, strip = (MeshBuilder() for _ in range(3))
        smoke.blob((0, 0, 0), 1, (255, 255, 255), 1, 0.55)
        spark.blob((0, 0, 0), 1, (255, 255, 255), 1, 1, detail=0)
        strip.face([(0, 0, -1), (1, 0, -1), (1, 0, 1), (0, 0, 1)], (255, 255, 255), 1, 1)
        self._smoke, self._spark, self._strip = (Mesh(stage, shape) for shape in (smoke, spark, strip))
        run.events.subscribe(BumpEvent, self._on_bump)
        run.events.subscribe(LandingEvent, self._on_landing)
        run.events.subscribe(ShotEvent, self._on_shot)
        run.events.subscribe(SkillEvent, lambda event: self._on_landing(LandingEvent(1.0)))
        run.events.subscribe(SmashEvent, self._on_smash)

    @property
    def dust(self) -> tuple[int, int, int]:
        return self._run.car.spot.road.landscape.dust

    def emit(self, particle: Particle) -> None:
        if len(self._particles) < self.LIMIT:
            self._particles.append(particle)

    def _scatter(self, amount: float, upwards: float = 0.0) -> Vector3:
        rng = self._rng
        return Vector3(rng.uniform(-amount, amount), rng.uniform(upwards * 0.4, upwards), rng.uniform(-amount, amount))

    def _wheels(self) -> tuple[Vector3, Vector3]:
        car = self._run.car
        place, (forward, up, right) = car.spot.place, car.spot.road.axes(car.spot.distance, car.turned)
        return tuple(place + up * 0.5 - forward * 14 + right * side * 9.7 for side in (-1, 1))

    def update(self, dt: float) -> None:
        run, car = self._run, self._run.car
        if not run.is_wrecked:
            forward = car.spot.road.axes(car.spot.distance)[0] * car.speed
            if run.flow.is_active or car.is_dashing:
                self._flames(forward)
            dusty = car.is_off_road and car.speed > 90
            if (car.drift or dusty) and not car.is_flying:
                self._mark(not dusty)
                if self._rng.random() < dt * 75:
                    self.emit(Particle(self._rng.choice(self._wheels()) + Vector3(0, 3, 0), forward * 0.3 + self._scatter(20, 30),
                                       self.dust if dusty else self.RUBBER, self._rng.uniform(0.5, 1.0), 3, 16, 0.5 if dusty else 0.4))
            else:
                self._last_wheels = None
        for p in self._particles:
            p.age += dt
            p.place += p.velocity * dt
            p.velocity *= max(0.0, 1 - 2.5 * dt)
        self._particles = [p for p in self._particles if p.age < p.life]

    def celebrate(self, spot: Spot, colors: tuple, dt: float) -> None:
        """Fireworks above the road ahead."""
        self._next_rocket -= dt
        if self._next_rocket > 0:
            return
        rng = self._rng
        self._next_rocket = rng.uniform(0.16, 0.42)
        ahead = spot.moved(rng.uniform(650, 1300))
        middle, color, force = ahead.road.place(ahead.distance, rng.uniform(-420, 420), rng.uniform(190, 400)), rng.choice(colors), rng.uniform(300, 480)
        for _ in range(34):
            way = Vector3(rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)).normalize()
            self.emit(Particle(Vector3(middle), way * force * rng.uniform(0.85, 1.0), color, rng.uniform(0.9, 1.5), 6.5, 1.5, 1, True))

    def _flames(self, velocity: Vector3) -> None:
        for spot in self._wheels():
            for _ in range(2):
                self.emit(Particle(spot + Vector3(0, 2.5, 0) - velocity * 0.014, velocity * 0.86 + self._scatter(14, 10),
                                   self._rng.choice(self.FIRE), self._rng.uniform(0.10, 0.22), 2.6, 0.5, 0.9, True))

    def _mark(self, is_visible: bool) -> None:
        wheels, before = self._wheels(), self._last_wheels
        if before is None or before[0].distance_to(wheels[0]) > 120:
            self._last_wheels = wheels
        elif before[0].distance_to(wheels[0]) > 9:
            if is_visible:
                for a, b in zip(before, wheels):
                    side = (b - a).cross(Vector3(0, 1, 0)).normalize() * 2.0
                    self._marks.append(placed(a, b - a, right=side, color=(16, 16, 18), opacity=0.34))
                del self._marks[:-self.MARKS]
                self._marks_changed = True
            self._last_wheels = wheels

    def _on_bump(self, event: BumpEvent) -> None:
        for _ in range(int(6 + 14 * event.force)):
            self.emit(Particle(Vector3(event.place), self._run.car.spot.road.axes(self._run.car.spot.distance)[0] * self._run.car.speed * 0.7
                               + self._scatter(130, 120), (255, 214, 110), self._rng.uniform(0.15, 0.4), 1.4, 0.4, 1, True))

    SMASHED = {"slime": ((130, 240, 60), (80, 190, 40)), "chicken": ((255, 255, 250), (246, 240, 224)), "barrel": ((130, 240, 60), (255, 206, 50)), "cone": ((250, 110, 40), (246, 246, 242))}

    def _on_shot(self, event: ShotEvent) -> None:
        """A flash, and a bullet that can be seen."""
        way = event.end - event.start
        moves = self._run.car.spot.road.axes(self._run.car.spot.distance)[0] * 440
        self.emit(Particle(Vector3(event.start), Vector3(moves), (255, 226, 130), 0.09, 8, 3, 1, True))
        for i in range(5):
            self.emit(Particle(event.start + way * i * 0.035, way / 0.16 + moves, (255, 240, 170), 0.16, 1.7, 1.2, 1.6, True))

    def _on_smash(self, event: SmashEvent) -> None:
        colors = self.SMASHED.get(event.kind)
        ahead = self._run.car.spot.road.axes(self._run.car.spot.distance)[0] * self._run.car.speed
        for _ in range(46 if event.kind == "chicken" else 26 if colors else 0):
            self.emit(Particle(event.place + self._scatter(9, 9), ahead * self._rng.uniform(0.5, 1.1) + self._scatter(120, 150), self._rng.choice(colors),
                               self._rng.uniform(0.5, 1.5 if event.kind == "chicken" else 0.8), 3.4, 1.6, 1, event.kind == "slime"))

    def _on_landing(self, event: LandingEvent) -> None:
        for spot in self._wheels():
            for _ in range(5):
                self.emit(Particle(spot + Vector3(0, 2, 0), self._scatter(50, 30), self.dust, self._rng.uniform(0.4, 0.8), 3, 14, 0.45))

    def draw_marks(self) -> None:
        if self._marks_changed:
            self._strip.place(flatten(self._marks))
            self._marks_changed = False
        self._strip.draw()

    def draw(self) -> None:
        self._smoke.draw_at(flatten(p.instance() for p in self._particles if not p.glows))
        self._spark.draw_at(flatten(p.instance() for p in self._particles if p.glows))
