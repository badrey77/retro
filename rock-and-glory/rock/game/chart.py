"""From the drum part of a song to the notes the player has to hit."""
from __future__ import annotations

from dataclasses import dataclass

from .lanes import BY_LETTER, CRASH, FLOOR, HAT, KICK, RIDE, SNARE, TOM, Lane
from .songs import Song


@dataclass(frozen=True)
class Level:
    name: str
    approach: float      # seconds a note is in the air
    harshness: float     # how much the crowd minds a mistake
    minds_strays: bool   # strokes that nobody asked for break the streak
    patience: float = 1.0     # how much wider the time for a hit is


LEVELS = (Level("Easy", 1.9, 0.5, False), Level("Medium", 1.6, 0.8, True), Level("Hard", 1.35, 1.0, True))
RELAXED, LESSON = 3, 4         # levels that are not in the menu
ALL_LEVELS = *LEVELS, Level("Relaxed", 2.3, 0.4, False, 1.5), Level("Lesson", 2.2, 0.3, False, 1.25)

# one hand has four fingers for four drums; their neighbours are played there, too, but keep their sound
FOLDED = {RIDE: HAT, FLOOR: TOM}
FOUR = HAT, CRASH, SNARE, TOM

RANK = CRASH, SNARE, TOM, FLOOR, RIDE, HAT


@dataclass(frozen=True)
class Stroke:
    """One stroke of the drum part."""
    time: float
    lane: Lane
    step: int            # counted from the first bar
    is_open: bool = False
    sound: Lane | None = None      # if it is not the one of the lane

    @property
    def drum(self) -> Lane:
        """What is heard."""
        return self.sound or self.lane


def drum_part(song: Song) -> list[Stroke]:
    """Everything the drummer on the record plays."""
    strokes, first = [], 0
    for section in song.sections:
        for bar in range(section.bars):
            is_fill = section.fill and bar == section.bars - 1
            pattern = section.fill if is_fill else section.groove
            for letter, line in pattern.items():
                begin = 0 if is_fill else bar * song.steps % len(line)
                for step, mark in enumerate(line[begin:begin + song.steps]):
                    lane = BY_LETTER[letter]
                    if mark in ".-" or section.crash and bar == step == 0 and lane in (HAT, RIDE, CRASH):
                        continue
                    strokes.append(Stroke(song.time_of(first + step), lane, first + step, mark == "o"))
            if section.crash and bar == 0:
                strokes.append(Stroke(song.time_of(first), CRASH, first))
            first += song.steps
    return sorted(strokes, key=lambda s: (s.step, s.lane.index))


def chart(song: Song, level: int) -> list[Stroke]:
    """What is left of the drum part for the player. The rest is played by the record."""
    part = drum_part(song)
    if level in (2, LESSON):
        return part
    beat, half = song.steps_per_beat, song.steps_per_beat // 2
    chosen: list[Stroke] = []
    for s in part:
        on_beat = s.step % beat == 0
        if on_beat or level == 1 and s.lane not in (HAT, RIDE) and (s.step % beat == 2 if song.is_shuffle else s.step % half == 0):
            chosen.append(s)
    if level in (0, RELAXED):           # one hand is enough: the most important one of each step stays
        best = {}
        for s in chosen:
            if s.lane is not KICK and (s.step not in best or RANK.index(s.lane) < RANK.index(best[s.step].lane)):
                best[s.step] = s
        chosen = [s for s in chosen if s.lane is KICK or best[s.step] is s]
    if level == RELAXED:
        chosen = [Stroke(s.time, FOLDED[s.lane], s.step, s.is_open, s.lane) if s.lane in FOLDED else s for s in chosen if s.lane is not KICK]
    return chosen


def feet_and_hands(strokes: list[Stroke]) -> dict[int, tuple[int, int]]:
    """For every step, how many feet and hands it takes."""
    needed: dict[int, tuple[int, int]] = {}
    for s in strokes:
        foot, hands = needed.get(s.step, (0, 0))
        needed[s.step] = (foot + 1, hands) if s.lane is KICK else (foot, hands + 1)
    return needed
