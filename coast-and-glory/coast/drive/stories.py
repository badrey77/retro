"""Strange things that happen on the way. A story has three acts, and goes on from one stage to the next."""
from __future__ import annotations

import math
from random import Random
from typing import TYPE_CHECKING

from ..events import NewsEvent, PassengerEvent, ShotEvent, SoundEvent
from ..road import Road, Spot
from .actors import Actor, Saucer, Weaver
from .traffic import LANE
from .vehicles import Vehicle

if TYPE_CHECKING:
    from .run import Run

HALF = Road.HALF


WITH_ARTICLE = {"Azure Coast", "Dune Sea", "Lavender Hills", "Salt Flats", "Golden Prairie", "Coral Keys", "Emerald Highlands", "Misty Jungle", "Moonlit Vineyards", "Lost Temple", "Northern Lights"}


class Act:
    """One scene of a story, somewhere in the first half of a stage. It is set up when the car enters the stage."""

    news = remark = ""
    WARNING = 4300.0         # so far ahead of the place, the radio reports it
    SEEN = 700.0             # so far behind it, it has been seen
    QUIET = 0.0              # seconds from the place on in which nobody else comes onto the road
    WIDE = 300.0             # of the free place that is looked for beside the road

    def __init__(self, run: "Run", road: Road, rng: Random, actors: list[Actor]) -> None:
        self.run, self.road, self.rng, self.actors = run, road, rng, actors
        self.is_announced = self.is_seen = self.has_begun = False
        self._since: dict[str, float] = {}
        self.time = 0.0                  # since the car has come to the place
        self.at, self.side = self._free_place()
        self.prepare()

    def _free_place(self) -> tuple[float, int]:
        """Where the fewest trees and houses are in the way."""
        road, start = self.road, self.road.length * (0.42 if self.road.parent is None else 0.16)
        sides = (1,) if road.landscape.has_sea else (-1, 1)

        def cost(place: tuple[float, int]) -> float:
            distance, side = place
            solids = sum(1 for d in range(-200, 401, 200) for solid in road.solids_near(distance + d)
                         if abs(solid.distance - distance) < 200 and 0 < solid.lateral * side - HALF < self.WIDE)
            return solids + 900 * abs(road.curvature_at(distance)) + (distance - start) / 9000

        return min(((start + d, side) for d in range(0, 3400, 170) for side in sides), key=cost)

    # --- helpers ---

    def put(self, kind: str, distance: float, lateral: float, **more) -> Actor:
        actor = Actor(kind, Spot(self.road, distance, lateral), phase=more.pop("phase", self.rng.uniform(0, math.tau)), **more)
        self.actors.append(actor)
        return actor

    def beside(self, kind: str, along: float, edge: float, side: int = 0, **more) -> Actor:
        """At the place of the act, so far from the edge of the road, looking at who comes."""
        side = side or self.side
        more.setdefault("turned", self.towards(side))
        return self.put(kind, self.at + along, side * (HALF + edge), **more)

    @staticmethod
    def towards(side: int) -> float:
        """Looking at the road and those who come."""
        return -side * 2.3

    def is_free(self, distance: float, lateral: float) -> bool:
        return all(math.hypot(solid.distance - distance, solid.lateral - lateral) > solid.radius + 14
                   for d in (-100, 100) for solid in self.road.solids_near(distance + d))

    def every(self, name: str, seconds: float, dt: float) -> bool:
        self._since[name] = self._since.get(name, seconds) + dt
        if self._since[name] < seconds:
            return False
        self._since[name] = 0.0
        return True

    def sound(self, name: str, spot: Spot, loudness: float = 1.0, reach: float = 2600.0) -> None:
        gap = self.run.car.spot.to(spot)
        volume = loudness * max(0.0, 1 - abs(gap[0]) / reach) if gap else 0.0
        if volume > 0.02:
            self.run.events.publish(SoundEvent(name, volume))

    def car(self, vehicle: Vehicle, color, ahead: float, lane: int, speed: float) -> Weaver:
        spot = self.run.car.spot.moved(ahead)
        car = (Saucer if vehicle is Vehicle.SAUCER else Weaver)(vehicle, color, Spot(spot.road, spot.distance, lane * LANE), lane, self.rng.choice((-1, 1)), speed)
        car.is_led = True
        self.run.traffic.cars.append(car)
        return car

    def lead(self, car: Weaver, wanted: float, fastest: float = 660.0) -> float:
        """Keep it so far ahead of the player, where it can be seen. Returns how far it is."""
        gap = self.run.car.spot.to(car.spot)
        ahead = gap[0] if gap else 0.0
        car.cruising = max(250.0, min(fastest, self.run.car.speed + (wanted - ahead) * 0.7))
        return ahead

    def let_go(self, cars: list[Weaver], speed: float) -> None:
        """They drive on by themselves."""
        for car in cars:
            car.is_led, car.cruising = False, speed

    def make_room(self, start: float, end: float) -> None:
        self.run.traffic.clear(self.run.car.spot, -start, end)

    # --- the course of events ---

    def step(self, dt: float) -> None:
        spot = self.run.car.spot
        gap = self.at - spot.distance if spot.road is self.road else -math.inf
        if not self.is_announced and gap < self.WARNING:
            self.is_announced = True
            self.run.events.publish(NewsEvent(self.news.format(("the " if self.road.stage.name in WITH_ARTICLE else "") + self.road.stage.name)))
        if self.QUIET and gap < self.WARNING and self.time < self.QUIET:
            self.run.traffic.hold(spot)
        if gap <= 0 and not self.has_begun:
            self.has_begun = True
            self.begin()
        if self.has_begun:
            self.time += dt
        self.go_on(gap, dt)

    def prepare(self) -> None:
        """What stands there already when the car enters the stage."""

    def begin(self) -> None:
        """The car has come to the place."""

    def go_on(self, gap: float, dt: float) -> None:
        """All the time; the gap is the way to the place."""


# --- visitors ---

ALIEN_SIGNS = ("GO EARTH!", "NICE CAR", "HONK!", "FASTER!", "WE CAME FOR THIS")


class Landing(Act):
    news = "Strange lights over {}. Experts say: weather balloon."
    remark = "Did you SEE that?!"

    def prepare(self) -> None:
        self.ship = self.beside("ufo", 0, 175, motion="spin", above=900)
        self.sheep = self.beside("sheep", 0, 175, motion="spin", above=20)
        self.crew = [self.beside("alien", along, edge, size=0.0) for along, edge in ((-130, 60), (-105, 95), (-140, 130), (60, 60), (-60, 45), (10, 40))]

    def go_on(self, gap: float, dt: float) -> None:
        down = max(0.0, min(1.0, (gap - 650) / 3000)) if gap > -500 else min(1.0, (-gap - 500) / 1500)
        self.ship.above = 26 + 760 * down ** 1.5
        self.sheep.size = 1.0 if self.ship.above > 60 else 0.0
        self.sheep.above = 14 + min(self.ship.above * 0.55, 60 + 14 * math.sin(self.run.time_driven * 2))
        for i, alien in enumerate(self.crew):
            if down < 0.06:
                alien.size = min(1.0, alien.size + dt * 2.5)
        if self.every("hum", 0.85, dt):
            self.sound("ufo", self.ship.spot, 0.8)


class Cheering(Act):
    news = "The visitors love motor sport. They line the road near {}."
    remark = "They are waving at us! Wave back!"
    SEEN = 2900.0

    def prepare(self) -> None:
        signs = 0
        for i in range(44):
            side, along = 1 if i % 2 else -1, i * 62 + self.rng.uniform(-20, 20)
            edge = self.rng.uniform(24, 58)
            if self.is_free(self.at + along, side * (HALF + edge)):
                actor = self.beside("alien", along, edge, side, motion="jump", size=self.rng.uniform(0.85, 1.25))
                if i % 5 == 0:
                    actor.text, signs = ALIEN_SIGNS[signs % len(ALIEN_SIGNS)], signs + 1
        self.beside("ufo", 1300, 200, motion="spin", above=26)

    def go_on(self, gap: float, dt: float) -> None:
        if -2900 < gap < 1200 and self.every("cheer", 0.9, dt):
            self.sound("cheer", self.run.car.spot, 0.8)


class AliensDrive(Act):
    news = "The visitors have found a car rental. Mind the saucers near {}."
    remark = "Who gave them a licence?"
    SEEN, QUIET = 8000.0, 14.0
    COLORS = ((120, 230, 160), (250, 130, 200), (130, 190, 255), (255, 210, 90), (190, 150, 255), (255, 140, 100))

    def begin(self) -> None:
        self.cars = [self.car(Vehicle.SAUCER, color, 1500 + i * 230, (i * 2) % 3 - 1, 440) for i, color in enumerate(self.COLORS)]
        self.mother = Actor("ufo", self.run.car.spot.moved(-900), above=330, size=2.6, motion="spin")
        self.actors.append(self.mother)

    def go_on(self, gap: float, dt: float) -> None:
        if not self.has_begun:
            return
        if self.every("swerve", 1.7, dt):    # they have not quite understood what lanes are for
            for car in self.cars:
                if car.is_led:
                    car.change_to(self.rng.choice([lane for lane in (-1, 0, 1) if abs(lane - car.lane) == 1]), self.run.car.spot, self.run.traffic.cars)
        if self.every("hum", 0.85, dt):
            nearest = min(self.cars, key=lambda car: abs(car.spot.travelled - self.run.car.spot.travelled))
            self.sound("ufo", nearest.spot, 0.6)
        for i, car in enumerate(self.cars):
            car.rise(self.run.traffic.cars, dt)
            if car.is_led:
                self.lead(car, 170 + i * 105)
        if self.time > 24:
            self.let_go(self.cars, 700)
        if self.time < 12:
            here = self.run.car.spot
            self.mother.spot = Spot(here.road, here.distance, 0).moved(-900 + 1900 * min(1.0, self.time / 6))
        else:
            self.mother.above += 60 * dt * (self.time - 11) ** 2
            self.mother.life = min(self.mother.life, self.mother.age + 6)


# --- gangsters ---

SALT, PEPPER = (70, 74, 92), (126, 30, 40)


class Shootout(Act):
    news = "Two gangs are settling a bill near {}. Keep your head down!"
    remark = "Were those real bullets?!"
    SEEN, QUIET = 7000.0, 13.0
    LASTS = 20.0

    def begin(self) -> None:
        self.make_room(2600, 7000)
        self.gang = [self.car(Vehicle.GANGSTER, SALT, 1700, -1, 450), self.car(Vehicle.GANGSTER, PEPPER, 1640, 1, 450)]
        self._safe = 0.0

    def go_on(self, gap: float, dt: float) -> None:
        if not self.has_begun:
            return
        run, (a, b) = self.run, self.gang
        if self.time > self.LASTS:
            self.let_go(self.gang, 930)
            return
        for car, phase in ((a, 0.0), (b, 2.0)):
            self.lead(car, 330 + 60 * math.sin(self.time * 1.3 + phase))
        self._safe -= dt
        for car, other in ((a, b), (b, a)):
            if self.time * 1.1 % 2 < 1.3 and self.rng.random() < dt * 5:
                self._fire(car, other)

    def _fire(self, shooter: Weaver, target: Weaver) -> None:
        run, gap = self.run, shooter.spot.to(target.spot)
        if not gap:
            return
        start = shooter.spot.moved(0, math.copysign(13, gap[1]))
        end = target.spot.moved(self.rng.uniform(-60, 60), self.rng.uniform(-10, 10))
        run.events.publish(ShotEvent(start.place.elementwise() + (0, 11, 0), end.place.elementwise() + (0, self.rng.uniform(4, 22), 0)))
        self.sound("shot", shooter.spot, 0.7, 3200)
        me = run.car.spot
        ahead, aside = shooter.spot.to(me) or (1e9, 0)
        if (self._safe <= 0 and not run.is_wrecked and min(0, gap[0]) - 45 < ahead < max(0, gap[0]) + 45 and min(0, gap[1]) < aside < max(0, gap[1])
                and self.rng.random() < 0.5):
            self._safe = 1.2
            run.take_shot()


class Chase(Act):
    news = "Police are after the gangs. Let them through!"
    remark = "Better them than us."
    SEEN, QUIET = 7500.0, 12.0
    LASTS = 19.0

    def begin(self) -> None:
        self.gang = [self.car(Vehicle.GANGSTER, SALT, -480, 1, 930), self.car(Vehicle.GANGSTER, PEPPER, -640, -1, 930)]
        self.police = [self.car(Vehicle.POLICE, (255, 255, 255), -980 - i * 230, (i + 1) % 3 - 1, 930) for i in range(3)]
        self.helicopter = Actor("helicopter", self.police[0].spot, above=170, motion="hover")
        self.actors.append(self.helicopter)

    def go_on(self, gap: float, dt: float) -> None:
        if not self.has_begun:
            return
        run, here = self.run, self.run.car.spot
        for i, car in enumerate((*self.gang, *self.police)):
            self.lead(car, (740, 620, 440, 320, 200)[i], 930)
            car.is_led = False
        if self.time > self.LASTS:
            self.let_go([*self.gang, *self.police], 930)
        self.helicopter.spot = Spot(self.police[0].spot.road, self.police[0].spot.distance, 40 * math.sin(self.time * 0.7)).moved(120)
        if self.time > self.LASTS + 4:
            self.helicopter.above += 90 * dt
            self.helicopter.life = min(self.helicopter.life, self.helicopter.age + 6)
        nearest = min(self.police, key=lambda car: abs(car.spot.travelled - here.travelled))
        if self.every("siren", 1.18, dt):
            self.sound("siren", nearest.spot, 0.7, 3000)
        if self.time < self.LASTS and self.rng.random() < dt * 1.5:
            shooter = self.gang[1]
            run.events.publish(ShotEvent(shooter.spot.place.elementwise() + (0, 11, 0), self.police[0].spot.place.elementwise() + (0, 14, 0)))
            self.sound("shot", shooter.spot, 0.6, 3000)


class Roadblock(Act):
    news = "They got them! Roadblock near {}: one lane is closed."
    remark = "That will be a long night for them."

    def prepare(self) -> None:
        side = self.side
        self.put("police_car", self.at, side * LANE, turned=1.45, effect="crash", half=(15, 24), tall=16)
        for i in range(9):
            self.put("cone", self.at - 760 + i * 80, side * (122 - i * 9.5), effect="bump", half=(4, 4), tall=9, is_light=True)
        self.beside("arrows", -800, 26, turned=0.0, text="<<<" if side > 0 else ">>>")
        self.beside("police_car", -170, 40, turned=0.3), self.beside("police_car", 330, 46, turned=2.6)
        self.beside("gang_car", 70, 58, turned=0.5, color=SALT), self.beside("gang_car", 175, 46, turned=-0.4, color=PEPPER)
        for i in range(4):
            self.beside("gangster", 10 + i * 48, 26, phase=i * 1.3)
        for along, edge in ((-60, 22), (-25, 50), (215, 24), (260, 40)):
            self.beside("officer", along, edge)

    def go_on(self, gap: float, dt: float) -> None:
        if -1200 < gap < 2600 and self.every("siren", 2.36, dt):
            self.sound("siren", Spot(self.road, self.at), 0.35)


# --- lorries ---

SLIME = (130, 240, 60)


class LostLoad(Act):
    news = "Lorries are losing their load near {}. Please do not touch it."
    remark = "Was it supposed to glow?"
    SEEN, QUIET = 7500.0, 13.0

    def begin(self) -> None:
        self.make_room(2600, 7000)
        self.lorries = [self.car(Vehicle.HAULER, (250, 190, 60), 1700, 0, 455), self.car(Vehicle.HAULER, (110, 200, 120), 2300, self.rng.choice((-1, 1)), 455)]
        self._dropped = [0, 0]

    def go_on(self, gap: float, dt: float) -> None:
        if not self.has_begun:
            return
        for i, (lorry, pause) in enumerate(zip(self.lorries, (0.55, 0.95))):
            ahead = (self.run.car.spot.to(lorry.spot) or (-1.0, 0))[0]
            if self._dropped[i] >= 16 or ahead < 110:
                self.let_go([lorry], 520)
                continue
            self.lead(lorry, (520, 820)[i])
            if ahead > 1900:
                continue
            if self.every(f"swing{i}", 2.4, dt):
                lorry.change_to(self.rng.choice((-1, 0, 1)), self.run.car.spot, self.run.traffic.cars)
            if self.every(f"drop{i}", pause, dt):
                self._dropped[i] += 1
                behind = lorry.spot.moved(-lorry.vehicle.length / 2 - 8, self.rng.uniform(-9, 9))
                if i == 0:
                    self.actors.append(Actor("barrel", behind, speed=330, aside=self.rng.uniform(-22, 22), friction=1.1, motion="roll", effect="bump", half=(7, 8), tall=14,
                                             is_light=True, color=self.rng.choice(((255, 206, 50), (255, 140, 50), (120, 220, 80)))))
                    self.sound("clank", behind, 0.6)
                else:
                    self.actors.append(Actor("slime", behind, turned=self.rng.uniform(0, 6), effect="slick", half=(20, 20), tall=2, size=self.rng.uniform(0.85, 1.2)))
                    self.sound("splash", behind, 0.6)


class Spill(Act):
    news = "Green slime all over {}. Experts say: harmless."
    remark = "Harmless. Of course."
    SEEN = 3400.0

    def prepare(self) -> None:
        for i in range(13):
            lane = self.rng.choice((-1, 0, 1))
            self.put("slime", self.at + i * 260, lane * LANE + self.rng.uniform(-14, 14), turned=self.rng.uniform(0, 6), effect="slick", half=(22, 22), tall=2,
                     size=self.rng.uniform(0.9, 1.4))
        self.beside("lorry_wreck", 220, 105, turned=0.5, color=(110, 200, 120))
        for along, edge in ((40, 30), (90, 62), (350, 34), (420, 60), (1100, 30), (1160, 48), (1900, 32)):
            self.beside("cleaner", along, edge, motion="wave")
        for along, edge in ((60, 90), (150, 40), (185, 58), (380, 90), (1130, 80), (1930, 60), (1960, 44)):
            self.beside("barrel", along, edge, color=(255, 206, 50))
        for i in range(12):
            along, side = 700 + i * 210, self.rng.choice((-1, 1))
            if self.is_free(self.at + along, side * (HALF + 70)):
                self.beside("mushroom", along, 70, side, size=self.rng.uniform(0.3, 0.7))


class Chickens(Act):
    news = "Experts were wrong. Giant chickens near {}."
    remark = "Now we know why it crossed the road."
    SEEN = 3700.0

    def prepare(self) -> None:
        self.birds = [self.put("chicken", self.at + i * 760, self.rng.uniform(-150, 150), aside=self.rng.choice((-1, 1)) * self.rng.uniform(46, 74), motion="walk", effect="bump",
                               half=(17, 21), tall=70) for i in range(5)]
        for i in range(24):
            along, side = i * 160, self.rng.choice((-1, 1))
            edge = self.rng.uniform(50, 130)
            if self.is_free(self.at + along, side * (HALF + edge)):
                if i % 4:
                    self.beside("mushroom", along, edge, side, size=self.rng.uniform(0.8, 1.9))
                else:
                    self.beside("egg", along, edge, side, size=self.rng.uniform(0.9, 1.4))

    def go_on(self, gap: float, dt: float) -> None:
        for bird in self.birds:
            if bird.knocked is None:
                if abs(bird.spot.lateral) > 205:
                    bird.aside = -math.copysign(bird.aside, bird.spot.lateral)
                bird.turned = math.copysign(math.pi / 2, bird.aside)
        if -3700 < gap < 1500 and self.every("cluck", 1.3, dt):
            nearest = min(self.birds, key=lambda bird: abs(bird.spot.travelled - self.run.car.spot.travelled))
            self.sound("cluck", nearest.spot, 0.8, 1500)


# --- lizards ---

GREEN, SAND, RUST = (96, 150, 90), (190, 160, 96), (176, 96, 66)


class Escape(Act):
    news = "A transport of the Dino Park has tipped over near {}."
    remark = "Something moved in the trees."

    def prepare(self) -> None:
        self.beside("cage", 0, 105, turned=0.45)
        for along, edge in ((-90, 34), (-120, 66), (110, 30)):
            self.beside("ranger", along, edge, motion="wave")
        for along, edge in ((60, 60), (84, 74), (70, 88)):
            self.beside("egg", along, edge, size=0.55)
        for i in range(11):
            self.put("print", self.at + 170 + i * 64, self.side * (150 - i * 32), turned=-self.side * 0.75)
        self.runner = self.beside("raptor", 1250, 40, turned=-self.side * math.pi / 2, color=GREEN)

    def go_on(self, gap: float, dt: float) -> None:
        if gap < -350 and abs(self.runner.spot.lateral) < 420:
            self.runner.aside = -self.side * 250
        else:
            self.runner.aside = 0.0
        if -2600 < gap < 2400 and self.every("thump", 1.15, dt):
            self.sound("thump", Spot(self.road, self.at + 1000), 0.9, 4200)


class Raptors(Act):
    news = "The raptors are out near {}. They are faster than we thought."
    remark = "They only wanted to play. Right?"
    SEEN = 8500.0
    LASTS = 15.0
    PACK = ((-1, 46, 120, GREEN), (-1, 78, -20, SAND), (1, 44, 210, RUST), (1, 74, 60, GREEN), (0, 0, 520, SAND), (0, 0, 760, RUST), (1, 60, -90, SAND))

    def begin(self) -> None:
        self.pack = []
        for side, edge, ahead, color in self.PACK:
            if side < 0 and self.road.landscape.has_sea:
                edge *= 0.7
            spot = self.run.car.spot.moved(-620 + ahead * 0.4)
            raptor = Actor("raptor", Spot(spot.road, spot.distance, side * (HALF + edge)), effect="bump", half=(20, 7), tall=26, phase=self.rng.uniform(0, 6), color=color)
            self.pack.append(raptor)
            self.actors.append(raptor)

    def go_on(self, gap: float, dt: float) -> None:
        if not self.has_begun:
            return
        here = self.run.car.spot
        for raptor, (side, edge, ahead, _) in zip(self.pack, self.PACK):
            away = here.to(raptor.spot)
            if raptor.knocked is not None or not away:
                continue
            if self.time < self.LASTS:
                raptor.speed = max(150.0, min(900.0, self.run.car.speed + (ahead - away[0]) * 0.9))
                wanted = side * (HALF + edge) if side else 150 * math.sin(self.time * 0.8 + raptor.phase)
            else:
                raptor.speed = 420.0
                wanted = (side or 1) * 620
                raptor.life = min(raptor.life, raptor.age + 6)
            raptor.aside = max(-190.0, min(190.0, (wanted - raptor.spot.lateral) * 1.6))
            raptor.turned = math.atan2(raptor.aside, max(250.0, raptor.speed))
        if self.time < self.LASTS and self.every("screech", 1.9, dt):
            self.sound("screech", self.rng.choice(self.pack).spot, 0.7, 1500)


class Giant(Act):
    news = "It stands across the road near {}. It is friendly. Drive between the legs."
    remark = "I touched it! I touched its knee!"

    def prepare(self) -> None:
        self.put("giant", self.at, 0, turned=0.0)
        self.put("giant_neck", self.at, 0, turned=0.0, motion="sway")
        for along in (-112, 112):
            for side in (-1, 1):
                self.put("", self.at + along, side * 172, effect="crash", half=(20, 18), tall=200)
        self.rex = self.beside("raptor", 1500, 150, size=4.2, color=RUST)
        for i in range(4):
            self.put("flyer", self.at - 300 + i * 420, 0, above=230 + i * 34, motion="circle", phase=i * 1.7)

    def go_on(self, gap: float, dt: float) -> None:
        if -2600 < gap < 2400 and self.every("thump", 1.9, dt):
            self.sound("thump", Spot(self.road, self.at), 0.8, 2600)
        if gap < -700 and self.every("roar", 5.0, dt):
            self.sound("roar", self.rex.spot, 1.0, 2400)


STORIES: dict[str, tuple[type[Act], type[Act], type[Act]]] = {
    "The visitors": (Landing, Cheering, AliensDrive),
    "The gang war": (Shootout, Chase, Roadblock),
    "The lost load": (LostLoad, Spill, Chickens),
    "The Dino Park": (Escape, Raptors, Giant),
}


class Stories:
    """Two of them on every journey, with one act in each stage."""

    POINTS, FLOW = 3000, 0.12        # for every act that has been seen
    LEFT_BEHIND = 2600.0

    def __init__(self, rng: Random) -> None:
        self._rng = rng
        self.chosen = tuple(rng.sample(sorted(STORIES), 2))
        self.actors: list[Actor] = []
        self.act: Act | None = None
        self.met = self.seen = 0
        self._road: Road | None = None

    @property
    def dangers(self) -> list[Actor]:
        return [actor for actor in self.actors if actor.is_dangerous]

    def step(self, run: "Run", dt: float) -> None:
        here = run.car.spot
        if here.road is not self._road:
            self._road = here.road
            self._raise_curtain(run, here.road)
        if self.act:
            self.act.step(dt)
            if not self.act.is_seen and here.road is self.act.road and here.distance > self.act.at + self.act.SEEN:
                self.act.is_seen = True
                self.seen += 1
                run.reward(self.POINTS, self.FLOW)
                if not run.passenger.request:
                    run.events.publish(PassengerEvent(self.act.remark, None))
        for actor in self.actors:
            actor.step(dt)
        self.actors[:] = [actor for actor in self.actors if actor.age < actor.life and (gap := here.to(actor.spot)) and gap[0] > -self.LEFT_BEHIND]
        self._lead_traffic(run, dt)

    def _raise_curtain(self, run: "Run", road: Road) -> None:
        row = len(run.route) - 1
        story, number = divmod(row, 3)
        self.act = STORIES[self.chosen[min(story, 1)]][number](run, road, self._rng, self.actors)
        self.met += 1

    def _lead_traffic(self, run: "Run", dt: float) -> None:
        """Other cars push small things aside, and change the lane for big ones."""
        dangers = [actor for actor in self.dangers if actor.effect != "slick"]
        for car in run.traffic.cars:
            if isinstance(car, Weaver) and not car.is_led:
                car.weave(run.car.spot, run.traffic.cars + dangers, dt)
        for car in run.traffic.cars if dangers else ():
            for actor in dangers:
                gap = car.spot.to(actor.spot)
                if not gap or not -60 < gap[0] < 800 or abs(gap[1]) > 34:
                    continue
                if actor.is_light:
                    if abs(gap[0]) < car.vehicle.length / 2 + 6 and abs(gap[1]) < car.vehicle.width / 2 + 5:
                        actor.knock(car.speed * 0.9, math.copysign(60, gap[1]))
                elif car.wanders and gap[0] > 0:
                    self._dodge(run, car, actor, gap[0])

    @staticmethod
    def _dodge(run: "Run", car, actor: Actor, ahead: float) -> None:
        def is_open(lane: int) -> bool:
            lateral = car.spot.lateral + (lane - car.lane) * LANE
            return abs(lateral - actor.spot.lateral) > 40 and not any(
                other is not car and (gap := car.spot.to(other.spot)) and abs(gap[0]) < 130 and abs(car.spot.lateral + gap[1] - lateral) < 40 for other in run.traffic.cars)

        if abs(car.wanted_lateral - actor.spot.lateral) > 40:
            return    # on its way already
        lanes = [lane for lane in (-1, 0, 1) if abs(lane - car.lane) == 1 and is_open(lane)]
        if lanes:
            car.lane, car.blinks = min(lanes, key=abs), 0
        else:
            car.speed = min(car.speed, max(0.0, (ahead - 90) * 0.9))
