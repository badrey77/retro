"""Rounds, hits and the referee."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from pygame import Vector3

from ..places import TEMPLE, Place
from .events import CallEvent, GrabEvent, HitEvent
from .fighter import Command, Fighter, State
from .moves import Level, Move
from .skeleton import distance_to_line
from .style import REN, Style
from .throw import THROWS, Throw

NOTHING = Command()


@dataclass(frozen=True)
class Rules:
    seconds: int = 45
    wins: int = 2
    is_practice: bool = False      # no clock, no end, health comes back


class Phase(Enum):
    READY = auto()
    FIGHT = auto()
    ENDED = auto()       # the decision has fallen, the bodies still move
    CHEER = auto()
    OVER = auto()


class Match:
    READY, CALL = 110, 66            # frames until the fight starts, and when "Fight" is called
    CHEER = 170
    APART = 0.62                     # two bodies cannot be closer
    FIST = 0.11
    ROOTS = {"hand": "elbow", "elbow": "shoulder", "foot": "knee", "knee": "hip", "shoulder": "neck", "head": "neck"}

    def __init__(self, styles: tuple[Style, Style] = (REN, REN), rules: Rules = Rules(), place: Place = TEMPLE) -> None:
        self.rules, self.place = rules, place
        self.fighters = tuple(Fighter(style, i, place.ring) for i, style in enumerate(styles))
        self.round = 0
        self.events: list = []
        self.combo = [0, 0]          # hits in a row by each of them
        self.combo_damage = [0, 0]
        self._start_round()

    def _start_round(self) -> None:
        self.round += 1
        self.phase, self.time = Phase.READY, 0
        self.clock = float(self.rules.seconds * 60)
        self.freeze = 0
        self.throw: Throw | None = None
        self._deep = 0.0      # how far the last blow would have gone into the body
        self.winner: Fighter | None = None
        self.end = ""
        self.combo, self.combo_damage = [0, 0], [0, 0]
        for fighter, sign in zip(self.fighters, (-1, 1)):
            fighter.reset(Vector3(1.15 * sign, 0, 0), Vector3(-sign, 0, 0))
        if self.rules.is_practice:
            self.phase = Phase.FIGHT
        else:
            self.events.append(CallEvent("round"))

    @property
    def seconds(self) -> int:
        return -int(-self.clock // 60)

    @property
    def is_over(self) -> bool:
        return self.phase is Phase.OVER

    def other(self, fighter: Fighter) -> Fighter:
        return self.fighters[1 - fighter.index]

    def update(self, first: Command = NOTHING, second: Command = NOTHING) -> None:
        """One frame."""
        if self.is_over:
            return
        self.time += 1
        if self.freeze:
            self.freeze -= 1
            for fighter, command in zip(self.fighters, (first, second)):
                fighter.remember()
                self._keep(fighter, command)
            return
        commands = (first, second) if self.phase is Phase.FIGHT else (NOTHING, NOTHING)
        a, b = self.fighters
        a.update(commands[0], b)
        b.update(commands[1], a)
        if self.throw:
            self.events += self.throw.update()
            if self.throw.is_over:
                self.throw = None
        else:
            self._separate()
        if self.phase in (Phase.FIGHT, Phase.ENDED):
            self._hits()
        for fighter in self.fighters:
            self.events += fighter.events
            fighter.events.clear()
            if fighter.state not in (State.STUN, State.AIR, State.THROWN, State.DOWN):
                self.combo[1 - fighter.index] = self.combo_damage[1 - fighter.index] = 0
        self._referee()

    @staticmethod
    def _keep(fighter: Fighter, command: Command) -> None:
        """Buttons pressed while the picture stands still must not get lost."""
        pressed = []
        for button in ("punch", "kick", "guard"):
            if getattr(command, button) and not getattr(fighter.command, button):
                fighter._buffer[button] = fighter.BUFFER
                pressed.append(button)
        fighter.command = command
        for button in pressed:
            fighter.queue(button)

    def _separate(self) -> None:
        a, b = self.fighters
        way = b.place - a.place
        for lying, other in ((a, b), (b, a)):
            if lying.state is State.DOWN:
                self._step_off(lying, other)
                return
        if abs(way.y) > 1.1:
            return
        way.y = 0
        distance = way.length()
        if distance < self.APART:
            way = way / distance if distance > 1e-4 else Vector3(a.way)
            push = way * (self.APART - distance) / 2
            a.place -= push
            b.place += push

    @staticmethod
    def _step_off(lying: Fighter, other: Fighter) -> None:
        """Nobody stands inside somebody who lies there."""
        if other.state in (State.DOWN, State.AIR, State.JUMP):
            return
        joints = lying.body.joints
        head, knee = (Vector3(joints[name].x, 0, joints[name].z) for name in ("head", "left foot"))
        place = Vector3(other.place.x, 0, other.place.z)
        way = knee - head
        t = max(0.0, min(1.0, (place - head).dot(way) / max(1e-6, way.length_squared())))
        gap = place - head - way * t
        if gap.length() < 0.42:
            gap = gap.normalize() if gap.length() > 0.02 else -other.way
            other._go(gap, 1.8)

    # --- hits ---

    def _hits(self) -> None:
        found = [(f, self._touch(f)) for f in self.fighters]
        for fighter, touch in found:
            if touch:
                self._land(fighter, *touch)

    def _touch(self, fighter: Fighter) -> tuple[Move, Vector3] | None:
        move, foe = fighter.strikes, self.other(fighter)
        if not move or foe.state in (State.RISE, State.THROWN, State.THROWS, State.CHEER) or foe.is_out:
            return None
        if move.level is Level.THROW:
            gap = foe.place - fighter.place
            standing = foe.state in (State.FREE, State.DASH, State.STEP, State.ATTACK, State.LAND, State.BLOCK) and not foe.is_low
            return (move, foe.place) if standing and gap.length() < 1.12 and gap.dot(fighter.way) > 0.3 else None
        if (move.level is Level.GROUND) != (foe.state is State.DOWN) or move.level is Level.HIGH and foe.is_low:
            return None
        *side, limb = move.tip.split()
        root = " ".join((*side, self.ROOTS[limb]))
        before, now = fighter.body_between(0).joints, fighter.body.joints
        root = root if root in now else self.ROOTS[limb]      # up close the forearm or the shin hits, not the fist
        deeper = {"hand": f"{' '.join(side)} shoulder", "foot": "hip"}.get(limb, root)
        near, deep = (9.0, now[move.tip]), 0.0
        for i in range(1, 5):
            tip, joint, base = (before[name].lerp(now[name], i / 4) for name in (move.tip, root, deeper))
            for point in (tip, tip.lerp(joint, 0.35), tip.lerp(joint, 0.7), joint.lerp(base, 0.1), joint.lerp(base, 0.5)):
                for start, end, thick in foe.body.targets:
                    gap = distance_to_line(point, start, end) - thick
                    if gap < near[0] - 0.01:
                        near = gap, point
                        way = end - start
                        t = max(0.0, min(1.0, (point - start).dot(way) / max(1e-9, way.length_squared())))
                        deep = (now[move.tip] - start - way * t).dot(fighter.way) + thick * 0.8
        self._deep = max(0.0, deep)
        return (move, near[1]) if near[0] <= self.FIST + (0.12 if move.level is Level.GROUND else 0) else None

    def _land(self, fighter: Fighter, move: Move, tip: Vector3) -> None:
        foe, i = self.other(fighter), fighter.index
        if move.level is Level.THROW:
            if not self.throw:
                self.throw = THROWS[move.key](fighter, foe, move)
                self.combo[i], self.combo_damage[i] = 1, move.damage
                self.events.append(GrabEvent(False))
            return
        fighter.has_hit = True
        fighter.stop_short(self._deep)
        left = fighter.left_over
        if foe.can_guard(move.level, fighter.way):
            foe.block(move, fighter.way, left)
            fighter.velocity -= fighter.way * move.push * 0.35
            self.freeze = 4
            self.events.append(HitEvent(Vector3(tip), Vector3(fighter.way), 0, True, False, move.is_heavy, i))
            return
        damage, counter = foe.take(move, fighter.way, tip.y - foe.place.y, left)
        self.combo[i] += 1
        self.combo_damage[i] += damage
        self.freeze = 13 if foe.is_ko else 8 if move.is_heavy else 5
        self.events.append(HitEvent(Vector3(tip), Vector3(fighter.way), damage, False, counter, move.is_heavy, i))

    # --- the referee ---

    def _referee(self) -> None:
        if self.rules.is_practice:
            self._practice()
        elif self.phase is Phase.READY:
            if self.time == self.CALL:
                self.events.append(CallEvent("fight"))
            if self.time >= self.READY:
                self._enter(Phase.FIGHT)
        elif self.phase is Phase.FIGHT:
            self.clock -= 1
            self._decide()
        elif self.phase is Phase.ENDED:
            calm = all(f.state in (State.FREE, State.DOWN) for f in self.fighters)
            if self.time > 75 and calm or self.time > 240:
                self._enter(Phase.CHEER)
                if self.winner:
                    self.winner.wins += 1
                    self.winner.enter(State.CHEER)
                self.events.append(CallEvent("win" if self.winner and self.winner.wins < self.rules.wins else "match" if self.winner else "draw"))
        elif self.time >= self.CHEER:
            if self.winner and self.winner.wins >= self.rules.wins:
                self._enter(Phase.OVER)
            else:
                self._start_round()

    def _enter(self, phase: Phase) -> None:
        self.phase, self.time = phase, 0

    def _decide(self) -> None:
        a, b = self.fighters
        lost = [f.is_ko or f.is_out for f in (a, b)]
        if any(lost):
            self.winner = None if all(lost) else b if lost[0] else a
            loser = a if lost[0] else b
            self.end = "ko" if loser.is_ko else "out"
        elif self.clock <= 0:
            self.winner = None if a.health == b.health else a if a.health > b.health else b
            self.end = "time"
        else:
            return
        self._enter(Phase.ENDED)
        self.events.append(CallEvent(self.end))

    def _practice(self) -> None:
        for fighter in self.fighters:
            if fighter.is_out and fighter.state is State.DOWN and fighter.time > 50:
                for f, sign in zip(self.fighters, (-1, 1)):
                    f.reset(Vector3(1.15 * sign, 0, 0), Vector3(-sign, 0, 0))
                return
            if fighter.is_free and fighter.time > 40 or fighter.is_ko and fighter.time > 60:
                fighter.health = min(fighter.HEALTH, fighter.health + 4)
