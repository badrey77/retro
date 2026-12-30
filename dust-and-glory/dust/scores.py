"""The best results with three letters each, in a small file next to the game."""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from .game import CHAPTERS, Locker

FILE = "dust-and-glory-scores.json"
RANKS = (0, "Greenhorn"), (25000, "Deputy"), (60000, "Sheriff"), (95000, "Marshal"), (140000, "Legend")


def rank_of(points: float) -> str:
    return next(name for least, name in reversed(RANKS) if points >= least)


def game_folder() -> Path:
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent


@dataclass(eq=False)
class Entry:
    name: str
    points: int
    accuracy: int       # percent
    skill: int
    chapter: str = "redwater"       # how far the ride went; "end" if all of it
    mode: str = "arcade"
    got: int = 0                    # stages that were finished, where the chapter does not tell


class ScoreBook:
    ROWS, KEPT = 10, 50
    FIRST_FIVE = "redwater", "train", "bounty", "prison", "duels"

    def __init__(self, path: Path | None = None) -> None:
        """Without a path, nothing is written."""
        self._path, self.name = path, "AAA"       # that was entered last
        self.entries: list[Entry] = []
        self.reached = 1                          # the furthest chapter
        self.locker = Locker()                    # money and guns
        self._is_strange = False                  # there is a file, but it cannot be understood
        if path and path.exists():
            try:
                self._read(json.loads(path.read_text("utf8")))
            except (OSError, ValueError, AttributeError, TypeError, KeyError):
                self.locker = Locker()
                self.name, self.entries, self.reached, self._is_strange = "AAA", [], 1, True

    def _read(self, data: dict) -> None:
        """Older files have "mission" for the chapter, or nothing: then there was only Redwater. Without a mode it is what is called Arcade today."""
        self.entries = sorted((Entry(str(e["name"]), int(e["points"]), int(e["accuracy"]), int(e["skill"]), str(e.get("chapter", e.get("mission", "redwater"))), str(e.get("mode", "arcade")), int(e.get("got", 0))) for e in data["entries"]), key=lambda e: -e.points)
        self.name = str(data["name"])
        keys = [c.key for c in CHAPTERS]
        if data.get("at") in keys:
            before = keys.index(data["at"]) + 1
        else:              # a number, from the time when there were five chapters
            before = keys.index(self.FIRST_FIVE[max(1, min(5, int(data.get("reached", 1)))) - 1]) + 1
        self.reached = max([before, *(c.number for c in CHAPTERS for e in self.entries if e.chapter in (c.key, "end") and e.mode in ("story", "arcade"))])
        if "locker" in data:
            self.locker.read(data["locker"])
        else:              # what was ridden before there was an armory is paid, too
            self.locker.money = sum(e.points for e in self.entries) // 100

    def best_of(self, mode: str) -> list[Entry]:
        return [e for e in self.entries if e.mode == mode][:self.ROWS]

    def save(self) -> None:
        self._write()

    def earn(self, dollars: int) -> None:
        if dollars > 0:
            self.locker.money += dollars
            self._write()

    def reach(self, number: int) -> None:
        if number > self.reached:
            self.reached = number
            self._write()

    def submit(self, points: int, accuracy: int, skill: int, chapter: str = "redwater", mode: str = "arcade", got: int = 0) -> Entry | None:
        """Returns the new entry if it is good enough for the list."""
        entry = Entry(self.name, points, accuracy, skill, chapter, mode, got)
        same = sorted([*(e for e in self.entries if e.mode == mode), entry], key=lambda e: -e.points)
        if points <= 0 or entry not in same[:self.ROWS]:
            return None
        self.entries = sorted([*(e for e in self.entries if e.mode != mode), *same[:self.KEPT]], key=lambda e: -e.points)
        self._write()
        return entry

    def sign(self, entry: Entry, name: str) -> None:
        entry.name = self.name = name
        self._write()

    def _write(self) -> None:
        if not self._path:
            return
        try:
            if self._is_strange:       # never throw away what somebody may still want
                self._path.replace(self._path.with_name(f"{self._path.stem}-old.json"))
                self._is_strange = False
            fresh = self._path.with_suffix(".new")
            fresh.write_text(json.dumps({"name": self.name, "at": CHAPTERS[self.reached - 1].key, "locker": self.locker.written(), "entries": [asdict(e) for e in self.entries]}, indent=1), "utf8")
            fresh.replace(self._path)
        except OSError:
            pass    # a read-only folder; the list counts until the game is closed
