"""Things that come flying at the player: they can be shot before they arrive."""
from __future__ import annotations

from dataclasses import dataclass

from pygame import Vector3

At = tuple[float, float, float]


@dataclass(frozen=True)
class Flight:
    points: int
    size: float            # metres around the middle that count as a hit
    high: float            # how far it rises above the straight line
    blast: float = 0.0     # it explodes, wherever it is
    note: str = ""


FLIGHTS = {"dynamite": Flight(300, 0.20, 1.6, 3.6, "In the air!"), "ball": Flight(400, 0.24, 1.2, 2.0, "In the air!"), "rock": Flight(150, 0.40, 0.0, 0.0, ""), "switch": Flight(250, 0.42, 0.0, 0.0, "Track changed")}


@dataclass(frozen=True)
class Hazard:
    """A missile that nobody throws. Without a goal it comes to the player."""
    key: str
    start: At
    after: float
    seconds: float
    goal: At | None = None


class Missile:
    is_broken = False

    def __init__(self, key: str, start: Vector3, goal: Vector3, seconds: float) -> None:
        self.key, self.flight, self.start, self.goal = key, FLIGHTS[key], Vector3(start), Vector3(goal)
        self.seconds, self.time, self.place = seconds, 0.0, Vector3(start)

    @property
    def share(self) -> float:
        return min(1.0, self.time / self.seconds)

    @property
    def turn(self) -> float:
        return 0.0 if self.key == "switch" else self.time * 200

    @property
    def tilt(self) -> float:
        return 0.0 if self.key == "switch" else self.time * 520

    def update(self, dt: float) -> bool:
        """Returns True when it arrives."""
        self.time += dt
        t = self.share
        self.place = self.start.lerp(self.goal, t)
        self.place.y += self.flight.high * 4 * t * (1 - t)
        return self.time >= self.seconds

    def meets(self, start: Vector3, way: Vector3) -> float | None:
        middle = self.place - start
        along = middle.dot(way)
        return along if along > 0 and (middle - way * along).length() < self.flight.size + along * 0.010 else None
