from __future__ import annotations

import math
from random import Random

import pygame
from pygame import Rect, Surface, Vector2, Vector3

from ..entities import Car
from ..entities.status import Dashing, Drafting, Nitro
from ..events import CollisionEvent
from ..race import RacePhase, RaceSession
from ..race.pickups import Pickup
from ..render.icons import draw_icon
from ..render.ui import INK, font
from .action import ActionCamera
from .camera import ChaseCamera
from .cars import CarFleet
from .effects import EffectsDirector
from .landscape import Landscape
from .mesh import MeshBuilder
from .panorama import REACH, PanoramaPainter
from .stage import Eye, Mesh, Stage, flatten, placed
from .wreck import WreckYard


class RoadItems:
    """Coins, power-ups, oil and the gate of the next checkpoint."""

    WARNING = 2.0
    GATE = (255, 214, 72)

    def __init__(self, session: RaceSession, landscape: Landscape, stage: Stage) -> None:
        self._session, self._relief, self._stage = session, landscape.relief, stage
        coin, ring, oil, post = (MeshBuilder() for _ in range(4))
        coin.cone((0, 0, -.12), (0, 0, .12), 1, 1, (210, 210, 210), 1, sides=20)
        for z in (-.13, .13):
            coin.face([(math.cos(a * math.tau / 20) * .84, math.sin(a * math.tau / 20) * .84, z) for a in range(20)], (255, 255, 255), 1, .45, (0, 0, 0))
            star = [(math.sin(i * math.tau / 10) * (.62 if i % 2 == 0 else .27), math.cos(i * math.tau / 10) * (.62 if i % 2 == 0 else .27), z * 1.25) for i in range(10)]
            for i in range(10):    # not convex, so in slices
                coin.face([(0, 0, z * 1.25), star[i], star[(i + 1) % 10]], (150, 150, 150), 1, .2, (0, 0, 0))
        for i in range(24):
            a, b = i * math.tau / 24, (i + 1) * math.tau / 24
            ring.face([(math.cos(a), 0, math.sin(a)), (math.cos(b), 0, math.sin(b)),
                       (math.cos(b) * .72, 0, math.sin(b) * .72), (math.cos(a) * .72, 0, math.sin(a) * .72)], (255, 255, 255), 1, 1)
        for color, size, lift in (((18, 16, 24), 1.0, 0), ((62, 50, 92), .72, .15), ((30, 26, 42), .50, .3)):
            for turn, reach, radius in ((0, 0, .78), (20, .62, .42), (95, .70, .34), (160, .58, .46), (235, .72, .36), (300, .60, .44)):
                spot = Vector2(reach * size, 0).rotate(turn)
                oil.disc(color, glow=.5, sides=14, centre=(spot.x, lift, spot.y), radius=radius * size)
        post.box((-1.6, -3, -1.6), (1.6, 34, 1.6), (255, 255, 255), 1, 1)
        self._coin, self._ring, self._oil, self._post = (Mesh(stage, shape) for shape in (coin, ring, oil, post))
        self._signs: dict[str, object] = {}

    def draw_solid(self) -> None:
        coins = []
        for coin in self._session.coins:
            turn = self._session.time * 2.6 + coin.position.x / 90
            size = 11.5 if coin.is_gold else 8.5
            c, s = math.cos(turn) * size, math.sin(turn) * size
            spot = self._relief.on(coin.position, 12 + 1.4 * math.sin(turn * 1.3))
            coins.append(placed(spot, (c, 0, s), (0, size, 0), (-s, 0, c), (255, 200, 60) if coin.is_gold else (214, 222, 234)))
        self._coin.draw_at(flatten(coins))
        if self._session.rules.shows_checkpoints and not self._session.player_tracker.finished:
            track, distance = self._session.track, self._session.player_tracker.next_checkpoint
            self._post.draw_at(flatten(placed(self._relief.on(track.pose_at(distance, side * (track.half_width + 6)).position), color=self.GATE)
                                       for side in (-1, 1)))

    def draw_shine(self, eye: Eye) -> None:
        slicks = []
        for slick in self._session.hazards:
            size = slick.RADIUS * min(1.0, 0.3 + slick.age * 4)
            slicks.append(placed(self._relief.on(slick.position, 2.5), (size, 0, 0), right=(0, 0, size),
                                 opacity=0.94 * min(1.0, (slick.LIFETIME - slick.age) / 3)))
        self._oil.draw_at(flatten(slicks))
        shown = [p for p in self._session.pickups if p.remaining > self.WARNING or int(p.remaining * 7) % 2 == 0]
        self._ring.draw_at(flatten(placed(self._relief.on(p.position, 2.6), (p.RADIUS, 0, 0), right=(0, 0, p.RADIUS),
                                          color=p.power_up.color, opacity=.8) for p in shown))
        for pickup in sorted(shown, key=lambda p: -Vector2(eye.place.x, eye.place.z).distance_to(p.position)):
            self._draw_pickup(pickup)

    def _draw_pickup(self, pickup: Pickup) -> None:
        kind = pickup.power_up
        if kind.icon not in self._signs:
            self._signs[kind.icon] = self._stage.texture(self._paint_sign(kind))
        size = 42 * min(1.0, pickup.age / 0.25)
        spot = self._relief.on(pickup.position, 25 + 2 * math.sin(pickup.age * 4))
        self._stage.draw_sign(self._signs[kind.icon], spot, size, size)

    @staticmethod
    def _paint_sign(kind) -> Surface:
        art = Surface((256, 256), pygame.SRCALPHA)
        for color, radius in (((*kind.color, 80), 127), ((*kind.color, 255), 110), ((20, 24, 32, 255), 98)):
            pygame.draw.circle(art, color, (128, 128), radius)
        draw_icon(art, kind.icon, Rect(58, 58, 140, 140))
        return art


class CarView:
    """All cars with what surrounds them: shadows, shields and name signs."""

    LIFT = 1.7
    NAMES_FROM, NAMES_TO = 60.0, 1100.0
    CLEAR = 96.0    # cars closer to the camera than this would hide the player's

    def __init__(self, session: RaceSession, landscape: Landscape, stage: Stage) -> None:
        self._session, self._relief, self._stage = session, landscape.relief, stage
        self._fleet = CarFleet(stage)
        self._rolled = {car: 0.0 for car in session.cars}
        self._moves = {car: [0.0, 0.0, 0.0, 0.0] for car in session.cars}    # steering, lean, dive, last speed
        shadow, shield = MeshBuilder(), MeshBuilder()
        shadow.disc((0, 0, 0), glow=1)
        shield.blob((0, 0, 0), 1, (255, 255, 255), 1, .7)
        self._shadow, self._shield = Mesh(stage, shadow), Mesh(stage, shield)
        self._names = {car: stage.texture(self._paint_name(car)) for car in session.cars if car is not session.player}

    @staticmethod
    def _paint_name(car: Car) -> Surface:
        words = font(44, True).render(car.name, True, INK)
        art = Surface((words.get_width() + 76, 68), pygame.SRCALPHA)
        pygame.draw.rect(art, (18, 22, 30, 205), art.get_rect(), border_radius=22)
        pygame.draw.circle(art, car.color, (34, 34), 13)
        art.blit(words, words.get_rect(midleft=(58, 35)))
        return art

    def update(self, dt: float) -> None:
        for car, move in self._moves.items():
            if dt <= 0 or car.is_frozen:
                continue
            along = car.velocity.dot(car.forward)
            self._rolled[car] = (self._rolled[car] + along * dt / 3.7) % math.tau
            share = min(1.0, dt * 9)
            grip = min(1.0, car.speed / 300)
            move[0] += (car.controls.steer - move[0]) * share
            move[1] += (car.controls.steer * grip * CarFleet.LEAN - move[1]) * share
            change = max(-900.0, min(900.0, (along - move[3]) / dt))
            move[2] += (change / 900 * CarFleet.DIVE - move[2]) * share
            move[3] = along

    def gather(self, alpha: float, eye: Eye) -> None:
        self._fleet.clear()
        self._poses = []
        for car in self._session.cars:
            if car.opacity:
                position, heading = car.pose(alpha)
                axes = self._relief.frame(position, heading)
                place = self._relief.on(position, self.LIFT)
                steer, lean, dive, _ = self._moves[car]
                self._poses.append((car, place, axes))
                opacity = car.opacity / 255
                if car is not self._session.player:
                    opacity *= max(0.15, min(1.0, (place.distance_to(eye.place) - 45) / (self.CLEAR - 45)))
                self._fleet.add(car.setup.car.model, car.color, place, axes, opacity, steer, self._rolled[car], -lean, dive)
        ghost = self._session.rules.ghost_pose(self._session)
        if ghost:
            self._fleet.add(self._session.player.setup.car.model, (225, 232, 245), self._relief.on(ghost[0], self.LIFT),
                            self._relief.frame(*ghost), 0.4)

    def draw_shadows(self) -> None:
        self._shadow.draw_at(flatten(placed(place + up * 1.1, forward * 29, up, right * 16.5, opacity=.36 * car.opacity / 255)
                                     for car, place, (forward, up, right) in self._poses))

    def draw_solid(self) -> None:
        self._fleet.draw_solid()

    def draw_shine(self, eye: Eye, with_names: bool) -> None:
        self._fleet.draw_glassy()
        shields = [placed(place + up * 5, forward * 31, up * 17, right * 21, status.color, status.aura / 255)
                   for car, place, (forward, up, right) in self._poses for status in car.statuses if status.aura]
        self._shield.draw_at(flatten(shields))
        for car, place, _ in self._poses if with_names else ():
            distance = place.distance_to(eye.place)
            if car in self._names and self.NAMES_FROM < distance < self.NAMES_TO:
                texture = self._names[car]
                height = 5.5 + distance * 0.016    # far signs shrink less than the cars
                self._stage.draw_sign(texture, place + Vector3(0, 21 + height, 0), height * texture.width / texture.height, height,
                                      min(1.0, (self.NAMES_TO - distance) / 300, (distance - self.NAMES_FROM) / 60))


class WorldView:
    """Facade over everything in the world, seen from behind the player's car."""

    def __init__(self, session: RaceSession, stage: Stage, title: str) -> None:
        self._session, self._stage = session, stage
        track = session.track
        self._landscape = Landscape(track, session.cars, stage, title)
        self._panorama = stage.texture(PanoramaPainter(track.theme.name, track.seed).paint(), repeats=True)
        self._cars = CarView(session, self._landscape, stage)
        self._items = RoadItems(session, self._landscape, stage)
        self._effects = EffectsDirector(session.cars, self._landscape.relief, session.events, stage)
        self._camera = ChaseCamera(self._landscape.relief)
        self._yard = self.action = None
        if session.config.mode.has_wrecks:
            self._yard = WreckYard(track, session.cars, self._landscape.relief, session.events, self._effects, stage)
            self.action = ActionCamera(session, self._landscape.relief, self._yard)
        self._rng = Random()
        self.looks_back = False
        session.events.subscribe(CollisionEvent, self._on_collision)
        self.update(0, 1)

    def _on_collision(self, event: CollisionEvent) -> None:
        if self._session.player in event.cars:
            self._camera.shake(event.impact / 75)

    def update(self, dt: float, alpha: float) -> None:
        player = self._session.player
        position, heading = player.pose(alpha)
        self._camera.update(position, heading, player.velocity, player.spec.max_speed, dt)
        self._cars.update(dt)
        self._effects.update(dt)
        if self._yard:
            self._yard.update(dt)

    def flight(self, t: float) -> Eye:
        player = self._session.player
        return self._camera.flight(player.position, player.heading, t)

    def draw(self, alpha: float, eye: Eye | None = None, is_scene: bool = False) -> None:
        """A scene is for watching, so it does without name signs and things to pick up."""
        stage, air = self._stage, self._landscape.air
        eye = eye or self._camera.eye(self.looks_back)
        stage.look(eye, air)
        stage.draw_sky(air, self._panorama, REACH)
        self._landscape.draw()
        self._draw_lamps()
        self._cars.gather(alpha, eye)
        self._cars.draw_solid()
        if self._yard:
            self._yard.draw_solid()
        if not is_scene:
            self._items.draw_solid()
        stage.translucent()
        self._effects.draw_marks()
        self._landscape.draw_shadows()
        self._cars.draw_shadows()
        if self._yard:
            self._yard.draw_shadows()
        if not is_scene:
            self._items.draw_shine(eye)
        self._cars.draw_shine(eye, not is_scene)
        self._effects.draw()
        if self._yard:
            self._yard.draw_shine()

    def _draw_lamps(self) -> None:
        session, lamps = self._session, self._landscape.gantry.LAMPS
        waited = 1 - max(0.0, session.countdown) / session.COUNTDOWN
        is_waiting = session.phase is RacePhase.COUNTDOWN
        self._landscape.gantry.draw(math.ceil(waited * lamps) if is_waiting else 0, not is_waiting and session.time < 3)

    def draw_rush(self, target: Surface) -> None:
        """Streaks at the edges of the picture while something pushes the car."""
        statuses = self._session.player.statuses
        strength = max((1.0 if isinstance(s, (Dashing, Nitro)) else 0.55 for s in statuses if isinstance(s, (Dashing, Nitro, Drafting))), default=0)
        if not strength or self._session.player.speed < 200:
            return
        middle = Vector2(target.get_rect().center)
        for _ in range(int(34 * strength)):
            way = Vector2(1, 0).rotate(self._rng.uniform(0, 360))
            start = self._rng.uniform(430, 660)
            pygame.draw.line(target, (255, 255, 255, int(self._rng.uniform(40, 120) * strength)), middle + way * start,
                             middle + way * (start + self._rng.uniform(60, 190)), self._rng.choice((2, 3)))
