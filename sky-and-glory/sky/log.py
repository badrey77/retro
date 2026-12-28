"""The pilot's log: what is remembered between two games."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .flight.handicap import HANDICAPS, USUAL
from .history import CAMPAIGNS, FIRST_PLANES, Mission, Side


def game_folder() -> Path:
    """Next to the program, also when it is packed into one file."""
    return Path(sys.executable if getattr(sys, "frozen", False) else sys.argv[0]).resolve().parent


class PilotLog:
    # what victories from before the campaigns count for
    EARLIER = {"bread RAF": "raf-1", "hardest RAF": "raf-2", "london RAF": "raf-3", "bread LUFTWAFFE": "lw-1"}

    def __init__(self, path: Path | None = None) -> None:
        self._path = path
        self.kills: dict[str, int] = {}
        self.sorties = 0
        self.stars: dict[str, int] = {}    # the best result of every mission that was won
        self.is_easy, self.is_inverted, self.shows_goals = True, False, True
        self.shows_map = True
        self.lessons: set[str] = set()     # of the flight school, like "RAF turn"
        self.view = "behind"
        self.handicap = USUAL
        self.best: dict[str, int] = {}     # the smallest handicap with which every mission was won
        self._load()

    def _load(self) -> None:
        if not self._path or not self._path.exists():
            return
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
            self.kills = {str(k): int(v) for k, v in data["kills"].items()}
            self.sorties, won = int(data["sorties"]), [str(w) for w in data["won"]]
            self.is_easy, self.is_inverted = bool(data["is_easy"]), bool(data["is_inverted"])
            self.shows_goals = bool(data.get("shows_goals", True))
            self.shows_map = bool(data.get("shows_map", True))
            self.lessons = {str(name) for name in data.get("lessons", [])}
            self.view = data.get("view") if data.get("view") in ("cockpit", "nose") else "behind"
            self.stars = {str(k): max(1, min(3, int(v))) for k, v in data.get("stars", {}).items()}
            most = len(HANDICAPS) - 1
            self.handicap = max(0, min(most, int(data.get("handicap", USUAL))))
            self.best = {str(k): max(0, min(most, int(v))) for k, v in data.get("best", {}).items()}
            for name in won:
                self.stars.setdefault(self.EARLIER.get(name, name), 1)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.stars, self.best = {}, {}
            try:    # keep what could not be read
                self._path.replace(self._path.with_name(self._path.stem + "-old.json"))
            except OSError:
                self._path = None

    @property
    def total(self) -> int:
        return sum(self.kills.values())

    def stars_of(self, side: Side) -> int:
        return sum(self.stars.get(mission.key, 0) for mission in CAMPAIGNS[side])

    def is_open(self, mission: Mission) -> bool:
        """The first mission, and every one after a victory."""
        missions = CAMPAIGNS[mission.side]
        return mission.number == 1 or missions[mission.number - 2].key in self.stars or mission.key in self.stars

    def planes(self, side: Side) -> list[str]:
        """The aircraft of the pilot: the first one and all rewards."""
        return [FIRST_PLANES[side]] + [mission.reward for mission in CAMPAIGNS[side] if mission.key in self.stars]

    def choice(self, mission: Mission) -> list[str]:
        """What can be flown in a mission. The aircraft of that day comes first and is always there."""
        return [mission.plane] + [key for key in reversed(self.planes(mission.side)) if key != mission.plane]

    def note(self, mission: Mission, stars: int, kills: list[str], handicap: int = 0) -> bool:
        """Write down a flight; no stars means that it was lost. Returns whether a new aircraft was earned."""
        self.sorties += 1
        for key in kills:
            self.kills[key] = self.kills.get(key, 0) + 1
        is_new = bool(stars) and mission.key not in self.stars
        if stars:
            self.stars[mission.key] = max(stars, self.stars.get(mission.key, 0))
            self.best[mission.key] = min(handicap, self.best.get(mission.key, 0 if not is_new else handicap))    # earlier victories were without help
        self.save()
        return is_new

    def lessons_of(self, side: Side) -> set[str]:
        return {name.split(" ", 1)[1] for name in self.lessons if name.startswith(side.name + " ")}

    def note_lesson(self, side: Side, key: str) -> None:
        self.lessons.add(f"{side.name} {key}")
        self.save()

    def save(self) -> None:
        if not self._path:
            return
        data = dict(kills=self.kills, sorties=self.sorties, won=list(self.stars), is_easy=self.is_easy, is_inverted=self.is_inverted,
                    shows_goals=self.shows_goals, shows_map=self.shows_map, lessons=sorted(self.lessons), view=self.view, handicap=self.handicap, best=self.best, stars=self.stars)
        try:
            draft = self._path.with_suffix(".new")
            draft.write_text(json.dumps(data, indent=1), encoding="utf-8")
            draft.replace(self._path)
        except OSError:
            pass    # a folder that cannot be written to; the game goes on
