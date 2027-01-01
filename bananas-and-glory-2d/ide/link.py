"""Tells the window ten times a second what is going on. The window is a program of its own, so that it never costs the game a frame."""
from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIDTH = 400                       # of the window, at the right edge of the screen


class Link:
    EVERY = 0.1                   # seconds

    def __init__(self) -> None:
        self._wait, self._frames, self._seconds = 0.0, 0, 0.0
        self._news: str | None = None
        self._has_news = threading.Condition()
        self._is_open = True
        try:
            self._process = subprocess.Popen([sys.executable, "-m", "ide.window"], stdin=subprocess.PIPE, cwd=ROOT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError:
            self._is_open = False
            return
        threading.Thread(target=self._send, daemon=True).start()

    def _send(self) -> None:
        """Only the latest news counts; whatever the window had no time for is forgotten."""
        while True:
            with self._has_news:
                self._has_news.wait_for(lambda: self._news or not self._is_open)
                news, self._news = self._news, None
            try:
                if news is None:
                    self._process.stdin.close()
                    return
                self._process.stdin.write(news.encode("utf8") + b"\n")
                self._process.stdin.flush()
            except (OSError, ValueError):        # the window is gone; the game goes on
                self._is_open = False
                return

    def update(self, dt: float, app) -> None:
        self._frames += 1
        self._seconds += dt
        self._wait -= dt
        if self._wait > 0 or not self._is_open:
            return
        news = json.dumps(report(app) | {"fps": round(self._frames / max(1e-6, self._seconds))})
        self._wait, self._frames, self._seconds = self.EVERY, 0, 0.0
        with self._has_news:
            self._news = news
            self._has_news.notify()

    def close(self) -> None:
        with self._has_news:
            self._is_open = False
            self._has_news.notify()


def report(app) -> dict:
    """Everything that changes. What never changes, the window reads from the level file itself."""
    scene = app.scene
    out = {"scene": type(scene).__name__.removesuffix("Scene"), "tune": scene.music, "level": ""}
    shown = scene.shown()
    if not shown:
        return out
    world, view = shown
    r, camera = world.runner, view.camera
    state = "climbs" if r.climbs else "spins" if r.spin > 0 else "rides" if r.raft else "in the air" if not r.ground else "runs" if abs(r.vx) > 0.8 else "stands"
    return out | {
        "level": world.level.key, "is_demo": world.is_god, "clock": round(world.clock, 1), "hearts": world.hearts, "most_hearts": world.most_hearts, "lost": world.lost, "is_done": world.is_done,
        "monkey": [round(r.x, 1), round(r.y, 1), state, round(r.vx, 1), round(r.vy, 1)], "camera": [round(camera.x / 64, 1), round(camera.y / 64, 1)], "bits": len(view._bits),
        "foes": [[round(f.x, 1), round(f.y, 1), f.mood] for f in world.foes], "taken": [p.is_taken for p in world.pickups], "rafts": [[round(q.x, 1), round(q.y, 1)] for q in world.rafts],
        "reached": [t in world.reached for t in world.level.of("C")], "broken": len(world.broken), "layers": [layer.depth for layer in view.theme.layers], "best": app.scores.best.get(world.level.key)}
