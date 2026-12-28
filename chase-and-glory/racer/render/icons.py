"""Power-up icons, drawn from shapes on a 100 x 100 canvas. An icon called x is painted by _x()."""
from __future__ import annotations

from functools import lru_cache

import pygame
from pygame import Rect, Surface, Vector2

from ..money import Money
from .ui import INK, draw_text, text_width


class IconPainter:
    CANVAS = 100
    DETAIL = 4

    def paint(self, name: str, size: int) -> Surface:
        side = self.CANVAS * self.DETAIL
        self._art = Surface((side, side), pygame.SRCALPHA)
        getattr(self, f"_{name}")()
        return pygame.transform.smoothscale(self._art, (size, size))

    def _shape(self, color, *points) -> None:
        pygame.draw.polygon(self._art, color, [Vector2(p) * self.DETAIL for p in points])

    def _line(self, color, start, end, width: float) -> None:
        self._stroke(color, (start, end), width)

    def _stroke(self, color, points, width: float) -> None:
        """A thick line with round ends and joints."""
        a = [Vector2(p) * self.DETAIL for p in points]
        for start, end in zip(a, a[1:]):
            side = (end - start).normalize().rotate(90) * width * self.DETAIL / 2
            pygame.draw.polygon(self._art, color, (start - side, end - side, end + side, start + side))
        for p in a:
            pygame.draw.circle(self._art, color, p, width * self.DETAIL / 2)

    def _disc(self, color, centre, radius: float) -> None:
        pygame.draw.circle(self._art, color, Vector2(centre) * self.DETAIL, radius * self.DETAIL)

    def _lightning(self) -> None:
        self._shape((214, 146, 20), (62, 4), (18, 56), (45, 56), (34, 97), (84, 40), (56, 40), (74, 4))
        self._shape((255, 210, 62), (60, 4), (18, 54), (47, 54), (36, 90), (78, 41), (52, 41), (70, 4))

    def _comet(self) -> None:
        for color, spread in (((108, 78, 190), 24), ((158, 128, 232), 15), ((214, 198, 255), 7)):
            self._shape(color, (4, 6), (68 + spread * .7, 68 - spread * .7), (68 - spread * .7, 68 + spread * .7))
        self._disc((108, 78, 190), (68, 68), 25)
        self._disc((236, 228, 255), (68, 68), 19)
        self._disc((196, 178, 246), (62, 73), 5)
        self._disc((196, 178, 246), (75, 63), 4)

    def _flame(self) -> None:
        outer = ((52, 3), (62, 24), (80, 42), (86, 64), (76, 86), (52, 97), (27, 88), (15, 66), (20, 46),
                 (31, 30), (36, 46), (46, 30))
        self._shape((236, 78, 36), *outer)
        self._shape((255, 164, 48), *(Vector2(52, 92) + (Vector2(p) - Vector2(52, 92)) * 0.68 for p in outer))
        self._shape((255, 232, 130), *(Vector2(52, 90) + (Vector2(p) - Vector2(52, 90)) * 0.36 for p in outer))

    def _feather(self) -> None:
        self._shape((150, 214, 226), (92, 6), (62, 10), (36, 28), (22, 52), (20, 78), (46, 76), (68, 62),
                    (62, 58), (80, 46), (74, 41), (88, 28))
        self._shape((214, 242, 248), (92, 6), (62, 10), (36, 28), (22, 52), (20, 78))
        self._line((82, 142, 160), (84, 14), (9, 93), 4)

    def _rock(self) -> None:
        self._shape((104, 108, 118), (8, 74), (18, 42), (42, 18), (68, 20), (90, 48), (94, 76), (76, 88), (24, 88))
        self._shape((162, 166, 176), (18, 42), (42, 18), (68, 20), (58, 44), (32, 52))
        self._shape((134, 138, 148), (68, 20), (90, 48), (94, 76), (66, 66), (58, 44))
        self._shape((118, 122, 132), (32, 52), (58, 44), (66, 66), (44, 88), (24, 88))

    def _anchor(self) -> None:
        blue = (92, 160, 232)
        self._disc(blue, (50, 16), 13)
        pygame.draw.circle(self._art, (0, 0, 0, 0), Vector2(50, 16) * self.DETAIL, 6 * self.DETAIL)
        self._line(blue, (50, 30), (50, 88), 9)
        self._line(blue, (30, 40), (70, 40), 9)
        self._stroke(blue, ((14, 60), (19, 74), (32, 86), (50, 91), (68, 86), (81, 74), (86, 60)), 9)
        self._shape(blue, (4, 66), (13, 46), (27, 62))
        self._shape(blue, (96, 66), (87, 46), (73, 62))

    def _dash(self) -> None:
        for x, color in ((8, (255, 196, 90)), (34, (255, 160, 50)), (60, (255, 120, 40))):
            self._shape(color, (x, 14), (x + 14, 14), (x + 36, 50), (x + 14, 86), (x, 86), (x + 22, 50))

    def _shield(self) -> None:
        self._shape((50, 130, 214), (50, 5), (88, 18), (86, 54), (72, 78), (50, 96), (28, 78), (14, 54), (12, 18))
        self._shape((120, 200, 255), (50, 16), (50, 84), (34, 70), (24, 50), (22, 25))
        self._shape((84, 168, 240), (50, 16), (78, 25), (76, 50), (66, 70), (50, 84))

    def _ghost(self) -> None:
        body = (232, 226, 255)
        self._disc(body, (50, 42), 34)
        self._shape(body, (16, 42), (84, 42), (84, 92), (72, 80), (61, 92), (50, 80), (39, 92), (28, 80), (16, 92))
        for x in (38, 62):
            self._disc((52, 46, 84), (x, 42), 7)

    def _clock(self) -> None:
        self._disc((70, 150, 170), (50, 50), 44)
        self._disc((232, 250, 252), (50, 50), 35)
        self._stroke((40, 70, 84), ((50, 26), (50, 50), (67, 60)), 8)

    def _flag(self) -> None:
        self._line((150, 156, 168), (18, 8), (18, 94), 6)
        for row in range(4):
            for column in range(5):
                x, y = 22 + column * 14, 10 + row * 13
                color = (246, 246, 242) if (row + column) % 2 else (34, 38, 46)
                self._shape(color, (x, y), (x + 14, y), (x + 14, y + 13), (x, y + 13))

    def _wrench(self) -> None:
        steel, dark = (126, 138, 156), (92, 102, 120)
        self._line(dark, (34, 68), (70, 32), 19)
        self._line(steel, (32, 66), (68, 30), 13)
        for centre, notch in (((74, 26), (92, 8)), ((26, 74), (8, 92))):
            self._disc(steel, centre, 21)
            self._stroke((0, 0, 0, 0), (centre, notch), 15)

    def _tyre(self) -> None:
        self._disc((26, 28, 34), (50, 50), 45)
        self._disc((70, 76, 88), (50, 50), 30)
        self._disc((196, 202, 212), (50, 50), 24)
        for angle in range(0, 360, 72):
            self._disc((70, 76, 88), Vector2(50, 50) + Vector2(14, 0).rotate(angle), 5)

    def _coin(self, rim, face, light) -> None:
        self._disc(rim, (50, 50), 47)
        self._disc(face, (50, 50), 38)
        pygame.draw.circle(self._art, light, Vector2(50, 50) * self.DETAIL, 39 * self.DETAIL, 4 * self.DETAIL)
        star = [Vector2(50, 50) + Vector2(0, -25 if i % 2 == 0 else -11).rotate(i * 36) for i in range(10)]
        self._shape(rim, *star)

    def _silver(self) -> None:
        self._coin((124, 134, 150), (196, 204, 216), (236, 240, 246))

    def _gold(self) -> None:
        self._coin((190, 124, 20), (250, 196, 52), (255, 234, 150))

    def _piston(self) -> None:
        steel, dark = (176, 184, 198), (108, 118, 136)
        self._line(dark, (50, 46), (50, 82), 15)
        self._disc(dark, (50, 82), 15)
        self._disc((38, 43, 52), (50, 82), 7)
        self._shape(steel, (20, 10), (80, 10), (80, 52), (20, 52))
        for y in (18, 28):
            self._shape(dark, (20, y), (80, y), (80, y + 5), (20, y + 5))

    def _turbo(self) -> None:
        self._shape((108, 118, 136), (50, 8), (94, 8), (94, 34), (50, 34))
        self._disc((108, 118, 136), (46, 52), 42)
        self._disc((176, 184, 198), (46, 52), 33)
        for angle in range(0, 360, 60):
            middle, tip = Vector2(46, 52), Vector2(27, 0).rotate(angle)
            self._shape((62, 70, 86), middle, middle + tip, middle + tip.rotate(26) * 0.92)
        self._disc((236, 116, 40), (46, 52), 8)

    def _rocket(self) -> None:
        self._shape((255, 164, 48), (14, 62), (38, 86), (6, 94))
        self._shape((214, 74, 60), (24, 44), (44, 40), (30, 66))
        self._shape((214, 74, 60), (56, 76), (60, 56), (34, 70))
        self._shape((236, 240, 246), (92, 8), (66, 14), (36, 44), (28, 62), (38, 72), (56, 64), (86, 34))
        self._disc((52, 128, 214), (63, 37), 9)

    def _bull(self) -> None:
        horn, hide = (240, 232, 214), (150, 78, 52)
        self._stroke(horn, ((30, 40), (14, 32), (10, 12)), 11)
        self._stroke(horn, ((70, 40), (86, 32), (90, 12)), 11)
        self._shape(hide, (26, 30), (74, 30), (80, 48), (66, 84), (34, 84), (20, 48))
        self._disc((214, 150, 120), (50, 80), 18)
        for x in (42, 58):
            self._disc((90, 44, 34), (x, 80), 4)
        for x in (36, 64):
            self._disc((26, 28, 34), (x, 52), 5)

    def _spider(self) -> None:
        leg = (134, 108, 190)
        for side in (-1, 1):
            for knee, foot in (((26, 26), (34, 6)), ((36, 40), (46, 28)), ((36, 60), (46, 74)), ((26, 74), (34, 94))):
                self._stroke(leg, ((50, 52), (50 + side * knee[0], knee[1]), (50 + side * foot[0], foot[1])), 6)
        self._disc((90, 66, 144), (50, 62), 22)
        self._disc((134, 108, 190), (50, 36), 13)
        for x in (45, 55):
            self._disc((255, 226, 90), (x, 32), 3)

    def _magnet(self) -> None:
        self._stroke((214, 48, 52), ((24, 62), (24, 42), (32, 26), (50, 18), (68, 26), (76, 42), (76, 62)), 21)
        for x in (24, 76):
            self._shape((226, 230, 238), (x - 11, 62), (x + 11, 62), (x + 11, 84), (x - 11, 84))

    def _clover(self) -> None:
        self._stroke((40, 118, 62), ((50, 50), (58, 74), (52, 95)), 6)
        for color, size in (((40, 128, 66), 19), ((78, 178, 92), 13)):
            for angle in (45, 135, 225, 315):
                for lean in (-20, 20):
                    self._disc(color, Vector2(50, 45) + Vector2(27, 0).rotate(angle + lean), size)

    def _armor(self) -> None:
        self._shape((108, 118, 136), (16, 12), (36, 8), (50, 18), (64, 8), (84, 12), (92, 40), (78, 48), (76, 92), (24, 92),
                    (22, 48), (8, 40))
        self._shape((176, 184, 198), (28, 24), (50, 32), (50, 84), (32, 82), (30, 46), (18, 38))
        self._shape((144, 152, 168), (72, 24), (50, 32), (50, 84), (68, 82), (70, 46), (82, 38))

    def _nitro(self) -> None:
        self._shape((108, 118, 136), (40, 4), (60, 4), (60, 22), (40, 22))
        self._stroke((214, 60, 44), ((50, 36), (50, 78)), 40)
        self._shape((250, 240, 226), (30, 44), (70, 44), (70, 70), (30, 70))
        self._shape((255, 140, 40), (54, 45), (37, 59), (48, 59), (44, 69), (63, 55), (52, 55))

    def _zap(self) -> None:
        for centre, size in (((30, 34), 19), ((52, 26), 22), ((72, 36), 17), ((50, 40), 18)):
            self._disc((130, 142, 164), centre, size)
        self._shape((255, 226, 90), (56, 44), (32, 72), (48, 72), (40, 97), (70, 64), (54, 64), (64, 44))

    def _oil(self) -> None:
        self._disc((96, 80, 140), (50, 64), 30)
        self._shape((96, 80, 140), (50, 5), (25, 48), (75, 48))
        self._disc((52, 42, 80), (52, 66), 21)
        self._shape((52, 42, 80), (51, 26), (35, 54), (68, 54))
        self._disc((206, 196, 236), (39, 68), 6)

    def _moneybag(self) -> None:
        self._shape((150, 108, 62), (34, 8), (66, 8), (58, 28), (42, 28))
        self._disc((184, 136, 80), (50, 62), 34)
        self._shape((184, 136, 80), (40, 28), (60, 28), (78, 48), (22, 48))
        self._line((112, 76, 40), (38, 29), (62, 29), 7)
        self._disc((250, 196, 52), (50, 63), 17)
        self._disc((190, 124, 20), (50, 63), 9)

    def _star(self) -> None:
        points = [Vector2(50, 53) + Vector2(0, -48 if i % 2 == 0 else -21).rotate(i * 36) for i in range(10)]
        self._shape((255, 208, 70), *points)

    def _garage(self) -> None:
        self._shape((214, 74, 60), (6, 40), (50, 10), (94, 40))
        self._shape((126, 138, 156), (12, 40), (88, 40), (88, 92), (12, 92))
        for y in range(48, 92, 11):
            self._shape((62, 70, 86), (24, y), (76, y), (76, y + 7), (24, y + 7))

    def _cross(self) -> None:
        for a, b in (((20, 20), (80, 80)), ((80, 20), (20, 80))):
            self._line((255, 92, 72), a, b, 20)

    def _takedown(self) -> None:
        for color, size in (((214, 62, 38), 1.0), ((255, 150, 48), 0.78), ((255, 226, 120), 0.50)):
            self._shape(color, *(Vector2(50, 50) + Vector2((47 if i % 2 else 29) * size, 0).rotate(i * 22.5 + 8) for i in range(16)))
        self._shape((36, 40, 50), (30, 60), (34, 49), (42, 41), (60, 41), (68, 50), (72, 60))
        self._shape((150, 190, 220), (39, 49), (44, 44), (58, 44), (63, 49))
        for x in (40, 62):
            self._disc((22, 24, 30), (x, 61), 6)
            self._disc((190, 196, 206), (x, 61), 2.6)

    def _shockwave(self) -> None:
        for radius, color in ((46, (255, 110, 150)), (30, (255, 160, 186))):
            pygame.draw.circle(self._art, color, Vector2(50, 50) * self.DETAIL, radius * self.DETAIL, 8 * self.DETAIL)
        self._disc((255, 226, 234), (50, 50), 11)


@lru_cache(maxsize=None)
def _icon_image(name: str, size: int) -> Surface:
    return IconPainter().paint(name, size)


def draw_icon(target: Surface, name: str, rect: Rect) -> None:
    target.blit(_icon_image(name, rect.w), rect)


def draw_money(target: Surface, amount: Money, position: tuple[int, int], size: int = 20, color=INK,
               anchor: str = "midright") -> Rect:
    """The amount in gold and silver coins, for example 3 (gold) 5 (silver)."""
    pieces = [(str(count), icon) for count, icon in ((amount.gold, "gold"), (amount.silver, "silver")) if count]
    pieces = pieces or [("0", "silver")]
    if amount.total < 0:
        pieces[0] = (f"-{pieces[0][0]}", pieces[0][1])
    coin, gap = round(size * 0.95), round(size * 0.45)
    width = sum(text_width(text, size, True) + 5 + coin for text, _ in pieces) + gap * (len(pieces) - 1)
    rect = Rect(0, 0, width, coin)
    setattr(rect, anchor, (int(position[0]), int(position[1])))
    x = rect.x
    for text, icon in pieces:
        x = draw_text(target, text, (x, rect.centery), size, color, "midleft", True).right + 5
        draw_icon(target, icon, Rect(x, rect.centery - coin // 2, coin, coin))
        x += coin + gap
    return rect
