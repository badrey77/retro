"""The displays of practice: list of moves, pressed buttons and frame data."""
from __future__ import annotations

from dataclasses import dataclass

import pygame
from pygame import Rect, Surface

from ..fight import Level, Match, Move, Style
from ..fight.training import FrameMeter, InputLog
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size
from .hud import GOLD

BUTTONS = {"P": (232, 84, 60), "K": (82, 146, 240), "G": (96, 190, 96)}
KINDS = {"startup": (90, 190, 110), "active": (236, 76, 66), "recovery": (74, 128, 224), "stun": (240, 196, 70), "guard": (150, 220, 240), "down": (150, 104, 70), "moves": (126, 128, 142), "": (44, 46, 58)}
HEIGHTS = {Level.HIGH: "high", Level.MID: "middle", Level.LOW: "low", Level.GROUND: "ground", Level.THROW: "throw"}
GOOD, BAD = (120, 220, 110), (255, 120, 100)


@dataclass
class Shown:
    """Kept while the program runs."""
    moves: bool = False
    buttons: bool = True
    frames: bool = True


def spaced(notation: str) -> str:
    return notation.replace("+", " + ")


def signed(value: int) -> str:
    return f"+{value}" if value > 0 else str(value)


def heights(moves: tuple[Move, ...]) -> str:
    """One word for one blow, letters for several."""
    return HEIGHTS[moves[0].level] if len(moves) == 1 else " ".join(HEIGHTS[m.level][0] for m in moves)


def draw_button(target: Surface, letter: str, centre: tuple[int, int], radius: int = 12) -> None:
    pygame.draw.circle(target, (14, 14, 22), centre, radius + 2)
    pygame.draw.circle(target, BUTTONS[letter], centre, radius)
    draw_text(target, letter, (centre[0], centre[1] + 1), round(radius * 1.45), INK, "center", True)


def draw_arrow(target: Surface, x: int, y: int, centre: tuple[int, int], size: int = 11) -> None:
    """Where the stick points on the screen; a dot for nowhere."""
    if not x and not y:
        pygame.draw.circle(target, MUTED, centre, 3)
        return
    way = pygame.Vector2(x, -y).normalize()
    side, middle = way.rotate(90), pygame.Vector2(centre)
    tip, neck, tail = middle + way * size, middle + way * 1, middle - way * size
    pygame.draw.polygon(target, INK, [tip, neck + side * size * 0.8, neck + side * size * 0.3, tail + side * size * 0.3, tail - side * size * 0.3, neck - side * size * 0.3, neck - side * size * 0.8])


class PracticeHud:
    def __init__(self, match: Match, log: InputLog, meter: FrameMeter, shown: Shown) -> None:
        self._match, self._log, self._meter, self.shown = match, log, meter, shown

    def draw(self, target: Surface, is_paused: bool = False) -> None:
        if self.shown.buttons:
            self._draw_buttons(target)
        if self.shown.frames and not is_paused:      # the menu lies there
            self._draw_frames(target)
        if self.shown.moves:
            self._draw_moves(target, self._match.fighters[0].style)

    # --- pressed buttons ---

    def _draw_buttons(self, target: Surface) -> None:
        entries = list(self._log.entries)[::-1]
        rect = Rect(12, 112, 142, 14 * 27 + 14)
        draw_panel(target, rect, 165)
        for i, (x, y, buttons, frames) in enumerate(entries[:14]):
            line = rect.y + 20 + i * 27
            draw_text(target, str(frames), (rect.x + 34, line), 15, GOLD if i == 0 else MUTED, "midright")
            draw_arrow(target, x, y, (rect.x + 52, line), 9)
            for k, letter in enumerate(buttons):
                draw_button(target, letter, (rect.x + 78 + k * 24, line), 9)

    # --- frame data ---

    def _draw_frames(self, target: Surface) -> None:
        meter, rect = self._meter, Rect(0, 0, 748, 124)
        rect.midbottom = target.get_width() // 2 - (79 if self.shown.moves else 0), target.get_height() - 54      # beside the list
        draw_panel(target, rect, 205)
        x, y = rect.x + 14, rect.y + 8
        if meter.move:
            self._draw_numbers(target, rect, meter)
        else:
            draw_text(target, "Frame data: use a move (60 frames are one second)", (x, y + 14), 19, MUTED)
        for row, (bar, name) in enumerate(zip(meter.bars, (f.name for f in self._match.fighters))):
            line = rect.y + 66 + row * 18
            draw_text(target, name, (x, line - 1 + (15 - fitting_size(name, 15, 66, False)) // 2), fitting_size(name, 15, 66, False), MUTED)
            for i in range(meter.BAR):
                kind = bar[i] if i < len(bar) else ""
                pygame.draw.rect(target, KINDS[kind], (x + 70 + i * 9, line, 8, 15))
        at = x + 70
        for kind, text in (("startup", "startup"), ("active", "hits"), ("recovery", "recovery"), ("stun", "hit"), ("guard", "guards"), ("down", "down")):
            pygame.draw.rect(target, KINDS[kind], (at, rect.bottom - 17, 10, 10))
            at = draw_text(target, text, (at + 14, rect.bottom - 20), 14, MUTED).right + 16

    @staticmethod
    def _draw_numbers(target: Surface, rect: Rect, meter: FrameMeter) -> None:
        move = meter.move
        if meter.advantage is not None:
            text, color = signed(meter.advantage), GOOD if meter.advantage > 0 else BAD if meter.advantage < 0 else INK
        else:
            text, color = ("knockdown", GOOD) if meter.is_down else ("", INK)
        cells = (("Move", move.name, INK, 176), ("Startup", str(move.startup), INK, 68), ("Hits for", str(move.active), INK, 68), ("Recovery", str(move.recovery), INK, 76), ("Height", HEIGHTS[move.level], INK, 72),
                 ("Result", meter.outcome, {"guarded": BAD, "missed": MUTED}.get(meter.outcome, GOOD), 80), ("Damage", str(meter.damage), INK, 68), ("Advantage", text, color, 110))
        x = rect.x + 14
        for title, value, tone, width in cells:
            draw_text(target, title, (x, rect.y + 8), 15, MUTED)
            draw_text(target, value, (x, rect.y + 28), fitting_size(value or " ", 22, width - 6, True), tone, bold=True)
            x += width

    # --- list of moves ---

    def _draw_moves(self, target: Surface, style: Style) -> None:
        count = sum(len(rows) + 1 for _, rows in style.sections)
        line = min(20, 566 // count)
        rect = Rect(target.get_width() - 312, 106, 300, count * line + 16)
        draw_panel(target, rect, 200)
        y = rect.y + 8
        now = self._meter.move
        for title, rows in style.sections:
            draw_text(target, title, (rect.x + 10, y + 1), 15, GOLD, bold=True)
            y += line
            for notation, moves in rows:
                is_now = now is moves[-1]
                if is_now:
                    pygame.draw.rect(target, (92, 70, 30), (rect.x + 5, y, rect.w - 10, line), border_radius=4)
                draw_text(target, moves[-1].name, (rect.x + 14, y + 1), 15, INK if is_now else MUTED)
                draw_text(target, spaced(notation), (rect.right - 10, y + 1), 15, INK, "topright")
                y += line
