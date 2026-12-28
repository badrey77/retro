"""Shows the actors of the stories: where they stand, how they move and what shines."""
from __future__ import annotations

import math
from collections.abc import Callable

import pygame
from pygame import Surface, Vector3

from ..drive import Run
from ..drive.actors import Actor
from ..drive.traffic import TrafficCar
from ..road import Spot
from ..ui import fitting_size, font
from .figures import FIGURES
from .mesh import MeshBuilder
from .stage import Mesh, Stage, flatten, placed

RED, BLUE = (255, 50, 40), (60, 110, 255)
UP = Vector3(0, 1, 0)


def turned(axes: tuple, around: int, angle: float) -> tuple:
    """Forward, up and right, turned around one of the three."""
    c, s = math.cos(angle), math.sin(angle)
    a, b = axes[(around + 1) % 3], axes[(around + 2) % 3]
    new = list(axes)
    new[(around + 1) % 3], new[(around + 2) % 3] = a * c + b * s, b * c - a * s
    return tuple(new)


class Cast:
    SEEN_FROM = 7600.0
    SHADOWS = {"alien": 7, "sheep": 9, "barrel": 9, "officer": 6, "gangster": 6, "cleaner": 6, "ranger": 6, "chicken": 24, "raptor": 15, "ufo": 80, "police_car": 25, "gang_car": 27, "helicopter": 26,
               "flyer": 22, "mushroom": 24, "egg": 20, "lorry_wreck": 62, "cage": 62}

    def __init__(self, run: Run, stage: Stage, ground: Callable[[Spot], float]) -> None:
        self._run, self._stage, self._ground = run, stage, ground
        self._shapes: dict[tuple[str, int], Mesh] = {}
        self._heights: dict[Actor, float] = {}
        self._words: dict[str, object] = {}
        self._solid: dict[tuple[str, int], list] = {}
        self._beams: list[tuple] = []
        self._signs: list[tuple[str, Vector3, float]] = []
        beam = MeshBuilder()
        beam.cone((0, -1, 0), (0, 0, 0), 1, 0.3, (255, 255, 255), 1, sides=18)
        self._beam = Mesh(stage, beam)

    def prepare(self) -> None:
        """Make the models of the act that comes next, one at a time, long before they are seen."""
        for actor in self._run.stories.actors:
            for key in self._keys(actor.kind):
                if key not in self._shapes:
                    self._shape(key)
                    return

    @staticmethod
    def _keys(kind: str) -> list[tuple[str, int]]:
        if not kind:
            return []
        keys = [(kind, pose) for pose in range(2 if FIGURES[kind][1] else 1)]
        return [*keys, ("rotor", 0)] if kind == "helicopter" else keys

    def _shape(self, key: tuple[str, int]) -> Mesh:
        if key not in self._shapes:
            builder = MeshBuilder()
            FIGURES[key[0]][0](builder, key[1])
            self._shapes[key] = Mesh(self._stage, builder)
        return self._shapes[key]

    def _height(self, actor: Actor) -> float:
        """Of the ground below it. Who stands still is only asked once."""
        spot = actor.spot
        if spot.edge < 12:
            return spot.place.y
        if actor.speed or actor.aside:
            return self._ground(spot)
        if actor not in self._heights:
            if len(self._heights) > 400:
                self._heights.clear()
            self._heights[actor] = self._ground(spot)
        return self._heights[actor]

    def gather(self, time: float, shadows: list, lamps: list) -> None:
        self._solid.clear(), self._beams.clear(), self._signs.clear()
        here = self._run.car.spot
        for actor in self._run.stories.actors:
            gap = here.to(actor.spot)
            if actor.kind and actor.size > 0.02 and gap and -700 < gap[0] < self.SEEN_FROM:
                self._add(actor, time, shadows, lamps)

    def _add(self, actor: Actor, time: float, shadows: list, lamps: list) -> None:
        spot, kind, clock = actor.spot, actor.kind, time + actor.phase
        ground = spot.place
        ground.y = self._height(actor)
        axes = spot.road.axes(spot.distance, actor.turned)
        if spot.edge > 12 or kind in ("ufo", "helicopter", "flyer", "giant", "giant_neck"):
            flat = Vector3(axes[0].x, 0, axes[0].z).normalize()
            axes = flat, UP, flat.cross(UP)
        place, motion = ground + UP * (actor.above + 0.3), actor.motion
        if motion == "jump":
            place = place + UP * 9 * abs(math.sin(clock * 5))
        elif motion == "spin":
            axes = turned(axes, 1, time * 0.9)
        elif motion == "walk":
            place = place + UP * 2.5 * abs(math.sin(clock * 5 * math.pi / 2))
        elif motion == "sway":
            pivot = UP * 262
            axes = turned(axes, 1, 0.16 * math.sin(clock * 0.6))
            place = place + pivot - axes[1] * 262
        elif motion == "hover":
            axes = turned(axes, 2, -0.12)
            place = place + UP * 5 * math.sin(time * 1.7)
        elif motion == "circle":
            a = clock * 0.55
            out = Vector3(math.cos(a), 0, math.sin(a))
            place, axes = place + out * 330, (Vector3(-math.sin(a), 0, math.cos(a)), UP, -out)
            ground = ground + out * 330
        if motion == "roll" or actor.knocked is not None and kind != "raptor":
            middle = axes[1] * 6
            axes = turned(axes, 2, -actor.rolled / 6 if motion == "roll" else -actor.rolled / 40)
            place = place + (middle - axes[1] * 6 if motion == "roll" else Vector3())
        if kind == "raptor" and actor.knocked is not None:
            axes = turned(axes, 0, min(1.4, actor.knocked * 5))
        _, rate = FIGURES[kind]
        moves = rate and (kind != "raptor" or actor.speed or actor.aside)
        pose = int(clock * rate) % 2 if moves else 0
        k = actor.size
        self._put((kind, pose), placed(place, axes[0] * k, axes[1] * k, axes[2] * k, actor.color))
        if kind in self.SHADOWS:
            r, fade = self.SHADOWS[kind] * k, 1 / (1 + (actor.above + max(0.0, place.y - ground.y)) / 160)
            wide = r * 0.5 if kind in ("raptor", "police_car", "gang_car", "lorry_wreck", "cage") else r
            shadows.append(placed(ground + UP * 1.1, axes[0] * r, right=axes[2] * wide, opacity=0.36 * fade))
        self._shine(actor, place, axes, time, lamps)

    def _shine(self, actor: Actor, place: Vector3, axes: tuple, time: float, lamps: list) -> None:
        kind = actor.kind
        if kind == "police_car":
            self.siren(place, axes, time + actor.phase, lamps)
        elif kind == "helicopter":
            self._put(("rotor", 0), placed(place + axes[1] * 23, *turned((axes[0], axes[1], axes[2]), 1, time * 31)))
            if self._run.car.spot.to(actor.spot)[0] > 130:    # not around the camera
                self._beams.append(placed(place - UP * 12, (46, 0, 0), UP * (actor.above - 10), (0, 0, 46), (255, 250, 220), 0.16))
        elif kind == "ufo" and actor.size < 2 and 36 < actor.above < 700:
            self._beams.append(placed(place, (72, 0, 0), UP * actor.above, (0, 0, 72), (150, 255, 190), 0.26))
        elif kind == "ufo" and actor.size > 2 and self._run.car.spot.to(actor.spot)[0] > 330:
            self._beams.append(placed(place, (170, 0, 0), UP * actor.above, (0, 0, 170), (150, 255, 190), 0.10))
        if actor.text:
            self._signs.append((actor.text, place - axes[0] * (5 if kind == "arrows" else 0) + UP * ((44 if kind == "alien" else 24) * actor.size), 46 if kind == "alien" else 44))

    def _put(self, key: tuple[str, int], instance: tuple) -> None:
        self._solid.setdefault(key, []).append(instance)

    @staticmethod
    def siren(place: Vector3, axes: tuple, time: float, lamps: list, is_near: bool = False) -> None:
        """Two lamps that take turns, and their light on the road."""
        side = 1 if time * 3.2 % 1 < 0.5 else -1
        color = RED if side < 0 else BLUE
        lamps.append(placed(place + axes[1] * 16.4 + axes[2] * 4 * side - axes[0] * 2, (4.6, 0, 0), (0, 3.4, 0), (0, 0, 4.6), color, 0.95))
        if is_near:
            return    # the glow would fill the picture
        lamps.append(placed(place + axes[1] * 16.4 + axes[2] * 4 * side - axes[0] * 2, (11, 0, 0), (0, 9, 0), (0, 0, 11), color, 0.28))
        lamps.append(placed(place + axes[1] * 0.9 + axes[2] * 26 * side, axes[0] * 36, axes[1] * 0.4, axes[2] * 30, color, 0.24))

    @staticmethod
    def saucer(car: TrafficCar, time: float, lamps: list) -> tuple[Vector3, tuple]:
        """A rented one floats, and leans into its bends."""
        axes = car.spot.road.axes(car.spot.distance, car.turned)
        shift = car.cruising * 0.01 + car.color[0]
        axes = turned(axes, 0, car.turned * 1.6 + 0.07 * math.sin(time * 3 + shift))
        place = car.spot.place + UP * (7 + car.above + 2.5 * math.sin(time * 2.6 + shift))
        lamps.append(placed(place - UP * 4, axes[0] * 17, UP * 1.5, axes[2] * 11, (150, 255, 200), 0.45))
        return place, axes

    def draw_solid(self) -> None:
        for key, instances in self._solid.items():
            self._shape(key).draw_at(flatten(instances))

    def draw_shine(self) -> None:
        self._beam.draw_at(flatten(self._beams))
        for text, place, width in self._signs:
            self._stage.draw_sign(self._board(text), place, width, width * 0.36)

    def _board(self, text: str):
        if text not in self._words:
            is_arrow = text[0] in "<>"
            art = Surface((280, 100), pygame.SRCALPHA)
            pygame.draw.rect(art, (22, 24, 30) if is_arrow else (250, 248, 236), (0, 0, 280, 100), border_radius=10)
            if is_arrow:
                for i in range(3):
                    x, d = 70 + i * 70, 26 if text[0] == ">" else -26
                    pygame.draw.lines(art, (255, 190, 50), False, ((x - d, 16), (x + d, 50), (x - d, 84)), 16)
            else:
                pygame.draw.rect(art, (60, 170, 90), (0, 0, 280, 100), 6, border_radius=10)
                words = font(fitting_size(text, 58, 250, True), True).render(text, True, (36, 60, 50))
                art.blit(words, words.get_rect(center=(140, 50)))
            self._words[text] = self._stage.texture(art)
        return self._words[text]
