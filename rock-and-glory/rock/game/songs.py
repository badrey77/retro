"""Eight songs, written for this game.

A bar has 16 steps, or 12 in a shuffle. In the drum patterns x is a stroke and o an open hi-hat.
In guitar and bass patterns X rings, m is muted with the palm, - lets it ring on and . is silence; they play the chord of the bar.
Melodies and riffs are written as note/steps: "e4/4 ./2"; a riff can add m for muted and p for a power chord.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Section:
    name: str
    chords: str                    # one for each bar
    groove: dict[str, str]
    fill: dict[str, str] = field(default_factory=dict)     # instead of the last bar
    guitar: str = ""
    bass: str = ""                 # "riff" doubles the guitar
    vocals: str = ""
    lead: str = ""                 # guitar solo
    organ: bool = False
    crash: bool = True             # on the first beat
    loud: float = 1.0

    @property
    def bars(self) -> int:
        return len(self.chords.split())


@dataclass(frozen=True)
class Song:
    key: str
    title: str
    style: str
    bpm: float
    sections: tuple[Section, ...]
    lights: tuple[tuple[int, int, int], ...]
    steps_per_beat: int = 4
    difficulty: int = 1            # one to four
    has_clicks: bool = False       # the sticks go on after the first four

    LEAD = 1.0                     # seconds of silence before the sticks count to four

    @property
    def steps(self) -> int:
        return 4 * self.steps_per_beat

    @property
    def is_shuffle(self) -> bool:
        return self.steps_per_beat == 3

    @property
    def beat(self) -> float:
        return 60 / self.bpm

    @property
    def start(self) -> float:
        """When the first bar begins."""
        return self.LEAD + 4 * self.beat

    @property
    def bars(self) -> int:
        return sum(s.bars for s in self.sections)

    @property
    def end(self) -> float:
        return self.start + self.bars * 4 * self.beat

    def time_of(self, step: float) -> float:
        return self.start + step * self.beat / self.steps_per_beat

    def section_at(self, time: float) -> Section:
        bar = int((time - self.start) / (4 * self.beat))
        for section in self.sections:
            if bar < section.bars:
                return section
            bar -= section.bars
        return self.sections[-1]


# --- drum patterns ---

EIGHTHS, QUARTERS = "x.x.x.x.x.x.x.x.", "x...x...x...x..."
BACKBEAT = "....x.......x..."

BASIC = {"h": EIGHTHS, "s": BACKBEAT, "k": "x.......x......."}
PUSH = {"h": EIGHTHS, "s": BACKBEAT, "k": "x.......x.x....." + "x.....x.x......."}
RIDING = {"r": EIGHTHS, "s": BACKBEAT, "k": "x.....x.x.x....." + "x.......x.x...x."}
OPEN = {"h": "o.o.o.o.o.o.o.o.", "s": BACKBEAT, "k": "x.x.....x.x....."}
FOUR = {"h": EIGHTHS, "k": QUARTERS}
TOMS = {"f": "x.x...x.x.x.....", "t": "............x.x.", "k": QUARTERS, "s": "....x..........."}
PUNK = {"h": EIGHTHS, "s": BACKBEAT, "k": "x.x...x.x.x....."}
FAST = {"h": EIGHTHS, "s": "..x...x...x...x.", "k": "x...x...x...x..."}
BUSY = {"h": "x.x.x.x.x.x.x.x.", "s": BACKBEAT + "....x..x.x..x...", "k": "x..x..x.x.x....." + "x.x.....x.x...x."}
GALLOP = {"r": QUARTERS, "s": BACKBEAT, "k": "x.xx..xxx.xx..xx"}
HALF = {"c": "x...............", "r": "....x...x...x...", "s": "........x.......", "k": "x..x.......x..x."}

FILL_SNARE = {"h": "x.x.x.x.........", "s": "....x...x.x.x.x.", "k": "x.......x......."}
FILL_DOWN = {"s": "x.x.x.x.........", "t": "........x.x.....", "f": "............x.x.", "k": "x.......x......."}
FILL_ROLL = {"s": "x.xxx...........", "t": "......xxx.......", "f": "..........xxx.x.", "k": "x...x...x...x..."}
FILL_STORM = {"s": "xxxx........x...", "t": "....xxxx........", "f": "........xxxx..x.", "k": "x...x...x...x..."}
FILL_STOP = {"c": "x...............", "s": "........x...x.x.", "k": "x..............."}
LAST = {"c": "x...............", "k": "x..............."}

# twelve steps
SHUFFLE = {"h": "x.xx.xx.xx.x", "s": "...x.....x..", "k": "x....xx....."}
SWAY = {"r": "x.xx.xx.xx.x", "s": "...x.....x..", "k": "x.....x.x..x"}
SLOW = {"h": "x..x..x..x..", "s": "......x.....", "k": "x.......x..."}
FILL_TRIPLETS = {"s": "x..xxx......", "t": "......xxx...", "f": ".........xxx", "k": "x.....x....."}
FILL_LAZY = {"h": "x..x........", "s": "...x..x.....", "t": "........x...", "f": ".........x.x", "k": "x.....x....."}
LAST_SLOW = {"c": "x...........", "k": "x..........."}

RING, DRIVE, CHUG = "X-----X-X-----X-", "X-X-X-X-X-X-X-X-", "m.m.m.m.m.m.m.m."
HOLD = "X" + "-" * 15


# --- the songs ---

_VERSE_1 = """b3/2 b3/2 d4/4 b3/4 a3/4   a3/6 ./2 f#3/4 a3/4   b3/2 b3/2 e4/4 d4/4 b3/4   g3/8 ./8
              b3/2 b3/2 d4/4 e4/4 d4/4   a3/6 ./2 d4/4 a3/4   b3/4 g3/4 b3/4 d4/4   e4/8 d4/4 ./4"""
_CHORUS_1 = """g4/6 e4/2 g4/4 e4/4   d4/8 b3/4 d4/4   a4/6 f#4/2 a4/4 f#4/4   g4/8 e4/4 ./4
               g4/4 g4/4 e4/4 g4/4   b4/8 g4/4 d4/4   a4/8 f#4/4 e4/4   d4/12 ./4"""

PAPER_CROWNS = Song("crowns", "Paper Crowns", "Pop rock, wide open", 116, (
    Section("Intro", "G D Em C", FOUR, FILL_SNARE, HOLD, "X-X-X-X-X-X-X-X-", organ=True),
    Section("Verse", "G D Em C G D Em C", BASIC, FILL_SNARE, CHUG, "X-X-X-X-X-X-X-X-", _VERSE_1, loud=0.85),
    Section("Chorus", "C G D Em C G D D", PUSH, FILL_DOWN, RING, "X-X-X-X-X-X-X-X-", _CHORUS_1, organ=True),
    Section("Verse", "G D Em C G D Em C", BASIC, FILL_SNARE, CHUG, "X---X-X-X---X-X-", _VERSE_1, loud=0.9),
    Section("Chorus", "C G D Em C G D D", RIDING, FILL_DOWN, RING, "X-X-X-X-X-X-X-X-", _CHORUS_1, organ=True),
    Section("Solo", "Em C G D Em C D D", TOMS, FILL_DOWN, HOLD, "X-----X-X-------", organ=True, lead="""
        e4/4 g4/4 b4/6 a4/2   g4/8 e4/4 g4/4   d5/6 b4/2 d5/4 b4/4   a4/12 f#4/4
        g4/2 a4/2 b4/4 e5/8   e5/4 d5/4 c5/4 g4/4   a4/2 b4/2 d5/4 f#5/8   f#5/2 e5/2 d5/4 a4/8"""),
    Section("Chorus", "C G D Em C G D D", RIDING, FILL_ROLL, RING, "X-X-X-X-X-X-X-X-", _CHORUS_1, organ=True),
    Section("End", "G G", LAST, {}, HOLD, HOLD, "d4/8 b3/8 g3/16", organ=True, crash=False)),
    ((255, 176, 66), (255, 92, 116), (92, 160, 255)), difficulty=1)

_VERSE_2 = """e4/2 e4/2 e4/2 g4/2 e4/4 ./4   e4/2 e4/2 d4/2 b3/2 d4/4 ./4   g4/2 g4/2 g4/2 a4/2 g4/4 ./4   e4/2 e4/2 c#4/2 e4/2 a3/4 ./4
              e4/2 e4/2 e4/2 g4/2 e4/4 ./4   e4/2 g4/2 a4/2 b4/2 g4/4 ./4   g4/2 g4/2 g4/2 a4/2 b4/4 ./4   a4/2 g4/2 e4/2 d4/2 e4/4 ./4"""
_CHORUS_2 = """e4/4 g4/4 g4/2 a4/6   b4/8 g4/6 ./2   a4/4 a4/4 f#4/2 d4/6   e4/12 ./4
               e4/4 g4/4 g4/2 a4/6   b4/8 d5/6 ./2   a4/4 a4/4 b4/2 a4/6   f#4/8 d#4/6 ./2"""
_RIFF_2 = "e2p/2 e2m/2 e2m/2 g2p/4 e2m/2 a2p/2 a#2p/2   a2p/2 e2m/2 e2m/2 g2p/4 e2m/2 d2p/4"

STATIC_HEART = Song("static", "Static Heart", "Punk with a hook", 138, (
    Section("Riff", "Em Em Em Em", PUNK, FILL_SNARE, _RIFF_2 + " " + _RIFF_2, "riff"),
    Section("Verse", "Em Em G A Em Em G A", PUNK, FILL_SNARE, CHUG, "X-X-X-X-X-X-X-X-", _VERSE_2, loud=0.9),
    Section("Chorus", "C G D Em C G D B", OPEN, FILL_DOWN, DRIVE, "X-X-X-X-X-X-X-X-", _CHORUS_2, organ=True),
    Section("Riff", "Em Em Em Em", PUNK, FILL_ROLL, _RIFF_2 + " " + _RIFF_2, "riff"),
    Section("Verse", "Em Em G A Em Em G A", PUNK, FILL_SNARE, CHUG, "X-X-X-X-X-X-X-X-", _VERSE_2, loud=0.9),
    Section("Chorus", "C G D Em C G D B", OPEN, FILL_DOWN, DRIVE, "X-X-X-X-X-X-X-X-", _CHORUS_2, organ=True),
    Section("Break", "Em Em C C Am Am B B", TOMS, FILL_ROLL, HOLD, "X-X-X-X-X-X-X-X-", lead="""
        b4/2 e5/2 d5/2 b4/2 a4/2 g4/2 e4/4   g4/2 a4/2 b4/4 e5/8   e5/2 g5/2 e5/2 c5/2 g4/4 c5/4   d5/8 c5/8
        c5/2 e5/2 a5/4 g5/2 e5/2 c5/4   a4/2 c5/2 e5/4 a5/8   b4/2 d#5/2 f#5/2 b5/2 a5/4 f#5/4   d#5/4 f#5/4 b5/8"""),
    Section("Chorus", "C G D Em C G D B", FAST, FILL_ROLL, DRIVE, "X-X-X-X-X-X-X-X-", _CHORUS_2, organ=True),
    Section("End", "Em Em Em", PUNK, LAST, _RIFF_2 + " e2p/16", "riff")),
    ((255, 58, 74), (255, 220, 90), (70, 220, 255)), difficulty=2)

_VERSE_3 = """a3/3 c4/2 d4/1 e4/6   d4/3 c4/2 a3/1 c4/6   a3/3 c4/2 d4/1 e4/3 g4/3   e4/9 ./3
              a4/3 g4/2 e4/1 d4/6   c4/3 d4/2 c4/1 a3/6   g3/3 a3/2 c4/1 d4/3 c4/3   a3/9 ./3"""
_CHORUS_3 = """a4/6 g4/3 e4/3   g4/9 e4/3   c5/6 b4/3 a4/3   g4/9 ./3
               a4/6 g4/3 e4/3   g4/6 c5/6   b4/6 g#4/6   a4/9 ./3"""
_RIFF_3 = "a2p/2 a2m/1 c3p/2 a2m/1 d3p/3 c3p/3   a2p/2 a2m/1 g2p/2 a2m/1 g2p/3 e2p/3"

SLOW_THUNDER = Song("thunder", "Slow Thunder", "A heavy shuffle in threes", 92, (
    Section("Riff", "Am Am Am Am", SHUFFLE, FILL_LAZY, _RIFF_3 + " " + _RIFF_3, "riff"),
    Section("Verse", "Am C Am G F C G Am", SLOW, FILL_LAZY, "X-----------", "X-----X--X-X", _VERSE_3, organ=True, loud=0.8),
    Section("Chorus", "F C Am G F C E Am", SWAY, FILL_TRIPLETS, "X--X-XX--X-X", "X-XX-XX-XX-X", _CHORUS_3, organ=True),
    Section("Riff", "Am Am", SHUFFLE, FILL_TRIPLETS, _RIFF_3, "riff"),
    Section("Solo", "Am C Am G F C E E", SHUFFLE, FILL_TRIPLETS, "X--X-XX--X-X", "X-XX-XX-XX-X", organ=True, lead="""
        a4/2 c5/1 d5/3 e5/6   g5/2 e5/1 d5/2 c5/1 e5/6   a5/6 g5/2 e5/1 d5/3   d5/3 b4/3 g4/6
        a4/1 c5/1 f5/1 e5/3 c5/6   c5/1 e5/1 g5/1 c6/3 g5/6   g#5/3 e5/3 b4/3 d5/3   e5/9 ./3"""),
    Section("Chorus", "F C Am G F C E Am", SWAY, FILL_TRIPLETS, "X--X-XX--X-X", "X-XX-XX-XX-X", _CHORUS_3, organ=True),
    Section("End", "Am Am Am", SHUFFLE, LAST_SLOW, _RIFF_3 + " a2p/12", "riff")),
    ((120, 84, 255), (255, 122, 52), (60, 200, 220)), steps_per_beat=3, difficulty=3)

_RIFF_4 = """e2m/2 e2m/1 e2m/1 g2p/2 e2m/1 e2m/1 a#2p/2 a2p/2 g2p/4   e2m/2 e2m/1 e2m/1 g2p/2 e2m/1 e2m/1 f2p/4 e2p/4"""
_VERSE_4 = """b3/4 e4/4 g4/2 f#4/2 e4/4   f4/8 e4/6 ./2   b3/4 e4/4 g4/2 a4/2 g4/4   f#4/8 b3/6 ./2
              b3/4 e4/4 g4/2 f#4/2 e4/4   f4/8 g4/6 ./2   a4/4 g4/4 f4/4 e4/4   d#4/8 b3/6 ./2"""
_CHORUS_4 = """e4/8 b4/8   a4/4 g4/4 e4/8   g4/8 d5/8   c5/4 b4/4 f#4/8
               e4/8 b4/8   a4/4 b4/4 c5/8   b4/8 a4/8   b4/12 ./4"""

IRON_WEATHER = Song("iron", "Iron Weather", "Metal, and it does not wait", 150, (
    Section("Riff", "Em Em Em Em", {"h": QUARTERS, "k": QUARTERS}, FILL_DOWN, _RIFF_4 + " " + _RIFF_4, "riff"),
    Section("Riff", "Em Em Em Em", GALLOP, FILL_ROLL, _RIFF_4 + " " + _RIFF_4, "riff"),
    Section("Verse", "Em F Em B Em F Am B", BUSY, FILL_STORM, "m.mmm.mmm.mmX---", "X-XXX-XXX-XXX---", _VERSE_4, loud=0.92),
    Section("Chorus", "Em C G D Em C Am B", HALF, FILL_STORM, "X-------X---X---", "X-X-X-X-X-X-X-X-", _CHORUS_4, organ=True),
    Section("Riff", "Em Em Em Em", GALLOP, FILL_ROLL, _RIFF_4 + " " + _RIFF_4, "riff"),
    Section("Verse", "Em F Em B Em F Am B", BUSY, FILL_STORM, "m.mmm.mmm.mmX---", "X-XXX-XXX-XXX---", _VERSE_4, loud=0.92),
    Section("Solo", "Em D C B Em D C B", RIDING, FILL_STORM, DRIVE, "X-X-X-X-X-X-X-X-", organ=True, lead="""
        e5/1 g5/1 b5/1 g5/1 e5/1 g5/1 b5/1 g5/1 e5/4 b4/4   d5/1 f#5/1 a5/1 f#5/1 d5/1 f#5/1 a5/1 f#5/1 d5/4 a4/4
        c5/1 e5/1 g5/1 e5/1 c5/1 e5/1 g5/1 e5/1 c5/4 g4/4   b4/4 d#5/4 f#5/8
        g5/6 f#5/2 e5/4 b4/4   a5/6 g5/2 f#5/4 d5/4   e5/2 g5/2 c6/4 b5/4 g5/4   f#5/4 a5/4 b5/8"""),
    Section("Chorus", "Em C G D Em C Am B", OPEN, FILL_STORM, DRIVE, "X-X-X-X-X-X-X-X-", _CHORUS_4, organ=True),
    Section("End", "Em Em Em", GALLOP, LAST, _RIFF_4 + " e2p/16", "riff")),
    ((90, 255, 170), (255, 48, 48), (200, 210, 255)), difficulty=4)

_VERSE_5 = """e4/4 e4/2 d4/2 c4/8   d4/4 d4/2 c4/2 b3/8   c4/4 c4/2 b3/2 a3/4 c4/4   a3/10 ./6
              e4/4 g4/4 e4/4 d4/4   d4/8 b3/4 d4/4   c4/4 a3/4 c4/4 f4/4   d4/10 ./6"""
_CHORUS_5 = """a4/6 g4/2 f4/4 c4/4   g4/10 e4/6   d4/4 g4/4 b4/8   c5/8 a4/8
               a4/6 g4/2 f4/4 a4/4   g4/8 e4/8   g4/4 a4/4 b4/4 g4/4   d4/12 ./4"""
BALLAD = {"h": EIGHTHS, "s": BACKBEAT, "k": "x.......x......." + "x.....x.x......."}
WIDE = {"r": EIGHTHS, "s": BACKBEAT, "k": "x.....x.x......." + "x.......x.x....."}

HARBOUR_LIGHTS = Song("harbour", "Harbour Lights Out", "A slow one, for the lighters", 74, (
    Section("Intro", "C G Am F", {"h": QUARTERS, "k": "x.......x......."}, FILL_SNARE, HOLD, "X-------X-------", organ=True, loud=0.7),
    Section("Verse", "C G Am F C G F G", BALLAD, FILL_SNARE, "", "X-----X-X-------", _VERSE_5, organ=True, crash=False, loud=0.7),
    Section("Chorus", "F C G Am F C G G", WIDE, FILL_DOWN, HOLD, "X-----X-X---X---", _CHORUS_5, organ=True),
    Section("Solo", "C G Am F", TOMS, FILL_DOWN, HOLD, "X-----X-X-------", organ=True, loud=0.9, lead="""
        e4/4 g4/4 c5/6 b4/2   d5/8 b4/4 g4/4   c5/2 d5/2 e5/6 d5/2 c5/4   a4/8 c5/4 b4/4"""),
    Section("Chorus", "F C G Am F C G G", WIDE, FILL_ROLL, HOLD, "X-----X-X---X---", _CHORUS_5, organ=True),
    Section("End", "C G F C", BALLAD, LAST, HOLD, "X-------X-------", "e4/8 g4/8   d4/8 b3/8   c4/8 a3/8   c4/16", organ=True, loud=0.8)),
    ((255, 190, 120), (110, 130, 255), (255, 120, 170)), difficulty=1)

_VERSE_6 = """a3/2 a3/2 d4/4 c4/4 a3/4   a#3/6 ./2 d4/4 c4/4   a3/2 a3/2 c4/4 f4/4 c4/4   g3/8 ./8
              a3/2 a3/2 d4/4 f4/4 d4/4   f4/6 d4/2 a#3/8   c4/4 a3/4 c4/4 f4/4   e4/10 ./6"""
_CHORUS_6 = """a4/6 g4/2 f4/4 d4/4   f4/8 d4/4 f4/4   a4/6 g4/2 a4/4 c5/4   g4/12 ./4
               a4/6 g4/2 f4/4 a4/4   a#4/8 a4/4 f4/4   c5/6 a4/2 g4/4 f4/4   g4/8 e4/4 ./4"""
PULSE = {"h": "..o...o...o...o.", "s": BACKBEAT, "k": QUARTERS}
DANCE = {"h": "x.o.x.o.x.o.x.o.", "s": BACKBEAT, "k": QUARTERS}
DANCE_WIDE = {"r": EIGHTHS, "s": BACKBEAT, "k": "x...x...x...x.x."}

NEON_COAST = Song("neon", "Neon Coast", "Dance rock, four on the floor", 122, (
    Section("Intro", "Dm A# F C", FOUR, FILL_SNARE, "", "X.X.X.X.X.X.X.X.", organ=True, loud=0.8),
    Section("Verse", "Dm A# F C Dm A# F C", PULSE, FILL_SNARE, "..X...X...X...X.", "X.XX..X.X.XX..X.", _VERSE_6, loud=0.85),
    Section("Chorus", "Dm A# F C Dm A# F C", DANCE, FILL_DOWN, RING, "X.X.X.X.X.X.X.X.", _CHORUS_6, organ=True),
    Section("Verse", "Dm A# F C Dm A# F C", PULSE, FILL_SNARE, "..X...X...X...X.", "X.XX..X.X.XX..X.", _VERSE_6, organ=True, loud=0.9),
    Section("Chorus", "Dm A# F C Dm A# F C", DANCE, FILL_DOWN, RING, "X.X.X.X.X.X.X.X.", _CHORUS_6, organ=True),
    Section("Break", "A# C Dm Dm A# C A A", TOMS, FILL_ROLL, HOLD, "X---X---X---X---", organ=True, lead="""
        d5/2 f5/2 d5/2 a#4/2 f4/4 a#4/4   c5/2 e5/2 g5/4 e5/4 c5/4   d5/6 e5/2 f5/8   a5/4 f5/4 d5/8
        a#4/2 d5/2 f5/4 a#5/8   g5/4 e5/4 c5/4 e5/4   c#5/2 e5/2 a5/4 g5/4 e5/4   a5/12 ./4"""),
    Section("Chorus", "Dm A# F C Dm A# F C", DANCE_WIDE, FILL_ROLL, RING, "X.X.X.X.X.X.X.X.", _CHORUS_6, organ=True),
    Section("End", "Dm Dm Dm", DANCE, LAST, HOLD, "X.X.X.X.X.X.X.X.", "a4/8 f4/8   d4/16   d4/16", organ=True)),
    ((255, 70, 200), (70, 230, 255), (140, 90, 255)), difficulty=2)

_RIFF_7 = "a2/2 ./1 a2m/1 c3/2 ./2 d3/2 ./1 d#3m/1 e3/2 g2/2   a2/2 ./1 a2m/1 c3/2 ./2 d3/2 c3/2 a2/4"
_VERSE_7 = """a3/2 c4/2 ./2 a3/2 c4/2 d4/2 ./4   e4/2 d4/2 c4/2 a3/4 ./6   a3/2 c4/2 ./2 a3/2 d4/2 c4/2 ./4   f#4/4 d4/4 a3/4 ./4
              a3/2 c4/2 ./2 a3/2 c4/2 d4/2 ./4   e4/2 g4/2 e4/2 d4/2 c4/2 a3/2 ./4   f#4/2 f#4/2 ./2 d4/2 f#4/2 a4/2 ./4   g#4/8 ./8"""
_CHORUS_7 = """a4/4 a4/2 g4/2 f4/4 c4/4   b4/4 b4/2 a4/2 g4/4 d4/4   c5/8 a4/8   e4/4 g4/4 a4/4 ./4
               a4/4 a4/2 g4/2 f4/4 a4/4   b4/4 b4/2 a4/2 g4/4 b4/4   c5/6 b4/2 g4/8   g#4/8 b4/4 ./4"""
FUNK = {"h": "x.x.x.xxx.x.x.x.", "s": "....x..x.x..x..." + "....x..x.x..x..x", "k": "x.x.......x..x.." + "x..x......x....."}
FUNK_OPEN = {"h": "x.x.x.x.x.x.x.o.", "s": BACKBEAT, "k": "x.....xx..x....." + "x.x...x...x..x.."}
SCRATCH, SLAP = "..X...mX..m.X...", "X..X..X...X.X-.."

LOOSE_CHANGE = Song("change", "Loose Change", "Funk, and the gaps count too", 102, (
    Section("Riff", "Am Am Am Am", FUNK_OPEN, FILL_SNARE, _RIFF_7 + " " + _RIFF_7, "riff"),
    Section("Verse", "Am Am D D Am Am D E", FUNK, FILL_DOWN, SCRATCH, SLAP, _VERSE_7, loud=0.85),
    Section("Chorus", "F G Am Am F G C E", PUSH, FILL_DOWN, RING, "X-X-X-X-X-X-X-X-", _CHORUS_7, organ=True),
    Section("Riff", "Am Am", FUNK, FILL_ROLL, _RIFF_7, "riff"),
    Section("Verse", "Am Am D D Am Am D E", FUNK, FILL_DOWN, SCRATCH, SLAP, _VERSE_7, organ=True, loud=0.88),
    Section("Solo", "Am Am D D F G E E", FUNK_OPEN, FILL_ROLL, SCRATCH, SLAP, organ=True, lead="""
        a4/2 c5/1 d5/1 e5/4 d5/2 c5/2 a4/4   g4/2 a4/2 c5/4 a4/8   f#4/2 a4/2 d5/4 f#5/4 e5/4   d5/6 c5/2 a4/8
        a4/2 c5/2 f5/4 e5/4 c5/4   b4/2 d5/2 g5/4 f5/4 d5/4   e5/2 g#5/2 b5/4 g#5/4 e5/4   e5/12 ./4"""),
    Section("Chorus", "F G Am Am F G C E", RIDING, FILL_ROLL, RING, "X-X-X-X-X-X-X-X-", _CHORUS_7, organ=True),
    Section("End", "Am Am Am", FUNK_OPEN, LAST, _RIFF_7 + " a2p/16", "riff")),
    ((255, 160, 40), (160, 80, 255), (80, 230, 140)), difficulty=3)

_THEME_8 = """a4/2 a4/2 b4/2 c5/2 b4/4 a4/4   e4/8 a4/8   g4/2 g4/2 a4/2 b4/2 a4/4 g4/4   d4/8 g4/8
              f4/2 f4/2 g4/2 a4/2 g4/4 f4/4   c5/8 a4/8   g#4/2 g#4/2 a4/2 b4/2 d5/4 b4/4   e5/12 ./4"""
_CHORUS_8 = """e4/8 g4/8   d4/8 g4/8   e4/8 a4/8   g#4/12 ./4
               g4/8 c5/8   b4/8 g4/8   c5/4 b4/4 a4/4 e4/4   g#4/12 ./4"""
SURF = {"r": EIGHTHS, "s": "....x.x.....x...", "k": "x.......x......."}
SURF_TOMS = {"f": "x.x.x.x.x.x.x.x.", "s": BACKBEAT, "k": QUARTERS}
SURF_OPEN = {"h": "o.o.o.o.o.o.o.o.", "s": "....x.x.....x...", "k": "x.......x.x....."}

SALT_AND_WIRE = Song("salt", "Salt and Wire", "Surf guitar in a storm", 156, (
    Section("Intro", "Am Am E E", SURF_TOMS, FILL_SNARE, "m.m.m.m.m.m.m.m.", "X-X-X-X-X-X-X-X-"),
    Section("Theme", "Am Am G G F F E E", SURF, FILL_SNARE, CHUG, "X-X-X-X-X-X-X-X-", lead=_THEME_8, loud=0.9),
    Section("Chorus", "C G Am E C G Am E", SURF_OPEN, FILL_DOWN, RING, "X-X-X-X-X-X-X-X-", _CHORUS_8, organ=True),
    Section("Theme", "Am Am G G F F E E", SURF, FILL_SNARE, CHUG, "X-X-X-X-X-X-X-X-", lead=_THEME_8, loud=0.9),
    Section("Break", "Am Am Dm Dm Am Am E E", SURF_TOMS, FILL_STORM, HOLD, "X-X-X-X-X-X-X-X-", organ=True, lead="""
        a4/1 b4/1 c5/1 b4/1 a4/1 b4/1 c5/1 b4/1 a4/8   e5/2 d5/2 c5/2 b4/2 a4/8   d5/1 e5/1 f5/1 e5/1 d5/1 e5/1 f5/1 e5/1 d5/8   a5/2 f5/2 e5/2 d5/2 a4/8
        c5/2 e5/2 a5/4 e5/4 c5/4   b4/2 c5/2 e5/4 a5/8   g#5/2 e5/2 b4/2 g#4/2 b4/4 e5/4   g#5/4 b5/4 e5/8"""),
    Section("Chorus", "C G Am E C G Am E", SURF_OPEN, FILL_DOWN, RING, "X-X-X-X-X-X-X-X-", _CHORUS_8, organ=True),
    Section("Theme", "Am Am G G F F E E", RIDING, FILL_STORM, DRIVE, "X-X-X-X-X-X-X-X-", lead=_THEME_8),
    Section("End", "Am Am Am", SURF, LAST, HOLD, "X-X-X-X-X-X-X-X-", lead="a4/2 c5/2 e5/4 a5/8   e5/4 c5/4 a4/8   a4/16")),
    ((60, 200, 255), (255, 240, 190), (40, 110, 255)), difficulty=3)

# from the easiest to the hardest; a concert plays them in this order
SONGS = PAPER_CROWNS, HARBOUR_LIGHTS, STATIC_HEART, NEON_COAST, SLOW_THUNDER, LOOSE_CHANGE, SALT_AND_WIRE, IRON_WEATHER


# --- reading the notation ---

NAMES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}


def pitch_of(text: str) -> int:
    """As a number of MIDI: a4 is 69."""
    sharp = "#" in text
    return NAMES[text[0].lower()] + sharp + 12 * (int(text.replace("#", "")[1]) + 1)


def chord_of(text: str) -> tuple[int, bool]:
    """The root, between e2 and d#3, and whether it is minor."""
    root = NAMES[text[0].lower()] + ("#" in text) + 36
    return root if root >= 40 else root + 12, text.endswith("m")


@dataclass(frozen=True)
class Tone:
    step: float
    steps: float
    pitch: int
    is_muted: bool = False
    is_power: bool = False


def read_notes(text: str) -> tuple[list[Tone], int]:
    """The notes, and how many steps there are in all."""
    at, tones = 0, []
    for token in text.split():
        name, _, steps = token.partition("/")
        if name != ".":
            tones.append(Tone(at, int(steps), pitch_of(name.rstrip("mp")), name.endswith("m"), name.endswith("p")))
        at += int(steps)
    return tones, at


def read_pattern(line: str) -> list[tuple[int, int, bool]]:
    """Start, length and whether it is muted, for each stroke of a guitar pattern."""
    found = []
    for i, mark in enumerate(line):
        if mark in "Xm":
            end = i + 1
            while end < len(line) and line[end] == "-":
                end += 1
            found.append((i, end - i, mark == "m"))
    return found
