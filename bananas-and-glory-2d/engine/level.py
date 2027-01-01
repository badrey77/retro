"""Levels are text files: a head with settings, and a map in sections. See LEGEND."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent / "levels"

LEGEND = {
    ".": "air (a space works too)", "#": "ground", "=": "wooden ledge: jump up through it, stand on it", "%": "crumbles half a second after somebody steps on it, and comes back",
    "^": "thorns, on the ground or hanging", "~": "water: whoever falls in loses a heart", "|": "vine to climb", "o": "spring",
    "P": "the monkey starts here", "F": "the goal", "C": "checkpoint",
    "b": "banana", "G": "golden banana (three in every level)", "h": "heart",
    "s": "snake: walks to and fro", "B": "boar: charges when it sees somebody", "f": "bat: flies up and down", "t": "toucan: flies to and fro", "j": "frog: leaps 3 tiles up on the spot, and rests",
    "w": "spider: hangs below a ceiling and drops on its thread when somebody comes within 4.5 tiles", "k": "crystal snail: slow, and too sharp to jump on; spin at it",
    "*": "lamp: a shining crystal on the ground, for levels with 'dark:' in the head",
    "m": "moving raft, two tiles wide; its track is drawn with - beside it or : below or above it", "-": "track of a raft", ":": "track of a raft",
    "1": "a sign; its text is in the head as 'sign 1: ...'. Digits 1 to 9"}
SOLID, LEDGE, CRUMBLE = 1, 2, 3
TILES = {"#": SOLID, "=": LEDGE, "%": CRUMBLE}
THEMES = ("jungle", "cave")        # in the order of the game
ANIMALS = "sBftjwk"                # those letters of the legend that bite


class LevelError(ValueError):
    pass


@dataclass(frozen=True)
class Thing:
    kind: str                     # the letter on the map
    x: float                      # middle of its tile
    y: float                      # lower edge of its tile


@dataclass(frozen=True)
class Track:
    """A raft goes from a to b and back. x is its middle, y its top."""
    ax: float
    ay: float
    bx: float
    by: float

    SPEED, WIDTH = 2.6, 2.0

    @property
    def period(self) -> float:
        return max(1.5, 2 * (abs(self.bx - self.ax) + abs(self.by - self.ay)) / self.SPEED * 1.35)

    def place(self, time: float) -> tuple[float, float]:
        t = (time / self.period) % 1
        t = 2 * t if t < 0.5 else 2 - 2 * t
        t = t * t * (3 - 2 * t)                  # it slows down at the ends
        return self.ax + (self.bx - self.ax) * t, self.ay + (self.by - self.ay) * t


@dataclass
class Level:
    key: str
    name: str
    theme: str
    width: int
    height: int
    cells: list[list[int]]                       # [column][row], row 0 is the lowest
    things: list[Thing] = field(default_factory=list)
    tracks: list[Track] = field(default_factory=list)
    vines: set[tuple[int, int]] = field(default_factory=set)
    thorns: set[tuple[int, int]] = field(default_factory=set)
    water: set[tuple[int, int]] = field(default_factory=set)
    springs: set[tuple[int, int]] = field(default_factory=set)
    signs: dict[str, str] = field(default_factory=dict)
    pad_signs: dict[str, str] = field(default_factory=dict)      # the same for somebody with a gamepad; {A} becomes the name of the button
    par: float = 60.0
    dark: float = 0.0                            # 0 is daylight, 1 is black
    lines: list[str] = field(default_factory=list)          # the whole map, joined
    sections: list[tuple[str, int, int]] = field(default_factory=list)      # name, first column, width

    def section(self, column: float) -> str:
        return next((name for name, first, wide in reversed(self.sections) if column >= first), "")

    def cell(self, column: int, row: int) -> int:
        """Beside the level there are walls; above and below it is open."""
        if not 0 <= column < self.width:
            return SOLID
        return self.cells[column][row] if 0 <= row < self.height else 0

    def of(self, kind: str) -> list[Thing]:
        return [t for t in self.things if t.kind == kind]

    @property
    def start(self) -> tuple[float, float]:
        t = self.of("P")[0]
        return t.x, t.y


def parse(text: str, key: str = "level") -> Level:
    """After the head come one or more sections, each after a line like '--- the first gap'. They are joined from left to right;
    their last lines are at the same height. With 'roof: 2' in the head there is rock above every section, and two rows of it above the highest."""
    head: dict[str, str] = {}
    parts: list[tuple[str, list[str]]] = []
    for line in text.replace("\t", "    ").splitlines():
        if line.startswith("---"):
            parts.append((line.strip("- ") or f"section {len(parts) + 1}", []))
        elif parts:
            parts[-1][1].append(line.rstrip())
        elif line.strip():
            if ":" not in line:
                raise LevelError(f"'{line}' in the head is not 'name: value'")
            name, value = line.split(":", 1)
            head[name.strip().lower()] = value.strip()
    for name, lines in parts:
        while lines and not lines[-1]:
            lines.pop()
        while lines and not lines[0]:
            lines.pop(0)
    parts = [(name, lines) for name, lines in parts if lines]
    if not parts:
        raise LevelError("there is no map; a section begins with a line of dashes")
    roof = int(_number(head, "roof", 0))
    height = max(len(lines) for _, lines in parts) + roof
    rows, sections = [""] * height, []
    for name, lines in parts:
        wide = max(map(len, lines))
        sections.append((name, len(rows[0]), wide))
        lines = ["#" * wide if roof else "." * wide] * (height - len(lines)) + [line.replace(" ", ".").ljust(wide, ".") for line in lines]
        rows = [a + b for a, b in zip(rows, lines)]
    width = len(rows[0])
    level = Level(key, head.get("name", key), head.get("theme", "jungle"), width, height, [[0] * height for _ in range(width)], lines=rows, sections=sections)
    if level.theme not in THEMES:
        raise LevelError(f"there is no theme '{level.theme}', only {', '.join(THEMES)}")
    level.par, level.dark = _number(head, "par", 60), _number(head, "dark", 0)
    level.signs = {name[4:].strip(): value for name, value in head.items() if name.startswith("sign")}
    level.pad_signs = {name[3:].strip(): value for name, value in head.items() if name.startswith("pad")}
    at = lambda c, r: rows[height - 1 - r][c] if 0 <= c < width and 0 <= r < height else "."
    for r in range(height):
        for c in range(width):
            letter = at(c, r)
            if letter == "." or letter in "-:":
                continue
            if letter in TILES:
                level.cells[c][r] = TILES[letter]
            elif letter == "|":
                level.vines.add((c, r))
            elif letter == "^":
                level.thorns.add((c, r))
            elif letter == "~":
                level.water.add((c, r))
            elif letter == "o":
                level.springs.add((c, r))
            elif letter == "m":
                level.tracks.append(_track(at, c, r))
            elif letter in LEGEND or letter in "23456789":
                level.things.append(Thing(letter, c + 0.5, float(r)))
            else:
                raise LevelError(f"'{letter}' in section '{level.section(c)}', column {c - next(a for _, a, w in reversed(sections) if c >= a) + 1}, row {r + 1} from below, means nothing")
    for letter, what in (("P", "start"), ("F", "goal")):
        if len(level.of(letter)) != 1:
            raise LevelError(f"a level needs exactly one {what} ({letter}), this one has {len(level.of(letter))}")
    for thing in level.things:
        if thing.kind.isdigit() and thing.kind not in level.signs:
            raise LevelError(f"there is a sign {thing.kind} on the map, but no 'sign {thing.kind}: ...' in the head")
    return level


def _number(head: dict[str, str], name: str, usual: float) -> float:
    try:
        return float(head.get(name, usual))
    except ValueError:
        raise LevelError(f"{name}: {head[name]} is not a number") from None


def _track(at, c: int, r: int) -> Track:
    """The raft begins at m and covers the tile to its right as well."""
    for letter, dx, dy in (("-", 1, 0), ("-", -1, 0), (":", 0, 1), (":", 0, -1)):
        n = 0
        while at(c + dx * (n + 1), r + dy * (n + 1)) == letter:
            n += 1
        if n:
            n -= dx > 0                          # the raft ends where the track ends
            x = c + 1.0
            return Track(x, r + 1.0, x + dx * max(0, n), r + 1.0 + dy * n)
    raise LevelError(f"the raft in column {c + 1} of the whole map has no track; draw it with - or :")


def load(key: str) -> Level:
    path = Path(key) if key.endswith(".txt") else FOLDER / f"{key}.txt"
    return parse(path.read_text("utf8"), path.stem)


def keys() -> list[str]:
    """In the order of the game."""
    place = lambda key: (next((i for i, t in enumerate(THEMES) if key.startswith(t)), len(THEMES)), key)
    return sorted((p.stem for p in FOLDER.glob("*.txt")), key=place)
