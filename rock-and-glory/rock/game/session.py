"""The rules: what counts as a hit, points, the streak, the crowd and the glory. Knows nothing about pictures or sound."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from enum import Enum

from .chart import Level, Stroke
from .lanes import CRASH, LANES, Lane


class Grade(Enum):
    PERFECT = "Perfect"
    GOOD = "Good"
    OK = "OK"
    MISS = "Miss"
    STRAY = "Stray"


WINDOWS = (Grade.PERFECT, 0.040), (Grade.GOOD, 0.080), (Grade.OK, 0.120)      # seconds, early or late
WORTH = {Grade.PERFECT: 1.0, Grade.GOOD: 0.7, Grade.OK: 0.4}
CHEER = {Grade.PERFECT: 0.014, Grade.GOOD: 0.009, Grade.OK: 0.002, Grade.MISS: -0.032, Grade.STRAY: -0.008}
STARS = 0.50, 0.65, 0.78, 0.88, 0.95


@dataclass
class Note:
    stroke: Stroke
    grade: Grade | None = None

    @property
    def time(self) -> float:
        return self.stroke.time

    @property
    def lane(self) -> Lane:
        return self.stroke.lane


@dataclass(frozen=True)
class Verdict:
    lane: Lane
    grade: Grade
    error: float = 0.0             # seconds; positive is late
    is_open: bool = False
    starts_glory: bool = False
    sound: Lane | None = None      # what is heard, if it is not the drum itself


class Session:
    STREAK_STEP, MOST = 10, 4      # hits for the next multiplier
    CHARGE, GLORY_TIME = 50, 10.0  # perfect hits until the glory is full; seconds it lasts

    def __init__(self, strokes: list[Stroke], level: Level, can_fail: bool = True, lives: int = 0, before: "Session | None" = None) -> None:
        """lives: so many misses end it, if there is a number. before: the song that was played just now, in a concert."""
        self.level, self.can_fail, self.lives, self._has_lives = level, can_fail, lives, lives > 0
        self.windows = [(grade, width * level.patience) for grade, width in WINDOWS]
        self.last = self.windows[-1][1]
        self.notes = [Note(s) for s in strokes]
        self._waiting = {lane: [n for n in self.notes if n.lane is lane] for lane in LANES}
        self.time = 0.0
        self.points = self.streak = self.best_streak = 0
        self.crowd, self.charge = 0.6, 0.0
        self.is_glorious = self.is_over = False
        self.counts: Counter[Grade] = Counter()
        self.errors: list[float] = []
        self.count = len(self.notes)           # with those of the songs before
        if before:
            self.points, self.streak, self.best_streak = before.points, before.streak, before.best_streak
            self.crowd, self.charge = before.crowd, 0.0 if before.is_glorious else before.charge
            self.counts, self.errors, self.count = Counter(before.counts), list(before.errors), self.count + before.count

    @property
    def multiplier(self) -> int:
        return min(self.MOST, 1 + self.streak // self.STREAK_STEP) * (2 if self.is_glorious else 1)

    @property
    def is_ready(self) -> bool:
        """The next crash starts the glory."""
        return self.charge >= 1 and not self.is_glorious

    def update(self, time: float) -> list[Verdict]:
        """Go on to this time of the song. Returns what was missed on the way."""
        passed, self.time = max(0.0, time - self.time), time
        if self.is_glorious:
            self.charge = max(0.0, self.charge - passed / self.GLORY_TIME)
            self.is_glorious = self.charge > 0
        missed = []
        for lane, notes in self._waiting.items():
            while notes and notes[0].time < time - self.last:
                missed.append(self._judge(notes.pop(0), Grade.MISS))
        return missed

    def hit(self, lane: Lane, time: float) -> Verdict:
        near = [n for n in self._waiting[lane][:4] if abs(n.time - time) <= self.last]
        if not near:
            if self.level.minds_strays:
                self.streak = 0
                self._please(Grade.STRAY)
            self.counts[Grade.STRAY] += 1
            return Verdict(lane, Grade.STRAY)
        note = min(near, key=lambda n: abs(n.time - time))
        self._waiting[lane].remove(note)
        error = time - note.time
        self.errors.append(error)
        return self._judge(note, next(g for g, width in self.windows if abs(error) <= width), error)

    def _judge(self, note: Note, grade: Grade, error: float = 0.0) -> Verdict:
        note.grade = grade
        self.counts[grade] += 1
        self._please(grade)
        starts = False
        if grade is Grade.MISS:
            self.streak = 0
            if self._has_lives:
                self.lives -= 1
                self.is_over = self.is_over or self.lives <= 0
        else:
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            if note.lane is CRASH and self.is_ready:
                self.is_glorious = starts = True
            elif not self.is_glorious:
                self.charge = min(1.0, self.charge + {Grade.PERFECT: 1.0, Grade.GOOD: 0.5}.get(grade, 0.0) / self.CHARGE)
            self.points += round(100 * WORTH[grade]) * self.multiplier
        return Verdict(note.lane, grade, error, note.stroke.is_open, starts, note.stroke.sound)

    def _please(self, grade: Grade) -> None:
        change = CHEER[grade]
        self.crowd = min(1.0, self.crowd + (change if change > 0 else change * self.level.harshness))
        if not self.can_fail:
            self.crowd = max(0.2, self.crowd)
        if self.crowd <= 0:
            self.crowd, self.is_over = 0.0, True

    # --- at the end ---

    @property
    def quality(self) -> float:
        """1 if every note was perfect."""
        return sum(WORTH[g] * self.counts[g] for g in WORTH) / max(1, self.count)

    @property
    def stars(self) -> int:
        return sum(self.quality >= least for least in STARS)

    @property
    def mean_error(self) -> float:
        """How late the player usually is, in seconds. The middle one of all, so that single slips do not count."""
        return sorted(self.errors)[len(self.errors) // 2] if self.errors else 0.0
