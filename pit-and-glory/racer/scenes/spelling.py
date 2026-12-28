"""Writing without a keyboard: change the last letter, add one or take one away."""
from __future__ import annotations

import pygame

ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
KEYS = (pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_INSERT)


def spell(text: str, key: int, limit: int, extra: str = "") -> str:
    """Page Up and Page Down go through the alphabet, Insert adds a letter."""
    letters = ALPHABET + extra
    if key == pygame.K_INSERT or not text:
        return text + _fitting("a", text) if len(text) < limit else text
    last = text[-1].lower()
    index = letters.index(last) if last in letters else 0
    step = 1 if key == pygame.K_PAGEDOWN else -1
    return text[:-1] + _fitting(letters[(index + step) % len(letters)], text[:-1])


def _fitting(letter: str, before: str) -> str:
    """Words start with a capital."""
    return letter.upper() if not before or before[-1] == " " else letter
