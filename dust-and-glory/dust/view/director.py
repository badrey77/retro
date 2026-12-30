"""Where the camera stands when the last one falls."""
from __future__ import annotations

import math

from pygame import Vector3

from ..game import Person, Shootout
from ..game.ride import View


def is_clear(start: Vector3, end: Vector3, game: Shootout) -> bool:
    way = end - start
    long = way.length()
    way = way / long
    boxes = (*game.place.solids, *(p.box for p in game.props if not p.is_broken and p.kind.size[1] > 0.5))
    return all((t := box.meets(start, way)) is None or t > long + 0.25 for box in boxes)


def last_view(person: Person, game: Shootout) -> View | None:
    """From the side, low, with as few walls as possible between the camera and the falling one; None if there is no good place."""
    eye, down = game.view.place, person.is_down
    if game.place.key == "shaft" or game.place.key == "river" and 0.9 < person.place.y < 3:       # too narrow
        return None
    middle = Vector3(person.place) + Vector3(0, 1.1, 0)
    if down:
        middle += Vector3(person.speed.x * 0.45, 0, 0)
    back = eye - middle
    back = Vector3(back.x, 0, back.z).normalize()
    for far in (4.2, 3.2) if not down else (6.0, 4.6):
        for turn in (62, -62, 38, -38, 85, -85, 15, 0):
            a = math.radians(turn)
            way = Vector3(back.x * math.cos(a) - back.z * math.sin(a), 0, back.x * math.sin(a) + back.z * math.cos(a))
            place = middle + way * far
            place.y = 0.75 + (person.role.place[1] if not down else 0.0 if game.place.key in ("town", "siege", "ghost") else 0.5)
            if is_clear(place, middle, game) and is_clear(place, middle - Vector3(0, 0.5, 0), game):
                return View(place, middle - Vector3(0, 0.25 if not down else 0.9, 0), 46 if not down else 54)
    return None
