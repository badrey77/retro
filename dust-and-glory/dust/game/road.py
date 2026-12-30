"""The stages of the longer road: mine, river, Hollow Creek and the siege. Every stage has a rule of its own."""
from __future__ import annotations

from .far_places import DECK, FRAMES, LEDGE, UPPER
from .missiles import Hazard
from .people import Role
from .ride import Key
from .script import B, Scene, bad, good

D, U, L = DECK, UPPER, LEDGE


def miner(place, start=None, how: str = "run", after: float = 0.0, aim: float = 2.8, **more) -> Role:
    return Role(more.pop("outfit", "miner"), place, start, how, after, aim, **more)


def cart(outfit: str, place, after: float = 0.0, aim: float = 2.7, **more) -> Role:
    return Role(outfit, place, (place[0], 0, place[2] - 30), "ride", after, aim, mount="cart", **more)


def canoe(outfit: str, place, start, after: float = 0.0, aim: float = 2.8, **more) -> Role:
    return Role(outfit, place, start, "ride", after, aim, mount="canoe", **more)


def runner(start, place, after: float = 0.0, seconds: float = 5.0) -> Role:
    """With a torch. Must not arrive."""
    return Role("brown" if after % 1 else "red", place, start, "torch", after, seconds)


def charge(outfit: str, x: float, after: float, seconds: float = 4.6, to: float = 0.4) -> Role:
    return Role(outfit, (x * to, 0, 32.6), (x, 0, 84), "charge", after, seconds)


ledge_west = dict(how="step", on_roof=True, out=1)
ledge_east = dict(how="step", on_roof=True, out=-1)

MINE = (
    Scene("Lights out", (
        Key(0.0, (0.0, 2.2, 33.0), (0, 1.8, 20), 60), Key(2.6, (0.5, 1.8, 32.0), (-0.6, 1.6, 20), 56), Key(4.6, (0.0, 1.65, 30.6), (0, 1.45, 16), 44)), (
        (miner((-1.6, 0, 23.0), (-3.6, 0, 23.0), "step", 0.3, 3.4), miner((1.6, 0, 19.5), (3.6, 0, 19.5), "step", 1.6, 3.3)),
        (miner((0.3, 0, 13.4), (0.0, 0, 5.0), after=0.0, aim=3.2), miner((-1.6, 0, 16.0), (-3.6, 0, 16.0), "step", 0.9, 3.1), good("clerk", (0.6, 0, 21.2), (3.8, 0, 19.5), (-3.8, 0, 23.0), 1.6)),
        (miner((1.6, 0, 19.5), (3.6, 0, 19.5), "step", 0.0, 2.9), miner((-1.6, 0, 23.0), (-3.6, 0, 23.0), "step", 0.6, 2.9), miner((-0.6, 0, 12.6), (0.0, 0, 5.0), after=1.0, aim=3.0))),
        place="mine", light="mine", look="lamp", hint="It is dark down here. Your lamp shines where you aim."),
    Scene("The runaway cart", (
        Key(0.0, (4.4, 3.6, 5.5), (0, 1.2, -4), 58), Key(2.6, (2.6, 2.6, 4.6), (0, 1.5, -10), 58), Key(4.2, (0.0, 2.0, 1.0), (0, 1.6, -14), 52)), (
        (cart("miner", (-3.0, 0, -9.0), aim=3.0), cart("red", (3.0, 0, -12.0), after=1.2, aim=2.9)),
        (cart("miner", (3.0, 0, -8.0), aim=2.7), cart("brown", (-3.0, 0, -13.0), after=0.8, aim=2.7)),
        (cart("miner", (-3.0, 0, -7.6), aim=2.6), cart("red", (3.0, 0, -10.0), after=0.9, aim=2.7), cart("black", (0.0, 0, -15.0), after=2.2, aim=2.7))),
        place="shaft", light="shaft", hint="Shoot the switches before you reach them, or the cart takes the wrong track!",
        hazards=((Hazard("switch", (1.5, 2.3, -62), 2.2, 4.0, (1.5, 2.3, 0.5)),),
                 (Hazard("switch", (-1.5, 2.3, -62), 0.8, 3.8, (-1.5, 2.3, 0.5)), Hazard("switch", (1.5, 2.3, -62), 3.0, 3.6, (1.5, 2.3, 0.5))),
                 (Hazard("switch", (1.5, 2.3, -62), 0.8, 3.8, (1.5, 2.3, 0.5)), Hazard("switch", (-1.5, 2.3, -62), 4.0, 3.6, (-1.5, 2.3, 0.5))))),
    Scene("Falling rocks", (
        Key(0.0, (-7.0, 6.6, 6.0), (2, 1.5, -14), 60), Key(3.0, (-2.0, 3.0, 7.6), (0, 2.0, -12), 60), Key(4.4, (0.0, 1.75, 7.4), (0, 2.2, -12), 46)), (
        (miner((-3.3, 0, -6.6), None, "rise", 0.0, 2.8), miner((-8.9, L, -7.0), (-11.0, L, -7.0), after=0.8, **ledge_west), miner((2.9, 0, -7.7), None, "rise", 1.6, 2.7)),
        (miner((9.0, L, -14.0), (11.0, L, -14.0), throws="dynamite", **ledge_east), miner((0.6, 0, -14.6), None, "rise", 0.5, 2.7), miner((-2.0, 0, -10.0), (0, 0, -34), after=1.0, aim=2.7)),
        (miner((-8.9, L, -10.0), (-11.0, L, -10.0), throws="dynamite", **ledge_west), miner((9.0, L, -11.0), (11.0, L, -11.0), after=0.9, **ledge_east), miner((3.0, 0, -7.7), None, "rise", 2.0, 2.6), miner((1.8, 0, -16.0), (0, 0, -34), after=2.6, aim=2.7))),
        place="mine", light="cave", hint="The roof is coming down. Break the rocks, and shoot dynamite while it is still over there.",
        hazards=((Hazard("rock", (-2.4, 8.4, -13.0), 2.4, 2.2),), (Hazard("rock", (3.8, 8.4, -14.0), 1.2, 2.1), Hazard("rock", (-4.2, 8.4, -12.6), 3.6, 2.0)),
                 (Hazard("rock", (1.0, 8.4, -15.0), 1.4, 2.1), Hazard("rock", (-4.8, 8.4, -14.0), 5.0, 2.0)))),
    Scene("Big Otto", (
        Key(0.0, (0.0, 1.75, 7.4), (0, 2.2, -12), 46), Key(1.8, (0.5, 2.2, 7.0), (0, 2.6, -28), 40), Key(3.4, (0.0, 1.9, 8.6), (0, 2.0, -12), 46)), (
        (miner((-8.9, L, -9.0), (-11.0, L, -9.0), aim=2.6, **ledge_west), miner((9.0, L, -12.0), (11.0, L, -12.0), after=0.7, aim=2.6, **ledge_east)),
        (Role("otto", (0.0, 0, 0.6), (0.0, 0, -36.0), "drive", 0.4, 17.0, health=7, name="Big Otto", size=1.12), miner((-8.9, L, -9.0), (-11.0, L, -9.0), after=6.0, aim=3.2, **ledge_west), miner((9.0, L, -12.0), (11.0, L, -12.0), after=11.0, aim=3.2, **ledge_east))),
        place="mine", light="cave", hint="Iron all around. Only the valve that glows can be hit, and every hit throws the drill back."))

RIVER = (
    Scene("Dynamite on the river", (
        Key(0.0, (17, 7.0, -40), (0, 3.0, -24), 48), Key(3.2, (16, 5.0, -8), (0, 3.0, -16), 52), Key(5.6, (7.6, 2.8, 14.0), (0, 3.2, -10), 50), Key(7.0, (3.2, 1.95, 12.2), (0, 3.6, -13), 40)), (
        (bad("sailor", (-3.0, U, -14.2), None, "rise", 0.0, 2.8, throws="dynamite"), canoe("red", (-3.6, 0, 1.0), (-7, 0, -30), 1.4, 2.9)),
        (bad("sailor", (2.9, U, -14.2), None, "rise", 0.0, 2.6, throws="dynamite"), bad("brown", (0.6, U, -14.8), (0.6, U, -22.0), after=0.6, aim=2.7), canoe("brown", (-5.0, 0, -1.0), (-8, 0, -34), 1.0, 2.8)),
        (bad("sailor", (-3.0, U, -14.2), None, "rise", 0.0, 2.4, throws="dynamite"), bad("sailor", (2.9, U, -14.2), None, "rise", 0.9, 2.5, throws="dynamite"), canoe("black", (-3.0, 0, 2.0), (-7, 0, -30), 0.5, 2.7), canoe("red", (7.4, 0, 1.0), (9, 0, -30), 1.6, 2.7))),
        place="river", light="evening", hint="They throw dynamite. Shoot it in the air, best while it is still close to them."),
    Scene("Watch their hands", (
        Key(0.0, (3.2, 1.95, 12.2), (0, 3.6, -13), 40), Key(1.8, (6.4, 3.0, -2.0), (4.0, 2.6, -16), 58), Key(3.2, (4.6, 2.75, -11.6), (-1, 2.4, -14), 60), Key(4.4, (0.6, 2.7, -12.8), (0, 2.4, -20), 62), Key(5.6, (0.0, 2.75, -15.8), (0, 1.95, -22), 56), Key(6.6, (0.0, 2.75, -16.6), (0, 1.9, -22), 50)), (
        (bad("lopez", (-1.5, D, -21.5), None, "sit", 0.0, 4.4, sly=True), Role("banker", (-0.95, D, -22.8), None, "sit", calm=True, is_friend=True, leave=(-0.2, D, -39.0)), bad("gambler", (0.0, D, -23.3), None, "sit", 0.0, 6.6, sly=True),
         Role("clerk", (0.95, D, -22.8), None, "sit", calm=True, is_friend=True, leave=(0.2, D, -39.0)), bad("pete", (1.5, D, -21.5), None, "sit", 0.0, 8.8, sly=True)),
        (bad("sailor", (-2.4, D, -30.0), None, "rise", 0.0, 2.6), bad("gambler", (0.9, D, -26.4), (4.0, D, -26.4), after=0.5, aim=2.6), bad("sailor", (2.4, D, -32.0), None, "rise", 1.3, 2.5)),
        (good("lady", (0.4, D, -25.8), (-4.0, D, -26.2), (4.0, D, -26.2), 0.3), bad("gambler", (-2.0, D, -26.2), (-4.4, D, -26.2), after=0.7, aim=2.4), bad("sailor", (-1.4, D, -35.0), None, "rise", 0.2, 2.5), bad("black", (0.5, D, -36.0), (0.0, D, -43), after=1.4, aim=2.5))),
        place="river", light="evening", hint="Five sit at the table, and three of them cheat. Watch the hands: whoever reaches for a gun is one of them."),
    Scene("Captain Duval", (
        Key(0.0, (0.0, 2.75, -16.6), (0, 1.9, -22), 50), Key(1.6, (0.4, 2.7, -12.9), (1.4, 2.8, -20), 58), Key(3.2, (6.2, 4.6, -10.6), (1.0, 4.4, -22), 58), Key(4.8, (5.6, 7.6, -12.0), (0, 5.0, -28), 54), Key(6.4, (0.0, 6.1, -12.8), (0, 5.0, -32), 44)), (
        (bad("sailor", (-2.9, U, -22.0), None, "rise", 0.0, 2.6), bad("sailor", (2.6, U, -20.4), None, "rise", 0.7, 2.6), bad("black", (1.4, U, -29.0), (3.9, U, -34.0), after=1.4, aim=2.5)),
        (Role("duval", (0.0, U, -32.9), None, "rise", 0.3, 2.4, health=8, throws="ball", name="Captain Duval"), bad("sailor", (3.0, U, -27.6), None, "rise", 5.0, 3.0), bad("sailor", (-2.9, U, -22.0), None, "rise", 9.0, 3.0))),
        place="river", light="night", hint="His cannon needs time to load. Shoot the ball in the air, or hit him before he fires."))

GHOST = (
    Scene("Sandstorm", (
        Key(0.0, (3.0, 5.0, 46), (0, 2.0, 24), 52), Key(3.0, (1.0, 2.4, 38), (0, 1.8, 18), 54), Key(4.6, (0.0, 1.7, 33.0), (0, 1.6, 16), 46)), (
        (bad("red", (-2.4, 0, 20.0), (-8, 0, 24), aim=3.6), bad("brown", (4.4, 0, 18.6), None, "rise", 1.4, 3.4)),
        (bad("black", (2.0, 0, 17.0), (8, 0, 25), aim=3.2), bad("red", (-4.4, 0, 19.9), None, "rise", 0.7, 3.2), good("lady", (0.6, 0, 22.0), (-8, 0, 24), (8, 0, 25), 1.0)),
        (bad("brown", (-1.2, 0, 15.0), (-8, 0, 10.6), aim=3.0), bad("black", (3.4, 0, 21.4), (8, 0, 25), after=0.5, aim=3.0), bad("red", (0.9, 0, 18.0), (8, 0, 11), after=1.2, aim=2.9))),
        place="ghost", light="sand", look="sand", hint="The storm hides them. Look for shadows, and wait for the gusts to pass."),
    Scene("The graveyard", (
        Key(0.0, (0.0, 1.7, 33.0), (0, 1.6, 16), 46), Key(1.8, (-1.2, 2.0, 26.0), (-9, 1.8, 22), 56), Key(3.4, (-8.0, 2.8, 23.9), (-24, 1.6, 19), 58), Key(5.0, (-15.4, 2.8, 22.6), (-31, 1.0, 15), 56), Key(6.8, (-20.0, 1.7, 15.4), (-34, 1.2, 15), 54)), (
        tuple(Role("ghost", (x - 0.75, 0, z), None, "rise", after, 3.8, health=2, under="brown") for x, z, after in ((-27.0, 12.0, 0.2), (-32.0, 18.6, 1.8))),
        tuple(Role("ghost", (x - 0.75, 0, z), None, "rise", after, 3.6, health=2, under="red") for x, z, after in ((-28.5, 16.6, 0.0), (-31.5, 10.4, 1.0), (-36.4, 16.6, 2.4))),
        tuple(Role("ghost", (x - 0.75, 0, z), None, "rise", after, 3.5, health=2, under="black") for x, z, after in ((-27.4, 20.6, 0.0), (-32.6, 14.4, 0.9), (-27.0, 12.0, 2.0), (-35.6, 12.2, 3.2)))),
        place="ghost", light="storm", look="storm", hint="Only the lightning shows them. The first hit takes the sheet, the second one the bandit."),
    Scene("Professor Mirage", (
        Key(0.0, (-20.0, 1.7, 15.4), (-34, 1.2, 15), 54), Key(1.6, (-18.6, 2.6, 11.4), (-21, 2.6, -6), 58), Key(3.0, (-14.0, 2.9, 10.8), (0, 3.0, 2), 60), Key(4.6, (-4.4, 2.8, 8.4), (0, 3.4, -8), 60), Key(6.4, (0.0, 1.9, -4.6), (0, 2.2, -20), 58), Key(7.6, (0.0, 1.9, -9.6), (0, 2.4, -24), 58), Key(9.2, (0.0, 2.1, -12.4), (0, 2.1, -25), 42)), (
        (bad("gambler", (-3.0, 1.0, -23.4), (-8.4, 1.0, -23.4), aim=2.7), bad("gambler", (3.0, 1.0, -23.4), (8.4, 1.0, -23.4), after=0.7, aim=2.7)),
        (Role("mirage", FRAMES[3], None, "appear", 0.6, 3.6, health=6, spots=(FRAMES[0], FRAMES[4], FRAMES[2], FRAMES[1]), name="Professor Mirage"), *(Role("mirage", f, None, "glass", aim=3.6, glass=True) for f in FRAMES))),
        place="ghost", light="theatre", hint="Four are only mirror images: they hold the gun in the wrong hand. The real one shoots with his right."))

SIEGE = (
    Scene("Torches in the night", (
        Key(0.0, (12, 11, -6), (0, 1.0, 20), 54), Key(3.0, (6, 6.4, -4), (0, 1.2, 22), 54), Key(4.8, (0.0, 3.1, 2.4), (0, 0.9, 24), 44)), (
        (runner((2.0, 0, 48), (5.4, 0, 21.0), 0.0, 6.2), runner((-3.0, 0, 48), (-5.4, 0, 21.5), 1.5, 6.0)),
        (runner((-5.0, 0, 48), (-5.4, 0, 21.5), 0.0, 5.4), runner((4.0, 0, 48), (5.4, 0, 20.5), 1.0, 5.4), bad("black", (6.6, B, 18.4), (8.6, B, 18.4), "step", 1.4, 2.8, on_roof=True), runner((0.0, 0, 50), (-5.4, 0, 18.0), 2.5, 5.2)),
        (runner((5.0, 0, 48), (5.4, 0, 21.0), 0.0, 4.9), runner((-2.0, 0, 48), (-5.4, 0, 21.5), 0.6, 4.9), good("clerk", (0.4, 0, 20.0), (-9.6, 0, 14.4), (9.6, 0, 13.6), 1.0), runner((1.0, 0, 50), (5.4, 0, 18.4), 1.9, 4.8), bad("black", (-6.6, B, 18.8), (-8.6, B, 18.8), "step", 2.2, 2.7, on_roof=True), runner((-6.0, 0, 48), (-5.4, 0, 18.0), 3.1, 4.7))),
        place="siege", light="night", hint="They want to burn the town. Nobody with a torch may reach a house!"),
    Scene("The church tower", (
        Key(0.0, (14, 5.0, -36), (0, 9.0, -56), 50), Key(2.8, (5, 12.0, -44), (0, 10.0, -54), 52), Key(6.0, (0.0, 13.0, -51.0), (0, 0.5, -4), 46)), (
        (bad("red", (-3.0, 0, -6.0), (-9.4, 0, -11.6), aim=6.4), bad("brown", (6.6, B, 4.0), (8.6, B, 4.0), "step", 1.4, 6.4, on_roof=True)),
        (bad("black", (-6.7, B, -7.0), (-8.6, B, -7.0), "step", 0.0, 5.8, on_roof=True), good("lady", (0.4, 0, -10.0), (9.4, 0, -13.6), (-9.4, 0, -11.6), 0.4), bad("red", (4.2, 0, -12.2), None, "rise", 0.8, 5.8), bad("brown", (-1.0, 0, 14.0), (9.6, 0, 13.6), after=1.6, aim=6.4)),
        (bad("black", (-6.7, B, -17.0), (-8.4, B, -17.0), "step", 0.0, 5.2, on_roof=True), bad("red", (3.0, 0, 6.2), None, "rise", 0.6, 5.8), bad("brown", (-4.4, 0, -9.8), None, "rise", 1.6, 5.8), good("clerk", (2.4, 0, 0.0), (9.4, 0, -2.6), (-9.4, 0, 0.4), 1.0), bad("red", (6.6, B, 9.0), (8.6, B, 9.0), "step", 2.6, 6.0, on_roof=True))),
        place="siege", light="dawn", look="scope", hint="A rifle with a scope. Marks at the edge show where somebody aims at you."),
    Scene("The last stand", (
        Key(0.0, (0.0, 13.0, -51.0), (0, 0.5, -4), 46), Key(2.4, (0.0, 11.0, -24.0), (0, 1.0, 20), 54), Key(4.6, (0.0, 7.4, 8.0), (0, 1.0, 48), 58), Key(6.4, (0.0, 2.3, 29.4), (0, 1.5, 56), 50)), (
        tuple(charge(("red", "brown", "black")[i % 3], x, i * 0.60, 5.0) for i, x in enumerate((-6, 7, 0, -12, 12, 4, -3, 9))),
        tuple(charge(("brown", "red", "black")[i % 3], x, i * 0.42, 4.5) for i, x in enumerate((9, -9, 2, -3, 14, -14, 6, -6, 0, 11, -11))),
        tuple(charge(("black", "red", "brown")[i % 3], x, i * 0.34, 4.1) for i, x in enumerate((0, -7, 7, -13, 13, 3, -3, 10, -10, 5, -5, 15, -15, 1, 8)))),
        place="siege", light="dawn", look="gatling", hint="Now it is your Gatling gun. Hold the trigger, but let it cool before it glows."))
