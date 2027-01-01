"""What a world has to offer so that the engine can show it. The gallery fills it in."""
from __future__ import annotations

from dataclasses import dataclass, field

from art import Sprite
from art.tiles import Tileset


@dataclass
class Layer:
    """A picture that repeats sideways. depth: 0 stays with the sky, 1 moves with the ground, more is in front of it."""
    sprite: Sprite
    depth: float
    y: float                      # units above the lower edge of the screen, when the camera is at the bottom
    hangs: bool = False           # always at the same height on the screen, for what hangs into the picture from above


@dataclass
class Prop:
    sprite: Sprite
    weight: float = 1.0
    wide: int = 1                 # tiles of flat ground it needs
    in_front: bool = False


@dataclass
class Theme:
    sky: tuple                    # colours from above to below
    layers: list[Layer]
    tiles: Tileset
    ledge: dict[tuple[bool, bool], Sprite]      # ends at the left, ends at the right; (0, 0) is the upper left corner
    crumble: Sprite               # the same corner
    raft: Sprite                  # (0, 0) is the middle of its upper edge
    thorns: list[Sprite]          # (0, 0) is the middle of the lower edge, as for everything below
    vine: Sprite                  # one tile of it
    props: list[Prop]
    hanging: list[Sprite]         # from ceilings; (0, 0) is where they hang
    water: tuple                  # its colour above and below
    density: float = 0.42         # share of the ground with props on it
    motes: tuple = (255, 250, 190)                # what floats in the air

    @property
    def sprites(self) -> list[Sprite]:
        return [*(x.sprite for x in self.layers), *self.tiles.sprites, *self.ledge.values(), self.crumble, self.raft, *self.thorns, self.vine, *(p.sprite for p in self.props), *self.hanging]


@dataclass
class Cast:
    """Everything that is the same in all worlds: rigs for what moves, sprites for the rest."""
    rigs: dict                    # monkey, and the letters of the animals
    things: dict[str, Sprite]     # b, G, h, C, C+ (reached), F, o, *, sign, glow, spark, dust, drop, ring
    extra: list[Sprite] = field(default_factory=list)

    @property
    def sprites(self) -> list[Sprite]:
        return [s for r in self.rigs.values() for s in r.sprites] + list(self.things.values()) + self.extra
