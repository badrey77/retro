"""Pictures of drivers: drawn helmets, or a photo of their own."""
from __future__ import annotations

import io
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import pygame
from pygame import Rect, Surface

from ..profiles import Profile
from .sprites import shade
from .ui import INK, draw_text
from .icons import draw_money

# background, helmet, stripe, visor, pattern
AVATARS = (
    ((52, 74, 110), (214, 40, 48), (248, 248, 244), (40, 52, 70), "stripe"),
    ((108, 70, 40), (236, 180, 40), (34, 38, 46), (60, 90, 120), "halves"),
    ((36, 88, 84), (240, 240, 240), (32, 164, 172), (30, 34, 44), "chevron"),
    ((84, 52, 104), (60, 66, 80), (236, 110, 160), (236, 150, 60), "stripe"),
    ((44, 92, 58), (54, 168, 106), (255, 232, 130), (30, 40, 52), "dots"),
    ((120, 52, 48), (52, 128, 214), (248, 248, 244), (250, 190, 70), "chevron"),
    ((48, 52, 64), (236, 116, 40), (52, 40, 90), (90, 200, 220), "halves"),
    ((92, 98, 112), (150, 86, 196), (190, 240, 120), (28, 30, 40), "dots"),
)


@dataclass(frozen=True)
class HelmetStyle:
    shell: tuple[int, int, int]
    stripe: tuple[int, int, int] = (248, 248, 244)
    visor: tuple[int, int, int] = (40, 52, 70)
    pattern: str = "stripe"


def avatar_helmet(index: int) -> HelmetStyle:
    return HelmetStyle(*AVATARS[index % len(AVATARS)][1:])


def paint_helmet(style: HelmetStyle) -> Surface:
    """Cut out, without a background."""
    return AvatarPainter().paint_helmet(style).subsurface((70, 40, 260, 295))


class AvatarPainter:
    SIDE = 400

    def paint(self, index: int) -> Surface:
        style = avatar_helmet(index)
        art = Surface((self.SIDE, self.SIDE), pygame.SRCALPHA)
        art.fill(AVATARS[index % len(AVATARS)][0])
        pygame.draw.ellipse(art, shade(style.shell, 0.55), (40, 318, 320, 200))           # shoulders
        pygame.draw.rect(art, shade(style.shell, 0.4), (140, 290, 120, 60), border_radius=20)
        art.blit(self.paint_helmet(style), (0, 0))
        return art

    def paint_helmet(self, style: HelmetStyle) -> Surface:
        helmet, visor = style.shell, style.visor
        art = Surface((self.SIDE, self.SIDE), pygame.SRCALPHA)
        shell = Rect(80, 50, 240, 275)
        design = Surface(art.get_size(), pygame.SRCALPHA)
        design.fill(helmet)
        self._decorate(design, style.pattern, style.stripe)
        pygame.draw.rect(design, shade(helmet, 0.72), (0, 262, 400, 80))             # chin guard
        mask = Surface(art.get_size(), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), shell, border_top_left_radius=118, border_top_right_radius=118,
                         border_bottom_left_radius=70, border_bottom_right_radius=70)
        design.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        art.blit(design, (0, 0))
        window = Rect(98, 152, 204, 92)
        pygame.draw.rect(art, (20, 22, 28), window.inflate(16, 16), border_radius=44)
        pygame.draw.rect(art, visor, window, border_radius=38)
        shine = [(134, 160), (182, 160), (152, 236), (112, 236)]
        pygame.draw.polygon(art, shade(visor, 1.45), shine)
        for x in (160, 190, 220):
            pygame.draw.rect(art, (20, 22, 28), (x, 284, 18, 8), border_radius=4)
        return art

    @staticmethod
    def _decorate(design: Surface, pattern: str, color) -> None:
        if pattern == "stripe":
            pygame.draw.rect(design, color, (176, 0, 48, 300))
        elif pattern == "halves":
            pygame.draw.rect(design, color, (200, 0, 200, 300))
        elif pattern == "chevron":
            for y in (40, 96):
                pygame.draw.polygon(design, color, [(60, y + 60), (200, y), (340, y + 60), (340, y + 88), (200, y + 28), (60, y + 88)])
        else:
            for x, y in ((130, 110), (200, 84), (270, 110), (165, 132), (235, 132), (105, 260), (295, 260)):
                pygame.draw.circle(design, color, (x, y), 15)


class PhotoLoader:
    """Turns any picture file into a small square one."""

    SIDE = 256

    @classmethod
    def load(cls, path: Path | str) -> bytes | None:
        """PNG data, or None if the file is not a picture."""
        try:
            image = pygame.image.load(str(path))
            side = min(image.get_size())
            square = Surface((side, side), pygame.SRCALPHA)
            square.blit(image, ((side - image.get_width()) // 2, (side - image.get_height()) // 2))
            data = io.BytesIO()
            pygame.image.save(pygame.transform.smoothscale(square, (cls.SIDE, cls.SIDE)), data, "photo.png")
            return data.getvalue()
        except (pygame.error, OSError, ValueError):
            return None


@lru_cache(maxsize=64)
def _portrait(avatar: int, photo: bytes | None, side: int) -> Surface:
    art = None
    if photo:
        try:
            art = pygame.image.load(io.BytesIO(photo), "photo.png").convert_alpha()
        except pygame.error:
            pass    # damaged: show the avatar instead
    art = art or AvatarPainter().paint(avatar)
    image = pygame.transform.smoothscale(art, (side, side))
    mask = Surface((side, side), pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=side // 7)
    image.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return image


def draw_portrait(target: Surface, avatar: int, photo: bytes | None, rect: Rect) -> None:
    target.blit(_portrait(avatar, photo, rect.w), rect)


def draw_badge(target: Surface, profile: Profile) -> None:
    """Who is playing and what they can spend, in the top right corner."""
    draw_portrait(target, profile.avatar, profile.photo, Rect(1176, 36, 64, 64))
    draw_text(target, profile.name, (1160, 38), 24, INK, "topright", True)
    draw_money(target, profile.wallet.balance, (1160, 86), 22, anchor="midright")
