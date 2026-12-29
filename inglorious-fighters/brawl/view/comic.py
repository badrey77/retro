"""Fighters who do not fight: small scenes in the arenas, and the pages of a comic in which they talk."""
from __future__ import annotations

import math
from functools import lru_cache

import pygame
from pygame import Rect, Surface, Vector3

from ..config import FRAME
from ..fight import Body, Style
from ..fight import poses as p
from ..fight.skeleton import PLACES, Pose, blend
from ..places import Place
from ..story import Line, Mood
from .arenas import arena_of
from .figure import Figures
from .stage import Eye, Stage

INK, PAPER, CAPTION = (24, 22, 32), (255, 253, 246), (255, 222, 84)
GESTURES: dict[Mood, tuple[Pose, Pose, float]] = {       # two poses and how fast they change
    Mood.CALM: (p.TALK, p.TALK_MORE, 2.6), Mood.ANGRY: (p.RAGE, p.RAGE_MORE, 11.0), Mood.LAUGHS: (p.LAUGH, p.LAUGH_MORE, 17.0), Mood.PROUD: (p.FOLDED, p.FOLDED, 1.0),
    Mood.POINTS: (p.POINT, p.POINT, 1.0), Mood.SHRUGS: (p.SHRUG, p.READY, 1.1), Mood.BEATEN: (p.SORRY, p.SORRY, 1.0), Mood.BOWS: (p.READY, p.BOW, 1.4)}


def gesture(mood: Mood, who: int) -> tuple[Pose, Pose, float]:
    """The arm that moves is the one away from the reader, so that no fist hides a face."""
    a, b, pace = GESTURES[mood]
    return (p.mirrored(a), p.mirrored(b), pace) if who == 0 else (a, b, pace)


class Actor:
    """Somebody who stands at a place and goes from one pose to the next."""

    def __init__(self, style: Style, place: Vector3, way: Vector3, pose: Pose | None = None) -> None:
        self.style, self.place, self.way = style, place, way.normalize()
        self.pose = self.goal = pose or p.READY

    def update(self, dt: float, goal: Pose) -> None:
        self.pose = blend(self.pose, goal, 1 - math.exp(-9 * dt))

    def body(self, time: float) -> Body:
        pose = list(self.pose)
        pose[PLACES["hip"].start + 1] += 0.5 * math.sin(time / FRAME * self.style.bounce[0] * 0.5) * self.style.bounce[1]
        return Body(tuple(pose), self.place, self.way, self.style.build)


class Diorama:
    """An arena with actors."""

    def __init__(self, stage: Stage, place: Place, actors: list[Actor]) -> None:
        self._stage, self.place, self.actors = stage, place, actors
        self._figures = Figures(stage, [a.style for a in actors])
        self.time = 0.0

    def draw(self, *views: tuple[Eye, Rect | None]) -> None:
        stage, arena = self._stage, arena_of(self._stage, self.place)
        self._figures.place([(a.body(self.time), a.style, a.style.colors[0]) for a in self.actors])
        stage.cast_shadows(arena.light, lambda: (arena.draw_shadow(), self._figures.draw_shadow()))
        for eye, part in views:
            stage.show_in(part)
            stage.look(eye, arena.light)
            stage.draw_sky(arena.light, self.time)
            arena.draw(self.time)
            self._figures.draw()
        stage.show_in()


def looking(place: Vector3, at: Vector3, fov: float) -> Eye:
    return Eye(place, (at - place).normalize(), fov)


# --- the page ---

@lru_cache(maxsize=None)
def lettering(size: int) -> pygame.font.Font:
    return pygame.font.SysFont("comicsansms,comicneue,bahnschrift,dejavusans,arial", size, True)


def _rows(text: str, size: int, width: int) -> list[str]:
    rows = [""]
    for word in text.split():
        longer = f"{rows[-1]} {word}".strip()
        if rows[-1] and lettering(size).size(longer)[0] > width:
            rows.append(word)
        else:
            rows[-1] = longer
    return rows


def bubble(line: Line, room: Rect, mouth: tuple[float, float]) -> Surface:
    """A picture as large as the canvas is wide, with what somebody says. Whoever is angry speaks with spikes."""
    is_loud, size, text = line.mood is Mood.ANGRY, 27, line.text.upper()
    while True:
        rows, high = _rows(text, size, room.w - 60), lettering(size).get_linesize() - 5
        if size <= 14 or len(rows) * high <= room.h - 34:
            break
        size -= 1
    box = Rect(0, 0, max(130, max(lettering(size).size(row)[0] for row in rows) + 54), len(rows) * high + 34)
    box.midtop = room.midtop
    fine, area = 2, Rect(room.x - 30, room.y - 30, room.w + 60, round(mouth[1]) - room.y + 60)
    big = Surface((area.w * fine, area.h * fine), pygame.SRCALPHA)
    points, count = [], 34 if is_loud else 72
    for i in range(count):
        a = i * math.tau / count
        c, s, r = math.cos(a), math.sin(a), (1.05 if i % 2 else 0.95) if is_loud else 1.0
        points.append((box.centerx + math.copysign(abs(c) ** 0.5, c) * box.w / 2 * r, box.centery + math.copysign(abs(s) ** 0.5, s) * box.h / 2 * r))
    foot = max(box.x + 50, min(box.right - 50, mouth[0]))
    tail = [(foot - 15, box.bottom - 8), mouth, (foot + 15, box.bottom - 8)]
    for grow, color in ((3.4, INK), (0, PAPER)):
        for shape in (tail, points):
            scaled = [((x - area.x) * fine, (y - area.y) * fine) for x, y in shape]
            pygame.draw.polygon(big, color, scaled)
            if grow:
                for a, b in zip(scaled, scaled[1:] + scaled[:1]):
                    pygame.draw.line(big, color, a, b, int(grow * 2 * fine))
                    pygame.draw.circle(big, color, a, grow * fine)
    image = Surface((1280, 720), pygame.SRCALPHA)
    image.blit(pygame.transform.smoothscale(big, area.size), area)
    for i, row in enumerate(rows):
        word = lettering(size).render(row, True, INK)
        image.blit(word, word.get_rect(center=(box.centerx, box.centery + (i - (len(rows) - 1) / 2) * high)))
    return image


def shout(text: str, size: int, tilt: float) -> Surface:
    """Letters that are part of the drawing."""
    inside, edge = (lettering(size).render(text, True, c) for c in ((255, 236, 90), INK))
    image = Surface((inside.get_width() + 20, inside.get_height() + 20), pygame.SRCALPHA)
    for i in range(16):
        image.blit(edge, (10 + 5 * math.cos(i * math.tau / 16), 10 + 5 * math.sin(i * math.tau / 16)))
    image.blit(inside, (10, 10))
    return pygame.transform.rotozoom(image, tilt, 1.0)


class ComicPage:
    """Two panels: on the left the player, on the right the other one. Both are alive."""

    HOLES = ((30, 74), (650, 74), (620, 640), (30, 640)), ((690, 74), (1250, 74), (1250, 640), (660, 640))
    PARTS = Rect(30, 74, 625, 566), Rect(655, 74, 595, 566)      # where the world is drawn; the edges are under the paper
    APART, FOV = 1.3, 30.0

    def __init__(self, stage: Stage, place: Place, me: Style, foe: Style, caption: str) -> None:
        self._actors = [Actor(style, Vector3(sign * self.APART, 0, 0), Vector3(-sign, 0, 0.62)) for style, sign in ((me, -1), (foe, 1))]
        self._diorama = Diorama(stage, place, self._actors)
        self._near = [0.0, 0.0]
        self._sheet = self._paper(caption)
        self._shade = [self._shadow(hole) for hole in self.HOLES]
        self._bubbles: dict[int, tuple[Surface, Surface | None]] = {}
        self._lines: dict[int, tuple[Line, float]] = {}      # what each of them has said, and when

    def _paper(self, caption: str) -> Surface:
        fine = 2
        sheet = Surface((1280 * fine, 720 * fine), pygame.SRCALPHA)
        sheet.fill((246, 236, 210, 255))
        for i in range(-1, 90):
            for k in range(-1, 52):
                pygame.draw.circle(sheet, (236, 218, 180), ((i * 14 + (k % 2) * 7 + 7) * fine, (k * 14 + 7) * fine), 3 * fine)
        for hole in self.HOLES:
            corners = [(x * fine, y * fine) for x, y in hole]
            pygame.draw.polygon(sheet, (0, 0, 0, 0), corners)
            for a, b in zip(corners, corners[1:] + corners[:1]):
                pygame.draw.line(sheet, INK, a, b, 6 * fine)
                pygame.draw.circle(sheet, INK, a, 3 * fine)
        sheet = pygame.transform.smoothscale(sheet, (1280, 720))
        word = lettering(24).render(caption, True, INK)
        box = word.get_rect(topleft=(46, 22)).inflate(32, 14)
        pygame.draw.rect(sheet, INK, box.move(4, 4))
        pygame.draw.rect(sheet, CAPTION, box)
        pygame.draw.rect(sheet, INK, box, 3)
        sheet.blit(word, word.get_rect(center=box.center))
        return sheet

    @staticmethod
    def _shadow(hole) -> Surface:
        image = Surface((1280, 720), pygame.SRCALPHA)
        pygame.draw.polygon(image, (16, 14, 34, 120), hole)
        return image

    def say(self, who: int, line: Line) -> None:
        """0: the player, 1: the other one."""
        self._lines[who] = line, self._diorama.time

    @property
    def speaker(self) -> int:
        return max(self._lines, key=lambda who: self._lines[who][1], default=1)

    def _eye(self, who: int) -> Eye:
        actor, sign = self._actors[who], -1 if who == 0 else 1
        near = self._near[who]
        head = 1.60 * actor.style.build.size + 0.03
        at = actor.place + Vector3(-sign * 0.06, head - 0.03 * near, 0)
        turn = -sign * 0.30 + 0.05 * math.sin(self._diorama.time * 0.5 + who * 2)
        return looking(at + Vector3(math.sin(turn), -0.05, math.cos(turn)) * (2.75 - 0.30 * near), at, self.FOV)

    def update(self, dt: float) -> None:
        self._diorama.time += dt
        now = self._diorama.time
        for who, actor in enumerate(self._actors):
            goal = p.READY
            if who in self._lines:
                line, since = self._lines[who]
                a, b, pace = gesture(line.mood, who)
                goal = blend(a, b, 0.5 - 0.5 * math.cos((now - since) * pace)) if now - since < 4 or line.mood is Mood.LAUGHS else a
            actor.update(dt, goal)
            self._near[who] += ((1.0 if who == self.speaker else 0.0) - self._near[who]) * (1 - math.exp(-5 * dt))

    def draw(self, target: Surface) -> None:
        self._diorama.draw(*((self._eye(who), self.PARTS[who]) for who in (0, 1)))
        if self._lines:
            target.blit(self._shade[1 - self.speaker], (0, 0))
        target.blit(self._sheet, (0, 0))
        for who, (line, since) in self._lines.items():
            age = self._diorama.time - since
            if who not in self._bubbles:
                self._bubbles[who] = self._speech(who, line)
            image, cry = self._bubbles[who]
            grow = min(1.0, age / 0.12)
            if grow >= 1:
                image.set_alpha(255 if who == self.speaker else 150)
                target.blit(image, (0, 0))
            if cry and age > 0.12:
                at = cry.get_rect(center=((170, 560) if who == 0 else (1110, 560)))
                target.blit(cry, at.move(0, round(5 * math.sin(age * 17))))

    def _speech(self, who: int, line: Line) -> tuple[Surface, Surface | None]:
        actor, part = self._actors[who], self.PARTS[who]
        body = Body(gesture(line.mood, who)[0], actor.place, actor.way, actor.style.build)
        x, y, _ = self._eye(who).project(body.joints["head"], part.size)
        side = 1 if who == 0 else -1
        room = Rect(52, 94, 546, 142) if who == 0 else Rect(706, 94, 522, 142)
        return bubble(line, room, (part.x + x + side * 26, min(part.y + y - 58, 300))), shout("HA HA HA!", 46, 8 * side) if line.mood is Mood.LAUGHS else None
