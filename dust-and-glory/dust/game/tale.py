"""The scenes between the chapters: who stands where, what they do, and what they say."""
from __future__ import annotations

import math
from dataclasses import dataclass

from pygame import Vector3

from . import poses as p
from .far_places import DECK, UPPER
from .people import Person, Role, State
from .places import TENDER
from .ride import Key
from .skeleton import Pose, blend
from .space import flat

At = tuple[float, float, float]
YOU, BELLE, JUDGE = "You", "Belle Carter", "Judge Holloway"


@dataclass(frozen=True)
class Cast:
    """does: stand, walk, run, ride, aim, cards, up (hands), knees, lie, cheer, drive."""
    name: str
    outfit: str
    place: At
    does: str = "stand"
    to: At | None = None        # for those who walk, run or ride
    look: At | None = None      # to whom somebody turns; else into the camera
    after: float = 0.0


@dataclass(frozen=True)
class Line:
    name: str               # empty for the one who tells the story
    text: str

    @property
    def seconds(self) -> float:
        return max(2.2, 1.1 + 0.062 * len(self.text))


@dataclass(frozen=True)
class Shot:
    place: str
    light: str
    ride: tuple[Key, ...]       # its last key is reached with the last line
    cast: tuple[Cast, ...]
    lines: tuple[Line, ...]
    look: str = ""
    tune: str = "night"

    @property
    def seconds(self) -> float:
        return sum(line.seconds for line in self.lines) + 0.5


class Actor(Person):
    """Does what the scene says, and never shoots."""
    WALK, GALLOP = 1.35, 3.6

    def __init__(self, cast: Cast) -> None:
        how = "drive" if cast.does == "drive" else "ride" if cast.does == "ride" else "stand"
        super().__init__(Role(cast.outfit, cast.place, how=how, is_friend=cast.does not in ("aim", "drive"), aim=99.0))
        self.cast, self.speaks, self._talk = cast, 0.0, 0.0
        self.state = State.AIMS if cast.does in ("aim", "drive") else State.LEAVES
        self.target = Vector3(cast.look) + Vector3(0, 1.4, 0) if cast.look else None
        if self.horse:
            self.horse.gait, self.horse.way = 0.0, None
        self.way = flat(Vector3(cast.to or cast.look or (cast.place[0], 0, cast.place[2] + 1)) - Vector3(cast.place))
        self.pose = self._usual(False)

    @property
    def is_on_the_way(self) -> bool:
        return self.cast.to is not None and self.age > self.cast.after and (Vector3(self.cast.to) - self.place).length() > 0.1

    def _usual(self, speaks: bool) -> Pose:
        does = self.cast.does
        if self.horse:
            return p.SADDLE
        calm = {"aim": p.AIM, "cards": p.CARDS, "up": p.UP, "knees": p.SURRENDER, "lie": p.LYING, "drive": p.DRIVES}.get(does)
        if calm:
            return calm
        if does == "cheer":
            return p.cheer(self.age * 1.5 + self.place.x * 0.7)
        return p.talk(self._talk) if speaks else p.EASY if self.cast.outfit in ("lady", "belle", "marshal") else p.UPRIGHT

    def act(self, dt: float, eye: Vector3, speaks: bool) -> None:
        self.time += dt
        self.age += dt
        self._talk += dt * speaks
        moving = self.is_on_the_way
        if moving:
            way = Vector3(self.cast.to) - self.place
            speed = {"run": self.RUN, "ride": self.GALLOP * min(1.0, 0.25 + 0.4 * (self.age - self.cast.after))}.get(self.cast.does, self.WALK)
            self.place += way.normalize() * min(speed * dt, way.length())
            goal = flat(way)
            self._run += dt * speed / (3.0 if self.cast.does == "run" else 1.5)
            pose = p.SADDLE if self.horse else p.run(self._run % 1.0, False) if self.cast.does == "run" else p.walk(self._run % 1.0)
            if self.cast.does == "drive":
                pose = p.DRIVES
        else:
            goal, pose = flat((self.target or eye) - self.place), self._usual(speaks)
        if self.horse:
            self.horse.place, self.horse.way = Vector3(self.place), Vector3(self.way)
            self.horse.gait += ((1.0 if moving else 0.0) - self.horse.gait) * min(1.0, 4 * dt)
            self.horse.phase = (self.horse.phase + dt * 1.35 * self.horse.gait) % 1.0
        if self.cast.does != "lie":
            self._look(self.place + goal * 5, dt * 0.6)
        self.pose = blend(self.pose, pose, min(1.0, (16 if moving else 7) * dt))


def _key(time: float, place: At, at: At, fov: float = 40.0) -> Key:
    return Key(time, place, at, fov)


def _two(a: At, b: At, side: float = 1.0) -> tuple[Key, ...]:
    """Both of them, slowly closer."""
    a, b = Vector3(a), Vector3(b)
    middle, across = (a + b) / 2, flat(b - a).cross(Vector3(0, 1, 0)) * side
    far, near = middle + across * 4.6 + flat(b - a) * 1.5 + Vector3(0, 1.5, 0), middle + across * 3.7 + flat(b - a) * 0.5 + Vector3(0, 1.45, 0)
    look = middle + Vector3(0, 1.22, 0)
    return _key(0, tuple(far), tuple(look), 38), _key(1, tuple(near), tuple(look), 36)


HERE, THERE = (0.7, 0, -30.2), (-0.8, 0, -30.6)          # in front of the church, where nothing is in the way
U, D, T = UPPER, DECK, TENDER

TALES: dict[str, tuple[Shot, ...]] = {
    "redwater": (
        Shot("town", "noon", (_key(0, (2.6, 0.7, 24.0), (0.0, 1.5, 32), 46), _key(1, (2.4, 1.3, 23.0), (-0.6, 1.3, 26.9), 44)),
             (Cast(YOU, "sheriff", (0.2, 0, 34.0), "walk", (0.2, 0, 27.6), look=(-1.2, 0, 26.4)), Cast("The clerk", "clerk", (-1.4, 0, 26.2), look=(0.2, 0, 28.0))),
             (Line("The clerk", "Stranger! Turn around while you still can. Silas Crow owns this town."), Line(YOU, "Does he have papers for it?"), Line("The clerk", "He has eleven men and a church tower."), Line(YOU, "Then it will be a long morning.")), tune="ride"),
        Shot("town", "noon", (_key(0, (1.4, 0.5, -25.6), (-0.2, 1.5, -34), 44), _key(1, (0.6, 0.8, -27.6), (-0.1, 1.55, -34), 38)),
             (Cast("Silas Crow", "crow", (0.0, 0, -32.0)), Cast("", "black", (-1.7, 0, -33.4)), Cast("", "red", (1.6, 0, -33.6))),
             (Line("Silas Crow", "One man with one star. Bring me the star."), Line("Silas Crow", "If he is still walking at noon, I will take it myself.")))),
    "train": (
        Shot("town", "evening", _two(HERE, THERE), (Cast(YOU, "sheriff", HERE, look=THERE), Cast(BELLE, "belle", THERE, look=HERE)),
             (Line(BELLE, "This was in Crow's pocket. One seat on the gold train."), Line(YOU, "And who reads the pockets of dead men?"), Line(BELLE, "Belle Carter. I run the telegraph. I hear everything."), Line(YOU, "Then tell the train that I am coming."))),
        Shot("train", "noon", (_key(0, (2.7, 4.6, -11.0), (0, 4.0, -17.5), 46), _key(1, (1.5, 4.9, -12.0), (0, 4.0, -17.5), 38)),
             (Cast("Iron Mary", "mary", (0.0, T, -17.9)),),
             (Line("Iron Mary", "Let him come. My girl here says six hundred words a minute."), Line("Iron Mary", "And all of them are no.")), tune="ride")),
    "bounty": (
        Shot("town", "evening", _two(HERE, THERE, -1), (Cast(YOU, "sheriff", HERE, look=THERE), Cast(BELLE, "belle", THERE, look=HERE)),
             (Line(BELLE, "Three of them got away. They shaved, changed their coats, and now they buy cigars like honest people."), Line(YOU, "Then I will look at the hats."), Line(BELLE, "Alive, sheriff. Dead men do not talk to a telegraph girl."))),),
    "mine": (
        Shot("town", "evening", _two(HERE, THERE), (Cast(YOU, "sheriff", HERE, look=THERE), Cast("Prisoner", "pete", THERE, "knees", look=HERE)),
             (Line("Prisoner", "All right! We sold it to the Silver Star. All of it!"), Line(YOU, "A mine that buys silver?"), Line("Prisoner", "It does not dig any. Ask the man who owns it. If you come back up."))),
        Shot("mine", "cave", (_key(0, (-2.4, 1.0, -1.6), (0.6, 1.9, -9), 52), _key(1, (-1.0, 1.4, -2.6), (0.7, 1.7, -9), 44)),
             (Cast(JUDGE, "judge", (1.9, 0, -6.4), look=(0.4, 0, -9)), Cast("Big Otto", "otto", (-0.4, 0, -10.6), "drive")),
             (Line(JUDGE, "Nobody may leave this mine who has seen my face, Otto."), Line("Big Otto", "Nobody ever did, Your Honor.")))),
    "prison": (
        Shot("prison", "night", (_key(0, (1.6, 1.75, 29.6), (-2.0, 1.3, 27.0), 54), _key(1, (1.0, 1.65, 29.5), (-2.1, 1.35, 27.1), 50)),
             (Cast(JUDGE, "judge", (-1.0, 0, 27.0), look=(-3.1, 0, 27.4)), Cast(YOU, "sheriff", (-3.1, 0, 27.4), look=(-1.0, 0, 27.0)), Cast("", "guard", (0.7, 0, 25.0), look=(-1.0, 0, 27.0))),
             (Line(JUDGE, "You broke into my mine, sheriff. The law is on my side."), Line(YOU, "Which law?"), Line(JUDGE, "I am the law. You hang on Friday."))),
        Shot("prison", "night", (_key(0, (1.6, 1.75, 29.6), (-1.4, 1.2, 26.4), 56), _key(1, (1.0, 1.65, 29.5), (-2.1, 1.35, 27.1), 50)),
             (Cast(BELLE, "belle", (-0.6, 0, 23.0), "walk", (-1.0, 0, 27.0), look=(-3.1, 0, 27.4)), Cast(YOU, "sheriff", (-3.1, 0, 27.4), look=(-1.0, 0, 27.0)), Cast("", "guard", (0.7, 0, 25.4), "lie")),
             (Line(BELLE, "The door is open, and the gun is under the straw. Do not ask how."), Line(YOU, "How?"), Line(BELLE, "With a hairpin. I said do not ask.")))),
    "river": (
        Shot("river", "evening", (_key(0, (-2.6, U + 1.0, -24.6), (0.4, U + 1.4, -31), 50), _key(1, (-1.4, U + 1.4, -25.6), (0.4, U + 1.3, -31), 42)),
             (Cast(JUDGE, "judge", (-0.7, U, -29.6), look=(1.2, U, -30.2)), Cast("Captain Duval", "duval", (1.2, U, -30.2), look=(-0.7, U, -29.6))),
             (Line(JUDGE, "Faster, captain! That sheriff is behind us, on a raft."), Line("Captain Duval", "On a raft! Shall I laugh, or load the cannon?"), Line(JUDGE, "Load it.")), tune="ragtime"),),
    "ghost": (
        Shot("river", "night", (_key(0, (-2.6, U + 1.0, -24.6), (0.4, U + 1.4, -31), 48), _key(1, (-1.5, U + 1.4, -25.8), (0.4, U + 1.3, -31), 40)),
             (Cast("Captain Duval", "duval", (1.1, U, -30.2), "up", look=(-0.7, U, -29.4)), Cast(YOU, "sheriff", (-0.7, U, -29.4), look=(1.1, U, -30.2))),
             (Line("Captain Duval", "Hollow Creek! He went to Hollow Creek! But nobody comes back from there. The dead shoot."), Line(YOU, "I have met worse shots than the dead."))),
        Shot("ghost", "theatre", (_key(0, (1.8, 1.6, -13.6), (0, 2.3, -21.4), 46), _key(1, (0.6, 2.0, -15.6), (0, 2.35, -21.4), 36)),
             (Cast("Professor Mirage", "mirage", (0.0, 1.0, -21.4)),),
             (Line("Professor Mirage", "Ladies and gentlemen! Tonight, before your very eyes..."), Line("Professor Mirage", "...the sheriff disappears.")))),
    "siege": (
        Shot("ghost", "theatre", (_key(0, (2.4, 2.0, -15.2), (-0.1, 2.2, -21.4), 46), _key(1, (1.0, 2.1, -16.4), (-0.1, 2.2, -21.4), 40)),
             (Cast("Professor Mirage", "mirage", (0.9, 1.0, -21.6), "knees", look=(-0.9, 1.0, -21.2)), Cast(YOU, "sheriff", (-0.9, 1.0, -21.2), look=(0.9, 1.0, -21.6))),
             (Line("Professor Mirage", "Ghosts keep curious people away. That was the whole trick."), Line(YOU, "Away from what?"), Line("Professor Mirage", "From an army, sheriff. It rides tonight. You are looking the wrong way: that is what magic is."))),
        Shot("siege", "night", (_key(0, (2.6, 0.9, 36.4), (0.2, 1.7, 44), 48), _key(1, (1.2, 1.2, 38.0), (0.0, 1.75, 44), 38)),
             (Cast("The Preacher", "preacher", (0.0, 0, 42.4)), *(Cast("", outfit, (x, 0, z), "ride", look=(x * 0.5, 0, 30)) for outfit, x, z in (("black", -2.6, 45.0), ("red", 2.7, 45.6), ("brown", -5.4, 47.2), ("black", 5.6, 48.0), ("red", 0.3, 48.4)))),
             (Line("The Preacher", "Redwater has forgotten how to be afraid."), Line("The Preacher", "Burn it. And leave the sheriff to me.")))),
    "duels": (
        Shot("town", "dawn", _two(HERE, THERE, -1), (Cast(YOU, "sheriff", HERE, look=THERE), Cast(JUDGE, "judge", THERE, "knees", look=HERE), Cast(BELLE, "belle", (0.6, 0, -32.2), look=THERE)),
             (Line(JUDGE, "It was the Preacher! The gold, the mine, the army. I only signed the papers."), Line(YOU, "Where is he?"), Line(JUDGE, "He has sent for the fastest guns in the west. They come one at a time, and he comes last."), Line(BELLE, "You do not have to go, you know."), Line(YOU, "I know."))),),
    "end": (
        Shot("town", "evening", _two((0.8, 0, -31.0), (-1.0, 0, -31.8)), (Cast(YOU, "sheriff", (0.8, 0, -31.0), look=(-1.0, 0, -31.8)), Cast("The Preacher", "preacher", (-1.0, 0, -31.8), "knees", look=(0.8, 0, -31.0))),
             (Line("The Preacher", "You were faster. Finish it."), Line(YOU, "No. You will say it all again, slowly, in front of a judge."), Line("The Preacher", "I own the judge."), Line(YOU, "Not any more."))),
        Shot("prison", "dawn", (_key(0, (1.6, 1.75, 29.6), (-1.6, 1.2, 26.6), 56), _key(1, (1.0, 1.65, 29.5), (-2.1, 1.35, 27.1), 50)),
             (Cast(JUDGE, "jailed", (-3.0, 0, 27.3), look=(-1.0, 0, 27.0)), Cast("", "convict", (-4.3, 0, 27.0), look=(-1.0, 0, 27.0)), Cast("The guard", "guard", (-0.4, 0, 24.0), "walk", (-1.0, 0, 27.0), look=(-3.0, 0, 27.3))),
             (Line("The guard", "Breakfast, Your Honor. Beans."), Line(JUDGE, "This is against the law!"), Line("The guard", "You would know."))),
        Shot("town", "noon", (_key(0, (-1.4, 2.2, 31.5), (0.4, 1.2, 22), 50), _key(1, (0.4, 1.6, 28.6), (0.2, 1.3, 21), 44)),
             (Cast("The banker", "banker", (-0.7, 0, 23.6), "cheer"), Cast("The clerk", "clerk", (0.8, 0, 23.2), "cheer"), Cast("", "lady", (2.2, 0, 22.4), "cheer"), Cast("", "conductor", (-2.2, 0, 22.6), "cheer"), Cast("", "miner", (0.0, 0, 21.6), "cheer"), Cast("", "convict", (1.6, 0, 20.8), "cheer"), Cast("", "sailor", (-1.5, 0, 20.9), "cheer")),
             (Line("The banker", "The gold is back, to the last coin!"), Line("The clerk", "And the saloon is open! Until the last man falls!")), tune="ragtime"),
        Shot("town", "evening", _two(HERE, THERE, -1), (Cast(YOU, "sheriff", HERE, look=THERE), Cast(BELLE, "belle", THERE, look=HERE)),
             (Line(YOU, "This town needs somebody who hears everything. Take the star."), Line(BELLE, "Me? A sheriff?"), Line(YOU, "You opened Fort Grimm with a hairpin."), Line(BELLE, "And what will you do?"), Line(YOU, "There is a town behind those hills. They say that somebody owns it."))),
        Shot("siege", "evening", (_key(0, (1.8, 1.5, 32.4), (-0.4, 1.7, 42), 46), _key(0.3, (0.9, 1.9, 33.6), (0.0, 1.7, 50), 40), _key(1, (0.0, 3.4, 35.0), (0.0, 2.6, 80), 30)),
             (Cast(YOU, "sheriff", (0.4, 0, 38.0), "ride", (0.0, 0, 185.0), after=1.4), Cast(BELLE, "marshal", (-1.6, 0, 37.4), look=(0.0, 0, 90))),
             (Line("", "Belle Carter was sheriff of Redwater for twenty-six years."), Line("", "The Preacher and the judge share a cell. They do not speak."), Line("", "Professor Mirage disappeared from his. Nobody knows how."), Line("", "And the stranger with the star was never seen again..."), Line("", "...except by those who needed one.")), tune="ride"))}
