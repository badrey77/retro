from __future__ import annotations

import pygame
from pygame import Surface


def paint_icon(size: int) -> Surface:
    """A road into the sun between palms."""
    art = Surface((512, 512), pygame.SRCALPHA)
    pygame.draw.rect(art, (30, 140, 214), (0, 0, 512, 512), border_radius=96)
    pygame.draw.circle(art, (255, 214, 72), (256, 250), 128)
    pygame.draw.rect(art, (28, 170, 200), (0, 280, 512, 100))
    pygame.draw.rect(art, (240, 208, 146), (0, 340, 512, 172), border_bottom_left_radius=96, border_bottom_right_radius=96)
    pygame.draw.polygon(art, (84, 88, 100), ((226, 280), (286, 280), (440, 512), (72, 512)))
    for y0, y1, w0, w1 in ((300, 330, 3, 5), (356, 404, 7, 11), (436, 500, 13, 18)):
        pygame.draw.polygon(art, (246, 246, 240), ((256 - w0, y0), (256 + w0, y0), (256 + w1, y1), (256 - w1, y1)))
    for x, top, side in ((96, 150, 1), (424, 180, -1)):
        pygame.draw.line(art, (110, 78, 54), (x, 400), (x + side * 14, top), 18)
        for dx, dy in ((-84, 10), (-60, -44), (0, -62), (60, -44), (84, 10)):
            tip = (x + side * 14 + dx, top + dy + 14)
            pygame.draw.polygon(art, (46, 150, 78), ((x + side * 14, top - 12), tip, (x + side * 14, top + 14)))
    return pygame.transform.smoothscale(art, (size, size))
