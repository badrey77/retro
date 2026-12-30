"""The course of a day: rides, waves, hits, points, lives."""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum, auto

from pygame import Vector3

from .events import BlastEvent, BreakEvent, CatchEvent, CueEvent, EnemyShotEvent, HitEvent, ShotEvent, ThudEvent, TimeEvent
from .armory import PLAIN, Loadout
from .gun import GUNS, Revolver
from .missiles import Hazard, Missile
from .people import Person, State
from .places import PLACES, Place
from .props import Prop
from .ride import Ride, View
from .chapters import REDWATER, Chapter
from .modes import ARCADE, Mode
from .script import Scene
from .space import Box


@dataclass(frozen=True)
class Skill:
    name: str
    lives: int
    patience: float       # how long they aim
    worth: float


SKILLS = Skill("Easy", 7, 1.45, 1.0), Skill("Normal", 5, 1.0, 1.5), Skill("Hard", 3, 0.72, 2.0)


class Phase(Enum):
    RIDE = auto()
    FIGHT = auto()
    LAST = auto()        # the last one falls, slowly
    DONE = auto()        # all scenes are over
    OVER = auto()        # no life left


class Tally:
    def __init__(self) -> None:
        self.shots = self.hits = self.heads = self.hands = self.hats = self.friends = self.things = 0
        self.perfect = 0                    # stages without a miss and without a wound
        self.caught = self.bounties = 0     # wanted people: taken alive, and all of them
        self.fastest = 0.0                  # of the duels, in seconds
        self.par = 0.0                      # of all chapters so far

    def duel(self, took: float) -> None:
        self.fastest = min(self.fastest or took, took)

    @property
    def accuracy(self) -> float:
        return self.hits / self.shots if self.shots else 0.0


class Shootout:
    POINTS = {Person.HEAD: 300, Person.BODY: 100, Person.HAND: 500, Person.HAT: 200}
    NOTES = {Person.HEAD: "Bullseye", Person.HAND: "Disarmed", Person.HAT: "Hat off"}
    LAST_TIME = 2.5         # seconds on the clock on the wall
    GROUND = Box((-400, -1, -400), (400, 0, 400), "dust")

    SECONDS = {Person.HEAD: 2.0, Person.BODY: 1.0, Person.HAND: 2.5, Person.HAT: 0.5}       # in time attack
    WORTH = 0.90, 0.66, 0.56           # of these seconds, on the three levels
    LOST, FRIEND_LOST, PERFECT, BOSS, MOST = 5.0, 6.0, 5.0, 6.0, 60.0
    SHORT = 2.6             # seconds of a ride that begins with a cut

    def __init__(self, skill: int = 1, chapter: Chapter = REDWATER, before: "Shootout | None" = None, mode: Mode = ARCADE, loadout: Loadout | None = None) -> None:
        """before: the chapter that was just won. Its points count on; the lives are full again."""
        self.mode = before.mode if before else mode
        self.loadout = (loadout or (before.loadout if before else PLAIN)) if self.mode.own_gun else PLAIN
        self.continues = before.continues if before else self.mode.continues        # for the whole ride
        self.clock = before.clock if before else self.mode.clock
        self.pay = before.pay if before else 0          # points that are not yet paid out
        self.flaws = 0                                  # of this stage: misses and wounds
        self.is_perfect = False                         # the stage that has just ended
        self.stage_time = 0.0                           # seconds of fighting
        self.chapter, scenes = chapter, chapter.scenes
        self.skill, self.scenes = SKILLS[skill], scenes
        self.lives, self.points, self.streak = self.full, before.points if before else 0, 0
        self.gun, self.tally = Revolver(self.loadout), before.tally if before else Tally()
        self.tally.par += chapter.par
        self.tally.bounties += len(chapter.posters)
        self.place: Place = PLACES[scenes[0].place if scenes else "town"]
        self.props: list[Prop] = self.place.furnish()
        self.people: list[Person] = []
        self.missiles: list[Missile] = []
        self._hazards: list[Hazard] = []
        self._wave_time = 0.0
        self.events: list = []
        self.time = 0.0                 # of the whole day
        self.fires: list[Vector3] = []  # houses that burn
        self.hurt = 9.0                 # seconds since the player was hit
        self.scene_at = -1
        self.last: Person | None = None
        self.last_time = 0.0
        self._next_scene()

    # --- the course ---

    @property
    def scene(self) -> Scene:
        return self.scenes[self.scene_at]

    @property
    def stage(self) -> int:
        """Its number in the whole story."""
        if self.chapter.is_mixed:
            return max(0, self.scene_at) + 1
        return self.chapter.first + max(0, self.scene_at)

    def _next_scene(self) -> None:
        if self.scene_at + 1 >= len(self.scenes):
            self._enter(Phase.DONE)
            self.events.append(CueEvent("clear"))
            return
        self.scene_at += 1
        self._ride, self.wave_at = Ride(self.scene.ride), -1
        if self.scene.place != self.place.key:
            self.place, self.people = PLACES[self.scene.place], []
            self.props = self.place.furnish()
        elif self.chapter.is_mixed:
            self.people, self.props = [], self.place.furnish()
        if self.chapter.is_mixed:
            self.fires = []
        self.flaws, self.stage_time = 0, 0.0
        self.gun, self.missiles = self._new_gun(), []
        self._enter(Phase.RIDE)
        if self.chapter.is_mixed:
            self.phase_time = max(0.0, self._ride.seconds - self.SHORT)
        self.events.append(CueEvent("scene"))

    def _new_gun(self) -> Revolver:
        return GUNS[self.scene.look]() if self.scenes and self.scene.look in GUNS else Revolver(self.loadout)

    @property
    def full(self) -> int:
        """All the stars that somebody has at the start."""
        return self.skill.lives + self.loadout.vest

    @property
    def patience(self) -> float:
        """How long they aim; in some modes less and less."""
        return self.skill.patience * max(0.35, self.mode.faster ** max(0, self.scene_at))

    def _enter(self, phase: Phase) -> None:
        self.phase, self.phase_time = phase, 0.0

    def _next_wave(self) -> None:
        self.wave_at += 1
        self.people = [f for f in self.people if f.state in (State.FALLS, State.GIVES_UP) or f.is_friend and f.is_active] if self.wave_at else []
        for role in self.scene.waves[self.wave_at]:
            person = Person(role)
            person.patience = self.patience * self._light_share
            person.flow = self.place.flow
            self.people.append(person)
        hazards = self.scene.hazards
        self._hazards, self._wave_time = list(hazards[self.wave_at]) if self.wave_at < len(hazards) else [], 0.0
        self.events.append(CueEvent("wave"))

    @property
    def _light_share(self) -> float:
        """Whoever stands in the light of a lamp is easier to hit."""
        return 1 - 0.13 * sum(p.key == "lamp" and not p.is_broken for p in self.props)

    @property
    def boss(self) -> Person | None:
        return next((p for p in self.people if p.role.name and p.role.health > 1 and p.is_danger), None)

    @property
    def wanted(self) -> Person | None:
        return next((p for p in self.people if p.role.wanted and p.is_danger), None)

    @property
    def needs_blast(self) -> bool:
        """Everybody is down, but the way is still closed."""
        return self.phase is Phase.FIGHT and self.is_blocked and not any(p.is_danger for p in self.people)

    @property
    def is_blocked(self) -> bool:
        return bool(self.scene.goal) and any(p.key == self.scene.goal and not p.is_broken for p in self.props)

    @property
    def view(self) -> View:
        return self._ride.view(self.phase_time if self.phase is Phase.RIDE else self._ride.seconds)

    @property
    def is_playing(self) -> bool:
        return self.phase in (Phase.RIDE, Phase.FIGHT)

    @property
    def pace(self) -> float:
        """Slow motion while the last one of a scene falls."""
        return 1.0 if self.phase is not Phase.LAST else 0.28 if self.phase_time < 1.5 else 0.85

    @property
    def multiplier(self) -> int:
        return min(5, 1 + self.streak // 4)

    def revive(self) -> None:
        """After the last life: a new start, for half of the points."""
        self.continues -= 1
        self.lives, self.points, self.streak = self.full, self.points // 20 * 10, 0
        self.gun = self._new_gun()

    def go_on(self) -> None:
        """The same wave again."""
        self.revive()
        self.wave_at -= 1
        self.people, self.missiles = [], []
        self._enter(Phase.FIGHT)
        self._next_wave()

    # --- every frame ---

    def update(self, dt: float) -> None:
        self.phase_time += dt
        self.hurt += dt
        if self.phase in (Phase.DONE, Phase.OVER):
            return
        self.time += dt
        dt *= self.pace
        if self.gun.update(dt):
            self.events.append(CueEvent("loaded"))
        for prop in self.props:
            if prop.update(dt):
                self._blast(prop.place, prop.kind.blast, prop)
        eye = self.view.place
        for person in self.people[:]:
            if person.place.z > 90:
                self.people.remove(person)
                continue
            if person.role.glass:
                person.reflect(next((p for p in self.people if p.role.how == "appear"), None))
                continue
            was_up, was_hidden = not person.has_landed, person.state is State.HIDES
            if person.update(dt, eye) and self.phase is Phase.FIGHT:
                self._harm(person, eye)
            elif person.role.gatling and person.state is State.SHOT and int(person.time / 0.09) != int((person.time - dt) / 0.09):
                self.events.append(EnemyShotEvent(person.gun))
            if was_hidden and person.role.how == "appear" and person.state is State.COMES:
                self.events.append(ThudEvent(Vector3(person.goal)))
            if was_up and person.has_landed:
                self.events.append(ThudEvent(Vector3(person.place)))
        self._fly(dt, eye)
        if self.phase is Phase.FIGHT:
            self._count(dt)
        if self.phase is Phase.RIDE and self.phase_time >= self._ride.seconds:
            self._enter(Phase.FIGHT)
            self._next_wave()
        elif self.phase is Phase.FIGHT and not (self.missiles or self._hazards) and not any(p.is_danger for p in self.people):
            for person in self.people:
                if person.role.calm and person.is_active and person.state is not State.LEAVES:
                    person.enter(State.LEAVES)          # the crowd runs
            if self.wave_at + 1 < len(self.scene.waves):
                self._next_wave()
            elif not self.is_blocked:
                self.last_time = 0.0
                self.events.append(CueEvent("last"))
                self._enter(Phase.LAST)
                self._judge()
        elif self.phase is Phase.LAST and self.phase_time > (self.LAST_TIME if self.last else 0.6):
            for person in self.people:
                if person.is_friend and person.is_active and person.state is not State.LEAVES:
                    person.enter(State.LEAVES)
            self.last = None
            self._next_scene()

    def _count(self, dt: float) -> None:
        """The clock only runs while there is something to shoot at."""
        self.stage_time += dt
        if self.mode.clock:
            before, self.clock = self.clock, max(0.0, self.clock - dt)
            if self.clock < 10 and math.ceil(self.clock) != math.ceil(before):
                self.events.append(CueEvent("hurry"))
            self._look_at_clock()

    def _look_at_clock(self) -> None:
        if self.clock <= 0 and self.phase is Phase.FIGHT:
            self._enter(Phase.OVER)
            self.events.append(CueEvent("over"))

    def _add_time(self, seconds: float, place: Vector3 | None = None, note: str = "") -> None:
        if self.mode.clock:
            if place and seconds > 0:              # later, a hit brings less
                stage = self.chapter.first + max(0, self.scene_at)
                seconds = max(0.1, round(seconds * self.WORTH[SKILLS.index(self.skill)] * 0.985 ** stage, 1))
            self.clock = max(0.0, min(self.MOST, self.clock + seconds))
            self.events.append(TimeEvent(seconds, Vector3(place) if place else None, note))
            self._look_at_clock()

    def _judge(self) -> None:
        """The stage is over. A perfect one had no miss and no wound."""
        self.is_perfect = self.flaws == 0
        if self.chapter.key == "wanted":
            self.earn(max(0, round(40 - self.stage_time)) * 100)
        if not self.is_perfect:
            return
        self.tally.perfect += 1
        self.earn(1000)
        self._add_time(self.PERFECT)
        if self.chapter.is_mixed and self.lives < self.full and self.tally.perfect % 3 == 0:
            self.lives += 1
            self.events.append(CueEvent("life"))
        self.events.append(CueEvent("perfect"))

    def earn(self, points: int) -> None:
        self.points += points
        self.pay += points

    def take_pay(self) -> int:
        """A dollar for a hundred points."""
        dollars, self.pay = divmod(self.pay, 100)
        return dollars

    def _harm(self, person: Person, eye: Vector3) -> None:
        """Somebody has fired, thrown or arrived."""
        throws, how = person.role.throws, person.role.how
        if throws:
            start = person.gun if throws == "dynamite" else person.place + Vector3(0, 0.9, 1.4)
            if throws == "ball":
                self.events += [EnemyShotEvent(start), CueEvent("cannon")]
            else:
                self.events.append(CueEvent("fuse"))
            self.missiles.append(Missile(throws, start, eye - Vector3(0, 0.15, 0), 1.7 * self.patience ** 0.7))
            return
        if how == "torch":
            self.events += [CueEvent("fire"), ThudEvent(Vector3(person.place))]
            self.fires.append(person.place + Vector3(1.6 if person.place.x > 0 else -1.6, 0.6, 0))
        elif how == "drive":
            self.events.append(BlastEvent(Vector3(person.place), 0.01))
        else:
            self.events.append(EnemyShotEvent(person.gun))
        self._hurt()

    def _fly(self, dt: float, eye: Vector3) -> None:
        if self.phase is not Phase.FIGHT:
            return
        self._wave_time += dt
        for hazard in [h for h in self._hazards if h.after <= self._wave_time]:
            self._hazards.remove(hazard)
            self.missiles.append(Missile(hazard.key, Vector3(hazard.start), Vector3(hazard.goal) if hazard.goal else eye - Vector3(0, 0.1, 0), hazard.seconds * (1 if hazard.goal else self.patience ** 0.7)))
        for missile in self.missiles[:]:
            if missile.update(dt):
                self.missiles.remove(missile)
                if missile.flight.blast:
                    self.events.append(BlastEvent(missile.place + (missile.start - missile.place).normalize() * 2.5, 1.0))
                self.events.append(CueEvent("crash" if missile.key in ("rock", "switch") else "hurt"))
                self._hurt()

    def _hurt(self) -> None:
        if self.phase is not Phase.FIGHT:
            return
        self.hurt, self.streak = 0.0, 0
        self.flaws += 1
        self.events.append(CueEvent("hurt"))
        if self.mode.clock:
            self._add_time(-self.LOST)
            return
        self.lives -= 1
        if self.lives <= 0:
            self._enter(Phase.OVER)
            self.events.append(CueEvent("over"))

    # --- shooting ---

    def reload(self) -> None:
        if self.gun.reload():
            self.events.append(CueEvent("reload"))

    def fire(self, start: Vector3, way: Vector3) -> None:
        """Along a ray through the place at which the player aims."""
        if not self.is_playing:
            return
        fired = self.gun.fire()
        if fired is None:
            return
        if not fired:
            self.events.append(CueEvent("click"))
            return
        if self.gun.spread:
            self._scatter(start, way)
            return
        found = self._meets(start, way)
        rapid = self.gun.is_automatic          # nobody counts these bullets
        self.tally.shots += not rapid or bool(found and isinstance(found[1], (Person, Missile)))
        if not found:
            if not rapid:
                self._miss()
            self.events.append(ShotEvent(start, start + way * 80, ""))
            return
        t, thing, part = found
        end = start + way * t
        self.events.append(ShotEvent(start, end, "person" if isinstance(thing, Person) else "" if isinstance(thing, Missile) else thing.kind.stuff if isinstance(thing, Prop) else thing.stuff))
        if isinstance(thing, Person):
            self._hit(thing, part, end, way)
        elif isinstance(thing, Missile):
            self._catch(thing)
        elif isinstance(thing, Prop) and thing.kind.points and not thing.is_loose:
            self.tally.hits += 1
            self.tally.things += 1
            self._shatter(thing)
        elif not rapid:
            self._miss()

    def _miss(self) -> None:
        self.streak = 0
        self.flaws += 1

    def _scatter(self, start: Vector3, way: Vector3) -> None:
        """Pellets in a circle. Each one hits something, but nobody is hit twice."""
        right = way.cross(Vector3(0, 1, 0)).normalize()
        up, wide = right.cross(way), math.tan(math.radians(self.gun.spread))
        ways = [way] + [(way + (right * math.cos(a) + up * math.sin(a)) * wide * share).normalize() for share, count in ((0.5, 6), (1.0, 10)) for a in (i * math.tau / count for i in range(count))]
        self.tally.shots += 1
        before, met = self.tally.hits, []
        for i, pellet in enumerate(ways):
            found = self._meets(start, pellet)
            t, thing, part = found or (80.0, None, "")
            end = start + pellet * t
            if i % 4 == 0:
                self.events.append(ShotEvent(start, end, "" if thing is None or isinstance(thing, Missile) else "person" if isinstance(thing, Person) else thing.kind.stuff if isinstance(thing, Prop) else thing.stuff, i > 0))
            if any(thing is other for other in met):
                continue
            met.append(thing)
            if isinstance(thing, Person) and thing.is_active and not (thing.role.glass and any(isinstance(m, Person) for m in met[:-1])):
                self._hit(thing, part, end, pellet)
            elif isinstance(thing, Missile) and thing in self.missiles:
                self._catch(thing)
            elif isinstance(thing, Prop) and thing.kind.points and not thing.is_loose and not thing.is_broken:
                self.tally.hits += 1
                self.tally.things += 1
                self._shatter(thing)
        if self.tally.hits == before:
            self._miss()
        self.tally.hits = min(self.tally.hits, before + 1)

    def _catch(self, missile: Missile) -> None:
        """Shot before it arrives."""
        self.missiles.remove(missile)
        self.tally.hits += 1
        self.tally.things += 1
        self.streak += 1
        flight = missile.flight
        self.events.append(CatchEvent(missile.key, Vector3(missile.place), self._gain(flight.points), flight.note))
        self._add_time(1.0, missile.place, flight.note)
        if flight.blast:
            self._blast(missile.place, flight.blast)

    def _meets(self, start: Vector3, way: Vector3):
        """What the bullet meets first."""
        found = []
        for box in (*self.place.solids, self.GROUND):
            t = box.meets(start, way)
            if t is not None:
                found.append((t, box, ""))
        for prop in self.props:
            if not prop.is_broken:
                t = prop.box.meets(start, way)
                if t is None and prop.kind.points:       # small things are easier to hit than they are large
                    middle = prop.middle - start
                    along = middle.dot(way)
                    if along > 0 and (middle - way * along).length() < 0.10 + along * 0.004:
                        t = along - 0.2
                if t is not None:
                    found.append((t, prop, ""))
        for missile in self.missiles:
            t = missile.meets(start, way)
            if t is not None:
                found.append((t, missile, ""))
        for person in self.people:
            touch = person.touched(start, way, (0.02 + 0.0025 * (person.place - start).length()) * self.gun.sight)
            if touch:
                found.append((touch[0], person, touch[1]))
        return min(found, key=lambda f: f[0]) if found else None

    def _gain(self, points: float) -> int:
        points = round(points * self.multiplier * self.skill.worth / 10) * 10
        self.earn(points)
        return points

    def _hit(self, person: Person, part: str, place: Vector3, way: Vector3) -> None:
        self.tally.hits += 1
        if person.role.glass:
            self.flaws += 1
            self._smash(person, place)
            return
        if person.is_friend:
            if part == Person.HAT:
                person.has_hat = False
                self.events.append(HitEvent(person, part, place, 0, "Careful!"))
                return
            self.tally.friends += 1
            self.points = max(0, self.points - 1000)
            self._add_time(self.LOST - self.FRIEND_LOST, place, "Not that one!")
            person.enter(State.LEAVES) if person.role.leave else person.fall(way)
            self.events.append(HitEvent(person, "friend", place, -1000, "Not that one!"))
            self._hurt()
            return
        note = self.NOTES.get(part, "")
        if part == Person.HAT:
            person.has_hat = False
            self.tally.hats += 1
            self.events.append(HitEvent(person, part, place, self._gain(self.POINTS[part]), note))
            self._add_time(self.SECONDS[part], place, note)
            return
        quick = part != Person.HAND and person.state is State.AIMS and person.share < 0.35
        points = self.POINTS[part] + (100 if quick else 0)
        self._add_time(self.SECONDS[part] + 0.5 * quick, place, note or ("Quick" if quick else ""))
        loss = 1 if person.role.under else (2 if part == Person.HEAD else 1) * self.gun.power
        if person.health > loss:
            person.health -= loss
            points *= max(1.0, self.gun.power)        # a strong gun needs fewer hits, and earns the same
            person.stagger()
            self.streak += 1
            self.events.append(HitEvent(person, part, place, self._gain(points), note))
            return
        person.health = 0
        if person.role.wanted:
            points = 3000 if part == Person.HAND else 1000
            note = "Alive!" if part == Person.HAND else "Dead"
            self.tally.caught += part == Person.HAND
        elif person.role.name and person.role.health > 1:
            points += 2500
            self._add_time(self.BOSS)
        if part == Person.HAND:
            self.tally.hands += 1
            person.disarm()
        else:
            self.tally.heads += part == Person.HEAD
            person.fall(way)
        self.streak += 1
        self.last = person
        self.events.append(HitEvent(person, part, place, self._gain(points), note or ("Quick" if quick else "")))
        if person.role.how == "drive":          # the boiler
            person.enter(State.GONE)
            self.last = None
            self._blast(person.place + Vector3(0, 1, 0), 6.0)

    def _smash(self, person: Person, place: Vector3) -> None:
        """Only a mirror."""
        person.is_smashed = True
        self.streak = 0
        mirror = min((p for p in self.props if p.key == "mirror"), key=lambda p: (p.place - person.place).length())
        mirror.is_broken = True
        self.events += [BreakEvent(mirror, 0), HitEvent(person, "glass", place, 0, "Only a mirror!")]

    def _shatter(self, prop: Prop) -> None:
        points = self._gain(prop.kind.points)
        self.events.append(BreakEvent(prop, points))
        if prop.kind.drops:
            prop.is_loose = True
            return
        prop.is_broken = True
        if prop.kind.gives == "life":
            self._add_time(5.0, prop.middle)
            self.lives = min(self.full + 1, self.lives + 1)
            self.events.append(CueEvent("life"))
        if prop.kind.blast:
            self._blast(prop.place, prop.kind.blast, prop)

    def _blast(self, at: Vector3, reach: float, prop: Prop | None = None) -> None:
        """Something explodes, or a chandelier comes down."""
        drops = bool(prop and prop.kind.drops)
        self.events.append(BlastEvent(Vector3(at), -reach if drops else reach))
        for person in self.people:
            way = person.place - at
            if person.role.how in ("drive", "glass") or person.is_sly and person.share <= person.DRAWS:
                continue
            if person.is_active and not person.is_friend and Vector3(way.x, 0, way.z).length() < reach and abs(way.y) < 3.4:
                if person.health > 3:
                    person.health -= 3
                    person.stagger()
                    self.events.append(HitEvent(person, Person.BODY, person.place + Vector3(0, 1.2, 0), self._gain(250), "Boom"))
                    self._add_time(1.5, person.place + Vector3(0, 1.2, 0), "Boom")
                    continue
                person.health = 0
                person.fall(way if way.length() > 0.1 else Vector3(0, 0, -1))
                self.last = person
                self.tally.hits += 1
                self.events.append(HitEvent(person, Person.BODY, person.place + Vector3(0, 1.2, 0), self._gain(250), "Lights out" if drops else "Boom"))
                self._add_time(1.5, person.place + Vector3(0, 1.2, 0), "Lights out" if drops else "Boom")
        for other in self.props:
            if other.kind.tough and not other.is_broken and (other.place - at).length() < reach:
                other.is_broken = True
                self.events.append(BreakEvent(other, 0))
            if other is not prop and not other.is_broken and other.kind.points and not other.kind.drops and (other.place - at).length() < reach * 0.8 and not drops:
                self._shatter(other)
