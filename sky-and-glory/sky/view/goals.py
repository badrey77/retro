"""The window with the objectives, at the left edge. It slides away when it is not wanted."""
from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..flight import Battle, Objective, State
from ..ui import INK, MUTED, PANEL, draw_text, wrapped

GOLD, GOOD, BAD = (255, 214, 72), (130, 224, 140), (255, 112, 92)


def draw_state(target: Surface, centre: tuple[float, float], state: State, r: int = 8) -> None:
    """An empty box, a tick or a cross."""
    x, y = centre
    color = {State.OPEN: MUTED, State.DONE: GOOD, State.FAILED: BAD}[state]
    pygame.draw.rect(target, color, (x - r, y - r, 2 * r, 2 * r), 2, border_radius=3)
    if state is State.DONE:
        pygame.draw.lines(target, color, False, ((x - r * 0.55, y), (x - r * 0.1, y + r * 0.45), (x + r * 0.6, y - r * 0.5)), 3)
    elif state is State.FAILED:
        d = r * 0.45
        pygame.draw.line(target, color, (x - d, y - d), (x + d, y + d), 3)
        pygame.draw.line(target, color, (x + d, y - d), (x - d, y + d), 3)


class GoalWindow:
    LEFT, TOP, WIDTH = 24, 122, 230

    def __init__(self, battle: Battle, is_open: bool) -> None:
        self._battle, self.is_open = battle, is_open
        self._shown = 1.0 if is_open else 0.0
        self._flash: dict[int, float] = {}
        self._lines = [wrapped(o.goal.text, 15, self.WIDTH - 48) for o in battle.objectives]

    def toggle(self) -> bool:
        self.is_open = not self.is_open
        return self.is_open

    def flash(self, objective: Objective) -> None:
        self._flash[id(objective)] = 2.5

    def update(self, dt: float) -> None:
        self._shown = min(1.0, self._shown + dt * 5) if self.is_open else max(0.0, self._shown - dt * 5)
        self._flash = {key: left - dt for key, left in self._flash.items() if left > dt}

    def draw(self, target: Surface, key: str) -> None:
        if self._shown < 0.02:
            tab = Rect(0, self.TOP, 30, 34)
            pygame.draw.rect(target, (*PANEL, 175), tab, border_top_right_radius=8, border_bottom_right_radius=8)
            draw_text(target, key[:2], tab.center, 17, GOLD, "center", bold=True)
            return
        height = 36 + sum(len(lines) * 18 + 24 for lines in self._lines) + 34
        image = Surface((self.WIDTH, height), pygame.SRCALPHA)
        pygame.draw.rect(image, (*PANEL, 185), image.get_rect(), border_radius=10)
        draw_text(image, "MAIN OBJECTIVE", (14, 10), 14, GOLD, bold=True)
        y = 32
        for index, (objective, lines) in enumerate(zip(self._battle.objectives, self._lines)):
            if index == 1:
                draw_text(image, "OPTIONAL", (14, y + 2), 14, GOLD, bold=True)
                y += 24
            if id(objective) in self._flash and int(self._flash[id(objective)] * 5) % 2:
                pygame.draw.rect(image, (*(GOOD if objective.state is State.DONE else BAD), 70), (6, y - 3, self.WIDTH - 12, len(lines) * 18 + 20), border_radius=6)
            draw_state(image, (22, y + 9), objective.state)
            color = INK if objective.state is State.OPEN else GOOD if objective.state is State.DONE else MUTED
            for line in lines:
                draw_text(image, line, (38, y), 15, color)
                y += 18
            progress = {State.OPEN: objective.progress, State.DONE: "Done", State.FAILED: "Failed"}[objective.state]
            draw_text(image, progress, (38, y), 14, GOLD if objective.state is State.OPEN else color, bold=True)
            y += 24
        draw_text(image, f"{key}: hide", (self.WIDTH - 12, 10), 13, MUTED, "topright")
        image = image.subsurface((0, 0, self.WIDTH, min(height, y + 4)))
        target.blit(image, (self.LEFT - (1 - self._shown) * (self.WIDTH + self.LEFT), self.TOP))
