"""The way of the camera: points in time, and a smooth line through all of them."""
from __future__ import annotations

from dataclasses import dataclass

from pygame import Vector3

from .skeleton import along

At = tuple[float, float, float]


@dataclass(frozen=True)
class Key:
    time: float
    place: At
    at: At              # where it looks
    fov: float = 52.0


@dataclass(frozen=True)
class View:
    place: Vector3
    at: Vector3
    fov: float

    @property
    def way(self) -> Vector3:
        return (self.at - self.place).normalize()


class Ride:
    def __init__(self, keys: tuple[Key, ...]) -> None:
        self.keys = keys
        self._track = [(k.time, (*k.place, *k.at, k.fov)) for k in keys]

    @property
    def seconds(self) -> float:
        return self.keys[-1].time

    def view(self, time: float) -> View:
        v = along(self._track, time)
        return View(Vector3(v[0:3]), Vector3(v[3:6]), v[6])


def still(key: Key) -> View:
    return View(Vector3(key.place), Vector3(key.at), key.fov)
