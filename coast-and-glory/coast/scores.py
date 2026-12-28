"""The best results with three letters each, kept in a small file next to the game."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

from .drive.garage import STELLA
from .drive.modes import MODES, Arcade


def game_folder() -> Path:
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent


@dataclass(eq=False)
class Entry:
    name: str
    value: int
    ending: str
    car: str = STELLA.name       # the only one for a long time


class ScoreBook:
    """One table for each mode: the first ten, and the best for every ending."""

    ROWS = 10
    BEFORE = "YOU"        # who made the scores from the time before there were names
    LOWER = {mode.name for mode in MODES if not mode.has_points}

    def __init__(self, path: Path | None = None) -> None:
        """Without a path, nothing is written."""
        self._path = path
        self.name = "AAA"            # that was entered last
        self.car = STELLA.name       # that was driven last
        self.station = ""            # that was on last
        self._tables: dict[str, list[Entry]] = {mode.name: [] for mode in MODES}
        self._is_old = self._is_broken = False
        try:
            self._read(json.loads(path.read_text("utf8")) if path else {})
        except (OSError, ValueError, AttributeError, TypeError, KeyError):
            self._is_broken = True    # or there is none yet

    def _read(self, data: dict) -> None:
        if "tables" in data:
            self.name, self.car = str(data["name"]), str(data.get("car", self.car))
            self.station = str(data.get("station", ""))
            for mode, rows in data["tables"].items():
                self._tables[mode] = [Entry(str(name), int(value), str(ending), *map(str, car)) for name, value, ending, *car in rows]
        else:
            self._tables[Arcade.name] = [Entry(self.BEFORE, int(value), str(ending)) for ending, value in data.items()]
            self._is_old = bool(data)
        for mode in self._tables:
            self._sort(mode)

    def _sort(self, mode: str) -> None:
        self._tables[mode].sort(key=lambda entry: entry.value, reverse=mode not in self.LOWER)

    def table(self, mode: str = Arcade.name) -> list[Entry]:
        return self._tables[mode][:self.ROWS]

    def best(self, ending: str | None = None, mode: str = Arcade.name) -> int:
        """The first in the table, or the first with this ending; 0 if there is none."""
        return next((entry.value for entry in self._tables[mode] if ending in (None, entry.ending)), 0)

    def is_best(self, entry: Entry, mode: str = Arcade.name) -> bool:
        """For its ending."""
        return next(other for other in self._tables[mode] if other.ending == entry.ending) is entry

    def found(self, endings: tuple[str, ...]) -> list[str]:
        """The endings that have been reached at least once, in any mode."""
        reached = {entry.ending for table in self._tables.values() for entry in table}
        return [name for name in endings if name in reached]

    def submit(self, ending: str, value: int, mode: str = Arcade.name) -> Entry | None:
        """Returns the new entry, if it is good enough for the table or the best for its ending."""
        self._is_broken = False
        entry, table = Entry(self.name, value, ending, self.car), self._tables[mode]
        if value <= 0:
            return None
        table.append(entry)
        self._sort(mode)
        firsts: dict[str, Entry] = {}
        for other in table:
            firsts.setdefault(other.ending, other)
        self._tables[mode] = [other for i, other in enumerate(table) if i < self.ROWS or firsts[other.ending] is other]
        if entry not in self._tables[mode]:
            return None
        self._write()
        return entry

    def sign(self, entry: Entry, name: str) -> None:
        entry.name = self.name = name
        self._write()

    def remember(self) -> None:
        """The last car and station, when the game is closed. Not before there is a file, or while it is an old one."""
        if self._path and self._path.exists() and not self._is_old and not self._is_broken:
            self._write()

    def _write(self) -> None:
        if not self._path:
            return
        data = {"name": self.name, "car": self.car, "station": self.station, "tables": {mode: [[e.name, e.value, e.ending, e.car] for e in table] for mode, table in self._tables.items()}}
        try:
            if self._is_old:    # keep the file from before there were names
                self._path.with_name(f"{self._path.stem}-old.json").write_bytes(self._path.read_bytes())
                self._is_old = False
            fresh = self._path.with_suffix(".new")
            fresh.write_text(json.dumps(data, indent=1), "utf8")
            fresh.replace(self._path)
        except OSError:
            pass    # a read-only folder; the score counts until the game is closed
