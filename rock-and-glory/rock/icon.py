from __future__ import annotations

import pygame
from pygame import Surface


def paint_icon(size: int) -> Surface:
    """A drum from above, and two crossed sticks."""
    art = Surface((512, 512), pygame.SRCALPHA)
    pygame.draw.rect(art, (30, 18, 52), (0, 0, 512, 512), border_radius=96)
    pygame.draw.circle(art, (255, 66, 88), (256, 256), 212)
    pygame.draw.circle(art, (214, 218, 230), (256, 256), 188)
    pygame.draw.circle(art, (246, 242, 232), (256, 256), 168)
    pygame.draw.circle(art, (222, 216, 204), (256, 256), 92)
    for a, b in (((92, 440), (392, 96)), ((420, 440), (120, 96))):
        pygame.draw.line(art, (92, 52, 24), a, b, 44)
        pygame.draw.line(art, (232, 176, 98), a, b, 28)
        pygame.draw.circle(art, (92, 52, 24), b, 30)
        pygame.draw.circle(art, (232, 176, 98), b, 22)
    return pygame.transform.smoothscale(art, (size, size))
