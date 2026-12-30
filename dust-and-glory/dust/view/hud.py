"""Rings, bullets, stars, points, and the frame of a film."""
from __future__ import annotations

import math

import pygame
from pygame import Rect, Surface, Vector3

from ..game import CHAPTERS, STAGES, BreakEvent, CatchEvent, CueEvent, HitEvent, Phase, Shootout, State, TimeEvent
from ..icon import paint_star
from ..ui import BLOOD, GAIN, GOLD, INK, MUTED, draw_panel, draw_poster, draw_text, number, text_width, wrapped
from .stage import Eye

DARK, BRASS, BRASS_LIGHT, LEAD = (40, 24, 16), (206, 152, 62), (246, 206, 112), (168, 120, 92)


def draw_bars(target: Surface, share: float) -> None:
    """The black edges of a film."""
    high = round(64 * max(0.0, min(1.0, share)))
    if high:
        for y in (0, target.get_height() - high):
            target.fill((8, 6, 6, 255), (0, y, target.get_width(), high))


def draw_iris(target: Surface, share: float, centre=(640, 360)) -> None:
    """A circle closes around a place: 0 open, 1 black."""
    if share <= 0:
        return
    radius = round(760 * (1 - min(1.0, share)) ** 1.4)
    shade = Surface(target.get_size(), pygame.SRCALPHA)
    shade.fill((8, 6, 6, 255))
    if radius > 2:
        pygame.draw.circle(shade, (0, 0, 0, 0), centre, radius)
    target.blit(shade, (0, 0))


def draw_cross(target: Surface, at: tuple[float, float], kick: float = 0.0, is_empty: bool = False) -> None:
    x, y, r = round(at[0]), round(at[1]), round(17 + 12 * kick)
    color = BLOOD if is_empty else INK
    for shift, c, w in ((1, DARK, 5), (0, color, 3)):
        pygame.draw.circle(target, c, (x, y + shift), r, w)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pygame.draw.line(target, c, (x + dx * (r - 6), y + dy * (r - 6) + shift), (x + dx * (r + 8), y + dy * (r + 8) + shift), w)
    pygame.draw.circle(target, DARK, (x, y), 4)
    pygame.draw.circle(target, color, (x, y), 2)


def ring_color(share: float) -> tuple[int, int, int]:
    stops = ((112, 220, 110), (255, 214, 74), (240, 58, 40))
    a, b, t = (stops[0], stops[1], share * 2) if share < 0.5 else (stops[1], stops[2], share * 2 - 1)
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class Hud:
    def __init__(self, game: Shootout) -> None:
        self._game = game
        self.poster = None        # who is wanted, and the picture
        self._notes: list[list] = []       # age, place in the world, text, color, size
        self._bars, self._shown, self._wave = 1.0, 0, 9.0
        self._life = 9.0
        self._perfect, self._gained, self._gained_time = 9.0, 0.0, 9.0       # seconds since then; of the clock

    def show(self, event) -> None:
        if isinstance(event, TimeEvent):
            text = f"{event.seconds:+.1f} s".replace(".0", "")
            if event.place:
                self._notes.append([0.0, Vector3(event.place) + Vector3(0, 0.35, 0), text, event.note, GAIN if event.seconds > 0 else BLOOD])
            else:
                self._gained, self._gained_time = event.seconds, 0.0
        elif isinstance(event, CueEvent) and event.key == "perfect":
            self._perfect = 0.0
        elif self._game.mode.clock and isinstance(event, (HitEvent, BreakEvent, CatchEvent)):
            return                  # there, only seconds count
        elif isinstance(event, HitEvent) and (event.points or event.note):
            color = BLOOD if event.points < 0 or event.part == "friend" else GOLD
            self._notes.append([0.0, Vector3(event.place) + Vector3(0, 0.35, 0), number(event.points) if event.points else "", event.note, color])
        elif isinstance(event, BreakEvent) and event.points:
            self._notes.append([0.0, event.prop.middle + Vector3(0, 0.4, 0), number(event.points), "+ 1 life" if event.prop.kind.gives else "", INK])
        elif isinstance(event, CatchEvent):
            self._notes.append([0.0, Vector3(event.place), number(event.points), event.note, GOLD])
        elif isinstance(event, CueEvent) and event.key == "life":
            self._life = 0.0

    def update(self, dt: float) -> None:
        self._life += dt
        self._perfect += dt
        self._gained_time += dt
        goal = 0.0 if self._game.phase is Phase.FIGHT else 1.0
        self._bars += (goal - self._bars) * min(1.0, 6 * dt)
        gap = self._game.points - self._shown
        self._shown = self._game.points if abs(gap) < 20 else self._shown + round(gap * min(1.0, 9 * dt))
        for note in self._notes:
            note[0] += dt
        self._notes = [note for note in self._notes if note[0] < 1.1]

    def draw(self, target: Surface, eye: Eye, aim: tuple[float, float] | None, scope: float = 0.0) -> None:
        """scope: 1 while the player looks through one."""
        game = self._game
        if game.hurt < 0.6 and game.scene_at >= 0 and game.phase is not Phase.DONE:
            self._draw_pain(target, 1 - game.hurt / 0.6)
        if scope > 0.5:
            self._draw_scope(target)
        if game.phase is Phase.FIGHT:
            self._draw_rings(target, eye, aim, scope > 0.5)
        for age, place, text, note, color in self._notes:
            x, y, depth = eye.project(place, target.get_size())
            if depth > 0:
                y -= 46 * age
                if text:
                    draw_poster(target, text, (x, y), 26, color, opacity=2.2 - 2 * age)
                if note:
                    draw_poster(target, note, (x, y - 30), 24, INK if color in (GOLD, GAIN) else color, opacity=2.2 - 2 * age)
        draw_bars(target, self._bars)
        if game.phase is Phase.RIDE:
            self._draw_title(target)
        elif game.needs_blast:
            self._draw_note(target, game.scene.hint, 130)
        elif game.boss:
            self._draw_boss(target, game.boss)
        if self.poster and (game.phase is Phase.RIDE or game.wanted):
            self._draw_poster(target, game.phase is Phase.RIDE)
        self._draw_state(target)
        if self._perfect < 2.0:
            self._draw_perfect(target)
        if aim and game.phase in (Phase.FIGHT, Phase.RIDE):
            if game.gun.is_automatic:
                if game.gun.is_hot:
                    draw_poster(target, "Too hot!", (640, 560), 46, BLOOD)
            elif not game.gun.bullets and not game.gun.loading and math.sin(game.time * 14) > -0.4:
                draw_poster(target, "Reload!", (640, 560), 46, BLOOD)
            if scope <= 0.5:
                draw_cross(target, aim, math.exp(-game.gun.age * 9), not game.gun.bullets or game.gun.is_automatic and game.gun.is_hot)

    HARD_TO_SEE = {"storm": 0.40, "sand": 0.40, "lamp": 0.50}       # there the rings help only later

    def _draw_rings(self, target: Surface, eye: Eye, aim, is_scoped: bool) -> None:
        """Around everybody who aims; when it has closed, the shot falls."""
        game, size = self._game, target.get_size()
        hidden = self.HARD_TO_SEE.get(game.scene.look, 0.0)
        for person in game.people:
            if not person.is_target or person.is_smashed or person.is_sly and not person.shows_gun:
                continue
            place, share = person.mark, person.share
            x, y, depth = eye.project(place, size)
            if depth <= 0 or is_scoped and math.hypot(x - 640, y - 360) > self.SCOPE:
                if is_scoped:
                    self._draw_arrow(target, (x - 640, y - 360) if depth > 0 else (640 - x, 360 - y), share)
                continue
            if share < hidden and not (game.scene.look == "lamp" and aim and math.hypot(x - aim[0], y - aim[1]) < 150):
                continue
            wide = 0.55 if person.role.how == "drive" else 0.58 * person.role.size
            self._draw_ring(target, (x, y), abs(eye.project(place + eye.up * wide, size)[1] - y) * 1.35, share)
        for missile in game.missiles:
            x, y, depth = eye.project(missile.place, size)
            if depth > 0.3:
                self._draw_ring(target, (x, y), abs(eye.project(missile.place + eye.up * (missile.flight.size + 0.12), size)[1] - y) * 1.35, missile.share)

    def _draw_ring(self, target: Surface, at, size: float, share: float) -> None:
        radius, color = round(min(330, max(20, size)) * (2.1 - 1.25 * share)), ring_color(share)
        if share > 0.75 and math.sin(self._game.time * 40) > 0.3:
            color = (255, 240, 220)
        pygame.draw.circle(target, DARK, at, radius + 2, 8)
        pygame.draw.circle(target, color, at, radius, 4)

    SCOPE = 318         # pixels: the radius of what can be seen through it

    def _draw_scope(self, target: Surface) -> None:
        if not hasattr(self, "_scope"):
            self._scope = Surface(target.get_size(), pygame.SRCALPHA)
            self._scope.fill((8, 6, 6, 255))
            pygame.draw.circle(self._scope, (196, 150, 72, 255), (640, 360), self.SCOPE + 16)
            pygame.draw.circle(self._scope, (30, 22, 18, 255), (640, 360), self.SCOPE + 8)
            pygame.draw.circle(self._scope, (0, 0, 0, 0), (640, 360), self.SCOPE)
            for a, b, w in (((640 - self.SCOPE, 360), (540, 360), 5), ((740, 360), (640 + self.SCOPE, 360), 5), ((640, 360 + self.SCOPE), (640, 460), 5), ((540, 360), (624, 360), 1), ((656, 360), (740, 360), 1), ((640, 376), (640, 460), 1), ((640, 260), (640, 344), 1)):
                pygame.draw.line(self._scope, (20, 14, 12, 255), a, b, w)
            pygame.draw.circle(self._scope, (220, 40, 30, 255), (640, 360), 3)
        target.blit(self._scope, (0, 0))

    def _draw_arrow(self, target: Surface, way, share: float) -> None:
        """At the edge of the scope: there is somebody who aims."""
        a = math.atan2(way[1], way[0])
        c, s, r = math.cos(a), math.sin(a), self.SCOPE + 26
        tip = 640 + c * (r + 34), 360 + s * (r + 34)
        if not 90 < tip[1] < 640:
            r = max(60.0, (min(max(tip[1], 90), 640) - 360) / s - 34)
        points = [(640 + c * (r + x) - s * y, 360 + s * (r + x) + c * y) for x, y in ((34, 0), (0, -22), (9, 0), (0, 22))]
        pygame.draw.polygon(target, ring_color(share), points)
        pygame.draw.polygon(target, DARK, points, 3)

    @staticmethod
    def _draw_heat(target: Surface, gun) -> None:
        rect = Rect(target.get_width() - 254, target.get_height() - 62, 220, 22)
        draw_panel(target, rect.inflate(12, 12), 210)
        pygame.draw.rect(target, BLOOD if gun.is_hot else ring_color(min(1.0, gun.heat)), (rect.x, rect.y, round(rect.w * min(1.0, gun.heat)), rect.h), border_radius=4)
        draw_text(target, "Heat", (rect.x - 14, rect.centery), 20, INK, "midright")

    def _draw_pain(self, target: Surface, share: float) -> None:
        shade = Surface(target.get_size(), pygame.SRCALPHA)
        w, h = target.get_size()
        for i in range(7):
            pygame.draw.rect(shade, (190, 26, 16, round(220 * share * (1 - i / 7))), (i * 16, i * 11, w - i * 32, h - i * 22), 16)
        target.blit(shade, (0, 0))

    def _draw_title(self, target: Surface) -> None:
        game = self._game
        t, long = game.phase_time, max(3.0, game._ride.seconds)
        fade = min(1.0, t / 0.35, max(0.0, (long - t) / 0.4))
        if fade > 0:
            draw_poster(target, self._where(), (640, 566), 24, INK, opacity=fade)
            draw_poster(target, game.scene.title, (640, 608), 48, GOLD, opacity=fade)
            if game.scene.hint and not game.scene.goal and fade >= 0.99:
                self._draw_note(target, game.scene.hint, 104, 780 if self.poster else 640)

    def _where(self) -> str:
        game = self._game
        if game.chapter.key == "survival":
            return f"Survival    Stage {game.stage}"
        if game.chapter.is_mixed:
            return f"{game.chapter.title}    {game.stage} of {len(game.scenes) + len(game.chapter.foes)}"
        if game.mode.clock:
            keys = game.mode.chapters
            sizes = [len(c.scenes) for k in keys for c in CHAPTERS if c.key == k]
            return f"{game.mode.title}    Stage {sum(sizes[:keys.index(game.chapter.key)]) + game.scene_at + 1} of {sum(sizes)}"
        return f"Chapter {game.chapter.number}    Stage {game.stage} of {STAGES}"

    def _draw_perfect(self, target: Surface) -> None:
        game, t = self._game, self._perfect
        fade = min(1.0, t * 6, (2.0 - t) * 3)
        draw_poster(target, "Perfect!", (640, 170), round(76 + 40 * max(0.0, 0.2 - t) * 5), GOLD, opacity=fade)
        gift = f"+{game.PERFECT:g} seconds" if game.mode.clock else "+1 000 points" + ("   +1 star" if self._life < 2.5 and game.chapter.is_mixed else "")
        draw_poster(target, gift, (640, 232), 30, GAIN, opacity=fade)

    def _draw_clock(self, target: Surface) -> None:
        game, right = self._game, target.get_width() - 34
        few = game.clock < 10
        color = BLOOD if few else INK
        size = 58 if not few or game.phase is not Phase.FIGHT else 58 + round(12 * max(0.0, (game.clock % 1) - 0.6))
        draw_panel(target, Rect(right - 176, 16, 190, 72), 190)
        draw_poster(target, f"{game.clock:.1f}", (right - 81, 53), size, color)
        if self._gained_time < 1.4:
            draw_poster(target, f"{self._gained:+g} s", (right - 81, 112), 32, GAIN if self._gained > 0 else BLOOD, opacity=2.8 - 2 * self._gained_time)

    @staticmethod
    def _draw_note(target: Surface, text: str, y: int, x: int = 640) -> None:
        lines = wrapped(text, 24, 700)
        rect = Rect(0, 0, max(text_width(line, 24) for line in lines) + 48, 18 + 30 * len(lines))
        rect.midtop = x, y
        draw_panel(target, rect, 200)
        for i, line in enumerate(lines):
            draw_text(target, line, (x, y + 9 + i * 30), 24, INK, "midtop")

    @staticmethod
    def _draw_boss(target: Surface, boss) -> None:
        draw_poster(target, boss.role.name, (640, 34), 30, INK)
        rect = Rect(440, 56, 400, 20)
        draw_panel(target, rect.inflate(10, 10), 210)
        pygame.draw.rect(target, BLOOD, (rect.x, rect.y, round(rect.w * boss.health / boss.role.health), rect.h), border_radius=4)
        for i in range(1, boss.role.health):
            x = rect.x + rect.w * i // boss.role.health
            pygame.draw.line(target, DARK, (x, rect.y), (x, rect.bottom), 3)

    def _draw_poster(self, target: Surface, is_large: bool) -> None:
        """The one who is wanted: large on the way, small in a corner while the player looks for the face."""
        poster, picture = self.poster
        w, h, k = (300, 440, 1.0) if is_large else (186, 292, 0.62)
        rect = Rect(40, 112, w, h) if is_large else Rect(24, 98, w, h)
        pygame.draw.rect(target, (238, 216, 168), rect)
        pygame.draw.rect(target, (120, 82, 48), rect, 4)
        ink = (70, 42, 26)
        size = lambda n: max(13, round(n * k))
        draw_text(target, "WANTED", (rect.centerx, rect.y + 28 * k), size(46), ink, "center", True)
        view = pygame.transform.smoothscale(picture, (round(190 * k), round(190 * k)))
        at = view.get_rect(midtop=(rect.centerx, rect.y + 54 * k))
        target.blit(view, at)
        pygame.draw.rect(target, ink, at, 2)
        draw_text(target, poster.name, (rect.centerx, rect.y + 264 * k), size(29), ink, "center", True)
        if is_large:
            draw_text(target, poster.crime, (rect.centerx, rect.y + 290), 17, ink, "center")
        for i, word in enumerate(poster.look.words):
            draw_text(target, word, (rect.centerx, rect.y + (318 if is_large else 192) + i * (27 if is_large else 22)), 22 if is_large else 18, (150, 38, 28), "center", True)

    def _draw_state(self, target: Surface) -> None:
        game = self._game
        rect = Rect(24, 20, 250, 62)
        draw_panel(target, rect, 175)
        draw_text(target, number(self._shown), (rect.x + 18, rect.centery), 34, GOLD, "midleft", True)
        if game.multiplier > 1:
            draw_poster(target, f"x{game.multiplier}", (rect.right + 34, rect.centery + 2), 36, (255, 150, 60))
        if game.mode.clock:
            self._draw_clock(target)
        for i in range(max(game.full, game.lives) if not game.mode.clock else 0):
            grown = 1 + 0.5 * max(0.0, 0.5 - self._life) * (i == game.lives - 1)
            alive = i < game.lives
            paint_star(target, (target.get_width() - 40 - i * 42, 50), 16 * grown, GOLD if alive else (84, 66, 54), DARK)
        gun, right, y = game.gun, target.get_width() - 34, target.get_height() - 34
        if gun.is_automatic:
            self._draw_heat(target, gun)
            return
        load = 1 - gun.loading / gun.RELOAD if gun.loading > 0 else 1.0
        step = min(25.0, 320 / gun.ROOM)
        for i in range(gun.ROOM):
            has = i < gun.bullets if not gun.loading else i < load * gun.ROOM
            x = round(right - (gun.ROOM - 1 - i) * step)
            box = Rect(x - 8, y - 44, 16, 44)
            if has:
                pygame.draw.rect(target, DARK, box.inflate(6, 6), border_radius=5)
                pygame.draw.ellipse(target, LEAD, (x - 7, y - 48, 14, 28))
                pygame.draw.rect(target, BRASS, (x - 8, y - 32, 16, 32), border_radius=2)
                pygame.draw.rect(target, BRASS_LIGHT, (x - 5, y - 30, 4, 27))
                pygame.draw.rect(target, DARK, (x - 8, y - 6, 16, 2))
            else:
                pygame.draw.rect(target, (40, 24, 16, 130), box, 2, border_radius=5)
