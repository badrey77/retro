"""The course of a day: rides, waves, hits, points, lives."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from pygame import Vector3

from .events import BlastEvent, BreakEvent, CueEvent, EnemyShotEvent, HitEvent, ShotEvent, ThudEvent
from .gun import Revolver
from .people import Person, State
from .places import PLACES, Place
from .props import Prop
from .ride import Ride, View
from .chapters import REDWATER, Chapter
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

    def __init__(self, skill: int = 1, chapter: Chapter = REDWATER, before: "Shootout | None" = None) -> None:
        """before: the chapter that was just won. Its points count on; the lives are full again."""
        self.chapter, scenes = chapter, chapter.scenes
        self.skill, self.scenes = SKILLS[skill], scenes
        self.lives, self.points, self.streak = self.skill.lives, before.points if before else 0, 0
        self.gun, self.tally = Revolver(), before.tally if before else Tally()
        self.tally.par += chapter.par
        self.tally.bounties += len(chapter.posters)
        self.place: Place = PLACES[scenes[0].place if scenes else "town"]
        self.props: list[Prop] = self.place.furnish()
        self.people: list[Person] = []
        self.events: list = []
        self.time = 0.0                 # of the whole day
        self.hurt = 9.0                 # seconds since the player was hit
        self.scene_at = -1
        self.last: Person | None = None
        self.last_time = 0.0
        self._next_scene()

    # --- the course ---

    @property
    def scene(self) -> Scene:
        return self.scenes[self.scene_at]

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
        self._enter(Phase.RIDE)
        self.events.append(CueEvent("scene"))

    def _enter(self, phase: Phase) -> None:
        self.phase, self.phase_time = phase, 0.0

    def _next_wave(self) -> None:
        self.wave_at += 1
        self.people = [f for f in self.people if f.state in (State.FALLS, State.GIVES_UP) or f.is_friend and f.is_active] if self.wave_at else []
        for role in self.scene.waves[self.wave_at]:
            person = Person(role)
            person.patience = self.skill.patience * self._light_share
            person.flow = self.place.flow
            self.people.append(person)
        self.events.append(CueEvent("wave"))

    @property
    def _light_share(self) -> float:
        """Whoever stands in the light of a lamp is easier to hit."""
        return 1 - 0.13 * sum(p.key == "lamp" and not p.is_broken for p in self.props)

    @property
    def boss(self) -> Person | None:
        return next((p for p in self.people if p.role.health > 1 and p.is_danger), None)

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
        self.lives, self.points, self.streak = self.skill.lives, self.points // 20 * 10, 0
        self.gun = Revolver()

    def go_on(self) -> None:
        """The same wave again."""
        self.revive()
        self.wave_at -= 1
        self.people = []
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
                self._blast(prop, prop.kind.blast)
        eye = self.view.place
        for person in self.people[:]:
            if person.place.z > 90:
                self.people.remove(person)
                continue
            was_up = not person.has_landed
            if person.update(dt, eye) and self.phase is Phase.FIGHT:
                self.events.append(EnemyShotEvent(person.gun))
                self._hurt()
            elif person.role.gatling and person.state is State.SHOT and int(person.time / 0.09) != int((person.time - dt) / 0.09):
                self.events.append(EnemyShotEvent(person.gun))
            if was_up and person.has_landed:
                self.events.append(ThudEvent(Vector3(person.place)))
        if self.phase is Phase.RIDE and self.phase_time >= self._ride.seconds:
            self._enter(Phase.FIGHT)
            self._next_wave()
        elif self.phase is Phase.FIGHT and not any(p.is_danger for p in self.people):
            for person in self.people:
                if person.role.calm and person.is_active and person.state is not State.LEAVES:
                    person.enter(State.LEAVES)          # the crowd runs
            if self.wave_at + 1 < len(self.scene.waves):
                self._next_wave()
            elif not self.is_blocked:
                self.last_time = 0.0
                self.events.append(CueEvent("last"))
                self._enter(Phase.LAST)
        elif self.phase is Phase.LAST and self.phase_time > (self.LAST_TIME if self.last else 0.6):
            for person in self.people:
                if person.is_friend and person.is_active and person.state is not State.LEAVES:
                    person.enter(State.LEAVES)
            self.last = None
            self._next_scene()

    def _hurt(self) -> None:
        self.lives -= 1
        self.hurt, self.streak = 0.0, 0
        self.events.append(CueEvent("hurt"))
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
        self.tally.shots += 1
        found = self._meets(start, way)
        if not found:
            self.streak = 0
            self.events.append(ShotEvent(start, start + way * 80, ""))
            return
        t, thing, part = found
        end = start + way * t
        self.events.append(ShotEvent(start, end, "person" if isinstance(thing, Person) else thing.kind.stuff if isinstance(thing, Prop) else thing.stuff))
        if isinstance(thing, Person):
            self._hit(thing, part, end, way)
        elif isinstance(thing, Prop) and thing.kind.points and not thing.is_loose:
            self.tally.hits += 1
            self.tally.things += 1
            self._shatter(thing)
        else:
            self.streak = 0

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
        for person in self.people:
            touch = person.touched(start, way, 0.02 + 0.0025 * (person.place - start).length())
            if touch:
                found.append((touch[0], person, touch[1]))
        return min(found, key=lambda f: f[0]) if found else None

    def _gain(self, points: float) -> int:
        points = round(points * self.multiplier * self.skill.worth / 10) * 10
        self.points += points
        return points

    def _hit(self, person: Person, part: str, place: Vector3, way: Vector3) -> None:
        self.tally.hits += 1
        if person.is_friend:
            if part == Person.HAT:
                person.has_hat = False
                self.events.append(HitEvent(person, part, place, 0, "Careful!"))
                return
            self.tally.friends += 1
            self.points = max(0, self.points - 1000)
            person.enter(State.LEAVES) if person.role.leave else person.fall(way)
            self.events.append(HitEvent(person, "friend", place, -1000, "Not that one!"))
            self._hurt()
            return
        note = self.NOTES.get(part, "")
        if part == Person.HAT:
            person.has_hat = False
            self.tally.hats += 1
            self.events.append(HitEvent(person, part, place, self._gain(self.POINTS[part]), note))
            return
        quick = part != Person.HAND and person.state is State.AIMS and person.share < 0.35
        points = self.POINTS[part] + (100 if quick else 0)
        if person.health > (2 if part == Person.HEAD else 1):
            person.health -= 2 if part == Person.HEAD else 1
            person.stagger()
            self.streak += 1
            self.events.append(HitEvent(person, part, place, self._gain(points), note))
            return
        person.health = 0
        if person.role.wanted:
            points = 3000 if part == Person.HAND else 1000
            note = "Alive!" if part == Person.HAND else "Dead"
            self.tally.caught += part == Person.HAND
        elif person.role.health > 1:
            points += 2500
        if part == Person.HAND:
            self.tally.hands += 1
            person.disarm()
        else:
            self.tally.heads += part == Person.HEAD
            person.fall(way)
        self.streak += 1
        self.last = person
        self.events.append(HitEvent(person, part, place, self._gain(points), note or ("Quick" if quick else "")))

    def _shatter(self, prop: Prop) -> None:
        points = self._gain(prop.kind.points)
        self.events.append(BreakEvent(prop, points))
        if prop.kind.drops:
            prop.is_loose = True
            return
        prop.is_broken = True
        if prop.kind.gives == "life":
            self.lives = min(self.skill.lives + 1, self.lives + 1)
            self.events.append(CueEvent("life"))
        if prop.kind.blast:
            self._blast(prop, prop.kind.blast)

    def _blast(self, prop: Prop, reach: float) -> None:
        """Something explodes, or a chandelier comes down."""
        self.events.append(BlastEvent(Vector3(prop.place), reach if not prop.kind.drops else -reach))
        for person in self.people:
            way = person.place - prop.place
            if person.is_active and not person.is_friend and Vector3(way.x, 0, way.z).length() < reach and abs(way.y) < 3:
                if person.health > 3:
                    person.health -= 3
                    person.stagger()
                    self.events.append(HitEvent(person, Person.BODY, person.place + Vector3(0, 1.2, 0), self._gain(250), "Boom"))
                    continue
                person.health = 0
                person.fall(way if way.length() > 0.1 else Vector3(0, 0, -1))
                self.last = person
                self.tally.hits += 1
                self.events.append(HitEvent(person, Person.BODY, person.place + Vector3(0, 1.2, 0), self._gain(250), "Boom" if not prop.kind.drops else "Lights out"))
        for other in self.props:
            if other.kind.tough and not other.is_broken and (other.place - prop.place).length() < reach:
                other.is_broken = True
                self.events.append(BreakEvent(other, 0))
            if other is not prop and not other.is_broken and other.kind.points and not other.kind.drops and (other.place - prop.place).length() < reach * 0.8 and not prop.kind.drops:
                self._shatter(other)
