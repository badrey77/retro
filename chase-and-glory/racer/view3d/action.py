"""Slow motion and cameras for the crashes that involve the player."""
from __future__ import annotations

import math
from dataclasses import dataclass
from random import Random
from typing import Callable

import pygame
from pygame import Rect, Surface, Vector2, Vector3

from ..events import TakedownEvent
from ..race import RacePhase, RaceSession
from ..render.ui import GAIN, INK, MUTED, draw_panel, draw_text, fitting_size
from .relief import Relief
from .stage import Eye
from .wreck import Wreck, WreckYard

GOLD = (255, 206, 72)


@dataclass(frozen=True)
class Shot:
    """One camera position. The pace is the speed of time, from its start to its end."""
    seconds: float
    pace: tuple[float, float]
    view: Callable[[float], Eye]    # given how much of the shot has passed, from 0 to 1


class ActionCamera:
    """Shows a crash from several sides while time crawls, then hands the picture back to the race."""

    PAUSE = 20.0             # seconds of racing between two scenes in slow motion
    RETURN = 0.8             # seconds until time runs normally again
    CARD_TIME = 2.8
    BARS = 66
    COLORS = ((255, 176, 58), (214, 218, 224))    # of a part that has just come off, and later

    def __init__(self, session: RaceSession, relief: Relief, yard: WreckYard) -> None:
        self._session, self._relief, self._yard = session, relief, yard
        self._rng = Random()
        self._shots: list[Shot] = []
        self._wreck: Wreck | None = None
        self._event: TakedownEvent | None = None
        self._elapsed = self._flash = self._bars = 0.0
        self._since_return = self.RETURN
        self._card_left = 0.0
        self._last_scene = -self.PAUSE
        self._eye: Eye | None = None
        self._white = None
        session.events.subscribe(TakedownEvent, self._on_takedown)

    # --- time ---

    @property
    def is_active(self) -> bool:
        return bool(self._shots)

    @property
    def pace(self) -> float:
        if self._shots:
            shot = self._shots[0]
            return shot.pace[0] + (shot.pace[1] - shot.pace[0]) * self._progress
        return min(1.0, 0.35 + 0.65 * self._since_return / self.RETURN)

    @property
    def _progress(self) -> float:
        return min(1.0, self._elapsed / self._shots[0].seconds)

    def update(self, dt: float) -> None:
        """Runs on the clock on the wall, not on that of the race."""
        self._flash = max(0.0, self._flash - dt * 5)
        self._since_return += dt
        self._card_left -= dt
        self._bars += ((1.0 if self.is_active else 0.0) - self._bars) * min(1.0, dt * 9)
        if self._shots:
            self._elapsed += dt
            if self._elapsed >= self._shots[0].seconds and not self._is_waiting:
                self._shots.pop(0)
                self._elapsed, self._flash = 0.0, 0.25
                if not self._shots:
                    self._close()

    def skip(self) -> None:
        """Leave the scene. After the player's own crash the camera stays until the new car is there."""
        if self._shots and self._event.victim is self._session.player:
            if self.can_skip:
                self._shots = [self._last_shot(self._session.player.statuses[0].remaining)]
                self._elapsed = 0.0
        elif self._shots:
            self._shots.clear()
            self._close()

    @property
    def can_skip(self) -> bool:
        return len(self._shots) > 1 or self._event.victim is not self._session.player

    @property
    def _is_waiting(self) -> bool:
        """The new car of the player is not there yet."""
        return not self.can_skip and self._session.player.is_frozen

    def _last_shot(self, seconds: float) -> Shot:
        return Shot(max(0.5, seconds), (1.0, 1.0), self._from_above())

    def _close(self) -> None:
        self._since_return = 0.0
        self._card_left = self.CARD_TIME
        self._last_scene = self._session.time

    # --- choosing the shots ---

    def _on_takedown(self, event: TakedownEvent) -> None:
        wreck = self._yard.add(event)
        player = self._session.player
        if self.is_active or player not in (event.victim, event.striker) or self._session.phase is not RacePhase.RACING:
            return
        is_own = event.victim is player
        is_due = self._session.time - self._last_scene > self.PAUSE
        if not is_own and not is_due:
            return
        self._wreck, self._event, self._elapsed, self._flash = wreck, event, 0.0, 1.0
        forward = wreck.body.forward
        self._along = Vector3(forward.x, 0, forward.z).normalize()
        lateral = self._session.track.sample(Vector2(wreck.body.place.x, wreck.body.place.z)).lateral
        towards_road = -1 if lateral > 0 else 1
        self._side = Vector3(-self._along.z, 0, self._along.x) * towards_road
        self._shots = self._slow_shots(event) if is_due else []
        if is_own:
            passed = sum(shot.seconds * sum(shot.pace) / 2 for shot in self._shots)
            rest = player.statuses[0].remaining - passed if player.statuses else 1.0
            self._shots.append(self._last_shot(rest))

    def _slow_shots(self, event: TakedownEvent) -> list[Shot]:
        trackside = Shot(1.8, (0.34, 0.30), self._from_trackside())
        orbit = Shot(2.2, (0.40, 0.24), self._around())
        return [Shot(1.1, (0.06, 0.10), self._close_up()), *((trackside, orbit) if self._rng.random() < 0.7 else (orbit, trackside)),
                Shot(1.7, (0.24, 0.40), self._alongside())]

    def _look(self, place: Vector3, target: Vector3, fov: float) -> Eye:
        """Keeps the camera above the ground and out of trees and houses."""
        spot = Vector2(place.x, place.z)
        for tree in self._session.track.tree_grid.near(spot, 90):
            gap = spot - tree.position
            room = tree.radius * 0.9 + 14
            if 0 < gap.length() < room:
                spot = tree.position + gap.normalize() * room
        place = Vector3(spot.x, max(place.y, self._relief.height(spot.x, spot.y) + 8), spot.y)
        return Eye(place, (target - place).normalize(), fov)

    @property
    def _subject(self) -> Vector3:
        return Vector3(self._wreck.body.place)

    def _close_up(self) -> Callable[[float], Eye]:
        end = 1 if self._along.dot(self._wreck.start - self._subject) > 0 else -1    # nose or tail, whichever was hit

        def view(t: float) -> Eye:
            subject = self._subject
            return self._look(subject + self._along * end * (32 - 6 * t) + self._side * (48 - 4 * t) + Vector3(0, 9 + 5 * t, 0),
                              subject + self._along * end * 12, 44 - 5 * t)
        return view

    def _from_trackside(self) -> Callable[[float], Eye]:
        track, start = self._session.track, self._subject
        sample = track.sample(Vector2(start.x, start.z))
        ahead = max(120.0, self._wreck.body.velocity.length() * 0.62)
        edge = math.copysign(track.half_width + 14, self._rng.choice((-1, 1)))
        spot = self._relief.on(track.pose_at(sample.distance + ahead, edge).position, 9)
        return lambda t: self._look(spot, self._subject + Vector3(0, 2, 0), 44 - 10 * t)

    def _around(self) -> Callable[[float], Eye]:
        turn, start = self._rng.choice((-1, 1)), math.radians(self._rng.uniform(30, 80))

        def view(t: float) -> Eye:
            angle = turn * (start - math.radians(130) * t)
            way = self._side * math.cos(angle) + self._along * math.sin(angle)
            return self._look(self._subject + way * 82 + Vector3(0, 26 - 14 * t, 0), self._subject, 46)
        return view

    def _alongside(self) -> Callable[[float], Eye]:
        return lambda t: self._look(self._subject + self._side * (76 - 10 * t) + self._along * (46 - 20 * t) + Vector3(0, 13, 0),
                                    self._subject + Vector3(0, 1, 0), 46)

    def _from_above(self) -> Callable[[float], Eye]:
        return lambda t: self._look(self._subject - self._along * (105 + 30 * t) + self._side * 30 + Vector3(0, 46 + 22 * t, 0), self._subject, 50)

    # --- picture ---

    def eye(self) -> Eye:
        return self._shots[0].view(self._progress)

    def draw(self, target: Surface, hint: str) -> None:
        """What lies over the picture while a scene is running."""
        height = int(self.BARS * self._bars)
        pygame.draw.rect(target, (0, 0, 0), (0, 0, target.get_width(), height))
        pygame.draw.rect(target, (0, 0, 0), (0, target.get_height() - height, target.get_width(), height))
        lost = self._wreck.lost[-8:]
        draw_panel(target, Rect(44, 84, 250, 56 + 28 * len(lost)), 170)
        name = self._wreck.car.name
        draw_text(target, name, (60, 108), fitting_size(name, 34, 216, True), anchor="midleft", bold=True)
        for i, (part, moment) in enumerate(lost):
            age = self._wreck.age - moment
            draw_text(target, part, (60 - int(max(0.0, 0.05 - age) * 700), 134 + i * 28), 22, self.COLORS[age > 0.25])
        if self.can_skip:
            draw_text(target, hint, (target.get_width() - 60, target.get_height() - height // 2), 20, MUTED, "midright")
        self._draw_flash(target)

    def _draw_flash(self, target: Surface) -> None:
        if self._flash > 0:
            self._white = self._white or Surface(target.get_size(), pygame.SRCALPHA)
            self._white.fill((255, 240, 210, int(220 * self._flash)))
            target.blit(self._white, (0, 0))

    def draw_card(self, target: Surface) -> None:
        """The summary, once the race is back on the screen."""
        if self._card_left <= 0 or self._session.phase is not RacePhase.RACING:
            return
        victim, striker, player = self._event.victim, self._event.striker, self._session.player
        turns, parts = self._wreck.body.turned / math.tau, len(self._wreck.lost)
        if victim is player:
            title = f"Wrecked by {striker.name}" if striker else "Wrecked"
            reward, color = "Back in the race", MUTED
        else:
            title, reward, color = "Takedown", f"+{self._session.rules.TAKEDOWN_POINTS} points and nitro", GAIN
        middle = target.get_width() // 2
        draw_panel(target, Rect(middle - 250, 78, 500, 136), 225)
        draw_text(target, title, (middle, 110), fitting_size(title, 40, 460, True), GOLD if victim is not player else INK, "center", True)
        facts = f"{victim.name}: {turns:.1f} turns, {parts} parts torn off"
        draw_text(target, facts, (middle, 152), fitting_size(facts, 22, 460), INK, "center")
        draw_text(target, reward, (middle, 186), 20, color, "center")
