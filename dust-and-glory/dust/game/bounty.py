"""Wanted posters: whoever has everything that is written there is the one. Others look nearly the same."""
from __future__ import annotations

from dataclasses import dataclass, replace
from random import Random

from .people import Role

HATS = {"black hat": (38, 34, 40), "brown hat": (124, 82, 50), "white hat": (232, 222, 200)}
SCARVES = {"red scarf": (200, 44, 40), "blue scarf": (60, 104, 178), "yellow scarf": (226, 182, 60)}
COATS = {"dark coat": (58, 56, 68), "green coat": (76, 112, 72), "red coat": (142, 54, 44)}
FACES = {"full beard": "full", "moustache": "short", "clean face": ""}
KINDS = HATS, SCARVES, COATS, FACES
NAMES = ("Jack Harlan", "Emmett Pike", "Cole Bannock", "Wade Tully", "Rufus Kane", "Ike Mercer", "Hank Dorsey", "Virgil Stroud", "Clem Foster")
CRIMES = ("for robbing the stage coach", "for cattle rustling", "for cheating at cards", "for blowing up the bank", "for stealing forty horses", "for burning down the hotel")


@dataclass(frozen=True)
class Look:
    """One word out of each kind."""
    words: tuple[str, str, str, str]

    @property
    def key(self) -> str:
        """The name of the outfit: dust/view/figure.py sews it."""
        return "look:" + "|".join(self.words)


@dataclass(frozen=True)
class Poster:
    name: str
    crime: str
    look: Look
    reward: int


def draw_posters(random: Random, count: int) -> list[Poster]:
    names, crimes = random.sample(NAMES, count), random.sample(CRIMES, count)
    return [Poster(names[i], crimes[i], Look(tuple(random.choice(list(kind)) for kind in KINDS)), 1000 * (i + 1)) for i in range(count)]


def others(random: Random, look: Look, count: int) -> list[Look]:
    """Everybody differs in one thing, or in two when all of these are taken."""
    near = [Look(look.words[:i] + (word,) + look.words[i + 1:]) for i, kind in enumerate(KINDS) for word in kind if word != look.words[i]]
    random.shuffle(near)
    return near[:count]


def crowd(random: Random, poster: Poster, roles: tuple[Role, ...]) -> tuple[Role, ...]:
    """Put the wanted one somewhere among people."""
    at, looks = random.randrange(len(roles)), others(random, poster.look, len(roles) - 1)
    return tuple(replace(role, outfit=poster.look.key, wanted=True, calm=False, is_friend=False, leave=None, name=poster.name) if i == at else replace(role, outfit=looks.pop().key) for i, role in enumerate(roles))
