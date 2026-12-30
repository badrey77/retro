"""Six lessons for people who have never held a stick. Every exercise is a tiny song."""
from __future__ import annotations

from dataclasses import dataclass

from .chart import LESSON, RELAXED
from .lanes import CRASH, FLOOR, HAT, KICK, RIDE, SNARE, TOM, Lane
from .songs import Section, Song


@dataclass(frozen=True)
class Step:
    """Either a drum to find, or something to play along with."""
    text: str
    lane: Lane | None = None
    song: Song | None = None
    is_charged: bool = False       # the glory is ready, and has to be started

    TIMES = 2                      # so often a new drum has to be hit
    ENOUGH = 0.7                   # of the notes, to go on


@dataclass(frozen=True)
class Lesson:
    key: str
    title: str
    text: str
    steps: tuple[Step, ...]
    level: int = LESSON


_count = 0


def _play(text: str, groove: dict[str, str], bpm: float = 84, bars: int = 4, fill: dict[str, str] | None = None, is_charged: bool = False) -> Step:
    global _count
    _count += 1
    chords = " ".join(("Em", "G", "C", "D")[i % 4] for i in range(bars))
    section = Section("Exercise", chords, groove, fill or {}, "X---------------", "X-----X-X-------", crash=False, loud=0.7)
    song = Song(f"lesson{_count}", "Exercise", "", bpm, (section,), ((96, 170, 255), (255, 176, 66), (120, 232, 170)), has_clicks=True)
    return Step(text, song=song, is_charged=is_charged)


QUARTERS, EIGHTHS, BACKBEAT, FOOT = "x...x...x...x...", "x.x.x.x.x.x.x.x.", "....x.......x...", "x.......x......."

LESSONS = (
    Lesson("kit", "Meet the kit", "Seven drums, and where they are", (
        Step("This is the snare, the heart of every beat. Hit it twice.", SNARE),
        Step("Your foot plays the big drum. Kick it twice.", KICK),
        Step("The hi-hat keeps the time.", HAT),
        Step("The crash is for big moments.", CRASH),
        Step("The tom. It sings when you play a fill.", TOM),
        Step("The ride: like the hi-hat, but wider.", RIDE),
        Step("And the floor tom, the deepest of them all.", FLOOR))),
    Lesson("notes", "Your first notes", "When to hit, and what the words mean", (
        _play("Hit the snare when the red disc lands on the ring. Listen to the clicks: it comes on two and on four.", {"s": BACKBEAT}),
        _play("White bars are for the foot, on one and on three. \"Early\" and \"late\" tell you how to get better.", {"k": FOOT}),
        _play("Now in turns: foot, snare, foot, snare.", {"k": FOOT, "s": BACKBEAT}))),
    Lesson("beat", "The rock beat", "The one you know from a thousand songs", (
        _play("The hi-hat on every beat, as even as a clock.", {"h": QUARTERS}),
        _play("Keep it going, and add the snare on two and four. Both hands land together.", {"h": QUARTERS, "s": BACKBEAT}),
        _play("Now the foot on one and three. This is a rock beat!", {"h": QUARTERS, "s": BACKBEAT, "k": FOOT}),
        _play("The same, with the hi-hat twice as fast. Now it rolls.", {"h": EIGHTHS, "s": BACKBEAT, "k": FOOT}, 76))),
    Lesson("fills", "Crash and fills", "How to get from one part to the next", (
        _play("A crash on the first beat says: here begins something new.", {"c": "x...............", "h": "....x...x...x...", "k": FOOT}),
        _play("A fill walks over the drums: snare, tom, floor tom.", {"s": "x...x...........", "t": "........x.......", "f": "............x..."}),
        _play("Three bars of beat, then the fill.", {"h": QUARTERS, "s": BACKBEAT, "k": FOOT}, fill={"s": "x.x.x...........", "t": "........x.......", "f": "............x..."}))),
    Lesson("glory", "Crowd and glory", "How to win them over", (
        _play("Good hits please the crowd, top right. Ten in a row raise the multiplier, top left. A miss ends the row.", {"s": BACKBEAT, "k": FOOT, "h": "..............x."}, 92),
        _play("The blue bar is full! The next crash starts the glory: ten seconds of double points.", {"c": "................" + "x..............." * 3, "s": BACKBEAT, "k": FOOT}, 92, is_charged=True))),
    Lesson("one", "With one hand", "The keys of the relaxed mode, for left or right", (
        Step("One hand is enough here. Your first finger on the left is the hi-hat.", HAT),
        Step("The next one is the crash.", CRASH),
        Step("The third is the snare.", SNARE),
        Step("And the thumb plays the tom.", TOM),
        _play("There is never more than one note at a time. The record plays the foot.", {"h": "x.......x.......", "s": BACKBEAT}),
        _play("All four. Take your time: nobody can boo you off in the relaxed mode.", {"c": "x..............." + "." * 16, "h": "........x......." + "x.......x.......", "s": BACKBEAT + "....x...........", "t": "." * 16 + "............x..."})), RELAXED),
)
