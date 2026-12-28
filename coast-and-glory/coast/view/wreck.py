"""Cars that fall apart into the pieces they are made of."""
from __future__ import annotations

import math
from array import array
from dataclasses import dataclass
from collections.abc import Callable
from functools import lru_cache
from random import Random

from pygame import Vector3

from ..drive.car import Car
from ..drive.vehicles import Vehicle
from ..events import CrashEvent, EventBus, WreckageEvent
from ..road import Road, Spot
from ..road.terrain import Terrain
from .cars import AXLES, BODIES, GLASS, Axles, CarBuilder, vehicle_shape, wheel_shape
from .effects import Effects, Particle
from .mesh import MeshBuilder
from .rigid import Contact, RigidBody
from .stage import Mesh, Stage, flatten, placed

BODY, WINDOWS, WING = "Body", "Windows", "Rear wing"
PANELS = {"Hood": (15, 6, 0), "Front bumper": (22, 3, 0), "Rear bumper": (-22, 3, 0), WING: (-21, 10, 0),
          "Left door": (0, 4.5, -11), "Right door": (0, 4.5, 11)}
WHEELS = {f"{side} {end} wheel": (x, CarBuilder.WHEEL_RADIUS, z * sign)
          for (x, z), end in zip(CarBuilder.WHEELS, ("rear", "front")) for side, sign in (("Left", -1), ("Right", 1))}
PLACES = {name: Vector3(place) for name, place in (PANELS | WHEELS).items()}
CENTRE = Vector3(0, 4.5, 0)    # of gravity


class CarKit:
    """The finished model, taken apart. Every triangle belongs to one piece, so this works for each car."""

    TRIANGLE = 3 * MeshBuilder.FLOATS

    @classmethod
    @lru_cache(maxsize=None)
    def of(cls, vehicle: Vehicle) -> dict[str, array]:
        whole, tall = vehicle_shape(vehicle).data, BODIES[vehicle].height
        pieces = {name: array("f") for name in (*PANELS, BODY, WINDOWS)}
        for i in range(0, len(whole), cls.TRIANGLE):
            triangle = whole[i:i + cls.TRIANGLE]
            pieces[cls._piece_of(triangle, tall)].extend(triangle)
        pieces[BODY].extend(cls._insides().data)
        return pieces

    @staticmethod
    def _piece_of(triangle: array, tall: float) -> str:
        x, y, z = (sum(triangle[corner + k] for corner in (0, 11, 22)) / 3 for k in range(3))
        upwards, sideways = triangle[4], triangle[5]
        if all(abs(triangle[6 + k] - GLASS[k] / 255) < 0.02 for k in range(3)):
            return WINDOWS
        if x < -17 and y > 7.5 * tall:
            return WING
        if 8 < x < 21 and upwards > 0.7 and y > 3.5:
            return "Hood"
        if x > 20:
            return "Front bumper"
        if x < -20.5 and y < 6.4 * tall:
            return "Rear bumper"
        if abs(x) < 7 and y < 7.2 * tall and abs(sideways) > 0.6:
            return "Left door" if sideways < 0 else "Right door"
        return BODY

    @staticmethod
    def _insides() -> MeshBuilder:
        """What shows once panels are missing: floor, engine, seats and roll cage."""
        mesh, dark, steel, seat = MeshBuilder(), (38, 40, 46), (112, 118, 130), (72, 34, 38)
        mesh.box((-20, 1.6, -9), (19, 2.6, 9), dark)
        mesh.box((9, 2.6, -5), (18.5, 3.6, 5), steel)
        mesh.box((10.5, 3.4, -3.6), (17, 4.3, 3.6), (196, 70, 50))
        for z in (-2.6, 0, 2.6):
            mesh.box((11, 4.2, z - 0.6), (16.5, 4.8, z + 0.6), (210, 214, 220))
        for z in (-5, 5):
            mesh.box((-6, 2.6, z - 2.6), (0, 4.0, z + 2.6), seat)
            mesh.box((-8, 2.6, z - 2.6), (-6, 7.4, z + 2.6), seat)
        for (x0, y0), (x1, y1) in (((-8, 2.6), (-5.5, 8.6)), ((-5.5, 8.6), (2, 8.6)), ((2, 8.6), (7, 4.5))):
            for z in (-6.2, 6.2):
                mesh.cone((x0, y0, z), (x1, y1, z), 0.5, 0.5, steel, sides=5)
        return mesh


def dent(data: array, at: Vector3, way: Vector3, depth: float, reach: float = 15.0) -> None:
    """Push everything near a blow inwards. Corners in the same place always move together, so nothing tears."""
    floats, triangle = MeshBuilder.FLOATS, CarKit.TRIANGLE
    for i in range(0, len(data), triangle):
        corners, moved = [], False
        for k in range(i, i + triangle, floats):
            corner = Vector3(data[k], data[k + 1], data[k + 2])
            share = 1 - corner.distance_to(at) / reach
            if share > 0:
                moved = True
                noise = Vector3(*(math.sin(corner.x * a + corner.y * b + corner.z * c)
                                  for a, b, c in ((3.1, 5.3, 2.3), (4.7, 2.9, 3.7), (2.1, 4.3, 5.9))))
                corner += way * (depth * share * (0.9 + 0.3 * noise.x)) + noise * (depth * 0.2 * share)
                data[k], data[k + 1], data[k + 2] = corner
            corners.append(corner)
        if moved:
            normal = (corners[1] - corners[0]).cross(corners[2] - corners[0])
            if normal.length() > 1e-4:
                normal.normalize_ip()
                if normal.dot(Vector3(*data[i + 3:i + 6])) < 0:
                    normal = -normal
                for k in range(i, i + triangle, floats):
                    data[k + 3], data[k + 4], data[k + 5] = normal


@dataclass
class Debris:
    """A piece on its own way."""
    name: str
    body: RigidBody
    mesh: Mesh


@dataclass
class Spark:
    place: Vector3
    velocity: Vector3
    life: float


@dataclass
class Shard:
    """A splinter of glass."""
    place: Vector3
    velocity: Vector3
    axis: Vector3
    angle: float
    size: float


class RoadGround:
    """The surface around a spot on the road. Remembers where it looked last, so that asking often is cheap."""

    CELL = 50.0

    def __init__(self, spot: Spot, terrain: Terrain) -> None:
        self._spot, self._terrain = Spot(spot.road, spot.distance), terrain
        self._known: dict[tuple[int, int], float] = {}

    def _land(self, x: float, z: float) -> float:
        """Beside the road, between corners that are measured only once."""
        i, j = math.floor(x / self.CELL), math.floor(z / self.CELL)
        a, b = x / self.CELL - i, z / self.CELL - j
        h00, h10, h01, h11 = (self._corner(i + di, j + dj) for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)))
        return (h00 * (1 - a) + h10 * a) * (1 - b) + (h01 * (1 - a) + h11 * a) * b

    def _corner(self, i: int, j: int) -> float:
        if (i, j) not in self._known:
            probe = self._terrain.probe(i * self.CELL, j * self.CELL)
            self._known[i, j] = probe.height if probe else 0.0
        return self._known[i, j]

    def height(self, x: float, z: float) -> float:
        road, distance = self._spot.road, self._spot.distance
        for _ in range(3):
            place, heading = road.place(distance), road.heading_at(distance)
            along = (x - place.x) * math.cos(heading) + (z - place.z) * math.sin(heading)
            distance += along
            if abs(along) < 6:
                break
        self._spot = self._spot.moved(distance - self._spot.distance)
        middle, heading = road.place(distance), road.heading_at(distance)
        lateral = (z - middle.z) * math.cos(heading) - (x - middle.x) * math.sin(heading)
        return self._land(x, z) if abs(lateral) > road.half_width(distance) + 60 else middle.y

    def spot_of(self, place: Vector3) -> Spot:
        self.height(place.x, place.z)
        road, distance = self._spot.road, self._spot.distance
        middle, heading = road.place(distance), road.heading_at(distance)
        return Spot(road, distance, (place.z - middle.z) * math.cos(heading) - (place.x - middle.x) * math.sin(heading))


class Wreck:
    """The car from the moment it takes off until its remains are cleared away."""

    HALF = (22, 5, 10.5)
    LIFT, LIFT_PER_IMPACT, MOST_LIFT = 20.0, 0.08, 46.0
    THROW = 0.38             # share of the blow that moves the car along
    ROLL = 8.0               # extra spin, for the show
    FIRST_CONTACTS = 0.18    # seconds in which the ground does no harm, while the car takes off
    PANEL_STRENGTH, WHEEL_STRENGTH = 24.0, 20.0
    WINDOW_STRENGTH = 30.0
    DENTS_ABOVE = 9.0
    FIRST_BLOW = 40.0

    def __init__(self, event: CrashEvent, car: Car, color, terrain: Terrain, stage: Stage, rng: Random) -> None:
        self.color = color
        self._size = AXLES.get(car.vehicle, Axles()).size    # of the wheels
        self._stage, self._rng = stage, rng
        self._pieces = {name: array("f", data) for name, data in CarKit.of(car.vehicle).items()}
        self._health = {name: self.PANEL_STRENGTH for name in PANELS if len(self._pieces[name])} | {name: self.WHEEL_STRENGTH for name in WHEELS}
        self._windows = self.WINDOW_STRENGTH
        self.lost: list[tuple[str, float]] = []    # what came off, and when
        self.debris: list[Debris] = []
        self.age = 0.0
        self.has_windows = True
        self._roll = 0.0
        self._shape: Mesh | None = None
        self._wheel = Mesh(stage, self._big_wheel())
        self._last_hit = -1.0
        self.ground = RoadGround(car.spot, terrain)
        self._debris_ground = RoadGround(car.spot, terrain)
        self.body = RigidBody(car.spot.place + Vector3(0, 1.7 + CENTRE.y, 0), car.spot.road.axes(car.spot.distance, car.turned),
                              event.velocity, Vector3(), self.HALF, friction=0.30, bounce=0.34)
        self._launch(event.push)

    def _launch(self, push: Vector3) -> None:
        """The blow lands low on the body, which lifts it and turns it over."""
        strength = push.length()
        lift = min(self.MOST_LIFT, self.LIFT + strength * self.LIFT_PER_IMPACT)
        side = 1 if push.dot(self.body.right) < 0 else -1
        low = self.body.to_world((21, -3.5, 6 * side))
        self.body.push(low, push * min(self.THROW, 60 / max(1.0, strength)) + Vector3(0, lift, 0))
        self.body.velocity.y += lift * 0.5
        self.body.spin += self.body.forward * -side * self.ROLL * self._rng.uniform(0.7, 1.3)
        self.start = low
        self.damage(low, self.FIRST_BLOW)

    def step(self, dt: float) -> list[Contact]:
        self.age += dt
        self._roll += 25 * dt * math.exp(-self.age)
        contacts = self.body.step(dt, self.ground)
        contacts += self._hit_obstacles()
        if self.age > self.FIRST_CONTACTS:
            for contact in contacts:
                if contact.force > self.DENTS_ABOVE:
                    self.damage(contact.place, contact.force)
        for piece in self.debris:
            piece.body.step(dt, self._debris_ground)
        return contacts

    def _hit_obstacles(self) -> list[Contact]:
        body, contacts = self.body, []
        spot = self.ground.spot_of(body.place)
        for solid in spot.road.solids_near(spot.distance):
            gap = body.place - spot.road.place(solid.distance, solid.lateral)
            tall, gap.y = gap.y, 0
            reach = solid.radius + 13
            if 0 < gap.length() < reach and tall < solid.height:
                away = gap.normalize()
                body.place += away * (reach - gap.length())
                closing = -body.velocity.dot(away)
                if closing > 5:
                    point = body.place - away * 11
                    body.push(point, away * closing * 1.3)
                    contacts.append(Contact(point, closing * 0.35, False))
        return contacts

    def damage(self, point: Vector3, force: float) -> None:
        at = self.body.to_local(point) + CENTRE
        if self.age - self._last_hit > 0.05:    # corners often land together; one dent will do
            self._last_hit = self.age
            for data in self._pieces.values():
                dent(data, at, (Vector3(0, 4, 0) - at).normalize(), min(3.0, force * 0.045))
            self._shape = None
        for name, place in PLACES.items():
            if self._health.get(name, 0) > 0:
                self._health[name] -= max(0.0, 1 - place.distance_to(at) / 19) * force
                if self._health[name] <= 0:
                    self._tear_off(name)
        self._windows -= force * (1.0 if at.y > 5 else 0.35)
        if self.has_windows and self._windows <= 0:
            self.has_windows = False
            self.lost.append((WINDOWS, self.age))
            self._shape = None

    def _tear_off(self, name: str) -> None:
        self.lost.append((name, self.age))
        rng, body = self._rng, self.body
        place = body.to_world(PLACES[name] - CENTRE)
        outwards = (place - body.place).normalize()
        velocity = body.velocity_at(place) * 1.04 + outwards * rng.uniform(22, 48) + Vector3(0, rng.uniform(22, 55), 0)
        spin = body.spin * 0.6 + Vector3(*(rng.uniform(-6, 6) for _ in range(3)))
        if name in WHEELS:
            shape, half, friction, bounce = self._big_wheel(), (3.4 * self._size, 3.4 * self._size, 2), 0.35, 0.62
        else:
            shape, half, friction, bounce = self._loose(name), self._half_of(name), 0.55, 0.35
            self._shape = None
        self.debris.append(Debris(name, RigidBody(place, body.axes, velocity, spin, half, 0.05, friction, bounce),
                                  Mesh(self._stage, shape)))

    def _big_wheel(self) -> MeshBuilder:
        shape = wheel_shape()
        for i in range(0, len(shape.data), MeshBuilder.FLOATS):
            for k in range(3):
                shape.data[i + k] *= self._size
        return shape

    @staticmethod
    def _half_of(name: str) -> tuple[float, float, float]:
        return {"Hood": (6, 0.7, 8), WING: (3, 1, 11)}.get(name, (6, 2, 0.8) if "door" in name else (1.5, 1.6, 9))

    def _loose(self, name: str) -> MeshBuilder:
        """The piece with its own middle as the origin."""
        shape, middle = MeshBuilder(), PLACES[name]
        shape.data.extend(self._pieces.pop(name))
        for i in range(0, len(shape.data), MeshBuilder.FLOATS):
            for k in range(3):
                shape.data[i + k] -= middle[k]
        return shape

    def draw(self) -> None:
        if self._shape is None:
            shape = MeshBuilder()
            for name, data in self._pieces.items():
                if name != WINDOWS or self.has_windows:
                    shape.data.extend(data)
            self._shape = Mesh(self._stage, shape)
        forward, up, right = self.body.axes
        self._shape.draw_at(flatten([placed(self.body.to_world(-CENTRE), forward, up, right, self.color)]))
        c, s = math.cos(self._roll), math.sin(self._roll)
        self._wheel.draw_at(flatten(placed(self.body.to_world(PLACES[name] - CENTRE), forward * c - up * s, forward * s + up * c, right)
                                    for name in WHEELS if self._health[name] > 0))
        for piece in self.debris:
            piece.mesh.draw_at(flatten([placed(piece.body.place, *piece.body.axes, self.color)]))


class CrashSite:
    """The wreck of the player's car with its sparks, splinters and smoke."""

    STEP = 1 / 200
    CLEARED_AFTER = 9.0
    MOST_SPARKS, MOST_SHARDS = 420, 120
    GLASS_TINT = (176, 218, 236)

    def __init__(self, events: EventBus, effects: Effects, terrain: Callable[[Road], Terrain], stage: Stage) -> None:
        self._terrain = terrain
        self._events, self._effects, self._stage = events, effects, stage
        self._rng = Random()
        self.wreck: Wreck | None = None
        self._sparks: list[Spark] = []
        self._shards: list[Shard] = []
        streak, chip, shadow = MeshBuilder(), MeshBuilder(), MeshBuilder()
        streak.box((0, -0.5, -0.5), (1, 0.5, 0.5), (255, 255, 255), 1, 1)
        chip.face([(-1, 0, -0.8), (1.1, 0, -0.3), (-0.2, 0, 1)], (255, 255, 255), 1, 0.25)
        shadow.disc((0, 0, 0), glow=1)
        self._streak, self._chip, self._shadow = (Mesh(stage, shape) for shape in (streak, chip, shadow))

    def begin(self, event: CrashEvent, car: Car, color) -> None:
        self.wreck = Wreck(event, car, color, self._terrain(car.spot.road), self._stage, self._rng)
        self._shards.clear()
        self._spray(self.wreck.start, self.wreck.body.velocity, 34)

    def update(self, dt: float) -> None:
        if self.wreck:
            steps = max(1, math.ceil(dt / self.STEP))
            for _ in range(steps):
                self._advance(self.wreck, dt / steps)
            self._smoke(self.wreck, dt)
            if self.wreck.age > self.CLEARED_AFTER:
                self.wreck = None
                self._shards.clear()
        self._move_sparks(dt)
        self._move_shards(dt)

    def _floor(self, place: Vector3) -> float:
        return self.wreck.ground.height(place.x, place.z) if self.wreck else -1e9

    def _advance(self, wreck: Wreck, dt: float) -> None:
        had_windows = wreck.has_windows
        contacts = wreck.step(dt)
        breaks = had_windows and not wreck.has_windows
        if breaks:
            self._shatter(wreck)
        strongest = max((contact.force for contact in contacts), default=0.0)
        if wreck.age > Wreck.FIRST_CONTACTS and (strongest > 12 or breaks):
            self._events.publish(WreckageEvent(min(1.0, strongest / 60), breaks))
        for contact in contacts:
            speed = wreck.body.velocity_at(contact.place)
            on_wheels = contact.is_below and wreck.body.up.y > 0.75
            if not on_wheels and (contact.force > 5 or speed.length() > 120 and self._rng.random() < 0.25):
                self._spray(contact.place, speed, min(34, 3 + contact.force * 0.9))
            if contact.force > 14:
                for _ in range(5):
                    self._puff(contact.place, wreck.body.velocity * 0.25 + self._scatter(30, 30), self._effects.dust,
                               self._rng.uniform(0.6, 1.2), 4, 17, 0.42)

    def _scatter(self, amount: float, upwards: float) -> Vector3:
        rng = self._rng
        return Vector3(rng.uniform(-amount, amount), rng.uniform(upwards * 0.15, upwards), rng.uniform(-amount, amount))

    def _puff(self, place: Vector3, velocity: Vector3, color, life: float, start: float, end: float, opacity: float, glows: bool = False) -> None:
        self._effects.emit(Particle(Vector3(place), velocity, color, life, start, end, opacity, glows))

    def _smoke(self, wreck: Wreck, dt: float) -> None:
        if len(wreck.lost) >= 2 and self._rng.random() < dt * 13:
            self._puff(wreck.body.to_world((14, 1, 0)), wreck.body.velocity * 0.5 + self._scatter(8, 34), (120, 120, 126),
                       self._rng.uniform(0.6, 1.0), 3, 13, 0.24)

    def _spray(self, place: Vector3, velocity: Vector3, count: float) -> None:
        for _ in range(int(count)):
            self._sparks.append(Spark(Vector3(place), velocity * self._rng.uniform(0.2, 0.75) + self._scatter(90, 130), self._rng.uniform(0.3, 1.0)))
        del self._sparks[:-self.MOST_SPARKS]

    def _shatter(self, wreck: Wreck) -> None:
        rng = self._rng
        for _ in range(60):
            self._shards.append(Shard(wreck.body.to_world((rng.uniform(-8, 8), rng.uniform(1, 5), rng.uniform(-8, 8))),
                                      wreck.body.velocity * rng.uniform(0.6, 1) + self._scatter(65, 85),
                                      Vector3(rng.uniform(-1, 1), 1, rng.uniform(-1, 1)).normalize(), rng.uniform(0, 6), rng.uniform(0.7, 1.7)))
        del self._shards[:-self.MOST_SHARDS]

    def _move_sparks(self, dt: float) -> None:
        for spark in self._sparks:
            spark.life -= dt
            spark.velocity.y -= 170 * dt
            spark.place += spark.velocity * dt
            floor = self._floor(spark.place) + 1.5
            if spark.place.y < floor:
                spark.place.y, spark.velocity.y = floor, abs(spark.velocity.y) * 0.45
        self._sparks = [spark for spark in self._sparks if spark.life > 0]

    def _move_shards(self, dt: float) -> None:
        for shard in self._shards:
            if shard.velocity.length_squared() < 4:
                continue
            shard.velocity.y -= RigidBody.GRAVITY * dt
            shard.place += shard.velocity * dt
            shard.angle += 9 * dt
            floor = self._floor(shard.place) + 2
            if shard.place.y < floor:
                shard.place.y = floor
                shard.velocity = Vector3(shard.velocity.x * 0.6, abs(shard.velocity.y) * 0.3, shard.velocity.z * 0.6)

    def draw_solid(self) -> None:
        if self.wreck:
            self.wreck.draw()
        self._chip.draw_at(flatten(placed(shard.place, *(Vector3(axis).rotate_rad(shard.angle, shard.axis) * shard.size
                                                         for axis in ((1, 0, 0), (0, 1, 0), (0, 0, 1))), self.GLASS_TINT)
                                   for shard in self._shards))

    def draw_shadows(self) -> None:
        self._shadow.draw_at(flatten(self._shadow_of(body, *size) for body, size in self._bodies()))

    def _bodies(self):
        if self.wreck:
            yield self.wreck.body, (27, 15)
            for piece in self.wreck.debris:
                yield piece.body, (piece.body.half[0] * 1.3, piece.body.half[2] * 1.3 + 1)

    def _shadow_of(self, body: RigidBody, length: float, width: float) -> tuple:
        along = Vector3(body.forward.x, 0, body.forward.z)
        along = along.normalize() if along.length() > 0.1 else Vector3(1, 0, 0)
        ground = Vector3(body.place.x, self._floor(body.place) + 1.2, body.place.z)
        height = max(0.0, body.place.y - ground.y)
        return placed(ground, along * length, right=Vector3(-along.z, 0, along.x) * width, opacity=0.42 / (1 + height / 45))

    def draw_shine(self) -> None:
        streaks = []
        for spark in self._sparks:
            along = spark.velocity * 0.022
            side = along.cross(Vector3(0, 1, 0))
            if side.length() > 0.01:
                side = side.normalize()
                up = side.cross(along).normalize()
                fade = min(1.0, spark.life * 3)
                streaks += [placed(spark.place, along, up * 0.25, side * 0.25, (255, 236, 170) if spark.life > 0.4 else (255, 150, 60), fade),
                            placed(spark.place, along, up * 0.7, side * 0.7, (255, 140, 40), 0.28 * fade)]
        self._streak.draw_at(flatten(streaks))
