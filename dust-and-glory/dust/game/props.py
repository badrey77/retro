"""Things that break, burst or fall when they are shot."""
from __future__ import annotations

from dataclasses import dataclass

from pygame import Vector3

from .space import Box
from .town import FLOOR


@dataclass(frozen=True)
class Kind:
    size: tuple[float, float, float]      # half width, height, half depth
    stuff: str
    points: int = 0            # 0: stops bullets and stays
    blast: float = 0.0         # metres
    drops: bool = False        # falls down on whoever is below
    gives: str = ""            # "life"
    tough: bool = False        # only an explosion breaks it


KINDS = {
    "barrel": Kind((0.36, 0.98, 0.36), "wood"), "crate": Kind((0.45, 0.85, 0.45), "wood"), "trough": Kind((1.3, 0.62, 0.36), "wood"), "wagon": Kind((1.15, 1.45, 2.0), "wood"),
    "hay": Kind((0.62, 0.72, 0.42), "hay"), "table": Kind((0.62, 0.86, 0.62), "wood"), "flipped": Kind((0.10, 1.05, 0.68), "wood"), "piano": Kind((0.42, 1.30, 0.85), "wood"),
    "bottle": Kind((0.06, 0.30, 0.06), "glass", 50), "lantern": Kind((0.12, 0.34, 0.12), "glass", 80), "tnt": Kind((0.34, 0.52, 0.34), "wood", 200, 4.2), "chandelier": Kind((0.85, 0.42, 0.85), "glass", 300, 2.4, True),
    "horseshoe": Kind((0.17, 0.36, 0.17), "iron", 100, gives="life"), "melon": Kind((0.17, 0.32, 0.17), "melon", 50), "bell": Kind((0.42, 0.8, 0.42), "iron", 150),
    "lamp": Kind((0.42, 0.75, 0.42), "glass", 250), "gate": Kind((2.3, 4.4, 0.14), "wood", tough=True), "gatling": Kind((0.62, 1.12, 0.10), "iron"), "gold": Kind((0.24, 0.42, 0.24), "gold", 300), "bench": Kind((0.95, 1.05, 0.10), "wood"),
    "grave": Kind((0.42, 1.0, 0.12), "iron"), "mirror": Kind((0.78, 2.5, 0.06), "glass"), "cannon": Kind((0.55, 0.95, 0.7), "iron")}


class Prop:
    def __init__(self, kind: str, x: float, y: float, z: float, turn: float = 0.0) -> None:
        self.key, self.kind, self.place, self.turn = kind, KINDS[kind], Vector3(x, y, z), turn
        self.is_broken = False
        self.fall = 0.0             # speed of something that has come loose
        self.is_loose = False
        self.box = self._box()

    def _box(self) -> Box:
        (w, h, d), at = self.kind.size, self.place
        if self.turn == 90:
            w, d = d, w
        return Box((at.x - w, at.y, at.z - d), (at.x + w, at.y + h, at.z + d), self.kind.stuff)

    @property
    def middle(self) -> Vector3:
        return self.place + Vector3(0, self.kind.size[1] / 2, 0)

    def update(self, dt: float) -> bool:
        """Returns True when something that fell hits the floor."""
        if not self.is_loose or self.is_broken:
            return False
        self.fall += 9.8 * dt
        self.place.y -= self.fall * dt
        self.box = self._box()
        if self.place.y <= FLOOR + 0.2:
            self.is_broken = True
            return True
        return False


def furnish() -> list[Prop]:
    """Everything that stands in Redwater."""
    f = FLOOR
    return [Prop(*row) for row in (
        # the south of the street
        ("barrel", -4.6, 0, 22.0), ("barrel", -5.35, 0, 21.7), ("bottle", -4.6, 0.98, 22.0), ("crate", 4.4, 0, 21.0), ("crate", 5.25, 0, 20.4), ("melon", 4.4, 0.85, 21.0), ("melon", 5.2, 0.85, 20.4), ("wagon", 2.6, 0, 11.6),
        ("lantern", -5.85, 2.6, 16.6), ("lantern", 5.85, 2.6, 15.6), ("hay", 6.6, f, 25.2), ("hay", 6.6, f, 24.2), ("bottle", -6.6, 1.22, 18.9), ("crate", -6.6, f + 0.12, 18.9), ("horseshoe", 7.9, 2.35, 19.0),
        # around the bank
        ("trough", 1.6, 0, 6.6, 90), ("barrel", -5.2, 0, 2.6), ("crate", -5.2, 0, 11.6), ("tnt", -3.4, 0, 10.7), ("bottle", -5.2, 0.98, 2.6), ("lantern", -5.85, 2.6, 5.4), ("lantern", -5.85, 2.6, 9.6),
        # seen from the balcony
        ("wagon", -1.4, 0, -9.4, 90), ("tnt", -1.0, 1.0, -9.4), ("barrel", 4.6, 0, -10.6), ("barrel", -4.8, 0, -11.4), ("crate", 1.9, 0, -14.2), ("lantern", -5.85, 2.6, -3.2), ("bottle", 1.9, 0.85, -14.2), ("hay", -4.4, 0, -3.0), ("tnt", -4.9, 0, -14.6),
        # the saloon
        ("table", -13.4, f, -17.6), ("table", -17.3, f, -22.0), ("flipped", -16.2, f, -17.9), ("flipped", -18.8, f, -20.3), ("piano", -12.6, f, -13.9), ("chandelier", -17.2, 4.3, -19.6),
        *(("bottle", x, f + 1.12, -24.6) for x in (-12.6, -13.7, -15.6, -17.0, -18.6)), *(("bottle", x, 2.12, -26.65) for x in (-13.0, -14.2, -15.4, -16.6, -17.8)), ("bottle", -13.4, f + 0.86, -17.5), ("bottle", -17.3, f + 0.86, -22.1),
        ("lantern", -12.6, 3.0, -26.7), ("lantern", -19.0, 3.0, -26.7), ("horseshoe", -23.8, 4.7, -20.0),
        # the north end
        ("barrel", -5.0, 0, -31.5), ("crate", 5.4, 0, -33.0), ("hay", 5.2, 0, -31.8))]
