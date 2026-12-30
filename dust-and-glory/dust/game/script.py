"""The first day in Redwater, scene by scene: how the camera gets there, and who waits."""
from __future__ import annotations

from dataclasses import dataclass

from .missiles import Hazard
from .people import Role
from .ride import Key
from .town import ROOF

W, G, B = 0.25, 3.0, ROOF       # the walk and the floor of the saloon, its gallery, the porch roofs and balconies


@dataclass(frozen=True)
class Scene:
    title: str
    ride: tuple[Key, ...]
    waves: tuple[tuple[Role, ...], ...]
    place: str = "town"
    light: str = "noon"
    goal: str = ""                 # something that has to be blown up before it goes on
    hint: str = ""
    look: str = ""                 # "lamp", "sand", "storm": hard to see; "scope", "gatling": another gun
    hazards: tuple[tuple[Hazard, ...], ...] = ()       # for each wave


def bad(outfit: str, place, start=None, how: str = "run", after: float = 0.0, aim: float = 2.6, **more) -> Role:
    return Role(outfit, place, start, how, after, aim, **more)


def good(outfit: str, place, start, leave=None, after: float = 0.0, how: str = "run") -> Role:
    return Role(outfit, place, start, how, after, is_friend=True, leave=leave)


STREET = Scene("Main Street", (
    Key(0.0, (26, 24, 74), (0, 2, 0), 44), Key(3.2, (10, 13, 56), (0, 2, 6), 48), Key(5.6, (1.5, 3.4, 39), (0, 1.8, 12), 50), Key(7.0, (0, 1.65, 31), (0, 1.5, 14), 43)), (
    (bad("red", (-4.7, 0, 20.9), how="rise", aim=3.4), bad("brown", (3.4, 0, 17.0), (9.6, 0, 13.6), after=1.4, aim=3.0)),
    (bad("black", (6.7, B, 17.8), (8.6, B, 17.8), "step", aim=3.0, on_roof=True), good("lady", (-1.6, 0, 19.0), (-9.6, 0, 14.6), (9.6, 0, 13.5), 0.5), bad("brown", (-3.0, 0, 16.0), (-9.6, 0, 14.4), after=2.2)),
    (bad("red", (4.7, 0, 19.7), how="rise", aim=2.8), bad("black", (0.7, 0, 10.6), (4.4, 0, 9.0), after=0.7, aim=2.8), bad("brown", (-6.8, B, 17.2), (-8.6, B, 17.2), "step", 1.5, 2.6, on_roof=True)),
    (good("clerk", (2.4, 0, 18.4), (9.6, 0, 13.6), (-9.6, 0, 14.4)), bad("black", (-1.0, 0, 15.0), (-9.6, 0, 14.6), after=0.8, aim=2.6), bad("red", (6.7, B, 16.8), (8.6, B, 16.8), "step", 1.0, 2.6, on_roof=True), bad("brown", (-2.9, 0, 11.6), (-9.4, 0, 14.2), after=1.9, aim=2.6, kneels=True)),
))
BANK = Scene("Bank of Redwater", (
    Key(0.0, (0, 1.65, 31), (0, 1.5, 14), 43), Key(1.6, (0.4, 1.7, 24), (-3, 1.8, 8), 54), Key(2.9, (-0.4, 1.5, 11.4), (-7, 1.7, 6.6), 56), Key(3.8, (3.1, 1.12, 6.9), (-8, 1.6, 7.2), 47)), (
    (good("clerk", (-5.6, W, 7.9), (-7.7, W, 7.5), (-9.4, 0, 14.5), 0.2), bad("black", (-6.6, W, 6.6), (-7.7, W, 7.5), after=1.0, aim=2.7), bad("red", (-5.2, 0, 1.7), how="rise", after=1.8, aim=2.6)),
    (bad("brown", (-6.4, W, 9.2), (-7.7, W, 7.5), after=0.0, aim=2.6), bad("red", (-4.5, 0, 11.0), (-9.4, 0, 14.4), after=0.4, aim=2.6), bad("black", (-6.8, B, 4.6), (-8.6, B, 4.6), "step", 1.3, 2.4, on_roof=True)),
    (good("banker", (-5.55, W, 7.30), None, None, 0.0, "stand"), bad("black", (-6.05, W, 7.74), None, "stand", aim=4.2, holds=True), bad("brown", (-4.6, 0, 3.6), (-9.4, 0, 0.6), after=1.6, aim=2.8)),
    (bad("red", (-4.6, 0, 11.0), (-9.4, 0, 14.4), after=0.0, aim=2.3), bad("black", (-6.8, B, 10.4), (-8.6, B, 10.4), "step", 0.6, 2.4, on_roof=True), bad("brown", (-2.6, 0, 5.0), (-9.4, 0, 0.8), after=1.0, aim=2.4, kneels=True)),
))
BALCONY = Scene("Grand Hotel, first floor", (
    Key(0.0, (3.1, 1.12, 6.9), (-8, 1.6, 7.2), 47), Key(1.1, (1.0, 2.6, 6.4), (-7, 2.6, -1), 58), Key(2.4, (2.6, 6.4, 5.6), (-5, 3.0, -8), 58), Key(3.6, (6.35, 5.05, 2.4), (-4.6, 2.2, -10), 46)), (
    (bad("red", (-6.7, B, -4.4), (-8.7, B, -4.4), "step", aim=2.7, on_roof=True), bad("brown", (-1.2, 0, -5.4), (-9.4, 0, 0.4), after=0.8, aim=2.7), bad("black", (4.6, 0, -11.5), how="rise", after=1.6, aim=2.5)),
    (bad("black", (-6.7, B, -17.0), (-8.4, B, -17.0), "step", aim=2.6, on_roof=True), bad("red", (-2.4, 0, -6.9), (-9.4, 0, 0.6), after=0.3, aim=2.6, kneels=True), bad("brown", (0.6, 0, -10.9), how="rise", after=0.8, aim=2.6), good("clerk", (3.2, 0, -5.2), (9.4, 0, -2.6), (-9.4, 0, 0.4), 1.0)),
    (bad("brown", (-6.7, B, -7.8), (-8.7, B, -7.8), "step", aim=2.4, on_roof=True), bad("red", (1.9, 0, -15.0), how="rise", after=0.5, aim=2.4), bad("black", (-6.7, B, -14.6), (-8.4, B, -14.6), "step", 1.0, 2.4, on_roof=True), bad("red", (-3.8, 0, -13.4), (-9.4, 0, -11.6), after=1.5, aim=2.5)),
    (good("lady", (0.6, 0, -6.6), (-9.4, 0, 0.4), (9.4, 0, -2.4), 0.2), bad("black", (-2.6, 0, -8.0), (-9.4, 0, -11.5), after=0.4, aim=2.4), bad("brown", (-6.7, B, -20.4), (-8.4, B, -20.4), "step", 0.8, 2.4, on_roof=True), bad("red", (3.4, 0, -13.2), (9.4, 0, -13.6), after=1.2, aim=2.4)),
))
SALOON = Scene("The Saloon", (
    Key(0.0, (6.35, 5.05, 2.4), (-4.6, 2.2, -10), 46), Key(1.0, (4.4, 5.6, -3.0), (-5, 1.0, -17), 58), Key(2.2, (0.2, 1.7, -14.4), (-8, 1.7, -20), 60), Key(3.1, (-3.2, 1.75, -19.8), (-12, 1.75, -20), 60), Key(3.8, (-7.2, 1.8, -20), (-17, 1.75, -20), 62), Key(4.7, (-9.9, 1.95, -20), (-18, 2.0, -20.6), 56)), (
    (bad("brown", (-16.7, W, -17.9), how="rise", aim=2.8), good("lady", (-14.8, W, -19.4), (-22.8, W, -16.6), (-9.0, W, -14.2), 0.4), bad("red", (-17.6, W, -25.7), how="rise", after=1.4, aim=2.6)),
    (bad("black", (-20.95, G, -17.4), (-23.4, G, -17.4), "step", aim=2.6, on_roof=True), bad("red", (-19.3, W, -20.3), how="rise", after=0.4, aim=2.6), bad("brown", (-18.4, W, -25.7), how="rise", after=0.9, aim=2.5)),
    (bad("black", (-20.95, G, -22.6), (-23.4, G, -22.6), "step", aim=2.5, on_roof=True), bad("brown", (-17.0, W, -18.9), (-23.0, W, -16.4), after=0.3, aim=2.5), bad("red", (-18.2, W, -19.4), (-23.0, W, -23.6), after=0.6, aim=2.5), bad("black", (-16.2, W, -25.7), how="rise", after=1.4, aim=2.4)),
    (bad("red", (-14.6, W, -18.6), (-22.8, W, -16.4), after=0.0, aim=2.2), bad("brown", (-15.6, W, -22.0), (-23.0, W, -23.6), after=0.2, aim=2.4), bad("black", (-20.95, G, -20.0), (-23.4, G, -20.0), "step", 0.5, 2.4, on_roof=True), bad("red", (-16.6, W, -25.7), how="rise", after=0.9, aim=2.4)),
))
SCENES = STREET, BANK, BALCONY, SALOON
SHOWDOWN_FOE = "crow"
