"""Fight them all: who comes next, how hard it gets and what it is worth."""
from __future__ import annotations

from dataclasses import dataclass, replace
from random import Random

from .fight import SKILLS, STYLES, Match, Skill, Style

LAST = {"ren": "wen", "mara": "vera", "bruno": "nilo", "vera": "mara", "nilo": "bruno", "wen": "ren"}      # whom everybody meets at the end


def skill_at(level: float) -> Skill:
    """Between easy (0), normal (1) and hard (2), and a little beyond."""
    level = max(0.0, level)
    i = min(int(level), len(SKILLS) - 2)
    a, b, t = SKILLS[i], SKILLS[i + 1], level - i
    share = {name: min(0.97, getattr(a, name) + (getattr(b, name) - getattr(a, name)) * t) for name in ("guards", "reads", "attacks", "combines")}
    return replace(b, reaction=max(9, round(a.reaction + (b.reaction - a.reaction) * t)), **share)


@dataclass(frozen=True)
class Tally:
    """What a round has brought."""
    rows: tuple[tuple[str, int], ...]
    is_perfect: bool

    @property
    def points(self) -> int:
        return sum(points for _, points in self.rows)


class Ladder:
    """One way through all the others with one fighter."""

    LEVELS = (0.0, 0.8), (0.6, 1.45), (1.3, 2.2)       # the first and the last opponent, for easy, normal and hard
    WORTH = 1.0, 1.5, 2.0
    HEALTH, SECOND, PERFECT, WIN = 2000, 40, 3000, 2000

    def __init__(self, style: Style, skill: int = 1, seed: int | None = None) -> None:
        self.style, self.skill = style, skill
        last = next(s for s in STYLES if s.key == LAST[style.key])
        others = [s for s in STYLES if s not in (style, last)]
        Random(seed).shuffle(others)
        self.foes: tuple[Style, ...] = (*others, last)
        self.stage = self.points = self.continues = self.perfects = 0

    @property
    def is_done(self) -> bool:
        return self.stage >= len(self.foes)

    @property
    def foe(self) -> Style:
        return self.foes[min(self.stage, len(self.foes) - 1)]

    @property
    def computer(self) -> Skill:
        first, last = self.LEVELS[self.skill]
        return skill_at(first + (last - first) * min(self.stage, len(self.foes) - 1) / (len(self.foes) - 1))

    def _worth(self, points: float) -> int:
        return round(points * self.WORTH[self.skill] / 10) * 10

    def round_won(self, match: Match) -> Tally:
        """Call it when the decision has fallen, before the next round begins."""
        me = match.fighters[0]
        rows = [("Health left", self._worth(self.HEALTH * me.health / me.HEALTH)), ("Time left", self._worth(self.SECOND * max(0, match.seconds)))]
        is_perfect = me.health >= me.HEALTH
        if is_perfect:
            rows.append(("Perfect", self._worth(self.PERFECT)))
            self.perfects += 1
        if me.wins >= match.rules.wins:
            rows.append((f"Fight {self.stage + 1} won", self._worth(self.WIN * (self.stage + 1))))
        tally = Tally(tuple(rows), is_perfect)
        self.points += tally.points
        return tally

    def won(self) -> None:
        self.stage += 1

    def go_on(self) -> None:
        """A continue costs half of the points."""
        self.continues += 1
        self.points = self.points // 20 * 10
