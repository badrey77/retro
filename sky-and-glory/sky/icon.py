from __future__ import annotations

import pygame
from pygame import Surface


def paint_icon(size: int) -> Surface:
    """A fighter in front of the sun."""
    art = Surface((512, 512), pygame.SRCALPHA)
    pygame.draw.rect(art, (44, 116, 196), (0, 0, 512, 512), border_radius=96)
    pygame.draw.circle(art, (255, 214, 92), (256, 256), 176)
    pygame.draw.circle(art, (255, 236, 160), (256, 256), 132)
    dark, light = (40, 52, 44), (86, 98, 62)
    pygame.draw.ellipse(art, dark, (28, 196, 456, 104))
    pygame.draw.ellipse(art, light, (40, 200, 432, 78))
    pygame.draw.ellipse(art, dark, (216, 60, 80, 372))
    pygame.draw.ellipse(art, light, (226, 66, 60, 356))
    pygame.draw.ellipse(art, dark, (166, 382, 180, 50))
    pygame.draw.ellipse(art, light, (174, 385, 164, 38))
    pygame.draw.polygon(art, (34, 36, 40), ((228, 92), (284, 92), (256, 36)))
    pygame.draw.ellipse(art, (176, 214, 232), (238, 190, 36, 86))
    for x in (104, 408):
        for r, color in ((36, (30, 52, 120)), (15, (196, 44, 44))):
            pygame.draw.circle(art, color, (x, 240), r)
    return pygame.transform.smoothscale(art, (size, size))
