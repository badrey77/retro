"""One against one: twelve metres, two hands, one bell."""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum, auto
from random import Random

from pygame import Vector3

from . import poses as p
from .events import CueEvent, EnemyShotEvent, HitEvent, ShotEvent
from .people import Person, Role, State
from .places import CAR_ROOF
from .ride import Key, Ride, View
from .skeleton import Build, along, blend
from .town import CLOCK


@dataclass(frozen=True)
class Foe:
    name: str
    outfit: str
    limit: float                 # seconds that they need
    me: tuple[float, float, float]
    place: str = "town"
    light: str = "noon"
    trick: str = ""              # "feint", "twins", "aside"
    text: str = ""
    size: float = 1.02
    wide: float = 10.5           # where the camera stands for the picture of both


FOES = {
    "crow": Foe("Silas Crow", "crow", 1.15, (0, 0, -29), text="The bell decides.", size=1.04),
    "pete": Foe("Dusty Pete", "pete", 1.45, (0, 0, 44), text="Slow, but he never misses.", size=0.97),
    "moraine": Foe("Doc Moraine", "doc", 1.30, (0, 0, 6), light="evening", trick="feint", text="He twitches. Do not fall for it.", wide=-8.8),
    "lopez": Foe("The Lopez twins", "lopez", 1.75, (0, CAR_ROOF, 27.6), "train", "noon", "twins", "Two hats, two guns, one bell.", 1.0),
    "ash": Foe("Lady Ash", "ash", 1.30, (0, 0, -29), light="evening", trick="aside", text="She will not stand still.", size=0.98),
    "preacher": Foe("The Preacher", "preacher", 0.98, (0, 0, 2), "prison", "night", "feint", "Nobody is faster. Nobody alive.", 1.06)}
FAR = 12.0


class Act(Enum):
    SHOTS = auto()      # the camera cuts between boots, eyes and hands
    HOLD = auto()       # keep the hand at the holster
    WAIT = auto()       # any moment now
    DRAW = auto()
    FOUL = auto()       # too early
    LOST = auto()       # the other one was faster
    WON = auto()


def camera_shots(me: Vector3, foe: Vector3, has_clock: bool, wide: float = 10.5, face: Vector3 | None = None, size: float = 1.04) -> tuple[tuple[str, tuple[Key, ...]], ...]:
    """Looking north, from me to the other one."""
    def a(base: Vector3, x: float, y: float, z: float) -> tuple[float, float, float]:
        return tuple(base + Vector3(x, y, z))
    middle, near, face, k = (me + foe) / 2, wide - math.copysign(1.3, wide), face or foe, size / 1.04
    shots = [
        ("boots", (Key(0, a(me, 0.75, 0.30, 1.7), a(foe, 0, 1.0, 0), 40), Key(3.0, a(me, 0.35, 0.42, 1.3), a(foe, 0, 1.0, 0), 34))),
        ("his eyes", (Key(0, a(face, 0.25, 1.60 * k, 1.4), a(face, 0, 1.60 * k, 0), 17), Key(1.9, a(face, 0.10, 1.62 * k, 1.3), a(face, 0, 1.63 * k, 0), 12))),
        ("my eyes", (Key(0, a(me, -0.25, 1.56, -1.4), a(me, 0, 1.53, 0), 17), Key(1.9, a(me, -0.10, 1.56, -1.3), a(me, 0, 1.53, 0), 13))),
        ("his hand", (Key(0, a(face, -0.95, 1.05, 1.1), a(face, -0.32, 0.93, 0.1), 32), Key(1.8, a(face, -0.85, 1.0, 0.9), a(face, -0.32, 0.93, 0.1), 28))),
        ("wide", (Key(0, a(middle, wide, 2.2, 0), a(middle, 0, 1.0, 0), 58), Key(2.2, a(middle, near, 1.6, 0), a(middle, 0, 1.1, 0), 54)))]
    if has_clock:
        shots.insert(0, ("clock", (Key(0, (1.6, 7.6, -46.0), CLOCK, 26), Key(2.6, (0.5, 9.4, -47.6), CLOCK, 20))))
    return tuple(shots)


class Duel:
    HOLD = 0.9
    POINTS = 3000

    def __init__(self, patience: float = 1.0, worth: float = 1.0, seed: int | None = None, foe: Foe = FOES["crow"]) -> None:
        self._random, self.worth, self.info = Random(seed), worth, foe
        self.limit = foe.limit * patience
        self.my_place, there = Vector3(foe.me), Vector3(foe.me) - Vector3(0, 0, FAR)
        self.aside = self._random.choice((-1, 1))
        spots = [there + Vector3(x, 0, 0) for x in ((-0.75, 0.75) if foe.trick == "twins" else (0,))]
        self.foes = [Person(Role(foe.outfit, tuple(spot), how="stand", aim=99), Build(foe.size)) for spot in spots]
        self.me = Person(Role("sheriff", tuple(self.my_place), how="stand", aim=99), Build(1.0))
        self.me.way = Vector3(0, 0, -1)
        for person in self.foes:
            person.way = Vector3(0, 0, 1)
        for person in (*self.foes, self.me):
            person.pose = p.DUEL
        self.shots = camera_shots(self.my_place, there, foe is FOES["crow"], foe.wide, spots[0], foe.size)
        self._aiming = View(self.my_place + Vector3(0, 1.62, 0), there + Vector3(0, 1.25, 0), 34)
        self.events: list = []
        self.time = self.took = 0.0
        self.points = 0
        self._shot = 0
        self._feints: list[float] = []
        self._rides = [Ride(keys) for _, keys in self.shots]
        self._enter(Act.SHOTS)

    def _enter(self, act: Act) -> None:
        self.act, self.act_time = act, 0.0

    @property
    def foe(self) -> Person:
        """Who is still dangerous; at the end, the last one."""
        return next((f for f in self.foes if f.state not in (State.FALLS, State.GIVES_UP)), self.foes[-1])

    @property
    def shot(self) -> str:
        return self.shots[self._shot][0] if self.act is Act.SHOTS else ""

    @property
    def view(self) -> View:
        return self._rides[self._shot].view(self.act_time) if self.act is Act.SHOTS else self._aiming

    @property
    def is_first_person(self) -> bool:
        return self.act is not Act.SHOTS

    @property
    def share(self) -> float:
        return min(1.0, self.act_time / self.limit) if self.act is Act.DRAW else 0.0

    def skip(self) -> None:
        if self.act is Act.SHOTS:
            self._enter(Act.HOLD)

    def update(self, dt: float, is_low: bool) -> None:
        """is_low: the player keeps the hand at the holster."""
        self.time += dt
        self.act_time += dt
        getattr(self, "_" + self.act.name.lower())(dt, is_low)
        if self.act in (Act.SHOTS, Act.HOLD, Act.WAIT, Act.FOUL):
            feint = max((1 - abs(self.act_time - at - 0.18) / 0.18 for at in self._feints), default=0.0) if self.act is Act.WAIT else 0.0
            for i, person in enumerate(self.foes):
                twitch = max(0.0, (self.time * 0.7 + i * 0.4) % 1.0 - 0.8) * 5
                person.pose = blend(p.DUEL, p.DUEL_ITCHY, 1 - abs(2 * twitch - 1) if twitch else 0.0)
                if feint > 0:         # the shoulder goes down, the hand jumps, and nothing follows
                    person.pose = blend(person.pose, p.pose(p.DUEL_ITCHY, lean=13, rh=(0.26, 1.06, 0.34)), feint)

    def _shots(self, dt: float, is_low: bool) -> None:
        if self.shot == "clock" and self.act_time - dt <= 1.0 < self.act_time:
            self.events.append(CueEvent("bell"))
        if self.act_time >= self._rides[self._shot].seconds:
            self.act_time = 0.0
            if self._shot + 1 < len(self.shots):
                self._shot += 1
            else:
                self._enter(Act.HOLD)

    def _hold(self, dt: float, is_low: bool) -> None:
        if not is_low:
            self.act_time = 0.0
        elif self.act_time > self.HOLD:
            self._wait_for = self._random.uniform(1.2, 3.6)
            self._feints = []
            if self.info.trick == "feint":
                self._wait_for += 1.0
                self._feints = [self._random.uniform(0.5, self._wait_for - 0.9) for _ in range(2)]
            self._enter(Act.WAIT)

    def _wait(self, dt: float, is_low: bool) -> None:
        for at in self._feints:
            if self.act_time - dt <= at < self.act_time:
                self.events.append(CueEvent("feint"))
        if not is_low:
            self.events.append(CueEvent("foul"))
            self._enter(Act.FOUL)
        elif self.act_time > self._wait_for:
            self.events.append(CueEvent("draw"))
            self._enter(Act.DRAW)
            for person in self.foes:
                if person.state not in (State.FALLS, State.GIVES_UP):
                    person.state = State.AIMS

    def _draw(self, dt: float, is_low: bool) -> None:
        a = self.limit
        for person in self.foes:
            if person.state is not State.AIMS:
                person.update(dt, self.my_place + Vector3(0, 1.6, 0))
                continue
            person.pose = along([(0.0, p.DUEL), (a * 0.35, p.DUEL_ITCHY), (a * 0.85, p.AIM), (a, p.AIM)], self.act_time)
            if self.info.trick == "aside":
                t = min(1.0, self.act_time / (a * 0.8))
                person.place.x = self.my_place.x + self.aside * 2.3 * t * t * (3 - 2 * t)
                if t < 1:
                    legs = p.run(self.act_time * 1.6 % 1.0)
                    person.pose = blend(person.pose, legs, 0.35)
        if self.act_time >= self.limit:
            self.events += [EnemyShotEvent(self.foe.gun), CueEvent("hurt")]
            self._enter(Act.LOST)

    def _foul(self, dt: float, is_low: bool) -> None:
        if self.act_time > 1.6:
            self._enter(Act.HOLD)

    def _lost(self, dt: float, is_low: bool) -> None:
        for person in self.foes:         # the next try begins with everybody on their feet
            person.pose = blend(p.AIM, p.DUEL, max(0.0, min(1.0, (self.act_time - 0.8) / 0.6))) if person.state is State.AIMS else person.pose
        if self.act_time > 1.8:
            for person in self.foes:
                person.state, person.has_gun, person.has_hat = State.WAITS, True, person.has_hat
                person.place, person.way, person.pose = Vector3(person.role.place), Vector3(0, 0, 1), p.DUEL
            self._enter(Act.HOLD)

    def _won(self, dt: float, is_low: bool) -> None:
        for person in self.foes:
            person.update(dt * (0.35 if self.act_time < 1.6 else 1.0), self.my_place + Vector3(0, 1.6, 0))

    def fire(self, start: Vector3, way: Vector3) -> None:
        if self.act in (Act.HOLD, Act.WAIT):
            self.events.append(CueEvent("foul"))
            self._enter(Act.FOUL)
        if self.act is not Act.DRAW:
            return
        touches = [(t[0], t[1], person) for person in self.foes if person.state is State.AIMS and (t := person.touched(start, way, 0.05))]
        hit = min(touches, key=lambda t: t[0]) if touches else None
        end = start + way * (hit[0] if hit else 40)
        self.events.append(ShotEvent(start, end, "person" if hit else ""))
        if not hit:
            return
        _, part, person = hit
        if part == Person.HAT:
            person.has_hat = False
            self.events.append(HitEvent(person, part, end, 0, "Only the hat!"))
            return
        person.disarm() if part == Person.HAND else person.fall(way)
        self.took = self.act_time
        bonus = max(0.0, (self.limit - self.took) / self.limit)
        points = round((self.POINTS + 7000 * bonus + (3000 if part == Person.HAND else 0)) / len(self.foes) * self.worth / 10) * 10
        self.points += points
        self.events.append(HitEvent(person, part, end, points, "Disarmed" if part == Person.HAND else ""))
        if self.foe.state is not State.AIMS:
            self.events.append(CueEvent("won"))
            self._enter(Act.WON)


class Versus:
    """Two players on one machine: whoever fires first after the bell wins the round."""
    ROUNDS = 3
    WORDS = "Dance!", "Dust!", "Drink!", "Drop!", "Drama!", "Duck!"

    def __init__(self, seed: int | None = None) -> None:
        self._random = Random(seed)
        self.wins = [0, 0]
        self.people: list[Person] = []
        self.events: list = []
        self._reset()

    def _reset(self) -> None:
        self.people = [Person(Role(outfit, (x, 0, -35), how="stand", aim=99), Build(1.0)) for outfit, x in (("sheriff", -5.0), ("crow", 5.0))]
        for person, way in zip(self.people, (1, -1)):
            person.way, person.pose = Vector3(way, 0, 0), p.DUEL
        self.time, self.state, self.word, self.word_time, self.took = 0.0, "wait", "", 9.0, 0.0
        self.winner, self.is_foul = -1, False
        self._bell = self._random.uniform(3.0, 6.5)
        self._words = sorted((self._random.uniform(1.4, self._bell - 0.7), self._random.choice(self.WORDS)) for _ in range(self._random.randint(0, 2)))

    @property
    def is_over(self) -> bool:
        return max(self.wins) >= self.ROUNDS

    @property
    def is_drawn(self) -> bool:
        return self.state == "done"

    def fire(self, who: int) -> None:
        if self.state == "done" or self.time < 0.6:
            return
        self.is_foul = self.state == "wait"
        self.winner = 1 - who if self.is_foul else who
        self.took = self.time - self._bell
        shooter, other = self.people[self.winner], self.people[1 - self.winner]
        self.wins[self.winner] += 1
        self.state, self.time = "done", 0.0
        shooter.state = State.AIMS
        shooter.pose, shooter.point = p.AIM, Vector3(shooter.way)
        self.events.append(CueEvent("foul") if self.is_foul else ShotEvent(shooter.gun, other.place + Vector3(0, 1.2, 0), "person"))
        if not self.is_foul:
            self.events += [EnemyShotEvent(shooter.gun), HitEvent(other, Person.HEAD, other.place + Vector3(0, 1.3, 0), 0)]
            other.fall(shooter.way)

    def update(self, dt: float) -> None:
        self.time += dt
        self.word_time += dt
        if self.state == "wait":
            if self._words and self.time >= self._words[0][0]:
                self.word, self.word_time = self._words.pop(0)[1], 0.0
                self.events.append(CueEvent("feint"))
            if self.time >= self._bell:
                self.state, self.word, self.word_time = "draw", "Draw!", 0.0
                self.events.append(CueEvent("draw"))
            for i, person in enumerate(self.people):
                person.pose = blend(p.DUEL, p.DUEL_ITCHY, 0.5 + 0.5 * math.sin(self.time * (2.1 + i)))
        elif self.state == "done":
            for person in self.people:
                if person.state is State.FALLS:
                    person.update(dt * (0.4 if self.time < 1.0 else 1.0), self.people[self.winner].place)
            if self.time > 3.2 and not self.is_over:
                self._reset()
