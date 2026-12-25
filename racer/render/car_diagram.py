from __future__ import annotations

import pygame
from pygame import Rect, Surface

from ..entities.condition import CarCondition, PartState
from .ui import DARK, INK, MUTED, draw_panel, draw_text

STATE_COLORS = {PartState.GOOD: (84, 196, 110), PartState.WORN: (255, 160, 50), PartState.DAMAGED: (240, 62, 52)}


class CarDiagram:
    """A plan view of the car, nose up, with every part in the colour of its state."""

    SIZE = (236, 236)

    def draw(self, target: Surface, topleft: tuple[int, int], condition: CarCondition) -> None:
        panel = Rect(topleft, self.SIZE)
        draw_panel(target, panel, 215)
        self._draw_car(target, panel.x + 14, panel.y + 14, condition)
        for i, part in enumerate(condition.parts):
            y = panel.y + 16 + i * 32
            color = STATE_COLORS[part.state]
            draw_text(target, part.label, (panel.x + 122, y), 16, INK)
            bar = Rect(panel.x + 122, y + 20, 100, 5)
            pygame.draw.rect(target, (64, 70, 80), bar, border_radius=2)
            bar.w = max(2, int(bar.w * part.health))
            pygame.draw.rect(target, color, bar, border_radius=2)
        self._draw_temperature(target, Rect(panel.x + 14, panel.bottom - 24, 208, 10), condition)

    @staticmethod
    def _draw_car(target: Surface, x: int, y: int, condition: CarCondition) -> None:
        def color(part) -> tuple[int, int, int]:
            return STATE_COLORS[part.state]

        def box(part_color, left, top, width, height, radius=0) -> None:
            pygame.draw.rect(target, part_color, (x + left, y + top, width, height), border_radius=radius)
            pygame.draw.rect(target, DARK, (x + left, y + top, width, height), 2, border_radius=radius)

        for top in (36, 122):
            box(color(condition.suspension), 12, top + 11, 70, 8, 3)            # axles and arms
        box(color(condition.bodywork), 23, 2, 48, 166, 16)
        for top in (36, 122):
            box(color(condition.suspension), 13, top + 11, 12, 8, 2)
            box(color(condition.suspension), 69, top + 11, 12, 8, 2)
            for left in (0, 80):
                box(color(condition.tyres), left, top, 14, 32, 4)
            for left in (15, 72):
                box(color(condition.brakes), left, top + 5, 7, 20, 2)
        box((38, 46, 58), 30, 66, 34, 60, 9)                                     # cabin
        box(color(condition.engine), 31, 20, 32, 34, 5)
        for line in range(3):
            pygame.draw.line(target, DARK, (x + 37, y + 29 + line * 8), (x + 56, y + 29 + line * 8), 2)

    @staticmethod
    def _draw_temperature(target: Surface, bar: Rect, condition: CarCondition) -> None:
        engine = condition.engine
        limit = engine.OVERHEATS_AT
        hot = STATE_COLORS[PartState.DAMAGED if engine.is_overheating else
                           PartState.WORN if engine.temperature > limit - 0.12 else PartState.GOOD]
        draw_text(target, "Overheating" if engine.is_overheating else "Engine heat", (bar.x, bar.y - 22), 15,
                  hot if engine.is_overheating else MUTED)
        pygame.draw.rect(target, (64, 70, 80), bar, border_radius=4)
        filled = Rect(bar.x, bar.y, int(bar.w * min(1.0, engine.temperature)), bar.h)
        pygame.draw.rect(target, hot, filled, border_radius=4)
        mark = bar.x + int(bar.w * limit)
        pygame.draw.line(target, INK, (mark, bar.y - 3), (mark, bar.bottom + 2), 2)
