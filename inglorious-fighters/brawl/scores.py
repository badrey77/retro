"""The best results with three letters each, and who has beaten everybody. Kept in a small file next to the game."""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

FILE = "inglorious-fighters-scores.json"


def game_folder() -> Path:
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent


@dataclass(eq=False)
class Entry:
    name: str
    points: int
    fighter: str        # key of the style
    beaten: int         # how many opponents
    skill: int


class ScoreBook:
    ROWS = 10

    def __init__(self, path: Path | None = None) -> None:
        """Without a path, nothing is written."""
        self._path, self.name = path, "AAA"       # that was entered last
        self.entries: list[Entry] = []
        self.champions: dict[str, int] = {}       # fighters who have beaten everybody, and the highest skill for it
        self._is_strange = False                  # there is a file, but it cannot be understood
        if path and path.exists():
            try:
                self._read(json.loads(path.read_text("utf8")))
            except (OSError, ValueError, AttributeError, TypeError, KeyError):
                self.name, self.entries, self.champions, self._is_strange = "AAA", [], {}, True

    def _read(self, data: dict) -> None:
        self.entries = sorted((Entry(str(e["name"]), int(e["points"]), str(e["fighter"]), int(e["beaten"]), int(e["skill"])) for e in data["entries"]), key=lambda e: -e.points)
        self.champions = {str(key): int(skill) for key, skill in data["champions"].items()}
        self.name = str(data["name"])

    def submit(self, points: int, fighter: str, beaten: int, skill: int) -> Entry | None:
        """Returns the new entry if it is good enough for the list."""
        entry = Entry(self.name, points, fighter, beaten, skill)
        if points <= 0:
            return None
        self.entries.append(entry)
        self.entries.sort(key=lambda e: -e.points)
        del self.entries[self.ROWS:]
        if entry not in self.entries:
            return None
        self._write()
        return entry

    def sign(self, entry: Entry, name: str) -> None:
        entry.name = self.name = name
        self._write()

    def crown(self, fighter: str, skill: int) -> None:
        self.champions[fighter] = max(skill, self.champions.get(fighter, 0))
        self._write()

    def _write(self) -> None:
        if not self._path:
            return
        data = {"name": self.name, "champions": self.champions, "entries": [asdict(e) for e in self.entries]}
        try:
            if self._is_strange:       # never throw away what somebody may still want
                self._path.replace(self._path.with_name(f"{self._path.stem}-old.json"))
                self._is_strange = False
            fresh = self._path.with_suffix(".new")
            fresh.write_text(json.dumps(data, indent=1), "utf8")
            fresh.replace(self._path)
        except OSError:
            pass    # a read-only folder; the list counts until the game is closed
