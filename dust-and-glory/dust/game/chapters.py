"""All chapters: what they are called, and the scripts of those that are new."""
from __future__ import annotations

from dataclasses import dataclass, replace
from random import Random

from . import bounty
from .bounty import Poster
from .people import Role
from .places import CAR_FLOOR, CAR_ROOF, TENDER, TOWER, WALKWAY
from .ride import Key
from .road import GHOST, MINE, RIVER, SIEGE
from .script import SCENES, SHOWDOWN_FOE, B, W, Scene, bad, good


@dataclass(frozen=True)
class Chapter:
    key: str
    title: str
    text: str
    scenes: tuple[Scene, ...] = ()
    foes: tuple[str, ...] = ()              # duels at the end; see duel.py
    won: str = "Well done"
    lost: str = "Not today"
    par: float = 1.0                        # how many points a good day brings, compared to Redwater
    posters: tuple[Poster, ...] = ()        # one for each scene
    is_mixed: bool = False                  # stages from everywhere, with cuts between them

    @property
    def number(self) -> int:
        return next((i for i, c in enumerate(CHAPTERS, 1) if c.key == self.key), 0)

    @property
    def stages(self) -> int:
        """Every shootout is one, and so are the duels at the end. The bounties are only written when they begin."""
        return (3 if self.key == "bounty" else len(self.scenes)) + bool(self.foes)

    @property
    def first(self) -> int:
        """The number of its first stage in the whole story."""
        return 1 + sum(c.stages for c in CHAPTERS[:self.number - 1])


F, R = CAR_FLOOR, CAR_ROOF


def rider(outfit: str, place, start, after: float = 0.0, aim: float = 2.8, **more) -> Role:
    return Role(outfit, place, start, "ride", after, aim, **more)


TRAIN = (
    Scene("The gold train", (
        Key(0.0, (15, 3.0, -62), (0, 2.4, -30), 40), Key(3.0, (14, 5.5, -20), (0, 2.2, -4), 52), Key(5.6, (11, 3.4, 22), (0, 2.6, 14), 54), Key(7.4, (8, 2.5, 38), (0, 3.6, 21), 44)), (
        (bad("red", (0.2, R, 24.0), (0.2, R, 15.0), aim=3.2, on_roof=True, out=1), bad("brown", (0.2, R, 18.5), (0.2, R, 8.0 + 6.5), after=1.0, aim=3.0, on_roof=True, out=1)),
        (rider("black", (4.6, 0, 20.0), (5.6, 0, -26), after=0.0, aim=2.8), bad("red", (0.2, R, 31.0), (0.2, R, 40.0), after=1.2, aim=2.8, on_roof=True, out=1), bad("brown", (0.2, R, 21.0), (0.2, R, 14.6), after=2.0, aim=2.8, on_roof=True, out=1)),
        (rider("red", (5.0, 0, 24.0), (6.5, 0, -22), aim=2.6), rider("brown", (3.4, 0, 14.0), (5.0, 0, -34), after=0.9, aim=2.6), bad("black", (0.2, R, 27.0), (0.2, R, 15.0), after=0.6, aim=2.6, on_roof=True, out=1))),
        place="train"),
    Scene("The passenger car", (
        Key(0.0, (8, 2.5, 38), (0, 3.6, 21), 44), Key(1.4, (5.0, 3.0, 31.5), (0, 2.8, 22), 58), Key(2.5, (1.9, 2.75, 29.0), (-0.6, 2.6, 20), 64), Key(3.5, (0.0, 2.72, 28.3), (0, 2.45, 16), 64), Key(4.4, (0.0, 2.72, 26.6), (0, 2.25, 14), 56)), (
        (good("lady", (-1.0, F, 23.6), None, how="sit"), good("banker", (1.0, F, 18.8), None, how="sit"), bad("red", (0.1, F, 17.8), (0.9, F, 18.3), "step", 0.4, 2.7), bad("brown", (1.0, F, 21.2), how="rise", after=1.5, aim=2.6)),
        (good("clerk", (0.15, F, 20.4), (0.0, F, 14.6), (0.0, F, 14.6), 0.1), bad("black", (-1.0, F, 18.8), how="rise", after=0.7, aim=2.6), bad("red", (0.0, F, 16.0), (0.0, F, 14.4), after=1.7, aim=2.6)),
        (good("conductor", (-0.18, F, 19.4), None, how="stand"), bad("black", (0.24, F, 19.0), None, "stand", aim=3.8, holds=True), bad("brown", (-1.0, F, 21.2), how="rise", after=1.6, aim=2.6), bad("red", (1.0, F, 16.4), how="rise", after=2.3, aim=2.6))),
        place="train"),
    Scene("Over the flat car", (
        Key(0.0, (0.0, 2.72, 26.6), (0, 2.25, 14), 56), Key(1.3, (0.0, 2.75, 18.0), (0, 2.6, 6), 60), Key(2.1, (0.0, 2.75, 13.2), (0, 3.4, 0), 62), Key(3.0, (0.0, 4.6, 12.9), (0, 3.2, -2), 60), Key(3.9, (0.0, 5.55, 15.0), (0, 2.5, 0), 44)), (
        (bad("red", (0.35, F, 7.6), (0.0, F, 0.4), aim=2.6), rider("brown", (4.2, 0, 5.0), (5.5, 0, 38), after=0.8, aim=2.7)),
        (rider("red", (-4.4, 0, 3.0), (-6.0, 0, 38), aim=2.6), bad("black", (0.0, R, -4.0), (0.0, R, -13.0), after=0.5, aim=2.6, on_roof=True, out=1), bad("brown", (-0.9, F, 8.2), how="rise", after=1.4, aim=2.5)),
        (rider("brown", (4.4, 0, 2.0), (6.0, 0, 38), aim=2.5), rider("black", (-3.8, 0, 6.0), (-6.0, 0, 40), after=0.5, aim=2.5), bad("red", (-0.6, F, 2.9), how="rise", after=1.0, aim=2.5), bad("red", (0.5, R, -5.5), (0.5, R, -13), after=1.6, aim=2.5, on_roof=True, out=-1))),
        place="train"),
    Scene("Iron Mary", (
        Key(0.0, (0.0, 5.55, 15.0), (0, 2.5, 0), 44), Key(1.2, (0.0, 4.9, 10.0), (0, 3.6, -6), 60), Key(2.3, (0.0, 4.7, 3.0), (0, 4.4, -10), 62), Key(3.4, (0.0, 5.3, -7.8), (0, 3.3, -18), 44)), (
        (rider("red", (4.4, 0, -17.5), (6.0, 0, 20), aim=2.5), rider("brown", (-4.2, 0, -18.5), (-6.0, 0, 22), after=0.6, aim=2.5)),
        (Role("mary", (0.0, TENDER, -17.7), None, "rise", 0.3, 2.9, health=7, gatling=True, name="Iron Mary"),)),
        place="train", hint="The Gatling gun needs time to turn. Hit her before the ring closes!"))

PRISON = (
    Scene("The cell block", (
        Key(0.0, (-4.3, 1.45, 28.9), (-1.5, 1.5, 28.0), 58), Key(2.2, (-3.9, 1.6, 28.5), (-1.5, 1.6, 28.0), 56), Key(3.4, (-2.0, 1.65, 28.2), (0.2, 1.6, 26), 60), Key(4.6, (0.0, 1.65, 28.2), (0, 1.45, 12), 52)), (
        (good("convict", (3.4, 0, 24.6), None, how="stand"), bad("guard", (1.2, 0, 20.8), (3.4, 0, 20.8), "step", 0.6, 3.0), bad("guard", (-0.6, 0, 14.5), (0.0, 0, 8.6), after=1.6, aim=2.9)),
        (good("convict", (-1.1, 0, 22.6), (-3.2, 0, 24.6), (-3.2, 0, 24.6), 0.4, "step"), bad("guard", (-1.3, 0, 17.2), (-3.4, 0, 17.2), "step", 0.8, 2.7), bad("guard", (1.45, 0, 13.3), how="rise", after=1.5, aim=2.6)),
        (bad("guard", (0.9, 0, 17.0), (0.0, 0, 8.6), after=0.0, aim=2.6), bad("guard", (-1.3, 0, 21.0), (-3.4, 0, 21.0), "step", 0.6, 2.5), bad("guard", (-1.35, 0, 9.9), how="rise", after=1.2, aim=2.5))),
        place="prison", light="night"),
    Scene("The yard", (
        Key(0.0, (0.0, 1.65, 28.2), (0, 1.45, 12), 52), Key(1.8, (0.0, 1.65, 15.0), (0, 1.5, 0), 58), Key(2.9, (0.0, 1.6, 6.4), (2, 2.5, -20), 62), Key(4.1, (-6.6, 1.62, 1.4), (2.6, 3.0, -20), 54)), (
        (bad("guard", (0.5, 0, -6.0), (12.0, 0, -3.0), aim=2.9), bad("guard", (-3.0, 0, -13.0), (-14.0, 0, -18.0), after=1.0, aim=2.9)),
        (bad("guard", (-11.5, TOWER, -26.6), (-12.6, TOWER, -28.2), "step", 0.0, 2.8, on_roof=True), bad("guard", (2.8, 0, -7.6), how="rise", after=0.6, aim=2.8), bad("guard", (3.9, 0, -14.8), (13.0, 0, -16.0), after=1.4, aim=2.7)),
        (bad("guard", (11.5, TOWER, -26.6), (12.6, TOWER, -28.2), "step", 0.0, 2.6, on_roof=True), bad("guard", (-3.6, 0, -15.4), how="rise", after=0.5, aim=2.6), good("convict", (-1.0, 0, -9.0), (-14.0, 0, -8.0), (14.0, 0, -6.0), 0.6), bad("guard", (-0.4, 0, -4.4), (13.0, 0, -8.0), after=1.8, aim=2.5))),
        place="prison", light="night", hint="Shoot the searchlights: in the dark the guards need longer to aim."),
    Scene("The gate", (
        Key(0.0, (-6.6, 1.62, 1.4), (2.6, 3.0, -20), 54), Key(1.4, (-4.6, 1.3, -4.5), (0, 2.0, -28), 58), Key(2.7, (-0.6, 1.5, -11.6), (0, 2.6, -32), 50)), (
        (bad("guard", (-4.6, WALKWAY, -31.2), (-8.4, WALKWAY, -31.2), aim=2.7, on_roof=True), bad("guard", (0.9, 0, -21.5), how="rise", after=0.6, aim=2.6), bad("guard", (4.6, WALKWAY, -31.2), (8.4, WALKWAY, -31.2), after=1.2, aim=2.6, on_roof=True)),
        (bad("guard", (5.6, 0, -24.9), how="rise", aim=2.5), bad("guard", (-5.4, 0, -25.3), how="rise", after=0.4, aim=2.5), bad("guard", (-3.0, 0, -22.6), (-14, 0, -20.0), after=0.9, aim=2.5), bad("guard", (3.4, WALKWAY, -31.2), (8.4, WALKWAY, -31.2), after=1.4, aim=2.5, on_roof=True))),
        place="prison", light="night", goal="gate", hint="The gate is locked. There is a red box in front of it..."),
    Scene("The road to the border", (
        Key(0.0, (9.0, 2.4, -9.0), (0, 1.4, 0), 50), Key(2.4, (5.5, 2.6, 0.5), (0, 1.6, 8), 52), Key(4.0, (0.0, 2.35, -0.6), (0, 1.5, 14), 52)), (
        (rider("guard", (-2.6, 0, 9.5), (-6, 0, 44), aim=2.8), rider("guard", (2.8, 0, 12.0), (6, 0, 48), after=0.8, aim=2.8)),
        (rider("guard", (0.2, 0, 13.0), (0, 0, 48), aim=2.6), rider("guard", (-4.4, 0, 10.0), (-9, 0, 46), after=0.5, aim=2.6), rider("guard", (4.6, 0, 10.5), (9, 0, 50), after=1.1, aim=2.6)),
        (rider("guard", (-5.0, 0, 13.0), (-9, 0, 46), aim=2.6), rider("warden", (1.0, 0, 9.0), (2, 0, 50), after=0.4, aim=2.6, health=6, spots=((-3.2, 0, 10.5), (3.6, 0, 8.0), (-0.6, 0, 12.0)), name="Warden Grimm"))),
        place="desert", light="dawn"))


def _calm(place, leave) -> Role:
    return Role("", place, None, "stand", 0.0, 7.5, is_friend=True, calm=True, leave=leave)


def hunt(random: Random) -> tuple[tuple[Scene, ...], tuple[Poster, ...]]:
    """Three posters, and people who look nearly like that. Different every time."""
    posters = bounty.draw_posters(random, 3)
    lines = (
        tuple(_calm(p, l) for p, l in (((-3.6, 0, 22.4), (-9.6, 0, 14.6)), ((-1.8, 0, 20.6), (-9.6, 0, 14.4)), ((0.1, 0, 21.4), (9.6, 0, 13.6)), ((2.0, 0, 20.4), (9.6, 0, 13.6)), ((3.4, 0, 23.0), (9.6, 0, 13.4)))),
        tuple(_calm(p, l) for p, l in (((-15.4, W, -17.0), (-22.8, W, -16.4)), ((-14.6, W, -19.2), (-22.8, W, -16.4)), ((-16.6, W, -20.9), (-23.0, W, -23.6)), ((-14.8, W, -22.3), (-23.0, W, -23.6)), ((-19.6, W, -22.95), (-23.0, W, -23.6)))),
        tuple(_calm(p, l) for p, l in (((-6.6, W, -21.8), (-9.4, 0, -28.6)), ((-6.8, W, -17.4), (-9.4, 0, -11.6)), ((-3.8, 0, -23.4), (-9.4, 0, -28.6)), ((-2.6, 0, -19.4), (9.4, 0, -13.6)), ((-4.2, 0, -16.2), (-9.4, 0, -11.6)), ((-6.8, B, -19.0), (-6.8, B, -26.0)), ((-6.8, B, -22.4), (-6.8, B, -26.0)))))
    gangs = (
        ((bad("red", (-3.0, 0, 16.4), (-9.6, 0, 14.4), aim=2.6), bad("brown", (6.7, B, 17.6), (8.6, B, 17.6), "step", 0.6, 2.6, on_roof=True), bad("black", (2.4, 0, 17.0), (9.6, 0, 13.6), after=1.2, aim=2.6)),),
        ((bad("black", (-20.95, 3.0, -18.0), (-23.4, 3.0, -18.0), "step", aim=2.5, on_roof=True), bad("brown", (-17.6, W, -25.7), how="rise", after=0.5, aim=2.5), bad("red", (-16.7, W, -17.9), how="rise", after=1.1, aim=2.5)),
         (bad("red", (-14.8, W, -20.4), (-22.8, W, -16.4), aim=2.4), bad("black", (-20.95, 3.0, -22.0), (-23.4, 3.0, -22.0), "step", 0.5, 2.4, on_roof=True), bad("brown", (-18.4, W, -25.7), how="rise", after=1.0, aim=2.4))),
        ((bad("red", (-3.0, 0, -16.0), (-9.4, 0, -11.6), aim=2.5), bad("brown", (-6.7, B, -23.6), (-8.4, B, -23.6), "step", 0.5, 2.5, on_roof=True), bad("black", (-2.4, 0, -24.0), (-9.4, 0, -28.6), after=1.0, aim=2.5)),
         (bad("black", (-6.7, B, -16.4), (-8.4, B, -16.4), "step", 0.0, 2.3, on_roof=True), bad("red", (-1.6, 0, -20.6), (-9.4, 0, -28.6), after=0.3, aim=2.4), bad("brown", (-6.4, W, -20.0), (-9.4, W, -20.0), after=0.8, aim=2.4))))
    rides = (
        (Key(0.0, (5.0, 6.5, 52), (0, 2, 14), 46), Key(3.0, (2.5, 3.0, 40), (0, 1.8, 20), 50), Key(5.0, (0, 1.65, 32), (0, 1.75, 20), 36)),
        (Key(0.0, (4.0, 1.7, -14.0), (-8, 2.4, -20), 56), Key(1.8, (-3.2, 1.75, -19.8), (-12, 1.75, -20), 60), Key(2.8, (-7.2, 1.8, -20), (-17, 1.75, -20), 62), Key(4.6, (-9.9, 1.95, -20), (-18, 1.95, -20.6), 54)),
        (Key(0.0, (4.6, 5.0, -34), (-6, 2.4, -20), 54), Key(2.6, (6.0, 2.6, -26), (-6, 2.2, -20), 54), Key(4.6, (5.2, 1.7, -20.4), (-6, 2.6, -20), 48)))
    hint = "Find the one on the poster. Alive is worth three times as much: wait until the gun is out, and hit the hand."
    scenes = tuple(Scene(f"Wanted: {poster.name}", ride, (bounty.crowd(random, poster, line), *gang), light="evening", hint=hint) for poster, ride, line, gang in zip(posters, rides, lines, gangs))
    return scenes, tuple(posters)


REDWATER = Chapter("redwater", "One day in Redwater", "Silas Crow and his gang have taken Redwater. You rode in alone this morning. Free the town, street by street, and meet Crow at noon.",
                   SCENES, (SHOWDOWN_FOE,), "Redwater is free", "Redwater is lost", 1.0)
CHAPTERS = (
    REDWATER,
    Chapter("train", "The gold train", "Crow had a ticket in his pocket. The gold of Redwater leaves on the next train, and Iron Mary sits on it with a Gatling gun. Catch that train.",
            TRAIN, (), "The gold goes home", "The train is gone", 0.8),
    Chapter("bounty", "Bounty hunter", "The gold is back, but three of the gang got away. They hide among honest people. Know the face before you fire: alive, they can talk.",
            (), (), "Three bounties paid", "They got away", 0.38),
    Chapter("mine", "The Silver Star Mine", "All three had sold their loot to the Silver Star. Nobody who goes down there with questions comes up again. You take a lamp and go down.",
            MINE, (), "The Silver Star is closed", "Lost in the dark", 0.8),
    Chapter("prison", "Escape from Fort Grimm", "The mine belonged to the judge. The same night he had you locked up in Fort Grimm. A friend left the cell open, and a gun.",
            PRISON, (), "Free at last", "Back to the cell", 0.95),
    Chapter("river", "The River Queen", "The judge is gone, on a paddle steamer full of card sharps and dynamite. The River Queen has a head start. You have a raft.",
            RIVER, (), "The River Queen is yours", "Down with the river", 0.7),
    Chapter("ghost", "Hollow Creek", "On the captain's map there is a town that no other map shows: Hollow Creek. They say that the dead shoot there. The judge went in, and a storm is coming.",
            GHOST, (), "No more ghosts", "One grave more", 0.7),
    Chapter("siege", "The siege of Redwater", "The ghosts were there to keep people away, while an army gathered behind the hills. Tonight it rides against Redwater. You have to be there first.",
            SIEGE, (), "Redwater stands", "Redwater burns", 0.8),
    Chapter("duels", "One against one", "The army has run, and the judge has talked. All the orders came from the Preacher. He has sent for the fastest guns in the west. They come one at a time, and he comes last.",
            (), ("pete", "moraine", "lopez", "ash", "preacher"), "The west is free", "Somebody was faster", 0.55))
STAGES = sum(c.stages for c in CHAPTERS)


def begin(key: str, random: Random | None = None) -> Chapter:
    chapter = next(m for m in CHAPTERS if m.key == key)
    if key == "bounty":
        scenes, posters = hunt(random or Random())
        return replace(chapter, scenes=scenes, posters=posters)
    return chapter
