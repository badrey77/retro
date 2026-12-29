"""Health, time, rounds and the calls of the referee."""
from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..audio import call_text
from ..fight import CallEvent, HitEvent, Match
from ..ui import INK, MUTED, draw_panel, draw_text, font
from .figure import colors_of

GOLD, HURT, FULL, LOW = (255, 206, 84), (232, 84, 60), (120, 220, 110), (250, 190, 70)


class Hud:
    BAR = 480, 26
    SHOWN = {"round": 1.0, "fight": 0.75, "ko": 1.9, "out": 1.6, "time": 1.6, "draw": 2.2, "win": 2.4, "match": 2.8}

    def __init__(self, match: Match) -> None:
        self._match = match
        self._colors = [tuple(min(255, c + 60) for c in color) for color in colors_of(tuple(f.style for f in match.fighters))]
        self._trail = [1.0, 1.0]              # what has just been lost, still shown for a moment
        self._call, self._age, self._life = "", 0.0, 0.0
        self._is_low = False                  # below the face of the winner
        self._images: dict[tuple, Surface] = {}
        self._combo = [[0, 0, 9.0], [0, 0, 9.0]]      # hits, damage, seconds since
        self._note = ["", 9.0]

    def show(self, event) -> None:
        if isinstance(event, CallEvent):
            self._call, self._age, self._life = call_text(event.key, self._match), 0.0, self.SHOWN[event.key]
            self._is_low = event.key in ("win", "match")
        elif isinstance(event, HitEvent) and event.is_counter:
            self._note = ["Counter", 0.0]
            self._note_by = event.by

    def update(self, dt: float) -> None:
        self._age += dt
        self._note[1] += dt
        for i, fighter in enumerate(self._match.fighters):
            share = fighter.health / fighter.HEALTH
            if not self._match.combo[1 - i]:
                self._trail[i] = max(share, self._trail[i] - 0.9 * dt)
            self._trail[i] = max(share, self._trail[i])
            combo = self._combo[i]
            combo[2] += dt
            if self._match.combo[i] >= 2:
                combo[:] = [self._match.combo[i], self._match.combo_damage[i], 0.0]

    def draw(self, target: Surface) -> None:
        for i in (0, 1):
            self._draw_health(target, i)
            self._draw_combo(target, i)
        self._draw_clock(target)
        self._draw_call(target)

    def _draw_health(self, target: Surface, i: int) -> None:
        fighter, (width, height) = self._match.fighters[i], self.BAR
        x = target.get_width() // 2 - 62 - width if i == 0 else target.get_width() // 2 + 62
        frame = Rect(x, 34, width, height)
        pygame.draw.rect(target, (14, 14, 22), frame.inflate(8, 8), border_radius=6)
        pygame.draw.rect(target, (70, 26, 30), frame, border_radius=3)
        share = fighter.health / fighter.HEALTH
        for part, color in ((self._trail[i], HURT), (share, FULL if share > 0.3 else LOW)):
            length = round(width * part)
            if length:
                bar = Rect(x + (width - length if i == 0 else 0), frame.y, length, height)
                pygame.draw.rect(target, color, bar, border_radius=3)
                pygame.draw.rect(target, tuple(min(255, c + 38) for c in color), (bar.x, bar.y + 3, bar.w, 6), border_radius=3)
        side = "topleft" if i == 0 else "topright"
        edge = x if i == 0 else x + width
        draw_text(target, fighter.name.upper(), (edge, 68), 26, self._colors[i], side, True, True, True)
        if not self._match.rules.is_practice:
            for k in range(self._match.rules.wins):
                centre = (x + width - 14 - k * 30 if i == 0 else x + 14 + k * 30, 84)
                pygame.draw.circle(target, (14, 14, 22), centre, 12)
                pygame.draw.circle(target, GOLD if k < fighter.wins else (74, 74, 88), centre, 8)

    def _draw_clock(self, target: Surface) -> None:
        middle = target.get_width() // 2
        pygame.draw.circle(target, (14, 14, 22), (middle, 52), 45)
        pygame.draw.circle(target, GOLD, (middle, 52), 45, 3)
        if self._match.rules.is_practice:
            draw_text(target, "free", (middle, 52), 26, INK, "center", True)
            return
        seconds = self._match.seconds
        draw_text(target, str(seconds), (middle, 53), 48, HURT if seconds <= 10 else INK, "center", True)

    def _draw_combo(self, target: Surface, i: int) -> None:
        hits, damage, age = self._combo[i]
        side, x = ("topleft", 90) if i == 0 else ("topright", target.get_width() - 90)
        if hits and age < 1.1:
            draw_text(target, f"{hits} hits", (x, 176), 46, GOLD, side, True, True, True)
            draw_text(target, f"{damage} damage", (x, 226), 24, INK, side, True, True, True)
        if self._note[1] < 0.8 and self._note_by == i:
            draw_text(target, self._note[0], (x, 140), 30, HURT, side, True, True, True)

    def _word(self, text: str, size: int) -> Surface:
        key = text, size
        if key not in self._images:
            face = font(size, True, True)
            edge, inside, light = (face.render(text, True, c) for c in ((60, 14, 20), (255, 176, 52), (255, 238, 170)))
            image = Surface((edge.get_width() + 24, edge.get_height() + 24), pygame.SRCALPHA)
            for dx, dy in ((-5, 0), (5, 0), (0, -5), (0, 5), (-4, -4), (4, 4), (4, -4), (-4, 4), (8, 9)):
                image.blit(edge, (12 + dx, 12 + dy))
            image.blit(inside, (12, 12))
            image.blit(light, (12, 12), (0, 0, light.get_width(), light.get_height() // 2))
            self._images[key] = image
        return self._images[key]

    def _draw_call(self, target: Surface) -> None:
        if not self._call or self._age > self._life:
            return
        image = self._word(self._call, 124)
        grow = 1 + max(0.0, 0.16 - self._age) * 6
        if grow > 1.01:
            image = pygame.transform.smoothscale(image, (round(image.get_width() * grow), round(image.get_height() * grow)))
        fade = min(1.0, self._age / 0.1, (self._life - self._age) / 0.18)
        image.set_alpha(round(255 * max(0.0, fade)))
        target.blit(image, image.get_rect(center=(target.get_width() // 2, 610 if self._is_low else 290)))


def draw_hint(target: Surface, text: str) -> None:
    width = font(18).size(text)[0] + 40
    rect = Rect(0, 0, width, 34)
    rect.midbottom = target.get_width() // 2, target.get_height() - 14
    draw_panel(target, rect, 150)
    draw_text(target, text, rect.center, 18, MUTED, "center")
