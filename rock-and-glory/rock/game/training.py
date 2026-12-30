"""The parts of a song, one at a time: slowly first, and then as fast as on stage."""
from __future__ import annotations

from dataclasses import replace

from .chart import LEVELS, chart
from .lessons import Lesson, Step
from .songs import Section, Song

TEMPOS = (60, "Slowly, to see where the notes are."), (80, "A little faster now."), (100, "And now at normal speed!")      # percent
FEWEST = 8           # notes that are worth a training


def _alone(song: Song, number: int, section: Section, percent: int) -> Song:
    return replace(song, key=f"{song.key}#{number}/{percent}", bpm=song.bpm * percent / 100, sections=(section,), has_clicks=True)


def parts(song: Song, level: int) -> list[Lesson]:
    """Those that differ on the drums. Each is a lesson with a step for every speed."""
    found, seen = [], []
    for number, section in enumerate(song.sections):
        what = section.name, section.groove, section.fill
        if what in seen or len(chart(_alone(song, number, section, 100), level)) < FEWEST:
            continue
        seen.append(what)
        found.append((number, section))
    names = [section.name for _, section in found]
    lessons = []
    for i, (number, section) in enumerate(found):
        name = section.name if names.count(section.name) == 1 else f"{section.name} {names[:i + 1].count(section.name)}"
        steps = tuple(Step(f"{name} at {percent} %. {text}", song=_alone(song, number, section, percent)) for percent, text in TEMPOS)
        lessons.append(Lesson(f"train:{song.key}/{number}/{LEVELS[level].name}", name, f"{section.bars} bars", steps, level))
    return lessons
