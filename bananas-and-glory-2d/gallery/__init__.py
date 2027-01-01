"""All drawings. THEMES and make_cast() are what the engine shows; DRAWINGS is what tools.sheet can put on a page."""
from __future__ import annotations

from functools import lru_cache

from art import Pen, Rig
from engine.theme import Cast, Theme

from . import animals, cave, jungle, monkey, things

THEMES = {"jungle": jungle.make_theme, "cave": cave.make_theme}
RIGS = {"monkey": monkey.make_monkey, "snake": animals.make_snake, "boar": animals.make_boar, "bat": animals.make_bat, "toucan": animals.make_toucan, "frog": animals.make_frog,
        "spider": animals.make_spider, "snail": animals.make_snail}
DRAWINGS: dict[str, object] = {**RIGS, **things.DRAWINGS, **jungle.DRAWINGS, **cave.DRAWINGS}
LETTERS = {"s": "snake", "B": "boar", "f": "bat", "t": "toucan", "j": "frog", "w": "spider", "k": "snail"}


@lru_cache(maxsize=None)
def make_cast() -> Cast:
    return Cast({"monkey": RIGS["monkey"](), **{letter: RIGS[name]() for letter, name in LETTERS.items()}}, {k: draw().bake(d) for k, (draw, d) in things.FOR_ENGINE.items()})


@lru_cache(maxsize=None)
def make_theme(name: str) -> Theme:
    return THEMES[name]()
