"""The display of the car radio."""
from __future__ import annotations

import math

import pygame
from pygame import Rect, Surface

from ..radio import STATIONS, Receiver
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size, text_width

SIZE = 480, 92
LOW, HIGH = 88.0, 109.0


def draw_dial(target: Surface, radio: Receiver, center: tuple[int, int], time: float) -> None:
    """The scale with its needle, the station, and the song."""
    if radio.shown_for <= 0:
        return
    shown = min(1.0, radio.shown_for / 0.25, (radio.SHOWN - radio.shown_for) / 0.12 + 0.2)
    art = Surface(SIZE, pygame.SRCALPHA)
    box, station = art.get_rect(), radio.station
    color = station.color if radio.is_on else MUTED
    draw_panel(art, box, 238)
    pygame.draw.rect(art, color, box, 3, border_radius=10)
    left, right, y = 22, box.right - 22, 20
    for tenth in range(int(LOW), int(HIGH) + 1):
        x = left + (right - left) * (tenth - LOW) / (HIGH - LOW)
        pygame.draw.line(art, (92, 100, 116), (x, y - (6 if tenth % 5 == 0 else 3)), (x, y + (6 if tenth % 5 == 0 else 3)), 2)
    for other in STATIONS:
        x = left + (right - left) * (other.frequency - LOW) / (HIGH - LOW)
        pygame.draw.circle(art, other.color, (x, y), 5 if other is station else 4)
    x = left + (right - left) * (radio.needle - LOW) / (HIGH - LOW)
    pygame.draw.line(art, (255, 70, 56), (x, 8), (x, 32), 3)
    if not radio.is_on:
        draw_text(art, "Radio off", (box.centerx, 60), 28, MUTED, "center", True, True)
    else:
        for i in range(5):    # dancing bars
            tall = 7 + 24 * abs(math.sin(time * (5.1 + i * 1.3) + i * 1.9))
            pygame.draw.rect(art, color, (22 + i * 9, 80 - tall, 6, tall))
        draw_text(art, station.name, (80, 36), 25, color, bold=True, italic=True)
        draw_text(art, f"{station.frequency:.1f}", (94 + text_width(station.name, 25, True), 41), 19, INK, bold=True)
        draw_text(art, station.style, (right, 42), 17, MUTED, "topright")
        line = f"{radio.song.title}  \u00b7  {radio.song.artist}"
        draw_text(art, line, (80, 66), fitting_size(line, 18, right - 80), INK)
    if shown < 1:
        art.set_alpha(int(255 * shown))
    target.blit(art, art.get_rect(center=center))
