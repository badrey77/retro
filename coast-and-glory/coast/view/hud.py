"""Time, speed, score, flow and announcements."""
from __future__ import annotations

import math
from random import Random
from dataclasses import dataclass

import pygame
from pygame import Rect, Surface

from ..color import mix
from ..config import TO_KMH
from ..drive import Phase, Run, Survival, TimeAttack
from ..drive.modes import clock_text
from ..drive.passenger import Wish
from ..road import Journey, Road
from ..road.stages import MAP, beyond
from ..events import CheckpointEvent, CountdownEvent, CrashEvent, DriftEndedEvent, FlowEvent, NearMissEvent, NewsEvent, PassengerEvent, PhotoEvent, RivalEvent, SmashEvent
from .comic import ANGRY, DARE, LAUGH, SULK, ComicBook, Quote, Strip
from .postcards import Postcards
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size, text_width

SUN, SEA, HOT, PINK = (255, 214, 72), (96, 226, 255), (255, 92, 72), (255, 120, 176)


def heart(target: Surface, at: tuple[float, float], size: float, color) -> None:
    x, y = at
    points = [(x + size * 16 * math.sin(t) ** 3 / 17, y - size * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17) for t in (i * math.tau / 30 for i in range(30))]
    pygame.draw.polygon(target, color, points)


def polaroid(photo: Surface, width: int, caption: str, is_golden: bool, is_grand: bool = False) -> Surface:
    """A photo on paper, with room for a line below. Special ones have a golden frame, those from an ending a night full of stars."""
    edge = max(6, width // 26)
    size = width - 2 * edge, round((width - 2 * edge) * photo.get_height() / photo.get_width())
    foot = edge * (4 if caption else 2)
    paper = Surface((width, size[1] + edge + foot), pygame.SRCALPHA)
    paper.fill((246, 200, 74) if is_golden else (250, 248, 242))
    if is_grand:
        rng = Random(5)
        paper.fill((30, 34, 82))
        for _ in range(width // 5):
            pygame.draw.circle(paper, rng.choice(((255, 236, 160), (255, 255, 255), (150, 170, 240))), (rng.randrange(width), rng.randrange(paper.get_height())), rng.uniform(0.6, 1 + width / 300))
        pygame.draw.rect(paper, (246, 200, 74), paper.get_rect(), max(2, edge // (3 if is_golden else 6)))
    elif is_golden:
        pygame.draw.rect(paper, (255, 236, 160), paper.get_rect().inflate(-edge // 2, -edge // 2), max(2, edge // 6))
    paper.blit(pygame.transform.smoothscale(photo, size), (edge, edge))
    if caption:
        draw_text(paper, caption, (width // 2, edge + size[1] + foot // 2), fitting_size(caption, foot * 6 // 10, width - 4 * edge), (255, 236, 170) if is_grand else (60, 52, 60), "center", italic=True)
    return paper


@dataclass
class Popup:
    text: str
    color: tuple[int, int, int]
    age: float = 0.0

    LIFE = 1.5


class Hud:
    def __init__(self, run: Run, postcards: Postcards, comics: ComicBook, record: int = 0) -> None:
        self.skill_key = "E"
        self.station, self.news_wait = "", False    # what the radio is tuned to; the display of the radio is in the way
        self._record = record    # the best of this mode so far
        self._news, self._news_age = "", 99.0
        self._run, self._postcards = run, postcards
        self._comics = comics
        self._strip: Strip | None = None     # the quarrel that is on now
        self._cards: dict[str, Surface] = {}
        self._card: Wish | None = None
        self._card_age = 0.0
        self._flying, self._flown = ("", False), None    # the photo just taken, and since when
        self._tilted: Surface | None = None
        self._white = 0.0
        self._popups: list[Popup] = []
        self._title, self._subtitle, self._title_left = "", "", 0.0
        self._title_color = INK
        self._time = 0.0
        self._said, self._said_left, self._mood = "", 0.0, None    # by the passenger
        self._portraits = {mood: self._portrait(mood) for mood in (None, True, False)}
        self._warned: Road | None = None     # whose fork has been announced
        listen = run.events.subscribe
        listen(CountdownEvent, lambda e: self._announce(str(e.remaining) if e.remaining else "Go!", "", 0.95, SUN))
        listen(CheckpointEvent, lambda e: self._announce(e.stage, e.note, 3.2, INK))
        listen(FlowEvent, lambda e: self._announce("In the flow!", "Extra speed, double points" if run.mode.has_points else "Extra speed", 1.8, SEA))
        listen(CrashEvent, lambda e: self._popups.clear())
        listen(NearMissEvent, lambda e: self._pop(f"Near miss{f' x{e.in_a_row}' if e.in_a_row > 1 else ''}{self._points(e.points)}", SUN))
        listen(PassengerEvent, self._on_passenger)
        listen(PhotoEvent, self._on_photo)
        listen(RivalEvent, self._on_rival)
        listen(DriftEndedEvent, lambda e: self._pop(f"Drift{self._points(e.points)}", SEA))
        listen(NewsEvent, self._on_news)
        listen(SmashEvent, lambda e: self._pop(self.SMASHED[e.kind], HOT) if e.kind in self.SMASHED else None)

    SMASHED = {"ram": "Out of the way!", "slime": "Slippery!", "barrel": "Barrel!", "cone": "Strike!", "chicken": "Poultry!", "raptor": "Sorry, raptor!", "shot": "Crossfire!", "police_car": "Evidence!"}

    def _points(self, points: int) -> str:
        return f"  +{points}" if self._run.mode.has_points else ""

    def _on_news(self, event: NewsEvent) -> None:
        self._news, self._news_age = event.text, 0.0

    def _announce(self, title: str, subtitle: str, seconds: float, color) -> None:
        self._title, self._subtitle, self._title_left, self._title_color = title, subtitle, seconds, color

    def _pop(self, text: str, color) -> None:
        self._popups = [*self._popups, Popup(text, color)][-4:]

    def update(self, dt: float) -> None:
        self._time += dt
        self._title_left -= dt
        self._said_left -= dt
        self._card_age += dt
        if not self.news_wait:
            self._news_age += dt
        if self._strip:
            self._strip.age += dt
            if self._strip.is_over:
                self._strip = None
        self._white = max(0.0, self._white - dt)
        if self._flown is not None:
            self._flown += dt
        for popup in self._popups:
            popup.age += dt
        self._popups = [popup for popup in self._popups if popup.age < popup.LIFE]
        spot = self._run.car.spot
        if spot.road.forks and self._warned is not spot.road and spot.road.length - spot.distance < 7400:
            self._warned = spot.road
            left, right = (road.stage.name for road in spot.road.branches)
            self._announce("Choose your road", f"Left: {left}    Right: {right}", 3.4, INK)

    def draw(self, target: Surface) -> None:
        run, middle = self._run, target.get_width() // 2
        self._draw_clock(target, middle)
        if run.mode.has_points:
            title, value = "SCORE", run.mode.text(int(run.score))
        else:
            title, value = "BEST", run.mode.text(self._record) if self._record else "-:--.--"
        draw_text(target, title, (36, 24), 20, INK, bold=True, shadow=True)
        draw_text(target, value, (36, 44), 44, INK, bold=True, italic=True, shadow=True)
        self._draw_route(target)
        draw_panel(target, Rect(target.get_width() - 270, target.get_height() - 112, 246, 88), 120)
        speed = draw_text(target, f"{run.car.speed * TO_KMH:.0f}", (target.get_width() - 104, target.get_height() - 30), 84,
                          SEA if run.flow.is_active else INK, "bottomright", True, True, True)
        draw_text(target, "km/h", (speed.right + 10, speed.bottom - 16), 24, INK, "bottomleft", True, True, True)
        self._draw_skill(target)
        self._draw_flow(target)
        self._draw_passenger(target)
        self._draw_wish(target)
        self._draw_race(target, middle)
        self._draw_messages(target, middle)
        self._draw_news(target)
        if self._strip:
            self._strip.draw(target)
        self.draw_flash(target)

    def _draw_clock(self, target: Surface, middle: int) -> None:
        run = self._run
        if isinstance(run.mode, TimeAttack):
            draw_text(target, "TIME", (middle, 20), 20, INK, "midtop", True, shadow=True)
            draw_text(target, clock_text(run.mode.time(run)), (middle, 80), 66, SUN, "center", True, True, True)
            return
        if isinstance(run.mode, Survival):
            self._draw_lives(target, middle, run.mode)
            return
        left = math.ceil(run.time_left) if run.phase is not Phase.ARRIVED else run.time_left
        is_low = run.time_left < 10 and run.phase is Phase.DRIVING
        size = 84 + int(10 * (1 - run.time_left % 1)) if is_low else 84
        draw_text(target, "TIME", (middle, 20), 20, INK, "midtop", True, shadow=True)
        draw_text(target, f"{left:.0f}", (middle, 82), size, HOT if is_low else SUN, "center", True, True, True)

    def _draw_lives(self, target: Surface, middle: int, mode: Survival) -> None:
        for i in range(mode.LIVES):
            at, is_left = (middle + (i - 1) * 66, 50), i < mode.lives
            size = 25 + 2 * math.sin(self._time * 7) if mode.lives == 1 and is_left else 25
            heart(target, (at[0] + 2, at[1] + 3), size + 3, (20, 24, 40))
            heart(target, at, size, HOT if is_left else (84, 92, 110))
        is_slow = self._run.car.speed < mode.SLOWEST and self._run.phase is Phase.DRIVING and not self._run.is_wrecked
        draw_text(target, "Faster! No points below 150 km/h" if is_slow else f"Clean driving  x{mode.multiplier}", (middle, 100), 22, INK if is_slow else (INK, SEA)[mode.multiplier > 1],
                  "center", True, shadow=True)

    def _draw_route(self, target: Surface) -> None:
        """The map: rows of stages from left to right, the way so far, and what can still be reached."""
        spot, x, y = self._run.car.spot, target.get_width() - 246, 82
        draw_panel(target, Rect(x - 16, y - 62, 238, 124), 130)
        row, column = Journey.place_of(spot.road)
        way, road = [], spot.road
        while road:
            way.insert(0, Journey.place_of(road))
            road = road.parent
        is_open = {(row, column)}
        for r in range(row, len(MAP) - 1):
            is_open |= {place for at in is_open if at[0] == r for place in beyond(*at)}

        def start(at: tuple[int, int]) -> tuple[float, float]:
            count = len(MAP[at[0]])
            return x + at[0] * 38, y + (at[1] - (count - 1) / 2) * (22 if count < 10 else 11)

        nodes = [(r, c) for r in range(len(MAP)) for c in range(len(MAP[r]))]
        for is_front in (False, True):
            for a, b in ((a, b) for a in nodes for b in beyond(*a)):
                is_done, can_be = a in way and b in way, a in is_open and b in is_open
                if (is_done or can_be) == is_front:
                    (x0, y0), (x1, y1) = start(a), start(b)
                    pygame.draw.line(target, SUN if is_done else INK if can_be else (86, 94, 110), (x0 + 16, y0), (x1, y1), 4 if is_done else 2)
        for node in nodes:
            x0, y0 = start(node)
            pygame.draw.line(target, SUN if node in way else INK if node in is_open else (86, 94, 110), (x0, y0), (x0 + 16, y0), 6 if node[0] < len(MAP) - 1 else 5)
        wish = self._run.passenger.wish
        if wish and wish.side:
            x0, y0 = start(Journey.place_of(wish.road))
            pygame.draw.circle(target, PINK, (x0 + 8, y0), 8 + 2 * math.sin(self._time * 6), 3)
        t = min(1.0, spot.distance / (spot.road.goal or spot.road.length))
        x0, y0 = start((row, column))
        pygame.draw.circle(target, (20, 28, 44), (x0 + 16 * t, y0), 9)
        pygame.draw.circle(target, HOT, (x0 + 16 * t, y0), 7)

    # --- company ---

    def _on_passenger(self, event: PassengerEvent) -> None:
        self._said, self._said_left, self._mood = event.text, 4.0, event.is_happy

    def _on_rival(self, event: RivalEvent) -> None:
        theirs, ours = {None: (DARE, DARE), True: (ANGRY, LAUGH), False: (LAUGH, SULK)}[event.is_beaten]
        self._strip = Strip(self._comics, Quote(event.name, event.text, theirs), Quote("friend" if event.by_friend else "driver", event.answer, ours))
        if event.is_beaten is None:
            self._announce(f"{event.name} wants to race!", "", 2.4, SUN)
        elif event.is_beaten:
            self._announce(f"You beat {event.name}!", "   ".join(([f"+{event.points}"] if self._run.mode.has_points else []) + ([f"{event.seconds:+.0f} seconds"] if event.seconds else [])), 3.0, SEA)
        else:
            self._announce(f"{event.name} was faster", "", 2.6, HOT)

    @staticmethod
    def _portrait(mood: bool | None) -> Surface:
        """The passenger, with hair in the wind and sunglasses."""
        art = Surface((288, 288), pygame.SRCALPHA)
        pygame.draw.circle(art, (112, 196, 226), (144, 144), 140)
        for x, y, r in ((100, 110, 62), (62, 142, 40), (38, 168, 26), (150, 88, 62), (196, 118, 48)):
            pygame.draw.circle(art, (244, 204, 92), (x, y), r)
        pygame.draw.rect(art, (232, 178, 140), (124, 190, 48, 60))
        pygame.draw.ellipse(art, (226, 74, 70), (74, 226, 148, 90))
        pygame.draw.ellipse(art, (244, 196, 160), (94, 84, 116, 138))
        pygame.draw.polygon(art, (244, 204, 92), ((92, 122), (110, 74), (180, 66), (212, 108), (150, 100)))
        for x in (102, 158):
            pygame.draw.rect(art, (30, 34, 48), (x, 124, 48, 30), border_radius=12)
        pygame.draw.line(art, (30, 34, 48), (146, 132), (162, 132), 6)
        if mood is False:
            pygame.draw.arc(art, (150, 60, 56), (128, 184, 50, 30), 0.3, math.pi - 0.3, 6)
        elif mood:
            pygame.draw.ellipse(art, (150, 50, 50), (126, 168, 54, 38))
            pygame.draw.rect(art, (244, 196, 160), (120, 162, 66, 20))
            pygame.draw.rect(art, (255, 255, 255), (134, 182, 38, 7))
        else:
            pygame.draw.arc(art, (150, 60, 56), (128, 158, 50, 34), math.pi + 0.3, math.tau - 0.3, 6)
        mask = Surface(art.get_size(), pygame.SRCALPHA)
        pygame.draw.circle(mask, (255, 255, 255), (144, 144), 140)
        art.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        return pygame.transform.smoothscale(art, (72, 72))

    def _draw_passenger(self, target: Surface) -> None:
        passenger, box = self._run.passenger, Rect(22, target.get_height() - 218, 0, 96)
        request = passenger.request
        if self._run.is_over or not request and self._said_left <= 0:
            return
        if not request:
            size = fitting_size(self._said, 24, 520, True)
            box.w = 96 + text_width(self._said, size, True) + 24
            draw_panel(target, box, 170)
            target.blit(self._portraits[self._mood], (box.x + 10, box.y + 12))
            draw_text(target, self._said, (box.x + 96, box.centery), size, INK, "midleft", True)
            return
        box.w = 96 + max(text_width(request.reason, 20), text_width(request.text, 24, True), 250) + 24
        draw_panel(target, box, 170)
        target.blit(self._portraits[None], (box.x + 10, box.y + 12))
        draw_text(target, request.reason, (box.x + 96, box.y + 9), 20, MUTED)
        draw_text(target, request.text, (box.x + 96, box.y + 33), 24, INK, bold=True)
        bar = Rect(box.x + 96, box.y + 72, 130, 10)
        draw_text(target, request.note, (bar.right + 12, bar.centery), 20, SUN, "midleft", True)
        pygame.draw.rect(target, (16, 26, 44), bar, border_radius=5)
        if request.progress > 0.02:
            pygame.draw.rect(target, SEA, (*bar.topleft, bar.w * request.progress, bar.h), border_radius=5)
        pygame.draw.rect(target, HOT if request.time_left < 5 else MUTED, (bar.x, bar.bottom + 4, bar.w * max(0.0, request.time_left / request.seconds), 3))

    CARD = Rect(22, 108, 330, 134)
    NEW_FOR = 1.0            # seconds in which a new card grows

    def _draw_wish(self, target: Surface) -> None:
        """The picture of what the passenger wants, and the way there. Then the photo flies to the others."""
        wish = self._run.passenger.wish
        if wish is not self._card:
            if wish and (not self._card or wish.side):
                self._card_age = 0.0
            self._card = wish
        box = self.CARD
        if wish and not self._run.is_over:
            grown = min(1.0, 0.6 + 0.4 * self._card_age / 0.25)
            box = Rect(box.x, box.y, box.w * grown, box.h * grown)
            draw_panel(target, self.CARD, 170)
            picture = self._small(wish.stage.name)
            target.blit(picture, (box.x + 9, box.y + 9))
            pygame.draw.rect(target, PINK if wish.side else INK, (box.x + 9, box.y + 9, *picture.get_size()), 3)
            middle = self.CARD.right - 74
            if wish.side:
                self._draw_arrow(target, (middle + wish.side * 7 * math.sin(self._time * 6), box.y + 54), wish.side, 40, PINK)
                draw_text(target, "Keep left" if wish.side < 0 else "Keep right", (middle, box.y + 94), 21, INK, "midtop", True)
            else:
                self._draw_arrow(target, (middle, box.y + 52 - 5 * abs(math.sin(self._time * 3))), 0, 34, SUN)
                far = max(0.0, wish.road.stop - self._run.car.spot.distance) / 10    # metres
                draw_text(target, f"{far / 1000:.1f} km" if far >= 950 else f"{far // 10 * 10:.0f} m", (middle, box.y + 94), 21, INK, "midtop", True)
        elif self._flown is not None and self._flown < 2.2 and not self._run.is_over:
            stage, is_golden = self._flying
            picture = self._framed(stage, is_golden)
            pop = 1 + 0.12 * max(0.0, 1 - self._flown * 4)
            image = pygame.transform.rotozoom(picture, 4, pop) if pop > 1.001 else self._tilted
            image.set_alpha(int(255 * min(1.0, (2.2 - self._flown) * 3)))
            target.blit(image, image.get_rect(center=(190, 200)))

    def _on_photo(self, event: PhotoEvent) -> None:
        self._flying, self._flown = (event.stage, event.is_golden), 0.0
        self._tilted = pygame.transform.rotozoom(self._framed(event.stage, event.is_golden), 4, 1)
        self._white = 0.35
        stage = self._run.car.spot.road.stage
        saved = f"  -{TimeAttack.GOLDEN if event.is_golden else TimeAttack.PHOTO:.0f} seconds" if isinstance(self._run.mode, TimeAttack) else ""
        self._pop(f"Photo{self._points(self._run.passenger.worth(stage, event.is_golden))}{saved}", SUN if event.is_golden else SEA)

    def _small(self, stage: str) -> Surface:
        if stage not in self._cards:
            self._cards[stage] = pygame.transform.smoothscale(self._postcards.place(stage), (174, 116))
        return self._cards[stage]

    def _framed(self, stage: str, is_golden: bool) -> Surface:
        key = f"{stage}/{is_golden}"
        if key not in self._cards:
            self._cards[key] = polaroid(self._postcards.photo(stage), 260, "", is_golden)
        return self._cards[key]

    @staticmethod
    def _draw_arrow(target: Surface, at: tuple[float, float], side: int, size: float, color) -> None:
        """Bent towards a side, or straight on."""
        x, y = at
        if side:
            shape = [(1.0, 0.0), (0.2, -0.85), (0.2, -0.35), (-0.45, -0.35), (-0.9, 0.05), (-0.9, 0.9), (-0.25, 0.9), (-0.25, 0.35), (0.2, 0.35), (0.2, 0.85)]
            points = [(x + side * a * size, y + b * size * 0.9) for a, b in shape]
        else:
            points = [(x + a * size, y + b * size) for a, b in ((0, -1.0), (0.85, -0.1), (0.35, -0.1), (0.35, 0.95), (-0.35, 0.95), (-0.35, -0.1), (-0.85, -0.1))]
        pygame.draw.polygon(target, (16, 24, 40), [(a + 3, b + 3) for a, b in points])
        pygame.draw.polygon(target, color, points)

    def _draw_race(self, target: Surface, middle: int) -> None:
        """Under the clock: who is ahead, by how much, and how far it is."""
        race, spot = self._run.challenges, self._run.car.spot
        if not race.rival or self._run.is_over:
            return
        lead = (spot.travelled - race.rival.spot.travelled) / 10
        color = race.rival.who.color
        if sum(color) < 400:
            color = mix(color, INK, 0.45)    # readable on the dark panel
        draw_panel(target, Rect(middle - 170, 126, 340, 50), 170)
        draw_text(target, race.rival.who.name, (middle - 154, 142), 20, color, "midleft", True)
        draw_text(target, f"{abs(lead):.0f} m {'ahead' if lead >= 0 else 'behind'}", (middle + 154, 142), 20, SEA if lead >= 0 else HOT, "midright", True)
        left, width = middle - 154, 308
        pygame.draw.line(target, (96, 104, 120), (left, 163), (left + width, 163), 4)
        for travelled, dot, size in ((race.rival.spot.travelled, color, 6), (spot.travelled, HOT, 7)):
            t = max(0.0, min(1.0, (travelled - race.start) / (race.finish - race.start)))
            pygame.draw.circle(target, (20, 28, 44), (left + width * t, 163), size + 2)
            pygame.draw.circle(target, dot, (left + width * t, 163), size)

    NEWS_LASTS = 6.0

    def _draw_news(self, target: Surface) -> None:
        """The radio knows more. The strip slides in from below."""
        if self._news_age > self.NEWS_LASTS or self._run.is_over or self.news_wait:
            return
        shown = min(1.0, self._news_age / 0.3, (self.NEWS_LASTS - self._news_age) / 0.3)
        width = 566
        words, size = self._news.split(), 21
        rows = [""]
        for word in words:
            longer = f"{rows[-1]} {word}".strip()
            if text_width(longer, size, True) > width - 104:
                rows.append(word)
            else:
                rows[-1] = longer
        box = Rect(408, target.get_height() - 24 - 88 * shown, width, 88)
        draw_panel(target, box, 205)
        middle = (box.x + 44, box.centery + 6)
        pygame.draw.circle(target, HOT, middle, 7)
        pygame.draw.line(target, HOT, middle, (middle[0], middle[1] + 24), 5)
        for i in range(1, 4):
            if self._news_age * 3 % 4 > i - 0.5:
                for start in (-0.7, math.pi - 0.7):
                    pygame.draw.arc(target, HOT, Rect(middle[0] - 6 - i * 8, middle[1] - 6 - i * 8, 12 + i * 16, 12 + i * 16), start, start + 1.4, 3)
        draw_text(target, (self.station or "Traffic news").upper(), (box.x + 88, box.y + 8), 16, SUN, bold=True)
        for i, row in enumerate(rows[:2]):
            draw_text(target, row, (box.x + 88, box.y + 29 + i * 26), size, INK, bold=True)

    def _draw_skill(self, target: Surface) -> None:
        """Above the speed: what the button does, and whether it is ready."""
        skill = self._run.car.skill
        if not skill or self._run.is_over:
            return
        box = Rect(target.get_width() - 270, target.get_height() - 178, 246, 58)
        is_ready = not skill.is_active and skill.wait <= 0
        draw_panel(target, box, 170)
        draw_text(target, skill.name, (box.x + 16, box.y + 8), 22, SUN if is_ready else INK, bold=True, italic=True)
        draw_text(target, self.skill_key, (box.right - 14, box.y + 11), 17, INK if is_ready else MUTED, "topright", True)
        bar = Rect(box.x + 16, box.y + 39, box.w - 30, 9)
        pygame.draw.rect(target, (16, 26, 44), bar, border_radius=4)
        color = SEA if skill.is_active else SUN if is_ready and self._time * 2 % 1 < 0.7 else (200, 150, 60)
        if skill.level > 0.03:
            pygame.draw.rect(target, color, (*bar.topleft, bar.w * min(1.0, skill.level), bar.h), border_radius=4)

    def _draw_flow(self, target: Surface) -> None:
        flow, bar = self._run.flow, Rect(36, target.get_height() - 62, 330, 22)
        draw_panel(target, bar.inflate(36, 52).move(4, -11), 120)
        draw_text(target, "FLOW", (bar.x, bar.y - 28), 22, SEA if flow.is_active else INK, bold=True, italic=True, shadow=True)
        if self._run.in_wake:
            draw_text(target, "Slipstream", (bar.right, bar.y - 26), 20, SEA, "topright", True, shadow=True)
        slant = 9

        def slab(width: float, color) -> None:
            pygame.draw.polygon(target, color, ((bar.x + slant, bar.y), (bar.x + slant + width, bar.y), (bar.x + width, bar.bottom), (bar.x, bar.bottom)))

        slab(bar.w, (16, 26, 44, 170))
        if flow.level > 0.01:
            pulse = 0.5 + 0.5 * math.sin(self._time * 14)
            color = tuple(int(a + (b - a) * (pulse if flow.is_active else flow.level)) for a, b in zip((255, 176, 60), SEA))
            slab(bar.w * flow.level, color)
        for i in range(1, 4):
            x = bar.x + bar.w * i / 4
            pygame.draw.line(target, (16, 26, 44), (x + slant, bar.y), (x, bar.bottom), 2)

    def draw_flash(self, target: Surface) -> None:
        """Of the camera."""
        if self._white > 0:
            light = Surface(target.get_size(), pygame.SRCALPHA)
            light.fill((255, 255, 255, int(255 * self._white / 0.35 * 0.8)))
            target.blit(light, (0, 0))

    def _draw_messages(self, target: Surface, middle: int) -> None:
        if self._title_left > 0:
            is_count = len(self._title) <= 3
            middle -= 22 if self._strip else 0    # between the wish and the comic
            size = 150 if is_count else fitting_size(self._title, 76, 440 if self._strip else 540, True)
            draw_text(target, self._title, (middle, 236), size, self._title_color, "center", True, True, True)
            if self._subtitle:
                draw_text(target, self._subtitle, (middle, 294), 30, SUN, "center", True, shadow=True)
        middle = target.get_width() // 2
        points = self._run.drift_points
        if points > 150:
            draw_text(target, f"Drift  {points}", (middle, 340), 34, SEA, "center", True, True, True)
        for i, popup in enumerate(reversed(self._popups)):
            rise = int(22 * popup.age / popup.LIFE)
            draw_text(target, popup.text, (middle + (-330 if self._strip else 330), 400 - i * 38 - rise), 30, popup.color if popup.age < 1.1 else MUTED, "center", True, True, True)
