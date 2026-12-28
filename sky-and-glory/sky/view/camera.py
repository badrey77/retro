from __future__ import annotations

import math
from random import Random

from pygame import Vector3

from ..flight import Aircraft, Battle, PlayerPilot
from .cockpit import Seat
from .stage import Eye

UP = Vector3(0, 1, 0)


class Camera:
    """Follows the player, sits in the cockpit or in front of the nose. Can look at the target instead."""

    VIEWS = "behind", "cockpit", "nose"
    MOST_ASIDE, MOST_UP, MOST_DOWN = math.radians(155), math.radians(75), math.radians(55)
    GAZE = math.radians(-4)       # a pilot looks a little down, at the dials

    BEHIND, ABOVE = 15.0, 4.2

    def __init__(self, battle: Battle) -> None:
        self._battle, self._rng = battle, Random()
        player = battle.player
        self._way, self._top = Vector3(player.forward), Vector3(UP)
        self.view = "behind"
        self.head = [0.0, 0.0]          # how far the head is turned to the right and up
        self.wanted_head = [0.0, 0.0]
        self._shake = 0.0
        self.eye = Eye(player.place - player.forward * 15, Vector3(player.forward))

    @property
    def is_in_nose(self) -> bool:
        return self.view == "nose"

    @property
    def is_in_cockpit(self) -> bool:
        return self.view == "cockpit" and self._battle.player.is_flying

    def next_view(self) -> str:
        self.view = self.VIEWS[(self.VIEWS.index(self.view) + 1) % len(self.VIEWS)]
        self.head = [0.0, 0.0]
        self._way, self._top = Vector3(self._battle.player.forward), Vector3(self._battle.player.up)
        return self.view

    def turn_head(self, across: float, upwards: float) -> None:
        """Where the pilot wants to look, both from -1 to 1. Without a wish, the head goes back to the front."""
        self.wanted_head = [across * self.MOST_ASIDE, upwards * (self.MOST_UP if upwards > 0 else self.MOST_DOWN)]

    def _look_around(self, dt: float, look_at: Aircraft | None) -> None:
        player = self._battle.player
        aside, up = self.wanted_head
        if look_at:
            way = (look_at.place - player.place).normalize()
            aside = max(-self.MOST_ASIDE, min(self.MOST_ASIDE, math.atan2(way.dot(player.right), way.dot(player.forward))))
            up = max(-self.MOST_DOWN, min(self.MOST_UP, math.asin(max(-1.0, min(1.0, way.dot(player.up))))))
        share = 1 - math.exp(-dt * 6.5)
        self.head[0] += (aside - self.head[0]) * share
        self.head[1] += (up - self.head[1]) * share
        yaw, rise = self.head[0], self.head[1] + self.GAZE * max(0.0, math.cos(self.head[0]))
        flat = player.forward * math.cos(yaw) + player.right * math.sin(yaw)
        way = flat * math.cos(rise) + player.up * math.sin(rise)
        top = player.up * math.cos(rise) - flat * math.sin(rise)
        seat = Seat(player.plane.key).eye
        lean = math.copysign(math.sin(min(abs(yaw), math.pi / 2)) * 0.135, yaw)    # to see past the armour
        place = player.place + player.forward * (seat.x + 0.06 * (1 - math.cos(yaw))) + player.up * seat.y + player.right * lean
        rng, much = self._rng, self._shake * 0.02
        place += Vector3(rng.uniform(-much, much), rng.uniform(-much, much), rng.uniform(-much, much))
        self._way, self._top = way, top
        self.eye = Eye(place, way.normalize(), 66, top)

    def shake(self, amount: float) -> None:
        self._shake = min(1.0, self._shake + amount)

    def update(self, dt: float, look_at: Aircraft | None) -> None:
        player: Aircraft = self._battle.player
        pilot: PlayerPilot = player.pilot
        self._shake = max(0.0, self._shake - dt * 2.6)
        if not player.is_flying:    # stay where it is and watch the fall
            goal = (player.place - self.eye.place)
            if goal.length_squared() > 1:
                self._way = self._blend(self._way, goal.normalize(), dt * 5)
            place = self.eye.place + (player.place - self.eye.place) * min(1.0, dt * 0.5) if goal.length() > 90 else self.eye.place
            self.eye = Eye(place, Vector3(self._way), 60)
            return
        if self.view == "cockpit":
            self._look_around(dt, look_at)
            return
        if look_at:
            wanted, top = (look_at.place - player.place).normalize(), UP
        elif pilot.is_easy and not self.is_in_nose:
            wanted, top = player.forward, (UP * 2 + player.up).normalize()    # leans into the turn a little
        else:
            wanted, top = player.forward, player.up
        self._way = Vector3(wanted) if self.is_in_nose and not look_at else self._blend(self._way, wanted, dt * 9)
        self._top = Vector3(top) if self.is_in_nose and not look_at else self._blend(self._top, top, dt * 7)
        if abs(self._top.dot(self._way)) > 0.995:
            self._top = Vector3(player.up)
        fov = 58 + 10 * max(0.0, min(1.0, (player.speed - 90) / 110))
        eye = Eye(Vector3(), self._way, fov, self._top)
        size = player.plane.length / 9.0
        place = player.place + player.forward * 2.2 + player.up * 0.75 if self.is_in_nose else \
            player.place - self._way * self.BEHIND * size + eye.up * self.ABOVE * size
        place.y = max(4.0, place.y)
        rng, much = self._rng, self._shake * 0.35
        self.eye = Eye(place + Vector3(rng.uniform(-much, much), rng.uniform(-much, much), rng.uniform(-much, much)), self._way, fov, self._top)

    @staticmethod
    def _blend(a: Vector3, b: Vector3, t: float) -> Vector3:
        way = a + (b - a) * min(1.0, t)
        return way.normalize() if way.length_squared() > 1e-4 else Vector3(b)


class FilmCamera:
    """Shows the battle behind the title: from beside one aircraft after another."""

    LASTS = 9.0

    def __init__(self, battle: Battle) -> None:
        self._battle, self._rng = battle, Random(5)
        self._star: Aircraft | None = None
        self._left = 0.0
        self.eye = Eye(battle.start, battle.raid_way)

    def update(self, dt: float) -> None:
        self._left -= dt
        if not self._star or self._star.is_gone or self._left <= 0:
            self._left = self.LASTS
            flying = [a for a in self._battle.aircraft if a.is_flying]
            fighters = [a for a in flying if getattr(a.pilot, "target", None)] or flying
            if fighters:
                self._star = self._rng.choice(fighters)
            self._angle, self._height = self._rng.uniform(2.2, 4.0), self._rng.uniform(1.5, 9)
        star = self._star
        self._angle += dt * 0.07
        flat = Vector3(star.forward.x, 0, star.forward.z)
        flat = flat.normalize() if flat.length_squared() > 0.01 else Vector3(1, 0, 0)
        way = flat.rotate_rad(self._angle, UP)
        reach = 15 + star.plane.span
        place = star.place + way * reach + UP * self._height
        place.y = max(5.0, place.y)
        before = self.eye.place + star.velocity * dt
        if before.distance_to(place) < 160:
            place = before + (place - before) * min(1.0, dt * 2.5)
        look = star.place + star.forward * 6 + UP * -3 - place
        self.eye = Eye(place, look.normalize(), 52)
