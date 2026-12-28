"""Tracers, smoke, fire, explosions, splashes and parachutes."""
from __future__ import annotations

import math
from random import Random

from pygame import Vector3

from ..flight import Aircraft, Battle, BombEvent, CrashEvent, DustEvent, FlakEvent, HitEvent, KillEvent, ShotEvent, Site, SiteEvent
from ..history import Side
from .landmarks import Landmarks
from .mesh import MeshBuilder
from .stage import Mesh, Stage, flatten, placed


class Particle:
    __slots__ = ("place", "velocity", "color", "life", "start", "end", "opacity", "glows", "age", "weight", "drag")

    def __init__(self, place, velocity, color, life, start, end, opacity=1.0, glows=False, weight=0.0, drag=1.2) -> None:
        self.place, self.velocity, self.color, self.life = Vector3(place), Vector3(velocity), color, life
        self.start, self.end, self.opacity, self.glows, self.age, self.weight, self.drag = start, end, opacity, glows, 0.0, weight, drag

    def instance(self, eye: Vector3) -> tuple:
        t = self.age / self.life
        r = self.start + (self.end - self.start) * t
        near = max(0.0, min(1.0, (self.place.distance_to(eye) - 5 - r) / 22))    # does not block the view
        return placed(self.place, (r, 0, 0), (0, r, 0), (0, 0, r), self.color, self.opacity * (1 - t) * near)


FIRE = ((255, 236, 150), (255, 190, 70), (250, 130, 40))


class Effects:
    LIMIT = 900
    TRAIL = 0.05        # seconds between two puffs
    SIGHT = 9000.0      # smaller things are left out beyond this

    def __init__(self, battle: Battle, stage: Stage, landmarks: Landmarks) -> None:
        self._battle, self._rng, self._landmarks = battle, Random(), landmarks
        self._particles: list[Particle] = []
        self._fires: list[list] = []        # place, seconds left, size
        self._jumpers: list[list] = []      # aircraft, seconds until the jump
        self._chutes: list[list] = []       # place, drift
        self._until_puff = 0.0
        smoke, spark, tracer, chute = (MeshBuilder() for _ in range(4))
        smoke.blob((0, 0, 0), 1, (255, 255, 255), 1, 0.45)
        spark.blob((0, 0, 0), 1, (255, 255, 255), 1, 1, detail=0)
        tracer.prism([(0, -1, -1), (0, 1, -1), (0, 1, 1), (0, -1, 1)], [(1, -0.2, -0.2), (1, 0.2, -0.2), (1, 0.2, 0.2), (1, -0.2, 0.2)], (255, 255, 255), 1, 1)
        ring = [(math.cos(i * math.tau / 10), math.sin(i * math.tau / 10)) for i in range(10)]
        for (y0, r0), (y1, r1) in (((5.0, 3.4), (6.4, 2.6)), ((6.4, 2.6), (7.1, 1.0)), ((7.1, 1.0), (7.2, 0.05))):
            for (ax, az), (bx, bz) in zip(ring, ring[1:] + ring[:1]):
                chute.face([(ax * r0, y0, az * r0), (bx * r0, y0, bz * r0), (bx * r1, y1, bz * r1), (ax * r1, y1, az * r1)], (244, 242, 232), inside=(0, 4, 0))
        for x, z in ring[::2]:
            chute.box((x * 1.7 - 0.03, 1.4, z * 1.7 - 0.03), (x * 1.7 + 0.03, 5.0, z * 1.7 + 0.03), (190, 190, 186))
        chute.box((-0.25, -0.4, -0.3), (0.25, 1.5, 0.3), (98, 84, 60))
        self._smoke, self._spark, self._tracer, self._chute = (Mesh(stage, b) for b in (smoke, spark, tracer, chute))
        for kind, listener in ((HitEvent, self._on_hit), (KillEvent, self._on_kill), (CrashEvent, self._on_crash), (BombEvent, self._on_bomb), (ShotEvent, self._on_shot),
                               (DustEvent, self._on_dust), (FlakEvent, self._on_flak), (SiteEvent, self._on_site)):
            battle.events.subscribe(kind, listener)

    # --- what happens ---

    def _add(self, *args, **named) -> None:
        if len(self._particles) < self.LIMIT:
            self._particles.append(Particle(*args, **named))

    def _any_way(self) -> Vector3:
        rng = self._rng
        return Vector3(rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)).normalize()

    def _on_shot(self, event: ShotEvent) -> None:
        craft = event.shooter
        if isinstance(craft, Site):
            return
        if craft.is_player or self._rng.random() < 0.3:
            offset = craft.plane.guns[-1 if event.is_cannon else 0].offset
            for side in (-1, 1):
                self._add(craft.place + craft.right * side * offset + craft.forward * 2.2 - craft.up * 0.3, craft.velocity, (255, 226, 130), 0.05, 0.5, 0.15, 0.9, True, drag=0.0)

    def _on_hit(self, event: HitEvent) -> None:
        for _ in range(5 if event.is_cannon else 2):
            self._add(event.place, event.target.velocity * 0.8 + self._any_way() * 18, self._rng.choice(FIRE), self._rng.uniform(0.15, 0.35), 0.35, 0.1, 1, True)
        if event.is_cannon:
            self._add(event.place, event.target.velocity * 0.6, (255, 220, 130), 0.18, 1.0, 2.6, 0.9, True)
        elif self._rng.random() < 0.4:
            self._add(event.place, event.target.velocity * 0.4 + self._any_way() * 6, (200, 200, 196), 0.6, 0.5, 2.2, 0.5)

    def _on_kill(self, event: KillEvent) -> None:
        craft, big = event.target, event.target.plane.span / 11
        self.burst(craft.place, craft.velocity * 0.75, 6.0 if craft.plane.key == "v1" else big * (1.5 if event.loses_wing else 1.0))
        for _ in range(12):
            self._add(craft.place, craft.velocity * 0.7 + self._any_way() * 28, (60, 62, 58), 3.0, self._rng.uniform(0.25, 0.7), 0.3, 1.0, weight=1.0, drag=0.5)
        for i in range(craft.plane.crew):
            if self._rng.random() < 0.7:
                self._jumpers.append([craft, self._rng.uniform(1.0, 2.6) + i * 0.5])

    def burst(self, place: Vector3, velocity: Vector3, size: float) -> None:
        for _ in range(int(9 + 5 * size)):
            self._add(place, velocity + self._any_way() * self._rng.uniform(6, 20) * size, self._rng.choice(FIRE), self._rng.uniform(0.35, 0.8), 1.4 * size, 3.6 * size, 0.95, True)
        for _ in range(7):
            self._add(place, velocity * 0.6 + self._any_way() * 9 * size, (58, 56, 56), self._rng.uniform(1.4, 2.6), 2.0 * size, 8.0 * size, 0.75)

    def _on_crash(self, event: CrashEvent) -> None:
        if event.is_land:
            self.burst(event.place, Vector3(0, 14, 0), 3.0 * event.size)
            self._fires.append([event.place, 60.0, 1.3])
        else:
            self._splash(event.place, 2.4 * event.size)

    def _on_dust(self, event: DustEvent) -> None:
        if self._rng.random() < 0.6:
            color = (150, 132, 100) if event.is_land else (236, 244, 246)
            self._add(event.place, Vector3(self._rng.uniform(-2, 2), self._rng.uniform(7, 13), self._rng.uniform(-2, 2)), color, 0.7, 0.4, 2.0, 0.8, weight=1.0)

    def _on_flak(self, event: FlakEvent) -> None:
        self._add(event.place, Vector3(), (255, 210, 120), 0.12, 2.0, 4.0, 0.9, True)
        for _ in range(4):
            self._add(event.place, self._any_way() * 6, (40, 40, 42), self._rng.uniform(2.5, 4.5), 2.5, 7.5, 0.75)

    def _on_site(self, event: SiteEvent) -> None:
        site = event.site
        self.burst(site.middle, Vector3(0, 16, 0), 5.0 if site.kind.radius > 10 else 3.2)
        self._fires.append([Vector3(site.place), 26.0 if site.kind.is_ship else 200.0, 2.6 if site.kind.radius > 10 else 1.5])

    def _on_bomb(self, event: BombEvent) -> None:
        ship = self._landmarks.nearest_ship(event.place)
        if event.is_land or ship:
            self.burst(event.place, Vector3(0, 22, 0), 5.0 if not self._battle.sites else 3.4)
            if ship or not self._battle.sites and self._rng.random() < 0.5:
                self._fires.append([Vector3(event.place), 200.0, 3.0])
        else:
            self._splash(event.place, 4.0)

    def _splash(self, place: Vector3, size: float) -> None:
        for _ in range(16):
            way = self._any_way()
            self._add(place, Vector3(way.x * 6, 14 + abs(way.y) * 24, way.z * 6) * size ** 0.5, (236, 244, 246), self._rng.uniform(1.4, 2.4), 1.6 * size, 3.4 * size, 0.85, weight=1.0, drag=0.3)

    # --- time ---

    def update(self, dt: float, eye: Vector3) -> None:
        self._until_puff -= dt
        if self._until_puff <= 0:
            self._until_puff = self.TRAIL
            for craft in self._battle.aircraft:
                self._trail(craft)
            for fire in self._fires:
                self._burn(fire, eye)
            for bomb in self._battle.bombs:
                if bomb.kind == "rocket" and bomb.age < 1.6:
                    self._add(bomb.place, bomb.velocity * 0.1 + self._any_way() * 2, (232, 232, 228), 1.3, 0.5, 2.6, 0.7)
                    self._add(bomb.place, bomb.velocity * 0.9, FIRE[1], 0.12, 0.6, 0.2, 1, True)
        for fire in self._fires:
            fire[1] -= dt
        self._fires = [f for f in self._fires if f[1] > 0][-40:]
        for p in self._particles:
            p.age += dt
            p.place += p.velocity * dt
            if p.drag:
                p.velocity *= max(0.0, 1 - p.drag * dt)
            if p.weight:
                p.velocity.y -= 9.8 * p.weight * dt
        self._particles = [p for p in self._particles if p.age < p.life]
        for jumper in self._jumpers:
            jumper[1] -= dt
            if jumper[1] <= 0 and jumper[0].place.y > 160:
                self._chutes.append([jumper[0].place - jumper[0].forward * 8, Vector3(self._rng.uniform(-2, 2), -6.0, self._rng.uniform(-2, 2))])
        self._jumpers = [j for j in self._jumpers if j[1] > 0]
        for chute in self._chutes:
            chute[0] = chute[0] + chute[1] * dt
        self._chutes = [c for c in self._chutes if c[0].y > 0]

    def _trail(self, craft: Aircraft) -> None:
        if craft.is_gone or craft.is_away:
            return
        rng, back = self._rng, craft.place - craft.forward * craft.plane.length * 0.2
        if craft.plane.key == "v1" and craft.is_flying and not craft.has_left:    # the flame of its pulse jet
            self._add(craft.place - craft.forward * 5 + craft.up * 1.1, craft.velocity * 0.93, rng.choice(FIRE), 0.16, 0.42, 0.12, 0.95, True)
        if craft.is_down:
            self._add(back, craft.velocity * 0.25 + self._any_way() * 3, (44, 42, 42), rng.uniform(2.6, 3.8), 1.3, 6.5, 0.8)
            self._add(craft.place, craft.velocity * 0.75 + self._any_way() * 4, rng.choice(FIRE), 0.35, 1.5, 0.6, 0.95, True)
        elif craft.condition < craft.BURNS:
            self._add(back, craft.velocity * 0.2 + self._any_way() * 2, (66, 64, 64), rng.uniform(1.6, 2.4), 0.8, 3.8, 0.65)
        elif craft.condition < craft.SMOKES:
            self._add(back, craft.velocity * 0.2 + self._any_way(), (226, 228, 228), rng.uniform(0.9, 1.5), 0.45, 2.4, 0.45)
        if craft.starved and craft.is_player:
            self._add(craft.place + craft.forward * 2, craft.velocity * 0.8, (70, 70, 70), 0.6, 0.4, 1.8, 0.6)
        if craft.is_flying and craft.load > 4.6:    # vapour from the wing tips
            for side in (-1, 1):
                self._add(craft.place + craft.right * side * craft.plane.span * 0.48, craft.velocity * 0.05, (250, 252, 255), 0.7, 0.22, 0.5, 0.4)

    def _burn(self, fire: list, eye: Vector3) -> None:
        if self._rng.random() < 0.32 and fire[0].distance_squared_to(eye) < self.SIGHT ** 2:
            size = fire[2]
            self._add(fire[0], Vector3(self._rng.uniform(1, 5), self._rng.uniform(12, 18), self._rng.uniform(-2, 2)), (50, 48, 48), self._rng.uniform(6, 9), 3 * size, 14 * size, 0.7, drag=0.05)
            self._add(fire[0], Vector3(0, 9, 0), self._rng.choice(FIRE), 0.8, 3 * size, 1 * size, 0.9, True)

    # --- pictures ---

    def _tracers(self, eye: Vector3) -> list[tuple]:
        instances = []
        for bullet in self._battle.bullets:
            distance = bullet.place.distance_to(eye)
            if distance > 2600:
                continue
            way = bullet.velocity.normalize()
            wide = (0.05 + distance * 0.0009) * (1.8 if bullet.is_cannon else 1.0)
            side = way.cross(Vector3(0, 1, 0)).normalize()
            color = (255, 170, 90) if bullet.is_cannon else (255, 236, 170) if bullet.shooter.side is Side.RAF else (196, 255, 170)
            instances.append(placed(bullet.place, way * (13 if bullet.is_cannon else 10), way.cross(side) * wide, side * wide, color))
        return instances

    def draw_solid(self, eye: Vector3) -> None:
        self._tracer.draw_at(flatten(self._tracers(eye)))
        self._chute.draw_at(flatten(placed(place) for place, _ in self._chutes))

    def draw(self, eye: Vector3) -> None:
        """Translucent things, the farthest first."""
        order = sorted(self._particles, key=lambda p: -p.place.distance_squared_to(eye))
        self._smoke.draw_at(flatten(p.instance(eye) for p in order if not p.glows))
        self._spark.draw_at(flatten(p.instance(eye) for p in order if p.glows))
