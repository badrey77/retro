"""The flight school: lessons made of small steps, and a battle in which nothing can go badly wrong."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

from pygame import Vector3

from ..history import PLANES, Goal, Group, Mission, Side, Wave
from .aircraft import UP, Aircraft, Controls, clamp
from .battle import Battle
from .events import MessageEvent
from .handicap import Handicap
from .pilots import FighterPilot, Pilot, steer_towards

FREE = Goal("shoot", "Learn to fly and to fight")
_COMMON = dict(number=0, kind="Flight school", title="Flight school", date="1940", clock="morning", height=1500, story="", call="", goal=FREE, extras=(), outcome="",
               clouds=(14, 2300, 3000), limit=1e9)


def _school(side: Side, unit: str, plane: str, other: str, place: str, name: str, target: tuple[float, float], comes_from: tuple[float, float]) -> Mission:
    waves = Wave(plane, unit, 1), Wave(other, "target", 1, after=1e9)    # the second one never comes by itself; the lessons bring it
    groups = Group("landing", "Practice barge", ((0, 0),), side.enemy, 3.0), Group("hut", "Practice building", ((0, 0),), side.enemy)
    return Mission(f"school-{side.name.lower()}", side=side, unit=unit, plane=plane, place=place, target_name=name, target=target, comes_from=comes_from,
                   waves=waves, reward=plane, groups=groups, **_COMMON)


SCHOOLS = {Side.RAF: _school(Side.RAF, "Flight school", "hurricane", "bf109", "Over the coast of Kent", "Hawkinge", (51.113, 1.153), (-2500, -5200)),
           Side.LUFTWAFFE: _school(Side.LUFTWAFFE, "Flight school", "bf109", "hurricane", "Near Calais", "Calais", (50.950, 1.855), (-3500, 6500))}
AUTHORS = {Side.RAF: "Sailor Malan, No. 74 Squadron, Ten Rules for Air Fighting", Side.LUFTWAFFE: "Oswald Boelcke, Dicta Boelcke, 1916"}


# --- those who help ---

class TargetPilot(Pilot):
    """Flies straight on, or in a circle, and never defends itself."""

    def __init__(self, height: float, turns: float = 0.0, speed: float = 72.0) -> None:
        self.height, self.turns, self.speed = height, turns, speed

    def fly(self, craft: Aircraft, battle: Battle, dt: float) -> Controls:
        controls = Controls()
        flat = Vector3(craft.forward.x, 0, craft.forward.z).normalize()
        way = flat + flat.cross(UP) * self.turns + UP * clamp((self.height - craft.place.y) / 400, -0.2, 0.2)
        steer_towards(craft, way.normalize(), controls, 0.6)
        controls.throttle = clamp(0.4 + (self.speed - craft.speed) * 0.08, 0, 1)
        return controls


class ChasePilot(FighterPilot):
    """Stays behind the player, whatever comes."""

    def _is_chased(self, craft: Aircraft, battle: Battle) -> bool:
        return False


class TrainingBattle(Battle):
    """No end, no losses, and always enough ammunition."""

    RESTARTS = 2.5

    def __init__(self, mission: Mission, is_land=lambda x, z: False, seed: int | None = None) -> None:
        super().__init__(mission, PLANES[mission.plane], seed, handicap=Handicap("School", ""), is_land=is_land)
        self._plain = mission
        self.lives = 0
        self.falls = 0               # how often the player had to start again
        self.may_go_home = False
        self.rings: list[Ring] = []
        for site in self.sites:
            self._hide(site)

    @staticmethod
    def _hide(site) -> None:
        site.health, site.since, site.place = 0.0, 99.0, Vector3(0, -900, 0)

    # --- what the lessons change ---

    def set_task(self, goal: Goal = FREE, load: tuple[str, int] = ("", 0)) -> None:
        self.mission = replace(self._plain, goal=goal, load=load)
        self.player.load_left = load[1]

    def clear(self) -> None:
        """Send everybody away."""
        self.send_away()
        self.bullets.clear()
        self.bombs.clear()
        self.rings.clear()
        for site in self.sites:
            self._hide(site)
        self.target, self.may_go_home, self._flying_at = Vector3(0, 0, 0), False, None
        self.set_task()

    def send_away(self) -> None:
        for craft in self.aircraft:
            craft.is_gone = craft.is_gone or craft is not self.player
        self.aircraft, self._flying_at = [self.player], None

    @property
    def ahead(self) -> Vector3:
        """The way the player flies, without up and down."""
        way = Vector3(self.player.forward.x, 0, self.player.forward.z)
        return way.normalize() if way.length_squared() > 0.01 else Vector3(1, 0, 0)

    def bring(self, pilot: Pilot, ahead: float, aside: float = 0.0, above: float = 0.0, comes_towards: bool = False, speed: float = 90.0) -> Aircraft:
        """Another aircraft, near the player."""
        key, way, player = self.mission.waves[1].plane, self.ahead, self.player
        place = player.place + way * ahead + way.cross(UP) * aside + UP * above
        place.y = max(500.0, place.y)
        craft = Aircraft(PLANES[key], "target", place, -way if comes_towards else way, self.rng)
        craft.pilot, craft.speed = pilot, speed
        self.aircraft.append(craft)
        self._flying_at = None
        return craft

    def bring_site(self, distance: float):
        """Something to bomb, on the ground or on the water."""
        place = self.player.place + self.ahead * distance
        site = next(s for s in self.sites if s.kind.is_ship != self._is_land(place.x, place.z))
        site.place, site.health, site.since = Vector3(place.x, 0, place.z), 25.0, 0.0
        self.target = site.place
        return site

    # --- what is different from a real battle ---

    @property
    def can_go_home(self) -> bool:
        return self.may_go_home and self.player.is_flying

    def short(self, craft) -> str:
        return "practice target" if isinstance(getattr(craft, "pilot", None), TargetPilot) else super().short(craft)

    def update(self, dt: float) -> None:
        super().update(dt)
        player = self.player
        if player.is_flying:
            most = player.plane.toughness
            player.health = min(most, max(0.7 * most, player.health + most * 0.1 * dt))

    def _watch_ammunition(self) -> None:
        if self.may_go_home or not self.player.is_flying:
            return
        guns = self.player.plane.guns
        if any(left < gun.rounds * 0.15 for left, gun in zip(self.player.rounds, guns)):
            self.player.rounds = [gun.rounds for gun in guns]

    def _fire_flak(self, site, dt: float) -> None:
        pass

    def _decide(self, dt: float) -> None:
        pass

    def _replace_player(self, dt: float) -> None:
        craft = self.player
        if craft.is_flying or craft.is_away:
            return
        self._takeover += dt
        if self._takeover < self.RESTARTS:
            return
        self._takeover = 0.0
        self.falls += 1
        way = self.ahead
        craft.is_down = craft.is_gone = False
        craft.lost_wing, craft.fall_time, craft.hunter = 0, 0.0, None
        craft.place = Vector3(craft.place.x, 1500, craft.place.z)
        craft.forward, craft.right, craft.up = way, way.cross(UP).normalize(), Vector3(UP)
        craft.speed = craft.plane.top_speed * 0.76
        self._arm(craft)
        craft.pilot.release()
        self._flying_at = None


@dataclass
class Ring:
    """A gate in the sky to fly through."""
    place: Vector3
    way: Vector3
    RADIUS = 48.0


# --- steps ---

class Step:
    """One thing to do. Texts name the controls as {left}, {fire} and so on."""

    def __init__(self, text: str, voice: str, hint: str = "", full: str = "") -> None:
        self.text, self.voice, self.hint, self.full = text, voice, hint, full    # full: when flying with full control

    def begin(self, school: "School") -> None:
        pass

    def update(self, school: "School", dt: float) -> float:
        """How much of it is done; 1 is all."""
        return 0.0


class TurnStep(Step):
    def __init__(self, degrees: float, *texts: str) -> None:
        super().__init__(*texts)
        self.degrees = degrees

    @staticmethod
    def _course(school: "School") -> float:
        return math.degrees(math.atan2(school.player.forward.z, school.player.forward.x))

    def begin(self, school: "School") -> None:
        self._last, self._sum = self._course(school), 0.0

    def update(self, school: "School", dt: float) -> float:
        now = self._course(school)
        self._sum += (now - self._last + 180) % 360 - 180
        self._last = now
        if self._sum * self.degrees < 0:    # the wrong way does not count
            self._sum = 0.0
        return self._sum / self.degrees


class HeightStep(Step):
    def __init__(self, metres: float, *texts: str) -> None:
        super().__init__(*texts)
        self.metres = metres

    def begin(self, school: "School") -> None:
        self._start = school.player.place.y

    def update(self, school: "School", dt: float) -> float:
        height = school.player.place.y
        self._start = min(self._start, height) if self.metres > 0 else max(self._start, height)
        return (height - self._start) / self.metres


class LevelStep(Step):
    """The nose on the horizon, for a moment."""

    NEEDS, WITHIN = 1.5, math.radians(6)

    def begin(self, school: "School") -> None:
        self._time = 0.0

    def update(self, school: "School", dt: float) -> float:
        self._time = self._time + dt if abs(school.player.rise) < self.WITHIN else 0.0
        return self._time / self.NEEDS


class ThrottleStep(Step):
    def __init__(self, goal: float, *texts: str) -> None:
        super().__init__(*texts)
        self.goal = goal

    def update(self, school: "School", dt: float) -> float:
        now = school.player.pilot.throttle
        return (1 - now) / (1 - self.goal) if self.goal < 0.5 else now / self.goal


class RingStep(Step):
    TURNS, CLIMBS = (0, 24, -30, -34, 28), (0, 60, -50, 70, -50)
    GAP = 850.0

    def begin(self, school: "School") -> None:
        self._passed = 0
        self._lay(school)

    def _lay(self, school: "School") -> None:
        battle, place, way = school.battle, Vector3(school.player.place), school.battle.ahead
        place.y = clamp(place.y, 700, 2100)
        battle.rings.clear()
        for turn, climb in list(zip(self.TURNS, self.CLIMBS))[self._passed:]:
            if battle.rings:    # the next one is straight ahead
                way = way.rotate_rad(math.radians(-turn), UP).normalize()
            place = place + way * self.GAP + (UP * climb if battle.rings else Vector3())
            battle.rings.append(Ring(Vector3(place), Vector3(way)))
        battle.target = battle.rings[0].place
        self._before = -1.0

    def update(self, school: "School", dt: float) -> float:
        battle, player = school.battle, school.player
        if battle.rings and player.is_flying:
            ring = battle.rings[0]
            way = player.place - ring.place
            along = way.dot(ring.way)
            if along >= 0 > self._before:
                if (way - ring.way * along).length() < Ring.RADIUS + 8:
                    self._passed += 1
                    battle.rings.pop(0)
                    school.cheers += 1
                    if battle.rings:
                        battle.target = battle.rings[0].place
                        along = (player.place - battle.rings[0].place).dot(battle.rings[0].way)
                else:
                    battle.events.emit(MessageEvent("Missed! The rings are ahead of you again", False))
                    self._lay(school)
                    along = -1.0
            elif way.length() > 3000:
                self._lay(school)
                along = -1.0
            self._before = along
        return self._passed / len(self.TURNS)


class NoteStep(Step):
    """Waits until something was used: the screen tells the school."""

    def __init__(self, note: str, *texts: str) -> None:
        super().__init__(*texts)
        self.note = note

    def begin(self, school: "School") -> None:
        school.notes.discard(self.note)

    def update(self, school: "School", dt: float) -> float:
        return float(self.note in school.notes)


class ViewStep(Step):
    def update(self, school: "School", dt: float) -> float:
        return float(school.view == "cockpit")


class TargetStep(Step):
    """Has another aircraft, and brings a new one if it gets lost."""

    LOST = 4500.0

    def begin(self, school: "School") -> None:
        self.other = next((a for a in school.battle.aircraft if a is not school.player and a.is_flying), None) if self._keeps else None
        if not self.other or self.other.place.distance_to(school.player.place) > 2500:
            self._renew(school)

    _keeps = False       # goes on with the aircraft of the step before

    def _renew(self, school: "School") -> None:
        battle = school.battle
        battle.send_away()
        self.other = self._bring(battle)

    def _bring(self, battle: TrainingBattle) -> Aircraft:
        return battle.bring(TargetPilot(battle.player.place.y), 1100, speed=75)

    def _look_after(self, school: "School") -> None:
        other = self.other
        if school.player.is_flying and (not other.is_flying or other.place.distance_to(school.player.place) > self.LOST):
            self._renew(school)


class LookStep(TargetStep):
    def begin(self, school: "School") -> None:
        school.notes.discard("look")
        self._time = 0.0
        super().begin(school)

    def update(self, school: "School", dt: float) -> float:
        self._look_after(school)
        self._time += dt if "look" in school.notes else 0.0
        school.notes.discard("look")
        return self._time / 0.8


class CloseStep(TargetStep):
    _keeps, NEAR = True, 300.0

    def update(self, school: "School", dt: float) -> float:
        self._look_after(school)
        way = self.other.place - school.player.place
        distance = way.length()
        is_behind = way.dot(self.other.forward) > distance * 0.8 and way.dot(school.player.forward) > 0
        return 1.0 if distance < self.NEAR and is_behind else clamp((1500 - distance) / (1500 - self.NEAR), 0, 0.95)


class ShootStep(TargetStep):
    _keeps = True

    def update(self, school: "School", dt: float) -> float:
        other = self.other
        if other.is_down and other.hunter is school.player:
            return 1.0
        self._look_after(school)
        return clamp(1 - self.other.condition, 0, 0.98)


class CircleStep(ShootStep):
    _keeps = False

    def _bring(self, battle: TrainingBattle) -> Aircraft:
        return battle.bring(TargetPilot(battle.player.place.y, 0.075, 72), 800, 150, speed=72)


class DuelStep(ShootStep):
    _keeps, SKILL = False, 0.1

    def _bring(self, battle: TrainingBattle) -> Aircraft:
        return battle.bring(FighterPilot(battle.rng, self.SKILL, False), 2200, 500, 100, True, 105)


class ShakeStep(TargetStep):
    """Get out of the sights of somebody who is behind."""

    NEEDS, FAR = 4.0, 800.0

    def begin(self, school: "School") -> None:
        self._safe = 0.0
        super().begin(school)

    def _bring(self, battle: TrainingBattle) -> Aircraft:
        return battle.bring(ChasePilot(battle.rng, 0.35, False), -330, 20, 30, speed=battle.player.speed)

    def update(self, school: "School", dt: float) -> float:
        self._look_after(school)
        way = school.player.place - self.other.place
        distance = way.length()
        is_safe = distance > self.FAR or way.dot(self.other.forward) < distance * math.cos(math.radians(32))
        self._safe = max(0.0, self._safe + (dt if is_safe else -dt * 2))
        return self._safe / self.NEEDS


class BombStep(Step):
    LOAD = "bomb", 3

    def begin(self, school: "School") -> None:
        self._renew(school)

    def _renew(self, school: "School") -> None:
        battle = school.battle
        for site in battle.sites:
            battle._hide(site)
        battle.set_task(Goal("destroy", "Hit the practice target", 1), self.LOAD)
        self.site = battle.bring_site(4300)

    def update(self, school: "School", dt: float) -> float:
        battle, player = school.battle, school.player
        if not self.site.is_flying:
            return 1.0
        if player.is_flying:
            if not player.load_left and not battle.bombs:
                player.load_left = self.LOAD[1]
            way = self.site.place - player.place
            if math.hypot(way.x, way.z) > 6000 or not self.site.is_flying:
                self._renew(school)
        return 0.0


class HomeStep(Step):
    def begin(self, school: "School") -> None:
        school.battle.may_go_home, self._was_away = True, False
        school.player.rounds = [gun.rounds * 0.08 for gun in school.player.plane.guns]

    def update(self, school: "School", dt: float) -> float:
        player = school.player
        self._was_away = self._was_away or player.is_away
        return float(self._was_away and player.is_flying)


class ControlStep(Step):
    """Easy flying off or on."""

    def __init__(self, is_easy: bool, *texts: str) -> None:
        super().__init__(*texts)
        self.is_easy = is_easy

    def update(self, school: "School", dt: float) -> float:
        return float(school.player.pilot.is_easy == self.is_easy)


class RollStep(Step):
    def begin(self, school: "School") -> None:
        self._last, self._sum = school.player.bank, 0.0

    def update(self, school: "School", dt: float) -> float:
        now = school.player.bank
        self._sum += (now - self._last + math.pi) % math.tau - math.pi
        self._last = now
        return abs(self._sum) / math.radians(350)


# --- lessons ---

@dataclass(frozen=True)
class Lesson:
    key: str
    title: str
    about: str
    steps: tuple[Step, ...]
    rules: dict[Side, str]         # what the great pilots said about it


def lessons_of(side: Side) -> tuple[Lesson, ...]:
    raf, lw = Side.RAF, Side.LUFTWAFFE
    escape = ("You turn tighter than a Messerschmitt: turn hard, and keep turning.", "Turn as hard as you can, pull the nose up a little, and keep turning.")[side is lw]
    return (
        Lesson("turn", "Turning", "Bank to the right and to the left. The aircraft turns towards its lower wing.", (
            TurnStep(70, "Hold {left_right[1]} until you have turned right", "Bank right, and turn.", "The wings level themselves when you let go.", "Roll right with {left_right[1]}, then pull with {climb}"),
            TurnStep(-70, "Now turn left with {left_right[0]}", "Good. Now turn left.", "The strip at the top of the screen shows your course.", "Roll left with {left_right[0]}, then pull with {climb}")),
            {raf: "Never fly straight and level for more than 30 seconds in the combat area."}),
        Lesson("climb", "Climbing and diving", "Height is stored speed. Climb to save it, dive to spend it.", (
            HeightStep(200, "Hold {climb} to climb", "Pull the nose up, and climb.", "Climbing costs speed."),
            HeightStep(-300, "Now dive with {dive}", "Now push the nose down, and dive.", "Diving makes you fast."),
            LevelStep("Level out: hold {climb} until the nose is on the horizon", "Level out, gently.", "The nose stays where you leave it. Never forget it in a dive!")),
            {raf: "Height gives you the initiative.", lw: "Try to secure advantages before attacking."}),
        Lesson("throttle", "Throttle", "More power to catch somebody, less power to stay behind.", (
            ThrottleStep(0.35, "Hold {slower} to take power away", "Reduce power.", "The yellow bar at the bottom left is the throttle."),
            ThrottleStep(0.99, "Now hold {faster} for full power", "Full power, now.", "Too slow, and the nose drops by itself: that is a stall.")), {}),
        Lesson("rings", "Rings in the sky", "Turning, climbing and diving together: fly through five rings.", (
            RingStep("Fly through the yellow ring", "Fly through the rings.", "Small, short corrections are better than long ones."),), {}),
        Lesson("look", "Looking around", "Most pilots who were shot down never saw who did it.", (
            ViewStep("Press {view} until you sit in the cockpit", "Take a seat in the cockpit.", "There are three views: from behind, cockpit and nose."),
            NoteStep("head", "Turn your head with {head}", "Turn your head, and look around.", "Your head comes back by itself."),
            NoteStep("map", "Open the map with {map}, and close it again", "Look at your map.", "North is at the top. The battle waits while the map is open.")),
            {raf: "Always keep a sharp lookout.", lw: "Always keep your eye on your opponent, and never let yourself be deceived by ruses."}),
        Lesson("shoot", "Approach and fire", "Come from behind, get close, then fire short bursts.", (
            LookStep("There is a practice target. Hold {look} to look at it", "Practice target ahead. Look at it.", "If it is not in view, the red arrow points to it. {next} picks another one."),
            CloseStep("Get behind it, closer than 300 m", "Get behind it, and close in.", "Use less power with {slower} before you fly past it."),
            ShootStep("Put the sight on the yellow circle, and fire with {fire}", "Aim at the yellow circle. Fire!", "The circle shows where the target will be when the bullets arrive.")),
            {raf: "Wait until you see the whites of his eyes.", lw: "Fire only at close range, and only when your opponent is properly in your sights."}),
        Lesson("lead", "Shooting at a turning target", "Bullets need time. Aim ahead of whoever is turning.", (
            CircleStep("This target flies in circles. Aim ahead of it, at the yellow circle", "This one is turning. Aim ahead of it.", "Turn with it, inside its circle. Fire when the sight and the yellow circle meet."),),
            {raf: "Whilst shooting think of nothing else.", lw: "In any form of attack it is essential to assail your enemy from behind."}),
        Lesson("shake", "Shaking off a pursuer", "Somebody is behind you. Get out of the way of the guns.", (
            ShakeStep("Enemy behind you! Get out of his sights for four seconds", "Enemy behind you! Break!", escape),),
            {raf: "Always turn and face the attack.", lw: "If your opponent dives on you, do not try to evade his onslaught, but fly to meet it."}),
        Lesson("bomb", "Bombs", "The orange circle shows where a bomb would fall now.", (
            BombStep("Fly at the target. Drop with {bomb} when the orange circle is on it", "Drop your bombs on the target.", "Go down to about half your height: lower is easier. You always get new bombs here."),),
            {raf: "Go in quickly – Punch hard – Get out!", lw: "Always carry through an attack when you have started it."}),
        Lesson("home", "Flying home to rearm", "Ammunition lasts only for seconds. You can get more.", (
            HomeStep("Your guns are nearly empty. Fly home with {home}", "Ammunition is low. Fly home, and rearm.", "It takes 40 seconds of the battle. With the handicap Ace it is not allowed."),),
            {raf: "Make your decisions promptly.", lw: "When over the enemy's lines never forget your own line of retreat."}),
        Lesson("full", "Full control", "Without help, the aircraft can roll and loop. It also stays upside down if you leave it so.", (
            ControlStep(False, "Switch easy flying off with {easy}", "Take full control.", "You can switch at any time, in every mission."),
            RollStep("Roll once all the way round: hold {left_right[1]}", "Roll all the way round.", "To turn: roll to the side, then pull with {climb}."),
            ControlStep(True, "Well rolled. Switch easy flying on again with {easy}", "Now back to easy flying.", "Or fly the missions with full control, once you like it better.")), {}),
        Lesson("duel", "The first dogfight", "One against one. This enemy defends himself, but he is a beginner, too.", (
            DuelStep("Shoot him down!", "Bandit ahead! Go and get him.", "Do not fly past him. Turn towards him, stay behind, and wait until you are close."),),
            {raf: "Go in quickly – Punch hard – Get out!", lw: "Always carry through an attack when you have started it."}))


class School:
    """Leads through the lessons, one step after the other."""

    PAUSE = 1.1           # seconds between two steps
    SHOWS_RULE = 5.5      # seconds after a lesson
    LEAST = 1.0           # nothing is over sooner

    def __init__(self, battle: TrainingBattle, first: int = 0) -> None:
        self.battle, self.lessons = battle, lessons_of(battle.mission.side)
        self.notes: set[str] = set()
        self.view = "behind"
        self.cheers = 0                # small successes; the screen rings a bell for each
        self.done: list[str] = []      # keys of the lessons that were finished
        self.is_finished = False
        self._falls = battle.falls
        self._begin_lesson(first)

    @property
    def player(self) -> Aircraft:
        return self.battle.player

    @property
    def lesson(self) -> Lesson:
        return self.lessons[self.index]

    @property
    def step(self) -> Step:
        return self.lesson.steps[self.step_index]

    @property
    def is_between(self) -> bool:
        """The lesson is over, the next one has not begun."""
        return self._rest > 0 and self.step_index == len(self.lesson.steps) - 1

    @property
    def rule(self) -> str:
        return self.lesson.rules.get(self.battle.mission.side, "")

    def _begin_lesson(self, index: int) -> None:
        self.index, self.age = index, 0.0
        self.battle.clear()
        player = self.player
        if player.is_flying:    # enough speed for whatever comes
            player.pilot.throttle = 1.0
            player.speed = max(player.speed, player.plane.top_speed * 0.68)
        self._begin_step(0)

    def _begin_step(self, index: int) -> None:
        self.step_index, self.progress, self._rest, self._step_age = index, 0.0, 0.0, 0.0
        self.step.begin(self)

    def again(self) -> None:
        self._begin_lesson(self.index)

    def skip(self) -> None:
        """On to the next lesson; after a finished one without waiting."""
        if self.index + 1 < len(self.lessons):
            self._begin_lesson(self.index + 1)
        else:
            self.is_finished = True

    def update(self, dt: float) -> None:
        if self.is_finished:
            return
        self.age += dt
        self._step_age += dt
        if self.battle.falls != self._falls:
            self._falls = self.battle.falls
            if not self._rest:
                self.battle.clear()
                self._begin_step(self.step_index)
        if self._rest:
            self._rest -= dt
            if self._rest <= 0:
                self._rest = 0.0
                if self.step_index + 1 < len(self.lesson.steps):
                    self._begin_step(self.step_index + 1)
                else:
                    self.skip()
            return
        self.progress = clamp(self.step.update(self, dt), 0, 1)
        if self.progress >= 1 and self._step_age > self.LEAST:
            self.cheers += 1
            is_last = self.step_index == len(self.lesson.steps) - 1
            if is_last:
                self.done.append(self.lesson.key)
            self._rest = (self.SHOWS_RULE if self.rule else 3.0) if is_last else self.PAUSE
