"""The simulation of one battle: who is in the air, what flies through it, and who wins."""
from __future__ import annotations

import math
from dataclasses import dataclass
from enum import Enum
from random import Random
from typing import Callable

from pygame import Vector3

from ..config import GRAVITY
from ..history import PLANES, Chart, Mission, PlaneType, Side, Wave
from .aircraft import UP, Aircraft, clamp
from .events import (AmmoEvent, BombEvent, CrashEvent, DustEvent, Events, FlakEvent, GoalEvent, HitEvent, KillEvent, LaunchEvent, MessageEvent, ShotEvent,
                     SiteEvent)
from .goals import Objective, State
from .handicap import HANDICAPS, Handicap
from .ground import Site
from .pilots import FighterPilot, FleePilot, PlayerPilot, RaidPilot, StrikePilot


class Result(Enum):
    WON = "won"
    LOST = "lost"
    DOWN = "down"      # nobody left to fly with


@dataclass
class Bullet:
    place: Vector3
    velocity: Vector3
    shooter: Aircraft
    targets: list[Aircraft]
    damage: float
    is_cannon: bool
    life: float
    is_gunners: bool = False


@dataclass
class Bomb:
    place: Vector3
    velocity: Vector3
    kind: str = "bomb"             # bomb, torpedo or rocket
    owner: Aircraft | None = None
    age: float = 0.0


NAMES = {"spitfire": "Spitfire", "hurricane": "Hurricane", "bf109": "Bf 109", "bf110": "Bf 110", "ju87": "Stuka", "do17": "Dornier", "he111": "Heinkel",
         "typhoon": "Typhoon", "tempest": "Tempest", "fw190": "Fw 190", "me262": "Me 262", "swordfish": "Swordfish", "v1": "Flying bomb"}


class Battle:
    MEETS = 230.0             # m, where the bullets of both wings come together
    BUNDLE = 4                # rounds that fly as one bullet
    GUNNER_RANGE = 430.0
    AFTERMATH = 8.0           # seconds from the decision to the end
    EXTRA_TIME = 90.0         # after success, for the optional objectives
    BLAST = {"bomb": (190.0, 46.0), "rocket": (75.0, 17.0), "torpedo": (0.0, 1.0)}    # damage and reach
    ROCKET_SPEED = 330.0
    TURNAROUND = 40.0         # seconds; much shorter than it really took
    FLAK_RANGE = 2400.0
    LIVES = 3
    TURNS_BACK = 0.24         # condition at which a bomber gives up
    SKILL, HELP = 0.62, 0.38    # of the enemies, and of those who fly with the player

    def __init__(self, mission: Mission, plane: PlaneType | None = None, seed: int | None = None, is_demo: bool = False, handicap: Handicap = HANDICAPS[0], is_land: Callable[[float, float], bool] = lambda x, z: False) -> None:
        self.mission, self.side = mission, None if is_demo else mission.side
        self._plane, self.handicap = plane or PLANES[mission.plane], handicap
        self.away = 0.0               # seconds until the player is back from rearming
        self._warned = 0              # 1 when the ammunition is low, 2 when it is gone
        self.rng = Random(seed)
        self.events = Events()
        self.chart = Chart(*mission.target)
        self._is_land = is_land
        self.aircraft: list[Aircraft] = []
        self.bullets: list[Bullet] = []
        self.bombs: list[Bomb] = []
        self.time = 0.0
        self.target = Vector3(0, 0, 0)
        north, east = mission.comes_from
        self.start = Vector3(north, mission.height, east)
        self.raid_way = Vector3(-north, 0, -east).normalize()
        self.raid_place = Vector3(self.start)
        self._home_turn = 0.0
        self.player: Aircraft | None = None
        self.lives = self.LIVES
        self.result: Result | None = None
        self._ending = self.AFTERMATH
        self.delivered = 0            # bombers that reached the target
        self.losses = {Side.RAF: 0, Side.LUFTWAFFE: 0}
        self.kills: list[str] = []    # of the player
        self.team_kills: list[str] = []
        self.sites = [Site(group.kind, group.name, Vector3(north, 0, east), group.side, Vector3(0.79, 0, 0.61) * group.speed)
                      for group in mission.groups for north, east in group.places]
        self.has_arrived = self.has_been_down = False
        self.escaped = 0
        self.fuel = mission.fuel
        self._late = [wave for wave in mission.waves if wave.after]
        self.main = Objective(mission.goal, True)
        self.objectives = [self.main] + [Objective(goal, False) for goal in mission.extras]
        self.shots = self.hits = 0
        self._takeover = 0.0
        self.is_diving = False
        for wave in mission.waves:
            if not wave.after:
                self._form(wave)
        self.bomber_count = len([a for a in self.aircraft if a.plane.is_bomber])
        self.raid_speed = min((a.plane.cruise for a in self.aircraft if a.plane.is_bomber), default=0.0)
        self.protected = [a for a in self.aircraft if a.plane.is_bomber]
        if self.side:
            own = [a for a in self.aircraft if a.unit == mission.unit]
            self._board(own[0])
            for craft in own[1:]:
                craft.load_left = mission.load[1]

    # --- setting up ---

    def _form(self, wave: Wave) -> None:
        plane, right = PLANES[wave.plane], self.raid_way.cross(UP)
        way = -self.raid_way if wave.comes_towards else self.raid_way
        middle = Vector3(self.start)
        if wave.after and self.player:    # appears around the player
            middle = Vector3(self.player.place.x, max(500.0, self.player.place.y), self.player.place.z)
        is_raid = wave.role == "raid"
        for i in range(wave.count):
            row, side = (i + 1) // 2, -1 if i % 2 else 1
            gap = plane.span * (1.9 if is_raid else 3.2)
            if plane.key == "v1":    # one after the other
                slot = Vector3(-i * 1500 + self.rng.uniform(-300, 300), self.rng.uniform(-60, 60), self.rng.uniform(-900, 900))
            elif is_raid:    # vics of three, one behind the other
                vic, spot = divmod(i, 3)
                slot = Vector3(-vic * gap * 2.4 - (spot > 0) * gap, -vic * min(7.0, self.mission.height * 0.1), (0, -1, 1)[spot] * gap + (vic % 2) * gap * 0.7)
            else:
                slot = Vector3(-row * gap, row * 3, side * row * gap * 1.1)
            if is_raid:
                slot += Vector3(wave.ahead, wave.above, wave.aside)
                place = self.start + way * slot.x + UP * slot.y + right * slot.z
            else:
                place = middle + self.raid_way * wave.ahead + right * wave.aside + UP * wave.above + way * slot.x + UP * slot.y + way.cross(UP) * slot.z
            craft = Aircraft(plane, wave.unit, place, way, self.rng)
            craft.pilot = self._pilot(wave, i, slot)
            if wave.role != "raid":
                craft.speed = plane.top_speed * 0.76
            self.aircraft.append(craft)

    def _pilot(self, wave: Wave, index: int, slot: Vector3):
        if wave.role == "raid":
            return RaidPilot(self.rng, slot)
        skill = clamp((self.HELP if PLANES[wave.plane].side is self.side else self.SKILL) + self.rng.uniform(-0.25, 0.25), 0, 1)
        kind = {"flee": FleePilot, "strike": StrikePilot}.get(wave.role, FighterPilot)
        pilot = kind(self.rng, skill, index < round(wave.count * wave.hunts_bombers))
        pilot.dozes = wave.dozes and wave.dozes + self.rng.uniform(-6, 6)
        return pilot

    def _board(self, craft: Aircraft) -> None:
        """The player takes over an aircraft."""
        before = self.player
        if before:
            before.is_player = False
        pilot = before.pilot if before else PlayerPilot()
        self.player, craft.is_player = craft, True
        craft.pilot = pilot
        self._arm(craft)
        pilot.release()

    def _arm(self, craft: Aircraft) -> None:
        """A whole aircraft with everything on board."""
        craft.refit(self._plane)
        craft.rounds = [rounds * self.handicap.ammunition for rounds in craft.rounds]
        craft.load_left = self.mission.load[1] * self.handicap.ammunition
        craft.starved, self._warned = 0.0, 0

    # --- flying home for ammunition ---

    @property
    def can_go_home(self) -> bool:
        return bool(self.handicap.can_rearm and self.player.is_flying and not self.is_over and self.mission.goal.kind != "reach")

    @property
    def is_short_of_ammunition(self) -> bool:
        return self._warned > 0 or bool(self.mission.load[1] and not self.player.load_left)

    def go_home(self) -> bool:
        """Break off. The battle goes on without the player for a while."""
        if self.can_go_home:
            self.away, self.player.is_away = self.TURNAROUND, True
            self.player.pilot.controls.fire = False
            self._flying_at = None
        return self.player.is_away

    def _come_back(self, dt: float) -> None:
        if not self.player or not self.player.is_away:
            return
        self.away = max(0.0, self.away - dt)
        if self.away:
            return
        craft = self.player
        enemies = [a for a in self._flying[craft.side.enemy]]
        anchor = Vector3(self.raid_place) if self.bombers_flying else Vector3(self.target) if self.sites else \
            Vector3(min(enemies, key=lambda a: a.place.distance_to(craft.place)).place) if enemies else Vector3(craft.place)
        way = Vector3(craft.place.x - anchor.x, 0, craft.place.z - anchor.z)
        way = way.normalize() if way.length_squared() > 100 else -self.raid_way
        craft.place = anchor + way * 3200
        craft.place.y = max(700.0, anchor.y + 500, self.mission.height if self.sites else 0)
        craft.forward, craft.right, craft.up = -way, (-way).cross(UP).normalize(), Vector3(UP)
        craft.speed, craft.is_away = self._plane.top_speed * 0.76, False
        self._arm(craft)
        craft.pilot.release()
        self._flying_at = None

    def _watch_ammunition(self) -> None:
        craft = self.player
        if not craft or not craft.is_flying or self.handicap.is_unlimited or not craft.plane.guns:
            return
        guns = list(zip(craft.plane.guns, craft.rounds))
        left = sum(rounds * gun.count * gun.damage for gun, rounds in guns) / sum(gun.rounds * gun.count * gun.damage * self.handicap.ammunition for gun, _ in guns)
        level = 2 if left <= 0 else 1 if left < 0.22 else 0
        if level > self._warned:
            self._warned = level
            self.events.emit(AmmoEvent("out" if level == 2 else "low"))
    # --- questions ---

    def flying(self, side: Side) -> list[Aircraft]:
        return self._flying[side]

    @property
    def _flying(self) -> dict[Side, list[Aircraft]]:
        if getattr(self, "_flying_at", None) != self.time:
            self._flying_at = self.time
            self._cached = {side: [a for a in self.aircraft if a.is_flying and a.side is side] for side in Side}
        return self._cached

    @property
    def bombers_flying(self) -> int:
        """With their bombs still on board."""
        return sum(a.is_flying and a.has_bombs and not a.has_left for a in self.protected)

    def hunters_of(self, target: Aircraft, asking: Aircraft) -> int:
        return sum(getattr(a.pilot, "target", None) is target for a in self._flying[asking.side] if a is not asking)

    def friends_to_protect(self, side: Side) -> list[Aircraft]:
        friends = [a for a in self.protected if a.is_flying and a.side is side]
        return friends + [self.player] if self.player and self.player.side is side else friends

    @property
    def is_over(self) -> bool:
        return self.result is not None

    @property
    def is_finished(self) -> bool:
        return self.is_over and self._ending <= 0

    @property
    def is_raid_complete(self) -> bool:
        """Whether no more bombers will come. Flying bombs arrive one by one."""
        return True

    @property
    def fuel_share(self) -> float:
        return self.fuel / self.mission.fuel if self.mission.fuel else 1.0

    @property
    def distance_left(self) -> float:
        """Metres that the player still has to fly to the target."""
        return max(0.0, (self.target - self.player.place).dot(self.raid_way))

    @property
    def seconds_left(self) -> float:
        return max(0.0, self.mission.limit - self.time)

    def left_to_shoot(self, what: str) -> int:
        """How many aircraft of a kind can still be shot down."""
        from .goals import fits
        late = sum(wave.count for wave in self._late if fits(wave.plane, what) and PLANES[wave.plane].side is not self.side)
        return late + sum(a.is_flying and not a.has_left and a.side is not self.side and fits(a.plane.key, what) for a in self.aircraft)

    @property
    def seconds_to_target(self) -> float:
        return max(0.0, (self.target - self.raid_place).dot(self.raid_way) - self._release_distance) / max(1.0, self.raid_speed)

    @property
    def _release_distance(self) -> float:
        fixed = {"airfield": 900.0, "ships": 1000.0, "stream": 0.0}.get(self.mission.target_kind)    # Stukas dive from almost above
        if fixed is not None:
            return fixed
        return self.raid_speed * math.sqrt(2 * self.mission.height / GRAVITY)

    # --- time ---

    def update(self, dt: float) -> None:
        self.time += dt
        for wave in [w for w in self._late if w.after <= self.time]:
            self._late.remove(wave)
            self._form(wave)
            self._flying_at = None
            if self.side:
                is_enemy = PLANES[wave.plane].side is not self.side
                self.events.emit(MessageEvent(f"More {self.name_of(wave.plane)}s!" if is_enemy else "Friends are coming!", not is_enemy))
        for site in self.sites:
            site.step(dt)
            if site.kind.flak and site.is_flying:
                self._fire_flak(site, dt)
        self._lead_raid(dt)
        for craft in self.aircraft:
            self._update(craft, dt)
        self._watch_line()
        self._burn_fuel(dt)
        self._move_bullets(dt)
        self._move_bombs(dt)
        self.aircraft = [a for a in self.aircraft if not a.is_gone or a.is_player]
        self._come_back(dt)
        self._watch_ammunition()
        self._replace_player(dt)
        self._decide(dt)

    def _lead_raid(self, dt: float) -> None:
        if not self.protected:
            return
        flagship = next((s for s in self.sites if s.kind_name == "capital"), None)
        if flagship and not self.has_bombed:    # the ships move on
            self.target = Vector3(flagship.place.x, 0, flagship.place.z)
            way = self.target - self.raid_place
            self.raid_way = Vector3(way.x, 0, way.z).normalize()
        self.raid_place += self.raid_way * self.raid_speed * dt
        if self.mission.target_kind == "stream":
            return
        if self._home_turn:    # a wide turn, then home
            angle = min(self._home_turn, dt * 0.06)
            self._home_turn = max(0.0, self._home_turn - angle)
            self.raid_way = self.raid_way.rotate_rad(-angle, UP).normalize()
        elif not self.is_diving and self.seconds_to_target <= 0 and not self.has_bombed:
            self.has_bombed = True
            if self.mission.target_kind == "airfield":
                self.is_diving = True
                waiting = [a for a in self.protected if a.is_flying and a.pilot.state == "formation" and not a.has_left]
                for i, craft in enumerate(waiting):
                    craft.pilot.state, craft.pilot.wait = "waiting", i * 0.9
                self.events.emit(MessageEvent("The Stukas are diving!", None))
            else:
                for craft in self.protected:
                    if craft.is_flying and not craft.has_left:
                        self.drop(craft)
                self.events.emit(MessageEvent("Torpedoes away!" if self.mission.target_kind == "ships" else "Bombs away!", None))
                self._home_turn = math.pi

    has_bombed = False

    def _update(self, craft: Aircraft, dt: float) -> None:
        if craft.is_gone or craft.is_away:
            return
        pilot = craft.pilot
        if isinstance(pilot, RaidPilot) and craft.is_flying:
            if self.mission.target_kind == "stream" and pilot.state == "formation" and (self.target - craft.place).dot(self.raid_way) <= 0:
                pilot.state, craft.has_bombs, craft.has_left = "glide", False, True
                self.delivered += 1
                self.events.emit(MessageEvent("A flying bomb got through to London", False))
            if craft.condition < self.TURNS_BACK and craft.plane.crew and craft.has_bombs and pilot.state in ("formation", "waiting"):
                craft.has_left, craft.has_bombs, pilot.state = True, False, "away"
                self.events.emit(MessageEvent(f"A {self.short(craft)} drops its bombs and turns back", self.side is Side.RAF))
            if pilot.state == "waiting":
                pilot.wait -= dt
                if pilot.wait <= 0:
                    pilot.state = "dive"
            if pilot.state in ("formation", "waiting"):
                pilot.hold(craft, self, dt)
            else:
                craft.step(dt, pilot.fly(craft, self, dt))
        else:
            controls = pilot.fly(craft, self, dt) if craft.is_flying else None
            craft.step(dt, controls)
            if controls:
                self._shoot(craft, controls.fire, dt)
        if craft.plane.gunner and craft.is_flying:
            self._defend(craft, dt)
        if craft.place.y <= 1.5:
            self._crash(craft)

    @staticmethod
    def name_of(key: str) -> str:
        return next((name for start, name in NAMES.items() if key == start), None) or next(name for start, name in NAMES.items() if key.startswith(start))

    def short(self, craft: Aircraft | Site) -> str:
        return craft.name if isinstance(craft, Site) else self.name_of(craft.plane.key)

    def _crash(self, craft: Aircraft) -> None:
        if not craft.is_down and not craft.has_left:
            self._lose(craft, craft.hunter if craft.condition < 0.6 else None)
        craft.is_gone = True
        craft.place.y = 0.0
        size = 3.0 if craft.plane.key == "v1" else craft.plane.span / 11
        self.events.emit(CrashEvent(Vector3(craft.place), self._is_land(craft.place.x, craft.place.z), size))

    # --- weapons ---

    def _shoot(self, craft: Aircraft, wants: bool, dt: float) -> None:
        for i, gun in enumerate(craft.plane.guns):
            craft.waits[i] = max(craft.waits[i] - dt, -dt)
            bundle = 1 if gun.is_cannon else self.BUNDLE
            while wants and craft.rounds[i] > 0 and craft.waits[i] <= 0:
                craft.waits[i] += bundle / (gun.rate * gun.count)
                if not (craft.is_player and self.handicap.is_unlimited):
                    craft.rounds[i] = max(0.0, craft.rounds[i] - bundle / gun.count)
                side = -1 if craft.shots % 2 else 1
                craft.shots += 1
                muzzle = craft.place + craft.right * side * gun.offset + craft.forward * 2.5 - craft.up * 0.3
                spread = 0.0032 if craft.is_player else 0.0045
                goal = craft.place + craft.forward * self.MEETS + UP * (0.5 * GRAVITY * (self.MEETS / gun.muzzle) ** 2)
                way = (goal - muzzle).normalize() + craft.right * self.rng.gauss(0, spread) + craft.up * self.rng.gauss(0, spread)
                self._launch(craft, muzzle, way * gun.muzzle + craft.velocity, gun.damage * bundle, gun.is_cannon)
                self.events.emit(ShotEvent(craft, gun.is_cannon))
                if craft.is_player:
                    self.shots += 1

    def _launch(self, craft: Aircraft, place: Vector3, velocity: Vector3, damage: float, is_cannon: bool) -> None:
        way, targets = velocity.normalize(), []
        for other in self._flying[craft.side.enemy]:
            to = other.place - place
            along = to.dot(way)
            if -20 < along < 1300 and to.length_squared() - along * along < (60 + along * 0.32) ** 2:
                targets.append(other)
        self.bullets.append(Bullet(place, velocity, craft, targets, damage, is_cannon, 1.15))

    def _defend(self, craft: Aircraft, dt: float) -> None:
        """The gunners of a bomber."""
        craft.gunner_wait = getattr(craft, "gunner_wait", self.rng.uniform(0, 1)) - dt
        if craft.gunner_wait > 0:
            return
        near = [a for a in self._flying[craft.side.enemy] if a.place.distance_squared_to(craft.place) < self.GUNNER_RANGE ** 2]
        if not near:
            craft.gunner_wait = 0.4
            return
        target = min(near, key=lambda a: a.place.distance_squared_to(craft.place))
        way = target.place - craft.place
        if way.dot(craft.forward) > 0.6 * way.length() and craft.plane.key == "ju87":
            craft.gunner_wait = 0.4
            return
        craft.burst = getattr(craft, "burst", 0) + 1
        craft.gunner_wait = 0.09 if craft.burst % 9 else self.rng.uniform(1.0, 2.4)
        time = way.length() / 755
        goal = target.place + (target.velocity - craft.velocity) * time
        way = (goal - craft.place).normalize()
        wobble = 0.017
        way += Vector3(self.rng.gauss(0, wobble), self.rng.gauss(0, wobble), self.rng.gauss(0, wobble))
        self._launch(craft, craft.place + craft.up * 1.6, way * 755 + craft.velocity, 2.0 * craft.plane.gunner, False)
        self.bullets[-1].is_gunners = True

    def _move_bullets(self, dt: float) -> None:
        kept = []
        for bullet in self.bullets:
            bullet.life -= dt
            if bullet.life > 0 and not any(self._touches(bullet, target, dt) for target in bullet.targets):
                bullet.velocity.y -= GRAVITY * dt
                bullet.place += bullet.velocity * dt
                if bullet.place.y > 110 or not self._lands(bullet):
                    kept.append(bullet)
        self.bullets = kept

    def _lands(self, bullet: Bullet) -> bool:
        """Hits something on the ground, or the ground itself."""
        place, side = bullet.place, bullet.shooter.side
        for site in self.sites:
            if site.side is not side and site.is_flying and place.y < site.kind.height + 2 and math.hypot(place.x - site.place.x, place.z - site.place.z) < site.kind.radius + 2:
                if bullet.shooter.is_player and not bullet.is_gunners:
                    self.hits += 1
                self.events.emit(HitEvent(site, bullet.shooter, Vector3(place), bullet.is_cannon))
                self._damage(site, bullet.damage * (1.0 if bullet.shooter.is_player else 0.15), bullet.shooter)
                return True
        if place.y > 0:
            return False
        self.events.emit(DustEvent(Vector3(place.x, 0, place.z), self._is_land(place.x, place.z)))
        return True

    def _damage(self, site: Site, damage: float, by) -> None:
        if not site.is_flying:
            return
        site.health -= damage
        if not site.is_flying:
            self.events.emit(SiteEvent(site))
            is_own = bool(by and by.is_player)
            word = "sunk" if site.kind.is_ship else "destroyed"
            self.events.emit(MessageEvent(f"You destroyed: {site.name}" if is_own and word != "sunk" else f"You sank: {site.name}" if is_own else f"{site.name} {word}", site.side is not self.side))

    def _fire_flak(self, site: Site, dt: float) -> None:
        site.wait -= dt
        if site.wait > 0:
            return
        near = [a for a in self._flying[site.side.enemy] if a.place.distance_squared_to(site.place) < self.FLAK_RANGE ** 2]
        if not near:
            site.wait = 0.5
            return
        target = min(near, key=lambda a: a.place.distance_squared_to(site.place))
        site.burst += 1
        site.wait = 0.13 if site.burst % 8 else self.rng.uniform(0.9, 2.2) / min(1.0, site.kind.flak)
        muzzle = site.place + UP * (site.kind.height + 2)
        way = target.place - muzzle
        way = (way + target.velocity * (way.length() / 820)).normalize()
        wobble = 0.021
        way += Vector3(self.rng.gauss(0, wobble), self.rng.gauss(0, wobble), self.rng.gauss(0, wobble))
        self._launch(site, muzzle, way * 820, 3.6 * site.kind.flak ** 0.5, True)
        self.bullets[-1].life = 2.4
        if site.burst % 8 == 0 and target.place.y > 120:
            place = target.place + target.velocity * 0.5 + Vector3(self.rng.gauss(0, 55), self.rng.gauss(0, 40), self.rng.gauss(0, 55))
            self.events.emit(FlakEvent(place))
            if place.distance_to(target.place) < 26 and target.hurt(6.0 if target.is_player else 3.0, None):
                self._lose(target, None)

    def _touches(self, bullet: Bullet, target: Aircraft, dt: float) -> bool:
        if not target.is_flying:
            return False
        flight = bullet.velocity - target.velocity
        offset = bullet.place - target.place
        t = clamp(-offset.dot(flight) / max(1.0, flight.length_squared()), 0, dt)
        near = offset + flight * t
        plane = target.plane
        if near.length_squared() > (plane.span * 0.55 + 2) ** 2:
            return False
        room = 0.75 if bullet.shooter.is_player else 0.25 if not target.is_player else 0.0
        z, y, x = abs(near.dot(target.right)), abs(near.dot(target.up)), abs(near.dot(target.forward))
        is_body = z < 0.8 + room and y < 1.1 + room and x < plane.length / 2 + 1
        if not is_body and not (z < plane.span / 2 + room and y < 0.6 + room and x < 1.6 + room + plane.span * 0.03):
            return False
        damage = bullet.damage * (1.15 if is_body else 0.75)
        if target.is_player:
            damage *= 0.42    # the player is worth more than one of many
        elif not bullet.shooter.is_player:
            damage *= 0.55    # battles of the others take their time
        if bullet.shooter.is_player and not bullet.is_gunners:
            self.hits += 1
        self.events.emit(HitEvent(target, bullet.shooter, target.place + near, bullet.is_cannon))
        if target.hurt(damage, bullet.shooter):
            self._lose(target, bullet.shooter)
        return True

    def _lose(self, craft: Aircraft, by: Aircraft | None) -> None:
        if not craft.is_down:
            craft.go_down()
        self.losses[craft.side] += 1
        craft.has_bombs = False
        if by:
            by.kills += 1
        if craft.side is not self.side:
            self.team_kills.append(craft.plane.key)
        self.events.emit(KillEvent(craft, by, bool(craft.lost_wing)))
        if craft.plane.key == "v1":    # almost a ton of explosive
            for near in self.aircraft:
                if near.is_flying and near is not craft and near.place.distance_to(craft.place) < 85 and near.hurt(30.0, None):
                    self._lose(near, None)
        if by and by.is_player:
            self.kills.append(craft.plane.key)
            self.events.emit(MessageEvent(f"You shot down a {self.short(craft)}!", True))
        elif craft.is_player:
            self.has_been_down = True
            self.events.emit(MessageEvent("You are going down! Bail out!", False))
        elif self.side:
            self.events.emit(MessageEvent(f"{craft.unit}: {self.short(craft)} down", craft.side is not self.side))

    def drop(self, craft: Aircraft) -> None:
        if not craft.has_bombs:
            return
        craft.has_bombs = False
        self.delivered += 1
        if craft.plane.key == "swordfish":
            self.bombs.append(Bomb(craft.place - craft.up * 2, craft.velocity, "torpedo", craft))
            return
        count = 1 if craft.plane.key == "ju87" else 5
        for i in range(count):
            push = craft.forward * (i - count / 2) * 5 + craft.right * self.rng.uniform(-3, 3)
            self.bombs.append(Bomb(craft.place - craft.up * (2 + i * 1.5), craft.velocity + push))

    def launch(self, craft: Aircraft) -> None:
        """Drop a bomb or fire a rocket."""
        if craft.load_left <= 0:
            return
        if not (craft.is_player and self.handicap.is_unlimited):
            craft.load_left -= 1
            if craft.is_player and not craft.load_left:
                self.events.emit(AmmoEvent("load"))
        kind, side = self.mission.load[0], -1 if craft.load_left % 2 else 1
        place = craft.place - craft.up * 1.2 + craft.right * side * (2.8 if kind == "rocket" else 1.0)
        speed = craft.velocity + craft.forward * (90 if kind == "rocket" else 0)
        self.bombs.append(Bomb(place, speed, kind, craft))
        self.events.emit(LaunchEvent(craft, kind))

    def impact(self, craft: Aircraft) -> Vector3:
        """Where a bomb or rocket would reach the ground if it was launched now."""
        if self.mission.load[0] == "rocket":
            bomb = Bomb(Vector3(craft.place), craft.velocity + craft.forward * 90, "rocket", craft)
            for _ in range(120):
                self._fall(bomb, 0.04)
                if bomb.place.y <= 0:
                    break
            place = bomb.place - bomb.velocity * (bomb.place.y / min(-1.0, bomb.velocity.y))    # back up to the surface
            return Vector3(place.x, 0, place.z)
        v, h = craft.velocity, max(0.0, craft.place.y)
        time = (v.y + math.sqrt(v.y * v.y + 2 * GRAVITY * h)) / GRAVITY
        return Vector3(craft.place.x + v.x * time, 0, craft.place.z + v.z * time)

    def _fall(self, bomb: Bomb, dt: float) -> None:
        bomb.age += dt
        if bomb.kind == "rocket" and bomb.age < 1.2:
            bomb.velocity += bomb.velocity.normalize() * self.ROCKET_SPEED / 1.2 * dt
        bomb.velocity.y -= GRAVITY * dt * (0.4 if bomb.kind == "rocket" else 1.0)
        bomb.place += bomb.velocity * dt

    def _move_bombs(self, dt: float) -> None:
        for bomb in self.bombs:
            self._fall(bomb, dt)
            struck = next((s for s in self.sites if bomb.owner and bomb.kind != "torpedo" and s.side is not bomb.owner.side and s.is_flying and bomb.place.y < s.kind.height
                           and math.hypot(bomb.place.x - s.place.x, bomb.place.z - s.place.z) < s.kind.radius), None)
            if struck or bomb.place.y <= 0:
                bomb.place.y = 0.0
                if bomb.kind == "torpedo":
                    self.events.emit(DustEvent(Vector3(bomb.place), False))
                else:
                    self._explode(bomb)
        self.bombs = [b for b in self.bombs if b.place.y > 0]

    def _explode(self, bomb: Bomb) -> None:
        place, (damage, reach) = bomb.place, self.BLAST[bomb.kind]
        has_hit = place.distance_to(self.target) < 900 and not self.sites
        if bomb.owner:
            for site in self.sites:
                away = max(0.0, math.hypot(place.x - site.place.x, place.z - site.place.z) - site.kind.radius)
                if site.side is not bomb.owner.side and site.is_flying and away < reach:
                    has_hit = True
                    self._damage(site, damage * (1 - away / reach) * (1.0 if bomb.owner.is_player else 0.22), bomb.owner)
        self.events.emit(BombEvent(Vector3(place), self._is_land(place.x, place.z), has_hit))

    # --- the way home ---

    def _watch_line(self) -> None:
        """Those who flee are safe behind the line through the target."""
        if self.protected or self.mission.goal.kind != "reach" and not any(isinstance(a.pilot, FleePilot) for a in self.aircraft):
            return
        for craft in self.aircraft:
            if craft.is_flying and (self.target - craft.place).dot(self.raid_way) <= 0:
                if craft.is_player:
                    self.has_arrived = self.mission.goal.kind == "reach"
                elif isinstance(craft.pilot, FleePilot) and not craft.has_left:
                    craft.has_left = True
                    self.escaped += 1
                    self.events.emit(MessageEvent(f"A {self.short(craft)} reached the coast", craft.side is self.side))
                    craft.is_gone = craft.side is not self.side

    def _burn_fuel(self, dt: float) -> None:
        if not self.mission.fuel or not self.player or not self.player.is_flying or self.is_over:
            return
        before = self.fuel_share
        self.fuel = max(0.0, self.fuel - dt * (0.35 + 0.65 * self.player.throttle))
        if before > 0.15 >= self.fuel_share:
            self.events.emit(MessageEvent("Fuel is running out!", False))
        if self.fuel <= 0:
            self.player.pilot.throttle = 0.0

    # --- the end ---

    def _replace_player(self, dt: float) -> None:
        """Whoever is shot down goes on with the next pilot of the squadron."""
        if not self.player or self.player.is_flying or self.player.is_away or self.is_over:
            return
        self._takeover += dt
        if self._takeover < 4.0 and not self.player.is_gone or self._takeover < 2.0:
            return
        self._takeover = 0.0
        self.lives -= 1
        own = [a for a in self._flying[self.player.side] if not a.plane.is_bomber and not a.has_left]
        same = [a for a in own if a.unit == self.player.unit]
        if self.lives <= 0 or not own:
            self._finish(Result.DOWN)
            return
        craft = max(same or own, key=lambda a: a.condition)
        self._board(craft)
        self.events.emit(MessageEvent(f"You fly on with {self.player.unit}. Aircraft left: {self.lives}", None))

    @property
    def has_extra_time(self) -> bool:
        """Won, but something optional can still be achieved."""
        return self.result is Result.WON and self._ending > self.AFTERMATH

    @property
    def seconds_to_end(self) -> float:
        return max(0.0, self._ending)

    def leave(self) -> None:
        """Go home now instead of waiting for the end."""
        if self.is_over:
            self._ending = min(self._ending, 0.01)

    def _finish(self, result: Result) -> None:
        self.result = result
        if result is Result.DOWN:
            self.main.state = State.FAILED
        counts = any(o.state is State.OPEN and o.goal.kind in ("shoot", "destroy") for o in self.objectives[1:])
        has_time = result is Result.WON and self.side and counts and self.main.goal.kind in ("shoot", "destroy", "stop", "deliver")
        self._ending = 3.0 if result is Result.DOWN else self.EXTRA_TIME if has_time else self.AFTERMATH

    def _decide(self, dt: float) -> None:
        if self.is_over:
            self._ending -= dt
            for objective in self.objectives[1:]:
                self._judge(objective, self._ending <= 0)
            if self.has_extra_time and not any(o.state is State.OPEN and o.goal.kind in ("shoot", "destroy") for o in self.objectives[1:]):
                self._ending = self.AFTERMATH
            return
        for objective in self.objectives:
            self._judge(objective, False)
        if self.main.state is State.OPEN and self.time > self.mission.limit:
            self.main.state = State.FAILED
            self.events.emit(GoalEvent(self.main))
        if self.main.state is not State.OPEN:
            self._finish(Result.WON if self.main.state is State.DONE else Result.LOST)

    def _judge(self, objective: Objective, is_end: bool) -> None:
        if objective.update(self, is_end):
            self.events.emit(GoalEvent(objective))
