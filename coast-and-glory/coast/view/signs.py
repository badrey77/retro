"""Gantries, billboards, arrows and posts."""
from __future__ import annotations

from collections.abc import Iterator

import pygame
from pygame import Rect, Surface, Vector3

from ..road import Chapter, Road, Spot
from ..ui import fitting_size, font
from .mesh import MeshBuilder
from .postcards import Postcards
from .stage import Mesh, Stage, flatten, placed

BLUE, WHITE, STEEL = (24, 74, 150), (246, 246, 242), (120, 126, 138)


class Board:
    """A picture that stands across the road or beside it."""

    def __init__(self, stage: Stage, image: Surface, road: Road, distance: float, lateral: float, low: float, width: float, height: float,
                 turn: float = 0.0) -> None:
        self.road, self.distance = road, distance
        _, _, right = road.axes(distance, turn)
        self._across = Vector3(right.x, 0, right.z).normalize() * width
        self._corner = road.place(distance, lateral, low) - self._across / 2
        self._upward = Vector3(0, height, 0)
        self._stage, self._texture = stage, stage.texture(image)

    def draw(self) -> None:
        self._stage.draw_picture(self._texture, self._corner, self._across, self._upward)


class Signs:
    SEEN = 7000.0

    def __init__(self, chapter: Chapter, stage: Stage, postcards: Postcards) -> None:
        self._chapter, self._road, self._stage, self._postcards = chapter, chapter.road, stage, postcards
        self._boards: list[Board] = []

    def build(self) -> Iterator[None]:
        road, solid = self._road, MeshBuilder()
        if road.parent is None:
            self._gantry(solid, road, 1500, self._banner("Coast & Glory", (226, 60, 52)))
        else:
            self._gantry(solid, road, 2700, self._banner(road.stage.name, road.landscape.kerb[0]))
            if road.offset < 0:    # one of the two is enough
                self._barrier(solid)
        yield
        for before in (3300, 900) if road.forks else ():
            self._gantry(solid, road, road.length - before, self._fork_sign([branch.stage.name for branch in road.branches]))
            yield
        if road.goal:
            self._gantry(solid, road, road.goal, self._banner("Finish", (30, 32, 40), True))
            yield
        else:
            self._outing(solid)
            yield
        for advert in self._chapter.billboards:
            self._billboard(solid, advert)
            yield
        self._solid = Mesh(self._stage, solid)
        self._solid.place(flatten([placed((0, 0, 0))]))
        self._posts, self._arrows = Mesh(self._stage, self._post()), Mesh(self._stage, self._arrow())
        self._posts.place(flatten(self._along(200, self._beside)))
        yield
        self._arrows.place(flatten(self._along(180, self._outside_bend, True)))
        yield

    def _beside(self, distance: float, side: int) -> float | None:
        road = self._road
        if road.parent and side == road.inner_side and distance < 5000 and road.gap(distance) < 110:
            return None
        return road.half_width(distance) + 22

    def _outside_bend(self, distance: float, side: int) -> float | None:
        return self._road.half_width(distance) + 48 if self._chapter.has_arrows(distance, side) else None

    def _along(self, step: int, choose, is_arrow: bool = False):
        road = self._road
        for i in range(1, int(road.length / step)):
            for side in (-1, 1):
                lateral = choose(i * step, side)
                if lateral is not None:
                    forward, _, right = road.axes(i * step)
                    yield placed(road.place(i * step, side * lateral), forward, right=right * (-side if is_arrow else 1))

    @staticmethod
    def _post() -> MeshBuilder:
        shape = MeshBuilder()
        shape.box((-1.1, -3, -1.1), (1.1, 12, 1.1), WHITE)
        shape.box((-1.3, 8, -1.3), (1.3, 10.5, 1.3), (255, 80, 60), glow=0.8)
        return shape

    @staticmethod
    def _arrow() -> MeshBuilder:
        """The arrow points to local right."""
        shape = MeshBuilder()
        for z in (-10, 8):
            shape.box((0.3, -4, z), (1.3, 8, z + 2), STEEL)
        shape.box((0, 7, -16), (1.4, 27, 16), (28, 28, 32))
        for shift in (-10, 0):
            for y0, y1 in ((9, 17), (25, 17)):
                shape.face([(-0.2, y0, shift), (-0.2, y0, shift + 5), (-0.2, y1, shift + 11), (-0.2, y1, shift + 6)], (255, 206, 60), glow=0.55, inside=(5, 17, 0))
        return shape

    def _pole(self, solid: MeshBuilder, foot: Vector3, top: float, thick: float = 4) -> None:
        solid.box(foot + Vector3(-thick, -20, -thick), Vector3(foot.x + thick, top, foot.z + thick), STEEL)

    def _gantry(self, solid: MeshBuilder, road: Road, distance: float, image: Surface) -> None:
        reach, low, height = road.half_width(distance) + 34, 74.0, 34.0
        top = road.place(distance).y + low + height
        for side in (-1, 1):
            self._pole(solid, road.place(distance, side * (reach + 5)), top + 3)
        a, b = road.place(distance + 2, -reach, low + height), road.place(distance + 2, reach, low + height)
        solid.cone(a, b, 2.5, 2.5, STEEL, sides=5)
        self._boards.append(Board(self._stage, image, road, distance, 0, low, reach * 2, height))

    def _billboard(self, solid: MeshBuilder, advert) -> None:
        turn = 0.22 if advert.lateral < 0 else -0.22
        place, width = advert.road.place(advert.distance, advert.lateral), 92.0
        across = advert.road.axes(advert.distance, turn)[2]
        for shift in (-0.36, 0.36):
            self._pole(solid, place + across * width * shift + Vector3(1.5, 0, 0), place.y + 30, 1.6)
        art = Surface((768, 320))
        art.fill(advert.colors[1])
        pygame.draw.rect(art, advert.colors[0], art.get_rect().inflate(-20, -20))
        pygame.draw.circle(art, advert.colors[1], (384, 420), 230, 16)
        words = font(fitting_size(advert.text, 104, 690, True), True).render(advert.text, True, advert.colors[1])
        art.blit(words, words.get_rect(center=(384, 122)))
        self._boards.append(Board(self._stage, art.convert(32), advert.road, advert.distance, advert.lateral, 26, width, 38, turn))

    def _outing(self, solid: MeshBuilder) -> None:
        """The board where the wish of this stage comes true: the picture, with a name on top."""
        road, distance, lateral = self._road, self._road.stop, self._chapter.stop_lateral
        turn, width, height = (0.26 if lateral < 0 else -0.26), 120.0, 96.0
        place, across = road.place(distance, lateral), road.axes(distance, turn)[2]
        for shift in (-0.42, 0.42):
            self._pole(solid, place + across * width * shift + Vector3(1.8, 0, 0), place.y + 24 + height, 2.2)
        art = Surface((768, 614))
        art.fill((250, 248, 240))
        art.blit(pygame.transform.smoothscale(self._postcards.place(road.stage.name), (736, 490)), (16, 108))
        name = road.stage.outing.sign
        words = font(fitting_size(name, 84, 700, True), True).render(name, True, (222, 54, 60))
        art.blit(words, words.get_rect(center=(384, 56)))
        self._boards.append(Board(self._stage, art.convert(32), road, distance, lateral, 20, width, height, turn))

    def _barrier(self, solid: MeshBuilder) -> None:
        """Yellow drums where the roads part."""
        left, right, split = self._road, self._road.sibling, self._chapter.SPLIT
        for i in range(4):
            distance = split + i * 26
            middle = (left.place(distance) + right.place(distance)) / 2
            for shift in range(-(i // 2), i // 2 + 1):
                spot = middle + left.axes(distance)[2] * shift * 15
                for low, high, color in ((-6, 7, (250, 190, 40)), (7, 11, (36, 36, 42)), (11, 20, (250, 190, 40))):
                    solid.cone(spot + Vector3(0, low, 0), spot + Vector3(0, high, 0), 7, 7, color, sides=10)
        chevrons = Surface((256, 160), pygame.SRCALPHA)
        chevrons.fill((250, 200, 50))
        for side in (-1, 1):
            for shift in (24, 76):
                x = 128 + side * shift
                pygame.draw.polygon(chevrons, (24, 26, 32), ((x, 14), (x + side * 26, 14), (x + side * 48, 80), (x + side * 26, 146), (x, 146), (x + side * 22, 80)))
        self._boards.append(Board(self._stage, chevrons, left, split + 60, Road.HALF + left.gap(split + 60) / 2, 18, 52, 34))

    @staticmethod
    def _banner(text: str, color, is_checkered: bool = False) -> Surface:
        art = Surface((1536, 160), pygame.SRCALPHA)
        art.fill(color)
        if is_checkered:
            for x in range(0, 1536, 40):
                for y in range(4):
                    if not 500 < x < 1010:
                        pygame.draw.rect(art, WHITE if (x // 40 + y) % 2 else (24, 24, 28), (x, y * 40, 40, 40))
        words = font(116, True).render(text, True, WHITE)
        art.blit(words, words.get_rect(center=(768, 80)))
        return art

    @staticmethod
    def _fork_sign(names: list[str]) -> Surface:
        art = Surface((1536, 170), pygame.SRCALPHA)
        art.fill(BLUE)
        pygame.draw.rect(art, WHITE, art.get_rect().inflate(-14, -14), 5, border_radius=14)
        pygame.draw.line(art, WHITE, (768, 10), (768, 160), 5)
        for side, name, grade in zip((-1, 1), names, ("easy", "hard")):
            tip, back = 768 + side * 716, 768 + side * 600
            pygame.draw.polygon(art, WHITE, ((tip, 85), (back, 30), (back, 62), (back - side * 60, 62), (back - side * 60, 108), (back, 108), (back, 140)))
            middle = 768 + side * 290
            words = font(fitting_size(name, 82, 440, True), True).render(name, True, WHITE)
            art.blit(words, words.get_rect(center=(middle, 66)))
            small = font(46).render(grade, True, (255, 214, 90))
            art.blit(small, small.get_rect(center=(middle, 132)))
        return art

    def draw(self, spot: Spot) -> None:
        self._solid.draw()
        self._posts.draw()
        self._arrows.draw()
        for board in self._boards:
            gap = spot.to(Spot(board.road, board.distance))
            if gap and -200 < gap[0] < self.SEEN:
                board.draw()
