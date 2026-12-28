"""Other people in fast cars, who want to know who gets to the fork first."""
from __future__ import annotations

from dataclasses import dataclass
from random import Random
from typing import TYPE_CHECKING

from ..events import RivalEvent
from ..road import Road, Spot
from .actors import Weaver
from .traffic import LANE
from .vehicles import Vehicle

if TYPE_CHECKING:
    from .run import Run


@dataclass(frozen=True)
class Line:
    """Something said, and the answer from the open car."""
    text: str
    answer: str
    by_friend: bool = False      # or else the driver answers


@dataclass(frozen=True)
class Quarrel:
    """It begins with a dare and ends in one of two ways."""
    dare: Line
    beaten: Line
    winning: Line


@dataclass(frozen=True)
class Character:
    name: str
    title: str
    vehicle: Vehicle
    color: tuple[int, int, int]
    pace: float              # cruising speed; the car of the player does 690
    nerve: float             # the lead it still fights for at the end; negative: it cracks
    quarrels: tuple[Quarrel, ...]


CHARACTERS = (
    Character("Vega", "the show-off", Vehicle.COUPE, (255, 214, 40), 590, -220, (
        Quarrel(Line("Is that thing on a Sunday trip?", "It likes to arrive first."),
                Line("My hair! My beautiful hair! Look what you did, you hooligans!", "You can still win a beauty contest.", True),
                Line("I've seen parked cars go faster!", "Grr. Next time.")),
        Quarrel(Line("Look at my car. No, really: LOOK!", "We'll see it in the mirror.", True),
                Line("You cheated! Nobody beats me, you... you tricycle!", "Toot toot!"),
                Line("Smile, snails! You're in my victory photo!", "Don't you dare smile.", True)))),
    Character("Kestrel", "the punk", Vehicle.ROADSTER, (40, 200, 220), 605, -140, (
        Quarrel(Line("First one there picks the music!", "I hope you like waltzes."),
                Line("Waltzes?! My ears! You monsters!", "One, two, three, one, two, three..."),
                Line("Punk it is! Cover your ears, grandma!", "Who's a grandma?!", True)),
        Quarrel(Line("Your engine is off-key. Wanna hear a real one?", "Turn it up!", True),
                Line("That doesn't count, you tone-deaf toasters!", "That was the encore.", True),
                Line("You drive like elevator music!", "Ouch. That one hurt.")))),
    Character("Old Baron", "champion of 1962", Vehicle.COUPE, (120, 60, 190), 620, -60, (
        Quarrel(Line("I raced here before you were born.", "And did you ever finish?"),
                Line("Outrageous! In my day, we'd have duelled at dawn!", "At dawn? We sleep late.", True),
                Line("Beaten by a pensioner, you rascals!", "Sixty years of head start...", True)),
        Quarrel(Line("Step aside, children. Royalty is passing.", "We brake for nobody, your lordship."),
                Line("Impudent pups! My monocle has cracked!", "Send us the bill!", True),
                Line("Back to driving school, you peasants!", "But I liked my teacher.")))),
    Character("Nightjar", "the phantom", Vehicle.ROADSTER, (245, 245, 250), 635, 20, (
        Quarrel(Line("Nobody passes me after dark.", "Then switch on a light.", True),
                Line("Impossible! I will haunt your glove box!", "Mind the parking tickets."),
                Line("I barely opened my eye, little worms.", "Creepy.", True)),
        Quarrel(Line("I have already seen how this ends.", "No spoilers, please!", True),
                Line("The cards lied! Wretched, stupid cards!", "You should have shuffled."),
                Line("As foreseen. Crawl home, little tortoise.", "Tortoises win races!")))),
    Character("Comet", "the human cannonball", Vehicle.COUPE, (255, 110, 60), 640, 40, (
        Quarrel(Line("Last one there pays for lunch!", "I hope you brought money."),
                Line("Not my lunch money! I'll eat your tyres!", "With or without ketchup?", True),
                Line("Ten burgers, please, slowpokes!", "TEN?!")),
        Quarrel(Line("I eat little cars like yours for breakfast!", "This one is hard to chew."),
                Line("I want a rematch! And a hug!", "There, there.", True),
                Line("You couldn't outrun a sandwich!", "What kind of sandwich?", True)))),
)


class Rival(Weaver):
    """Waits for the player a little and hurries when behind."""

    LEAD = 420.0             # it wants to be so far ahead at first
    EFFORT, PATIENCE = 180.0, 320.0    # change of speed, and the distance over which it comes

    def __init__(self, who: Character, spot: Spot, lane: int, side: int) -> None:
        super().__init__(who.vehicle, who.color, spot, lane, side, who.pace + 60)
        self.who = who
        self.is_racing = self.is_led = True

    def think(self, player: Spot, cars: list, share: float, dt: float) -> None:
        """The share is how much of the race is over."""
        gap = player.to(self.spot)
        lead = gap[0] if gap else 0.0        # of the rival
        if not self.is_racing:
            return
        wanted = self.LEAD + (self.who.nerve - self.LEAD) * min(1.0, share * 1.15)
        self.cruising = self.who.pace + self.EFFORT * max(-0.6, min(1.0, (wanted - lead) / self.PATIENCE))
        if lead > 1600:
            self.cruising = 470.0 if lead < 3000 else 200.0    # waits
        self.weave(player, cars, dt)

    def give_up(self, has_won: bool) -> None:
        self.is_racing = self.is_led = False
        self.cruising = 760.0 if has_won else 520.0


class Challenges:
    """One rival in every stage but the first."""

    COMES_AT = 0.34          # share of the stage
    BEHIND = 750.0
    BEFORE_FORK = 3300.0     # where the first big sign stands
    POINTS, SECONDS = 10000, 5.0

    def __init__(self, rng: Random) -> None:
        self._rng = rng
        self.rival: Rival | None = None      # while there is a race
        self.start = self.finish = 0.0       # travelled distances
        self.met = self.beaten = 0
        self._stage: Road | None = None
        self._quarrel = CHARACTERS[0].quarrels[0]

    def step(self, run: "Run", dt: float) -> None:
        spot = run.car.spot
        if self.rival:
            player, rival = spot.travelled, self.rival.spot.travelled
            self.rival.think(spot, run.traffic.cars + run.stories.dangers, (player - self.start) / (self.finish - self.start), dt)
            if max(player, rival) >= self.finish:
                self._decide(run, player >= rival)
            return
        road = spot.road
        if road is self._stage or road.parent is None or run.is_wrecked:
            return
        if spot.distance > road.length * self.COMES_AT:
            self._stage = road
            self._begin(run, road)

    def _begin(self, run: "Run", road: Road) -> None:
        who = CHARACTERS[self.met % len(CHARACTERS)]
        self.met += 1
        spot = run.car.spot
        lane = self._rng.choice((-1, 1))
        run.traffic.clear(spot, self.BEHIND + 250, -self.BEHIND + 250)
        self.rival = Rival(who, Spot(road, spot.distance - self.BEHIND, lane * LANE), lane, self._rng.choice((-1, 1)))
        self.start, self.finish = spot.travelled, road.begins_at + (road.goal or road.length - self.BEFORE_FORK)
        run.traffic.cars.append(self.rival)
        self._quarrel = self._rng.choice(who.quarrels)
        line = self._quarrel.dare
        run.events.publish(RivalEvent(who.name, line.text, line.answer, line.by_friend, None))

    def _decide(self, run: "Run", is_beaten: bool) -> None:
        rival, self.rival = self.rival, None
        rival.give_up(not is_beaten)
        seconds = 0.0
        if is_beaten:
            self.beaten += 1
            run.reward(self.POINTS, 0.3)
            seconds = run.mode.beat(run, self.SECONDS)
        line = self._quarrel.beaten if is_beaten else self._quarrel.winning
        run.events.publish(RivalEvent(rival.who.name, line.text, line.answer, line.by_friend, is_beaten, self.POINTS if is_beaten else 0, seconds))
