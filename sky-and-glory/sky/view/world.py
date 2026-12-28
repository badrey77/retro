"""Shows a battle: aircraft, clouds, ground and effects."""
from __future__ import annotations

import math
from random import Random

from pygame import Vector3

from ..flight import Aircraft, Battle
from ..history import Mission
from .air import WEATHER
from .cockpit import Cockpit
from .chart import Ground, ground_of
from .effects import Effects
from .landmarks import Landmarks
from .mesh import MeshBuilder
from .planes import PROPELLERS, plane_parts, propeller
from .stage import Eye, Mesh, Stage, flatten, placed


class World:
    CLOUDS_REACH = 15000.0

    def __init__(self, battle: Battle, stage: Stage, ground: Ground) -> None:
        self._battle, self._stage, mission = battle, stage, battle.mission
        self.air = WEATHER[mission.weather]
        self._ground = ground
        self._chart = stage.texture(ground.image)
        self.landmarks = Landmarks(battle, stage, ground)
        self.effects = Effects(battle, stage, self.landmarks)
        self._parts = {key: {part: Mesh(stage, shape) for part, shape in plane_parts(key, mission.yellow_noses).items()} for key in {wave.plane for wave in mission.waves} | {battle.player.plane.key if battle.player else mission.plane}}
        self._propeller, self._cloud, self._bomb = Mesh(stage, propeller()), Mesh(stage, self._puff()), Mesh(stage, self._bomb_shape())
        self.clouds = self._make_clouds(mission)
        self._cloud.place(flatten(placed(place, (size, 0, 0), (0, size * 0.55, 0), (0, 0, size)) for place, size in self.clouds))
        self._turn = 0.0
        self._cockpit: Cockpit | None = None

    @staticmethod
    def _puff() -> MeshBuilder:
        m = MeshBuilder()
        m.blob((0, 0, 0), 1, (250, 251, 252), glow=0.30)
        return m

    @staticmethod
    def _bomb_shape() -> MeshBuilder:
        m = MeshBuilder()
        m.cone((-0.9, 0, 0), (0.7, 0, 0), 0.30, 0.26, (70, 78, 70), sides=7)
        m.cone((0.7, 0, 0), (1.2, 0, 0), 0.26, 0.05, (70, 78, 70), sides=7)
        m.box((-1.4, -0.35, -0.03), (-0.7, 0.35, 0.03), (90, 96, 90))
        m.box((-1.4, -0.03, -0.35), (-0.7, 0.03, 0.35), (90, 96, 90))
        return m

    def _make_clouds(self, mission: Mission) -> list[tuple[Vector3, float]]:
        rng, puffs = Random(mission.key), []
        count, low, high = mission.clouds
        for _ in range(count):
            middle = Vector3(rng.uniform(-1, 1), 0, rng.uniform(-1, 1)) * self.CLOUDS_REACH
            middle.y = rng.uniform(low, high)
            size, way = rng.uniform(170, 420), rng.uniform(0, math.tau)
            for i in range(rng.randint(4, 7)):
                along = rng.uniform(-1.7, 1.7) * size
                puffs.append((middle + Vector3(math.cos(way) * along, rng.uniform(-0.1, 0.25) * size, math.sin(way) * along), size * rng.uniform(0.55, 1.0)))
        return puffs

    def cloud_at(self, place: Vector3) -> float:
        """How deep a place is inside a cloud, from 0 to 1."""
        deepest = 0.0
        for middle, size in self.clouds:
            way = place - middle
            if abs(way.y) < size * 0.6 and abs(way.x) < size and abs(way.z) < size:
                way.y /= 0.55
                deepest = max(deepest, 1 - way.length() / size)
        return min(1.0, deepest * 5)

    def update(self, dt: float, eye: Vector3) -> None:
        self._turn += dt * 23
        self.effects.update(dt, eye)

    def draw(self, eye: Eye, hidden: Aircraft | None = None) -> None:
        stage, battle = self._stage, self._battle
        stage.look(eye, self.air)
        stage.draw_surroundings(self.air, self._chart, self._ground.extent, battle.time)
        stage.translucent()
        self.landmarks.draw_wakes()
        stage.opaque()
        self.landmarks.draw()
        self._cloud.draw()
        seen = [a for a in battle.aircraft if not a.is_gone and not a.is_away and a is not hidden]
        for key, parts in self._parts.items():
            own = [a for a in seen if a.plane.key == key]
            for part, mesh in parts.items():
                lost = {"left": -1, "right": 1}.get(part, 9)
                mesh.draw_at(flatten(placed(a.place, a.forward, a.up, a.right) for a in own if a.lost_wing != lost))
        self._bomb.draw_at(flatten(self._bombs(seen, eye.place)))
        self.effects.draw_solid(eye.place)
        stage.translucent()
        self._propeller.draw_at(flatten(self._propellers(seen, eye.place)))
        self.effects.draw(eye.place)

    def draw_cockpit(self, eye: Eye) -> None:
        """The player's own aircraft, seen from the seat."""
        player = self._battle.player
        if not self._cockpit:
            self._cockpit = Cockpit(self._stage, player.plane.key, self._battle.mission.yellow_noses)
        self._cockpit.draw(eye, player, self._battle, self.air, self._turn)

    def _bombs(self, seen: list[Aircraft], eye: Vector3) -> list[tuple]:
        """Those in the air, and those that still hang under the aircraft."""
        sizes = {"bomb": (1.0, 1.0), "rocket": (0.8, 0.45), "torpedo": (2.1, 0.9)}
        instances = []
        for b in self._battle.bombs:
            way = b.velocity.normalize()
            side = way.cross(Vector3(0.01, 1, 0)).normalize()
            long, wide = sizes[b.kind]
            instances.append(placed(b.place, way * long, side.cross(way) * wide, side * wide))
        kind = self._battle.mission.load[0]
        for a in seen:
            if a.place.distance_squared_to(eye) > 900 ** 2 or a.is_down:
                continue
            hung = []
            if a.plane.key == "swordfish" and a.has_bombs:
                hung = [(0.4, -1.15, 0.0, "torpedo")]
            elif kind == "rocket":
                hung = [(0.3, -0.95, (2.9 + i // 2 * 0.45) * (1 if i % 2 else -1), kind) for i in range(min(8, a.load_left))]
            elif a.load_left:
                hung = [(0.3, -0.95, z, kind) for z in (0.0, -2.6, 2.6)[:a.load_left]]
            for x, y, z, name in hung:
                long, wide = sizes[name]
                instances.append(placed(a.place + a.forward * x + a.up * y + a.right * z, a.forward * long, a.up * wide, a.right * wide))
        return instances

    def _propellers(self, seen: list[Aircraft], eye: Vector3) -> list[tuple]:
        instances = []
        for craft in seen:
            if craft.place.distance_squared_to(eye) > 900 ** 2:
                continue
            turn = self._turn * (0.25 if craft.is_down or craft.starved else 1.0) + craft.id
            up = craft.up * math.cos(turn) + craft.right * math.sin(turn)
            right = craft.forward.cross(up)
            for x, y, z, r in PROPELLERS[craft.plane.key]:
                if craft.lost_wing and z * craft.lost_wing > 0:
                    continue
                instances.append(placed(craft.place + craft.forward * x + craft.up * y + craft.right * z, craft.forward, up * r, right * r, opacity=0.34))
        return instances


def world_of(battle: Battle, stage: Stage) -> World:
    return World(battle, stage, ground_of(*battle.mission.target))
