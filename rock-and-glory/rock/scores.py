"""The best result of every song and level, and the settings, in a small file next to the game."""
from __future__ import annotations

import json
import sys
from pathlib import Path

FILE = "rock-and-glory-scores.json"


def game_folder() -> Path:
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent


class ScoreBook:
    MOST_DELAY = 200

    def __init__(self, path: Path | None = None) -> None:
        """Without a path, nothing is written."""
        self._path = path
        self.best: dict[str, dict[str, int]] = {}      # "song/level" -> points, stars, percent
        self.delay = 0                                 # milliseconds between the sound card and the ear
        self.level, self.speed = 0, 70
        self.lessons: list[str] = []                   # that were finished
        self._is_strange = False                       # there is a file, but it cannot be understood
        if path and path.exists():
            try:
                data = json.loads(path.read_text("utf8"))
                best = {str(k): {name: int(v[name]) for name in ("points", "stars", "percent")} for k, v in data["best"].items()}
                delay, level = int(data["delay"]), min(2, max(0, int(data["level"])))
                speed, lessons = min(90, max(50, int(data.get("speed", 70)))) // 10 * 10, [str(k) for k in data.get("lessons", [])]
                self.best, self.level, self.speed, self.lessons = best, level, speed, lessons
                self.set_delay(delay, save=False)
            except (OSError, ValueError, AttributeError, TypeError, KeyError):
                self._is_strange = True

    def of(self, song: str, level: int) -> dict[str, int] | None:
        return self.best.get(f"{song}/{level}")

    def submit(self, song: str, level: int, points: int, stars: int, percent: int) -> bool:
        """Whether it is a new record."""
        before = self.of(song, level)
        if points <= 0 or before and before["points"] >= points:
            return False
        self.best[f"{song}/{level}"] = {"points": points, "stars": max(stars, before["stars"] if before else 0), "percent": percent}
        self.save()
        return True

    def finish(self, lesson: str) -> None:
        if lesson not in self.lessons:
            self.lessons.append(lesson)
            self.save()

    def set_delay(self, milliseconds: int, save: bool = True) -> None:
        self.delay = max(-self.MOST_DELAY, min(self.MOST_DELAY, milliseconds))
        if save:
            self.save()

    def save(self) -> None:
        if not self._path:
            return
        try:
            if self._is_strange:       # never throw away what somebody may still want
                self._path.replace(self._path.with_name(f"{self._path.stem}-old.json"))
                self._is_strange = False
            fresh = self._path.with_suffix(".new")
            fresh.write_text(json.dumps({"delay": self.delay, "level": self.level, "speed": self.speed, "lessons": self.lessons, "best": self.best}, indent=1), "utf8")
            fresh.replace(self._path)
        except OSError:
            pass    # a read-only folder; the results count until the game is closed
