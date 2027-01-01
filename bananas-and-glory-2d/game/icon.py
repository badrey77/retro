from __future__ import annotations

import numpy as np
import pygame

from gallery.things import badge


def paint_icon(size: int) -> pygame.Surface:
    """The monkey's face, and what it is after. Drawn with the same pen as everything else."""
    sprite = badge().bake(2.0).flat().body
    alpha = sprite[..., 3:]
    colors = np.concatenate((sprite[..., :3] / np.maximum(alpha, 1e-4), alpha), 2)
    image = pygame.image.frombytes((np.clip(colors, 0, 1) * 255).astype(np.uint8).tobytes(), sprite.shape[1::-1], "RGBA")
    return pygame.transform.smoothscale(image, (size, size))
