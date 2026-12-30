"""The story between the shootouts, and the list of chapters to begin with."""
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface, Vector3

from ..announcer import CLEAR
from ..audio import Cue
from ..game import CHAPTERS, Person, Role, Shootout, State, begin
from ..game import poses as p
from ..game.places import PLACES
from ..game.ride import View
from ..ui import GOLD, INK, draw_hint, draw_poster, draw_text, number, wrapped
from ..view.world import World
from .base import MENU_BUTTONS, MENU_CUES, Scene
from .duel import DuelScene
from .play import PlayScene

if TYPE_CHECKING:
    from ..app import Application

ENTER = pygame.K_RETURN, pygame.K_KP_ENTER
PAPER, INK_DARK = (236, 214, 166), (70, 42, 26)


def _person(outfit: str, place, eye: Vector3, state: State = State.AIMS, how: str = "stand", time: float = 0.5, **more) -> Person:
    person = Person(Role(outfit, tuple(place), how=how, **more))
    person.state, person.time = state, time
    for _ in range(20):
        person.update(1 / 60, eye)
    return person


PICTURE = 660, 352


def picture_of(app: "Application", key: str) -> Surface:
    """A scene of the chapter with the real figures. Each is made once, when it is needed."""
    made = app.stage.__dict__.setdefault("pictures", {})
    if key not in made:
        place, light, view, people, drawn = _SHOTS[key]()
        world = World(app.stage)
        world.enter(place, light)
        world.look(view, sway=0)
        world.update(0.001)
        made[key] = app.stage.photo(lambda: world.draw(people, PLACES[place].furnish(), None, drawn), PICTURE)
    return made[key]


def _redwater():
    eye = Vector3(1.2, 1.2, 24.5)
    return "town", "noon", View(eye, Vector3(-0.6, 1.9, 14), 46), [_person("black", (-0.9, 0, 20.6), eye), _person("red", (1.6, 0, 18.4), eye)], True


def _train():
    eye = Vector3(5.4, 3.2, 3.0)
    return "train", "noon", View(eye, Vector3(0.4, 2.7, -12), 50), [_person("mary", (0.2, 3.9, -4.6), eye), _person("brown", (4.4, 0, -5.2), eye, how="ride")], True


def _bounty():
    look, eye = "look:black hat|red scarf|green coat|moustache", Vector3(-0.2, 1.5, 25.0)
    crowd = (look.replace("black", "white"), -1.7, 21.4), (look, -0.2, 22.4), (look.replace("green", "red"), 1.3, 21.2)
    return "town", "evening", View(eye, Vector3(-0.2, 1.45, 14), 38), [_person(k, (x, 0, z), eye, is_friend=True, calm=True) for k, x, z in crowd], True


def _prison():
    eye = Vector3(-3.4, 1.4, -9.0)
    convict = _person("convict", (-1.9, 0, -13.0), eye, is_friend=True)
    convict.pose, convict.way = p.run(0.2, False), Vector3(-0.8, 0, 0.6).normalize()
    return "prison", "night", View(eye, Vector3(0.6, 2.6, -28), 52), [convict, _person("guard", (1.5, 0, -17.0), eye), _person("guard", (3.6, 0, -19.0), eye)], True


def _duels():
    eye = Vector3(0.95, 0.5, -27.2)
    me, foe = _person("sheriff", (0, 0, -29), eye), _person("preacher", (0, 0, -38), eye)
    for person, way in ((me, -1), (foe, 1)):
        person.way, person.pose = Vector3(0, 0, way), p.DUEL
    return "town", "evening", View(eye, Vector3(0.0, 1.05, -38), 40), [me, foe], False


_SHOTS = {"redwater": _redwater, "train": _train, "bounty": _bounty, "prison": _prison, "duels": _duels}


def move_on(app: "Application", game: Shootout, skill: int) -> None:
    """A chapter is won: on to the next one, or to the end."""
    number = game.chapter.number + 1
    if number > len(CHAPTERS):
        from .menus import ResultScene
        app.scenes.reset(ResultScene(app, game, True))
        return
    app.scores.reach(number)
    app.scenes.reset(StoryScene(app, skill, number, game))


class StoryScene(Scene):
    """A page of the story in front of every chapter."""
    pad_keys = MENU_BUTTONS
    cues = MENU_CUES

    def __init__(self, app: "Application", skill: int, at: int, before: Shootout | None = None) -> None:
        super().__init__(app)
        self.skill, self.number, self.before, self._time, self._end = skill, at, before, 0.0, 0.0
        self.chapter = begin(CHAPTERS[at - 1].key)
        self._picture = picture_of(app, self.chapter.key)
        app.audio.tune("ride")
        app.audio.around("")
        if before and before.chapter.key == "redwater":
            app.audio.announcer.say(CLEAR)

    def handle(self, event: pygame.event.Event) -> None:
        if self._time < 0.6 or self._end:
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE and not self.before:
            from .menus import TitleScene
            self.app.scenes.reset(TitleScene(self.app, self.skill))
        elif event.type == pygame.KEYDOWN and event.key in (*ENTER, pygame.K_SPACE) or event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._end = 0.01

    def update(self, dt: float) -> None:
        self._time += dt
        if self._end:
            self._end += dt / 0.5
            if self._end >= 1:
                if self.chapter.scenes:
                    self.app.scenes.reset(PlayScene(self.app, self.skill, self.chapter, self.before))
                else:
                    self.app.scenes.reset(DuelScene(self.app, Shootout(self.skill, self.chapter, self.before), self.skill))

    def draw(self, target: Surface) -> None:
        target.fill((24, 15, 11))
        if self.before:
            draw_poster(target, self.before.chapter.won, (640, 36), 34, INK)
            draw_text(target, f"{number(self.before.points)} points", (1240, 24), 24, GOLD, "topright", True)
        frame = Rect(310, 72, *PICTURE)
        pygame.draw.rect(target, PAPER, frame.inflate(20, 20))
        near = 1 + 0.10 * min(1.0, self._time / 14)         # slowly closer
        part = Rect(0, 0, round(PICTURE[0] / near), round(PICTURE[1] / near))
        part.center = PICTURE[0] // 2, PICTURE[1] // 2
        target.blit(pygame.transform.smoothscale(self._picture.subsurface(part), PICTURE), frame)
        pygame.draw.rect(target, INK_DARK, frame, 3)
        draw_poster(target, f"Chapter {self.number}", (640, 466), 26, INK)
        draw_poster(target, self.chapter.title, (640, 512), 56, GOLD)
        for i, line in enumerate(wrapped(self.chapter.text, 25, 860)):
            draw_text(target, line, (640, 560 + i * 33), 25, INK, "midtop")
        draw_hint(target, self.app.pads.hint("Click or Enter: ride on", "{A}: ride on"))
        shade = max(1 - self._time / 0.5, self._end)
        if shade > 0:
            black = Surface(target.get_size(), pygame.SRCALPHA)
            black.fill((8, 6, 6, round(255 * min(1.0, shade))))
            target.blit(black, (0, 0))


class ChaptersScene(Scene):
    """Begin again with any chapter that was reached before."""
    pad_keys = MENU_BUTTONS
    cues = MENU_CUES
    SIZE = 330, 176

    def __init__(self, app: "Application", skill: int = 1) -> None:
        super().__init__(app)
        self.skill, self.at, self._time = skill, app.scores.reached - 1, 0.0
        self._pictures = [pygame.transform.smoothscale(picture_of(app, c.key), self.SIZE) if self.is_open(i) else None for i, c in enumerate(CHAPTERS)]
        self.world, self._props = World(app.stage), PLACES["town"].furnish()

    def is_open(self, i: int) -> bool:
        return i < self.app.scores.reached

    def rect(self, i: int) -> Rect:
        """Three above, two below."""
        return Rect(100 + i * 370, 96, 340, 252) if i < 3 else Rect(285 + (i - 3) * 370, 372, 340, 252)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
                step = 1 if event.key in (pygame.K_RIGHT, pygame.K_DOWN) else -1
                self.at = (self.at + step) % self.app.scores.reached
            elif event.key in ENTER:
                self.start()
            elif event.key == pygame.K_ESCAPE:
                from .menus import TitleScene
                self.app.scenes.reset(TitleScene(self.app, self.skill))
        elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
            over = next((i for i in range(len(CHAPTERS)) if self.is_open(i) and self.rect(i).collidepoint(event.pos)), None)
            if over is None:
                return
            if over != self.at:
                self.at = over
                self.app.audio.play(Cue.MOVE)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.app.audio.play(Cue.CONFIRM)
                self.start()

    def start(self) -> None:
        self.app.scenes.reset(StoryScene(self.app, self.skill, self.at + 1))

    def update(self, dt: float) -> None:
        self._time += dt
        self.world.look(View(Vector3(4.4, 1.9, 30 - 0.15 * min(60, self._time)), Vector3(9, 2.0, 21), 50))
        self.world.update(dt)

    def draw(self, target: Surface) -> None:
        self.world.draw([], self._props)
        shade = Surface(target.get_size(), pygame.SRCALPHA)
        shade.fill((30, 16, 8, 150))
        target.blit(shade, (0, 0))
        draw_poster(target, "Chapters", (640, 46), 50, GOLD)
        for i, chapter in enumerate(CHAPTERS):
            rect, view = self.rect(i), self._pictures[i]
            if i == self.at:
                pygame.draw.rect(target, GOLD, rect.inflate(14, 14), border_radius=6)
            pygame.draw.rect(target, PAPER if view else (120, 104, 82), rect)
            inner = Rect(rect.x + 5, rect.y + 5, *self.SIZE)
            if view:
                target.blit(view, inner)
            else:
                pygame.draw.rect(target, (52, 38, 30), inner)
                draw_poster(target, "?", inner.center, 90, (120, 104, 82))
            pygame.draw.rect(target, INK_DARK, inner, 2)
            draw_text(target, f"Chapter {i + 1}", (rect.centerx, rect.y + 196), 18, (130, 84, 52) if view else INK_DARK, "center")
            draw_text(target, chapter.title if view else "Not reached yet", (rect.centerx, rect.y + 224), 25, INK_DARK, "center", True)
        draw_text(target, "Points are counted from the chapter where you begin.", (640, 648), 22, INK, "center")
        draw_hint(target, self.app.pads.hint("Click or Enter: begin   Esc: back", "{A}: begin   {B}: back"))
