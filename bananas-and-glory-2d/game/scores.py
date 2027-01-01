"""What was reached in every level, and the settings, in a small file next to the game."""
from __future__ import annotations

import json
import sys
from pathlib import Path

from engine.level import Level
from engine.world import World

FILE = "bananas-and-glory-2d-scores.json"


def game_folder() -> Path:
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent


class ScoreBook:
    def __init__(self, path: Path | None = None) -> None:
        """Without a path, nothing is written."""
        self._path = path
        self.best: dict[str, dict] = {}          # level -> bananas, golds (which of the three), time
        self.is_relaxed = self.is_muted = False
        self._is_strange = False                 # there is a file, but it cannot be understood
        if path and path.exists():
            try:
                data = json.loads(path.read_text("utf8"))
                self.best = {str(k): {"bananas": int(v["bananas"]), "golds": sorted({int(g) for g in v["golds"]} & {0, 1, 2}), "time": float(v["time"])} for k, v in data["best"].items()}
                self.is_relaxed, self.is_muted = bool(data["relaxed"]), bool(data["muted"])
            except (OSError, ValueError, AttributeError, TypeError, KeyError):
                self._is_strange = True

    @property
    def hearts(self) -> int:
        return 5 if self.is_relaxed else 3

    def is_open(self, key: str) -> bool:
        """The first level of every world is always open; the others follow one after the other."""
        world, number = key.rsplit("-", 1)
        return number == "1" or f"{world}-{int(number) - 1}" in self.best

    def stars(self, level: Level) -> int:
        """One for the goal, one for all golden bananas, one for being fast."""
        best = self.best.get(level.key)
        return 0 if not best else 1 + (len(best["golds"]) == 3) + (best["time"] <= level.par)

    def submit(self, world: World) -> bool:
        """Whether it is a new best time. Golden bananas are collected over several runs."""
        key, before = world.level.key, self.best.get(world.level.key)
        golds = {i for i, is_taken in enumerate(world.golds) if is_taken}
        self.best[key] = {"bananas": max(world.bananas, before["bananas"] if before else 0), "golds": sorted(golds | set(before["golds"] if before else ())),
                          "time": round(min(world.clock, before["time"] if before else 1e9), 2)}
        self.save()
        return before is not None and world.clock < before["time"]

    def save(self) -> None:
        if not self._path:
            return
        try:
            if self._is_strange:                 # never throw away what somebody may still want
                self._path.replace(self._path.with_name(f"{self._path.stem}-old.json"))
                self._is_strange = False
            fresh = self._path.with_suffix(".new")
            fresh.write_text(json.dumps({"relaxed": self.is_relaxed, "muted": self.is_muted, "best": self.best}, indent=1), "utf8")
            fresh.replace(self._path)
        except OSError:
            pass    # a read-only folder; the results count until the game is closed
