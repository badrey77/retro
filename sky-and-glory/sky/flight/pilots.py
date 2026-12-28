"""Those who fly: the player and the computer. All of them move the same controls."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from random import Random
from typing import TYPE_CHECKING

from pygame import Vector3

from ..config import GRAVITY
from .aircraft import UP, Aircraft, Controls, clamp

if TYPE_CHECKING:
    from .battle import Battle


def steer_towards(craft: Aircraft, way: Vector3, controls: Controls, keenness: float = 1.0) -> float:
    """Move the stick so that the nose comes to point along a direction. Returns the angle that is left."""
    ahead, up, right = way.dot(craft.forward), way.dot(craft.up), way.dot(craft.right)
    angle = math.acos(clamp(ahead))
    most = max(0.12, craft.turn_rate(craft.most_g))
    fine = clamp((math.radians(13) - angle) / math.radians(9), 0, 1)
    side = math.hypot(up, right) or 1e-6
    # far off: roll until the target is above the pilot's head, then pull
    lean = math.atan2(right, up)
    roll, pull = clamp(lean * 1.9), clamp(angle * 2.6 / most) * max(0.0, math.cos(lean))
    # nearly there: small corrections with elevator and rudder, wings towards the turn
    level = craft.right.y if craft.up.y > 0 else math.copysign(1.0, craft.right.y)
    wanted = clamp(right * 5.0, -0.9, 0.9)
    can_push = clamp(up * 3.2 / most, -0.6, 1.0)
    if craft.plane.has_carburettor:    # gently enough for the engine to keep running
        least = craft.turn_rate(craft.STARVES_BELOW + 0.15) / max(0.05, -craft.turn_rate(max(craft.LEAST_G, -craft.most_g)))
        can_push = max(can_push, min(0.0, least))
    controls.pitch = (pull * (1 - fine) + can_push * fine) * keenness
    controls.roll = roll * (1 - fine) + clamp((level + wanted) * 1.8) * fine
    controls.yaw = clamp(right / side * angle * 9) * fine
    return angle


def lead(shooter: Aircraft, target: Aircraft, muzzle: float) -> Vector3:
    """Where to aim so that the bullets and the target meet."""
    place = getattr(target, "middle", target.place)
    way = place - shooter.place
    time = way.length() / muzzle
    time = (way + (target.velocity - shooter.velocity) * time).length() / muzzle
    return place + (target.velocity - shooter.velocity) * time + UP * (0.5 * GRAVITY * time * time)


class Pilot(ABC):
    @abstractmethod
    def fly(self, craft: Aircraft, battle: "Battle", dt: float) -> Controls: ...


class PlayerPilot(Pilot):
    """Follows what the devices say. The screen fills it in every frame."""

    MOST_BANK, MOST_RISE = math.radians(68), math.radians(62)
    CLIMBS = 0.50                  # radians per second at full stick
    HELPS = math.radians(5)        # so close to the right aim, the nose is drawn towards it
    HELP_RANGE = 750.0
    LEAST_G = -1.4                 # of the British fighters

    def __init__(self) -> None:
        self.controls = Controls()
        self.is_easy = True        # the aircraft keeps itself upright
        self.turn = self.climb = 0.0    # wanted, from -1 to 1
        self.throttle = 1.0
        self.target: Aircraft | None = None
        self._turn = self._climb = 0.0    # the same, without jumps
        self._held: float | None = None   # the rise that is kept while nobody climbs or dives

    def release(self) -> None:
        self.turn = self.climb = self._turn = self._climb = 0.0
        self._held = None

    def fly(self, craft: Aircraft, battle: "Battle", dt: float) -> Controls:
        self.controls.throttle = self.throttle
        self.controls.spares_engine = self.is_easy
        if self.is_easy:
            self._keep_upright(craft, dt)
        return self.controls

    def _keep_upright(self, craft: Aircraft, dt: float) -> None:
        """Left and right bank up to a limit, up and down move the nose. Without either, it flies straight on."""
        self._turn += clamp(self.turn - self._turn, -dt * 3.2, dt * 3.2)
        self._climb += clamp(self.climb - self._climb, -dt * 3.5, dt * 3.5)
        across, upwards = self._help(craft)
        rise = craft.rise
        if self._climb:
            self._held = rise
            room = (self.MOST_RISE - rise if self._climb > 0 else self.MOST_RISE + rise) / 0.35
            wanted = self._climb * self.CLIMBS * clamp(room, -1, 1)
        else:
            self._held = rise if self._held is None or upwards else clamp(self._held, -self.MOST_RISE, self.MOST_RISE)
            wanted = clamp((self._held - rise) * 2.5, -self.CLIMBS, self.CLIMBS) + upwards
        c = self.controls
        c.roll = clamp((self._turn * self.MOST_BANK - craft.bank) * 2.6)
        c.yaw = clamp(self._turn * 0.6 + across)
        slip = craft.sideslip + c.yaw * 0.16
        rate = (wanted * math.cos(rise) - slip * craft.right.y) / max(0.3, craft.up.y)
        if craft.plane.has_carburettor:    # a 109 still gets its nose down faster
            rate = max(rate, craft.turn_rate(self.LEAST_G))
        limit = craft.turn_rate(craft.most_g if rate > 0 else max(craft.LEAST_G, -craft.most_g))
        c.pitch = clamp(rate / max(0.05, abs(limit)))

    def _help(self, craft: Aircraft) -> tuple[float, float]:
        """A small pull towards the point to aim at: rudder, and radians per second upwards."""
        target = self.target
        if not target or not target.is_flying or not craft.plane.guns or target.place.distance_to(craft.place) > self.HELP_RANGE:
            return 0.0, 0.0
        way = (lead(craft, target, craft.plane.guns[0].muzzle) - craft.place).normalize()
        off = math.acos(clamp(way.dot(craft.forward)))
        if off > self.HELPS:
            return 0.0, 0.0
        flat = craft.forward.cross(UP).normalize()
        return clamp(way.dot(flat) * 14, -0.7, 0.7), clamp((math.asin(clamp(way.y)) - craft.rise) * 2.2, -0.12, 0.12)


class FighterPilot(Pilot):
    SEES, FIRES = 5200.0, 420.0

    def __init__(self, rng: Random, skill: float, hunts_bombers: bool) -> None:
        self._rng, self.skill, self.hunts_bombers = rng, skill, hunts_bombers
        self.target: Aircraft | None = None
        self._until_choice = rng.uniform(0, 1.0)
        self._breaking = 0.0       # seconds left of getting away
        self._away = Vector3(1, 0, 0)
        self._phase = rng.uniform(0, 9)
        self._burst = 0.0
        self.dozes = 0.0           # seconds in which it does not look around

    def fly(self, craft: Aircraft, battle: "Battle", dt: float) -> Controls:
        controls = Controls()
        self._phase += dt
        self._breaking -= dt
        self._until_choice -= dt
        self.dozes -= dt
        if self.dozes > 0:    # climbing in wide circles
            steer_towards(craft, (craft.forward + craft.forward.cross(UP) * 0.22 + UP * (0.10 - craft.forward.y)).normalize(), controls, 0.5)
            if craft.condition == 1:
                return controls
            self.dozes = 0.0
        if self._until_choice <= 0 or self.target and not self.target.is_flying:
            self._until_choice = self._rng.uniform(1.2, 2.4)
            self.target = self._choose(craft, battle)
        if self._is_low(craft):
            steer_towards(craft, (Vector3(craft.forward.x, 0, craft.forward.z) + UP * 0.6).normalize(), controls)
        elif self._breaking > 0 and not (craft.place.y < 200 and self._away.y < 0):
            steer_towards(craft, self._away, controls)
        elif self._is_chased(craft, battle):
            self._break_away(craft)
        elif self._has_own_plan(craft, battle, controls):
            pass
        elif self.target:
            self._attack(craft, self.target, controls, battle)
        else:
            self._go_with_the_others(craft, battle, controls)
        if craft.speed < craft.plane.stall * 1.6:    # get some speed first
            controls.pitch = min(controls.pitch, 0.35)
        return controls

    def _is_low(self, craft: Aircraft) -> bool:
        """About to hit the ground, unless the nose goes up now."""
        floor = 22 if self.target and self.target.place.y < 300 else 60
        return craft.place.y + min(0.0, craft.velocity.y) * 2.6 < floor and craft.forward.y < 0.2

    def _has_own_plan(self, craft: Aircraft, battle: "Battle", controls: Controls) -> bool:
        return False

    def _choose(self, craft: Aircraft, battle: "Battle") -> Aircraft | None:
        best, least = None, self.SEES
        for other in battle.flying(craft.side.enemy):
            distance = craft.place.distance_to(other.place)
            cost = distance * (1.35 - 0.35 * craft.forward.dot((other.place - craft.place) / max(1.0, distance)))
            if other.plane.is_bomber != self.hunts_bombers:
                cost += 2600 if other.plane.is_bomber else 1500
            cost += 700 * battle.hunters_of(other, craft)
            if other.pilot and getattr(other.pilot, "target", None) in battle.friends_to_protect(craft.side):
                cost -= 600
            if cost < least:
                best, least = other, cost
        return best

    def _is_chased(self, craft: Aircraft, battle: "Battle") -> bool:
        if self._rng.random() > 0.05 + 0.05 * self.skill:    # does not look behind all the time
            return False
        for other in battle.flying(craft.side.enemy):
            if not other.plane.is_bomber:
                way = craft.place - other.place
                distance = way.length()
                if distance < 480 and way.dot(other.forward) > distance * 0.97 and way.dot(craft.forward) > 0:
                    return True
        return False

    def _break_away(self, craft: Aircraft) -> None:
        self._breaking = self._rng.uniform(1.4, 3.0)
        side = craft.right * self._rng.choice((-1, 1))
        dive = -0.55 if craft.place.y > 900 else 0.15
        if craft.plane.side.name == "RAF":
            dive *= 0.4    # they rather turn, the others rather dive
        self._away = (side + craft.forward * 0.15 + UP * dive).normalize()

    def _attack(self, craft: Aircraft, target: Aircraft, controls: Controls, battle: "Battle") -> None:
        way = target.place - craft.place
        distance = way.length()
        if distance < 65 + target.plane.span * 2:    # too close: pull away and come back
            self._breaking = self._rng.uniform(1.6, 2.8)
            self._away = (craft.forward * 0.8 + craft.right * self._rng.choice((-1, 1)) * 0.6 + UP * self._rng.uniform(-0.35, 0.5)).normalize()
            return
        gun = craft.plane.guns[0]
        point = lead(craft, target, gun.muzzle) if distance < 1100 else target.place + target.velocity * min(4.0, distance / 260)
        shake = (1.15 - self.skill) * 0.020
        aim = (point - craft.place).normalize()
        aim += craft.right * math.sin(self._phase * 1.7) * shake + craft.up * math.sin(self._phase * 2.3 + 1) * shake
        angle = steer_towards(craft, aim.normalize(), controls, 0.82 + 0.18 * self.skill)
        self._burst += 0.016
        controls.fire = distance < self.FIRES and angle < 0.045 and math.sin(self._phase * 2.6) > -0.45
        if distance < 260 and way.dot(target.forward) > 0.8 * distance:    # do not overshoot
            controls.throttle = clamp(0.55 + (target.speed - craft.speed) * 0.05 + (distance - 150) * 0.004, 0.1, 1)

    def _go_with_the_others(self, craft: Aircraft, battle: "Battle", controls: Controls) -> None:
        leader = battle.player
        if battle.bombers_flying:
            goal = battle.raid_place + UP * min(500, 100 + battle.raid_place.y * 0.15) + Vector3(math.sin(self._phase * 0.25), 0, math.cos(self._phase * 0.25)) * 600
        elif leader and leader.is_flying:
            goal = leader.place + UP * 150 + Vector3(math.sin(self.skill * 90), 0, math.cos(self.skill * 90)) * 220
        else:
            goal = battle.start
        way = goal - craft.place
        steer_towards(craft, way.normalize() if way.length_squared() > 1 else craft.forward, controls, 0.6)


class FleePilot(FighterPilot):
    """Wants to get home, and only dodges."""

    def _has_own_plan(self, craft: Aircraft, battle: "Battle", controls: Controls) -> bool:
        way = battle.raid_way
        height = 0.0 if craft.place.y < 500 else -0.045
        weave = way.cross(UP) * math.sin(self._phase * 0.5) * 0.10
        steer_towards(craft, (way + weave + UP * height).normalize(), controls, 0.7)
        controls.throttle = 0.95 if craft.side is battle.side else 0.60    # those who are chased have little fuel left
        return True


class StrikePilot(FighterPilot):
    """Attacks targets on the ground, then defends itself."""

    STARTS, ENDS = 3200.0, 480.0

    def __init__(self, rng: Random, skill: float, hunts_bombers: bool = False) -> None:
        super().__init__(rng, skill, hunts_bombers)
        self.site = None
        self._leaving = 0.0
        self._until_shot = 0.0

    def _has_own_plan(self, craft: Aircraft, battle: "Battle", controls: Controls) -> bool:
        if not self.site or not self.site.is_flying:
            sites = [s for s in battle.sites if s.is_flying and s.side is not craft.side and s.kind_name not in ("mast", "capital")]
            wanted = [s for s in sites if battle.mission.goal.what in ("any", s.kind_name)] or sites
            self.site = self._rng.choice(wanted) if wanted and (craft.load_left or sum(craft.rounds[-1:]) > 20) else None
        if not self.site:
            return False
        dt = 0.016
        self._leaving -= dt
        self._until_shot -= dt
        way = self.site.middle - craft.place
        distance, flat = way.length(), math.hypot(way.x, way.z)
        if self._leaving > 0 or flat < 600 and craft.place.y > flat * 1.3:    # out, and up again for another run
            outwards = Vector3(craft.forward.x, 0, craft.forward.z).normalize()
            steer_towards(craft, (outwards + UP * (0.45 if craft.place.y < 1300 else 0.0)).normalize(), controls)
            return True
        if flat > self.STARTS:
            level = Vector3(way.x, 0, way.z).normalize()
            steer_towards(craft, (level + UP * clamp((1300 - craft.place.y) / 1500, -0.2, 0.3)).normalize(), controls)
            return True
        is_bomb = battle.mission.load[0] == "bomb" and craft.load_left > 0
        aim = way + UP * (distance * (0.17 if is_bomb else 0.012))
        angle = steer_towards(craft, aim.normalize(), controls, 0.9)
        controls.throttle = 0.6
        near = battle.impact(craft).distance_to(self.site.place) if craft.load_left else 999.0
        if craft.load_left and self._until_shot <= 0 and distance < 1300 and near < 24 + (1 - self.skill) * 26:
            battle.launch(craft)
            self._until_shot = 0.35
        controls.fire = not is_bomb and distance < 800 and angle < 0.03
        if distance < self.ENDS or craft.place.y < 170:
            self._leaving = self._rng.uniform(9, 13)
        return True


class RaidPilot(Pilot):
    """A bomber. In formation it keeps its place; a Stuka leaves it to dive."""

    RELEASE, DIVE_SPEED = 620.0, 165.0

    def __init__(self, rng: Random, slot: Vector3) -> None:
        self.slot, self._rng = slot, rng
        self.lag = 0.0
        self.state = "formation"      # formation, waiting, dive, glide, away
        self.wait = 0.0
        self._phase = rng.uniform(0, 9)

    def fly(self, craft: Aircraft, battle: "Battle", dt: float) -> Controls:
        controls = Controls()
        if self.state == "glide":    # the engine of a flying bomb has stopped
            steer_towards(craft, (battle.raid_way + UP * -1.1).normalize(), controls)
            controls.throttle = 0.0
        elif self.state == "dive":
            goal = battle.target + Vector3(self.slot.z * 1.3, 0, self.slot.x * 0.9)
            steer_towards(craft, (goal - craft.place).normalize(), controls)
            controls.throttle = 0.0
            if craft.speed > self.DIVE_SPEED:
                craft.speed -= (craft.speed - self.DIVE_SPEED) * min(1.0, dt * 3)    # dive brakes
            if craft.place.y < self.RELEASE:
                battle.drop(craft)
                self.state = "away"
        else:
            home = (battle.start - craft.place)
            home.y = 0
            rise = 0.35 if craft.place.y < min(350, battle.mission.height * 0.8) else 0.0
            steer_towards(craft, (home.normalize() + UP * rise).normalize(), controls, 0.75)
        return controls

    def hold(self, craft: Aircraft, battle: "Battle", dt: float) -> None:
        """Fly in formation."""
        self._phase += dt
        if craft.condition < 0.5:
            self.lag += dt * (0.5 - craft.condition) * 34
        forward, right = battle.raid_way, battle.raid_way.cross(UP)
        drift = Vector3(math.sin(self._phase * 0.7), math.sin(self._phase * 0.9 + 1), math.sin(self._phase * 0.5 + 2)) * 1.6
        goal = battle.raid_place + forward * (self.slot.x - self.lag) + UP * (self.slot.y - self.lag * 0.12) + right * self.slot.z + drift
        craft.place += (goal - craft.place) * min(1.0, dt * 2.5)
        craft.forward, craft.speed = Vector3(forward), battle.raid_speed
        craft.right = (right + UP * -0.03 * math.sin(self._phase * 0.8)).normalize()
        craft.up = craft.right.cross(craft.forward)
