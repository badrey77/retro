"""The way through the map. Behind a fork the road goes on to one of two stages in the next row."""
from __future__ import annotations

from functools import partial

from pygame import Vector3

from .road import Road
from .road import Section as S
from .stages import MAP, beyond

RUN_OUT = (S(4600),)    # road behind the finish


class Journey:
    """Roads are made when they come into reach. Two ways to the same stage give two roads, as they lie elsewhere."""

    def __init__(self) -> None:
        stage = MAP[0][0]
        self.first = Road(stage.sections, Vector3(0, 6, 0), 0.0, stage, grow=partial(self._grow, 0, 0))

    def _grow(self, row: int, column: int, road: Road) -> tuple[Road, ...]:
        return tuple(self._branch(road, *place, side) for place, side in zip(beyond(row, column), (-1, 1)))

    @staticmethod
    def place_of(road: Road) -> tuple[int, int]:
        """Row and column on the map."""
        return beyond(*Journey.place_of(road.parent))[road.offset > 0] if road.parent else (0, 0)

    def _branch(self, before: Road, row: int, column: int, side: int) -> Road:
        stage, offset = MAP[row][column], side * Road.HALF
        sections, is_last = (S(2200, side * 58), *stage.sections), row == len(MAP) - 1
        goal = sum(round(section.length / Road.SPACING) for section in sections) * Road.SPACING if is_last else None
        return Road((*sections, *RUN_OUT) if is_last else sections, before.place(before.length, offset), before.headings[-1], stage, before, offset,
                    None if is_last else partial(self._grow, row, column), goal)
