"""Throws. For their length, both fighters follow one choreography."""
from __future__ import annotations


from pygame import Vector3

from . import poses as p
from .events import FallEvent, GrabEvent, HitEvent, SwingEvent
from .fighter import Fighter, State, ease
from .moves import Move
from .skeleton import UP, blend, pose


class Throw:
    """A step says: frame, pose of the thrower (none for the stance), pose of the other, how far in front, how high."""

    ESCAPE = 11             # frames in which the other can break free
    STEPS: tuple = ()
    spins = False           # the camera must not follow

    def __init__(self, thrower: Fighter, victim: Fighter, move: Move) -> None:
        self.thrower, self.victim, self.move, self.time = thrower, victim, move, 0
        self.is_over = False
        thrower.enter(State.THROWS)
        victim.enter(State.THROWN)
        victim.way = -thrower.way
        self._start = 0, thrower.pose, victim.pose, (victim.place - thrower.place).length(), 0.0
        thrower.velocity, victim.velocity = Vector3(), Vector3()

    def update(self) -> list:
        self.time += 1
        a, b = self.thrower, self.victim
        if self.time <= self.ESCAPE and "punch" in b._pressed and b.command.guard:
            for fighter in (a, b):
                fighter.velocity = -fighter.way * 3.4
                fighter.enter(State.STUN, 18)
                fighter._goal = p.BACKSTEP
            self.is_over = True
            return [GrabEvent(True)]
        self._lead(self.time)
        return self._happen(self.time)

    def _lead(self, t: int) -> None:
        a, b = self.thrower, self.victim
        i = next((i for i, step in enumerate(self.STEPS) if t <= step[0]), len(self.STEPS) - 1)
        first, last = self.STEPS[i - 1] if i else self._start, self.STEPS[i]
        share = min(1.0, (t - first[0]) / (last[0] - first[0]))
        smooth = share if self._is_flying(t) else ease(share)
        a.pose = blend(first[1] or a.stance, last[1] or a.stance, ease(share))
        b.pose = blend(first[2], last[2], smooth)
        b.place = a.place + a.way * (first[3] + (last[3] - first[3]) * smooth) + UP * (first[4] + (last[4] - first[4]) * smooth)

    def _is_flying(self, t: int) -> bool:
        return False

    def _happen(self, t: int) -> list:
        raise NotImplementedError

    def _hurt(self, share: float) -> int:
        damage = round(self.move.damage * share)
        self.victim.health = max(0, self.victim.health - damage)
        return damage


BACK_DOWN = pose(p.LYING, pitch=270)


class Overhead(Throw):
    STEPS = ((12, p.HOLD, p.HELD, 0.66, 0.0), (22, pose(p.HOLD, hip=(0.12, 0.66, 0)), pose(p.HELD, pitch=16), 0.52, 0.04),
             (36, p.LIFT, pose(p.CARRIED, pitch=88), 0.10, 1.02), (46, p.SLAM, pose(p.CARRIED, pitch=170), -0.52, 0.84),
             (55, pose(p.SLAM, hip=(-0.10, 0.70, 0)), BACK_DOWN, -1.12, 0.0), (78, None, BACK_DOWN, -1.22, 0.0))
    IMPACT, LENGTH = 55, 78

    def _is_flying(self, t: int) -> bool:
        return 22 < t <= self.IMPACT

    def _happen(self, t: int) -> list:
        a, b = self.thrower, self.victim
        if t == self.IMPACT:
            self._hurt(1)
            return [FallEvent(Vector3(b.place), True)]
        if t == self.LENGTH:
            self.is_over = True
            a.enter(State.FREE)
            b.pose = pose(b.pose, pitch=-90)
            b.remember()
            b.enter(State.DOWN if b.is_inside else State.AIR, b.LIES - 10)
        return []


class Clinch(Throw):
    """Two knees while the neck is held, then a push."""

    JOLT = pose(p.HIT_MID, hip=(-0.14, 0.80, 0), lean=52, lh=(0.36, 1.06, -0.22), rh=(0.34, 1.02, 0.22))
    BENT = pose(p.HELD, lean=26, nod=20)
    STEPS = ((12, p.CLINCH, BENT, 0.74, 0.0), (22, p.CLINCH_BACK, BENT, 0.74, 0.0), (28, p.CLINCH_KNEE, JOLT, 0.80, 0.05), (39, p.CLINCH_BACK, BENT, 0.74, 0.0),
             (45, p.CLINCH_KNEE, JOLT, 0.82, 0.08), (52, p.CLINCH_KNEE, JOLT, 0.86, 0.04), (66, None, JOLT, 1.0, 0.0))
    BLOWS = {28: 0.4, 45: 0.6}       # frame: share of the damage
    TIP, LAST = "right knee", p.CLINCH
    PUSH = 2.4, 2.4                  # away and up

    def _happen(self, t: int) -> list:
        a, b = self.thrower, self.victim
        if t not in self.BLOWS:
            return []
        damage = self._hurt(self.BLOWS[t])
        event = HitEvent(Vector3(a.body.joints[self.TIP]), Vector3(a.way), damage, False, False, True, a.index)
        if t == max(self.BLOWS):
            self.is_over = True
            b.velocity = a.way * self.PUSH[0] + UP * self.PUSH[1]
            b.enter(State.AIR)
            a.enter(State.STUN, 24)
            a._goal = self.LAST
        return [event]


class GiantSwing(Throw):
    """By the legs, round and round, and away."""

    spins = True
    STEPS = ((13, p.HOLD, p.HELD, 0.72, 0.0), (28, p.SWING_LOW, p.LYING, 1.26, 0.0), (36, p.SWING_LOW, p.SWUNG, 1.30, 0.02), (52, p.SWING, p.SWUNG, 1.36, 0.62), (112, p.SWING, p.SWUNG, 1.40, 0.80))
    LIFTS, LETS_GO, TURNS = 36, 112, 3

    def __init__(self, thrower: Fighter, victim: Fighter, move: Move) -> None:
        super().__init__(thrower, victim, move)
        self._way = Vector3(thrower.way)

    def _lead(self, t: int) -> None:
        a, b = self.thrower, self.victim
        if t > self.LIFTS:
            share = (t - self.LIFTS) / (self.LETS_GO - self.LIFTS)
            a.way = self._way.rotate(360 * self.TURNS * share ** 1.6, UP).normalize()
            b.way = -a.way
        super()._lead(t)

    def _happen(self, t: int) -> list:
        a, b = self.thrower, self.victim
        if t == self.LIFTS - 8:
            return [FallEvent(Vector3(b.place), False)]
        if t == self.LETS_GO:
            self._hurt(1)
            self.is_over = True
            b.velocity = a.way * 5.2 + UP * 2.2
            b.enter(State.AIR)
            a.enter(State.STUN, 30)
            a._goal = p.SWING
        elif t > self.LIFTS + 16 and t % 15 == 0:
            return [SwingEvent(True, a.index)]
        return []


class DirtyClinch(Clinch):
    """Three short ones to the body where the referee cannot see them, and one that everybody sees."""

    JOLT, BENT = Clinch.JOLT, Clinch.BENT
    STEPS = ((12, p.CLINCH, BENT, 0.72, 0.0), (18, p.SHORT_BACK, BENT, 0.72, 0.0), (22, p.SHORT, JOLT, 0.74, 0.02), (28, p.SHORT_BACK, BENT, 0.72, 0.0), (32, p.SHORT, JOLT, 0.74, 0.02),
             (38, p.SHORT_BACK, BENT, 0.72, 0.0), (42, p.SHORT, JOLT, 0.74, 0.02), (51, p.SHORT_BACK, BENT, 0.70, 0.0), (56, p.SHORT_UP, pose(p.HIT_HIGH, lean=-30), 0.74, 0.08), (70, p.SHORT_UP, p.HIT_HIGH, 0.9, 0.0))
    BLOWS = {22: 0.18, 32: 0.18, 42: 0.18, 56: 0.46}
    TIP, LAST = "right hand", p.SHORT_UP
    PUSH = 1.8, 3.4


class ShowToTheDoor(Clinch):
    """Little pain, but far away."""

    STEPS = ((12, p.HOLD, p.HELD, 0.70, 0.0), (26, p.DOUBLE_BACK, Clinch.BENT, 0.72, 0.0), (31, p.DOUBLE, Clinch.JOLT, 0.86, 0.04), (50, p.DOUBLE, Clinch.JOLT, 1.0, 0.0))
    BLOWS = {31: 1.0}
    TIP, LAST = "right hand", p.DOUBLE
    PUSH = 6.6, 2.5


class OverTheFeet(Overhead):
    """Falls on the back and lets the other fly on."""

    STEPS = ((12, p.HOLD, p.HELD, 0.66, 0.0), (25, p.SIT_BACK, pose(p.HELD, pitch=30), 0.62, 0.04), (36, p.FEET_UP, pose(p.CARRIED, pitch=84), 0.16, 0.62),
             (46, p.FEET_OUT, pose(p.CARRIED, pitch=160), -0.40, 0.98), (58, p.FEET_UP, BACK_DOWN, -1.55, 0.0), (74, p.LYING, BACK_DOWN, -1.62, 0.0))
    IMPACT, LENGTH = 58, 74

    def _happen(self, t: int) -> list:
        events = super()._happen(t)
        if self.is_over:
            self.thrower.enter(State.RISE, 22)
        return events


class TurningThrow(Overhead):
    """A step aside, and the other runs on over the hands."""

    spins = True
    STEPS = ((12, p.HOLD, p.HELD, 0.68, 0.0), (24, p.TURN_AWAY, pose(p.HELD, pitch=40), 0.72, 0.10), (36, p.TURN_AWAY, pose(p.CARRIED, pitch=150), 0.84, 0.72),
             (47, p.TURN_END, BACK_DOWN, 1.02, 0.0), (72, None, BACK_DOWN, 1.10, 0.0))
    IMPACT, LENGTH = 47, 72

    def __init__(self, thrower: Fighter, victim: Fighter, move: Move) -> None:
        super().__init__(thrower, victim, move)
        self._way = Vector3(thrower.way)

    def _lead(self, t: int) -> None:
        if t > 12:
            self.thrower.way = self._way.rotate(180 * ease((t - 12) / (self.IMPACT - 12)), UP).normalize()
            self.victim.way = -self.thrower.way
        super()._lead(t)


THROWS = {"throw": Overhead, "b_suplex": Overhead, "m_clinch": Clinch, "b_swing": GiantSwing, "v_dirty": DirtyClinch, "n_monkey": OverTheFeet, "w_turn": TurningThrow, "w_out": ShowToTheDoor}
