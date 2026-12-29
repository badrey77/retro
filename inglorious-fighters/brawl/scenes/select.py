"""Who fights, and where? All fighters stand in the ring and wait."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface, Vector3

from ..audio import Cue
from ..config import FRAME
from ..controls import FIRST, SECOND
from ..fight import STYLES, Body, Style
from ..fight import poses as p
from ..fight.skeleton import Pose, blend
from ..gamepad import A, B, START
from ..ui import INK, MUTED, draw_panel, draw_text, wrapped
from ..places import PLACES, TEMPLE
from ..view.arenas import arena_of
from ..view.figure import Figures, colors_of
from ..view.hud import GOLD, draw_hint
from ..view.stage import Eye
from .base import Scene
from .fight import FightScene
from .ladder import LadderScene, draw_star

if TYPE_CHECKING:
    from ..app import Application

ENTER = pygame.K_RETURN, pygame.K_KP_ENTER


class SelectScene(Scene):
    """Alone, one player chooses both fighters, one after the other. With two players, each chooses at the same time.
    Then comes the arena; the one where the opponent is at home is offered first."""

    APART = 1.12
    MARKS = (255, 96, 80), (110, 168, 255)
    is_fight = True          # both gamepads count here
    cues = {pygame.K_ESCAPE: Cue.BACK}
    pad_keys = {}

    def __init__(self, app: "Application", mode: str, skill: int) -> None:
        super().__init__(app)
        self.mode, self._skill = mode, skill
        self.at, self.is_set = [0, 1], [False, False]
        self.is_placing, self.place_at = False, 0
        self._figures = Figures(app.stage, STYLES)
        self._poses: list[Pose] = [style.stance for style in STYLES]
        self._time = 0.0
        look, place = Vector3(0, 0.52, 0), Vector3(0, 1.45, 6.5)
        self._eye = Eye(place, (look - place).normalize(), 36)
        self._pushed: dict = {}

    @property
    def _is_versus(self) -> bool:
        return self.mode == FightScene.VERSUS

    @property
    def _choosing(self) -> int:
        """Alone: whose turn it is."""
        return 1 if self.is_set[0] else 0

    def on_exit(self) -> None:
        self.app.audio.announcer.hush()

    # --- choosing ---

    def move(self, who: int, step: int) -> None:
        if self.is_placing:
            self.place_at = (self.place_at + step) % len(PLACES)
            self.app.audio.play(Cue.MOVE)
        elif not self.is_set[who]:
            self.at[who] = (self.at[who] + step) % len(STYLES)
            self.app.audio.play(Cue.MOVE)

    def choose(self, who: int) -> None:
        if self.is_placing:
            self.app.audio.play(Cue.CONFIRM)
            self.is_set, self.is_placing = [False, False], False
            self.app.scenes.push(FightScene(self.app, self.mode, self._skill, self.styles, PLACES[self.place_at]))
            return
        if self.is_set[who]:
            return
        self.app.audio.play(Cue.CONFIRM)
        if self.mode == FightScene.LADDER:
            self.app.scenes.push(LadderScene(self.app, STYLES[self.at[0]], self._skill))
            return
        self.is_set[who] = True
        if all(self.is_set):
            self.is_placing, self.place_at = True, PLACES.index(self.styles[1].home)

    @property
    def styles(self) -> tuple[Style, Style]:
        return STYLES[self.at[0]], STYLES[self.at[1]]

    def back(self, who: int) -> None:
        if self.is_placing:
            self.is_placing = False
            self.is_set[1 if not self._is_versus else who] = False
            return
        mine = who if self._is_versus else 0
        if self.is_set[mine]:
            self.is_set[mine] = False
        else:
            self.app.scenes.pop()

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            self._key(event)
        elif event.type == pygame.CONTROLLERBUTTONDOWN:
            who = self._pad_owner(event.instance_id)
            if event.button in (A, START):
                self.choose(who)
            elif event.button == B:
                self.back(who)
            elif event.button in (pygame.CONTROLLER_BUTTON_DPAD_LEFT, pygame.CONTROLLER_BUTTON_DPAD_RIGHT):
                self.move(who, 1 if event.button == pygame.CONTROLLER_BUTTON_DPAD_RIGHT else -1)
        elif event.type == pygame.CONTROLLERAXISMOTION and event.axis == pygame.CONTROLLER_AXIS_LEFTX:
            before = self._pushed.get(event.instance_id, 0)
            value = event.value / 32767
            now = (value > 0) - (value < 0) if abs(value) > (0.6 if not before else 0.4) else 0
            self._pushed[event.instance_id] = now
            if now and now != before:
                self.move(self._pad_owner(event.instance_id), now)

    def _pad_owner(self, pad: int) -> int:
        if not self._is_versus:
            return self._choosing
        return min(1, self.app.pads.number_of(pad))

    def _key(self, event: pygame.event.Event) -> None:
        code = getattr(event, "scancode", None)
        if event.key == pygame.K_ESCAPE:
            self.back(1 if self.is_set[1] else 0)
        elif self._is_versus and event.key not in (pygame.K_LEFT, pygame.K_RIGHT, *ENTER) and code in (*FIRST.left, *FIRST.right):
            self.move(0, 1 if code in FIRST.right else -1)
        elif self._is_versus and code in FIRST.punch:
            self.choose(0)
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.move(1 if self._is_versus else self._choosing, 1 if event.key == pygame.K_RIGHT else -1)
        elif event.key in ENTER or self._is_versus and code in SECOND.punch:
            self.choose(1 if self._is_versus else self._choosing)

    # --- the picture ---

    def update(self, dt: float) -> None:
        self._time += dt
        for i, style in enumerate(STYLES):
            chosen = any(at == i and is_set for at, is_set in zip(self.at, self.is_set))
            shown = i in self.at if self._is_versus else i == self.at[self._choosing]
            goal = p.CHEER if chosen else style.stance if shown else p.READY
            self._poses[i] = blend(self._poses[i], goal, 1 - math.exp(-9 * dt))

    def _bodies(self) -> list:
        found = []
        for i, style in enumerate(STYLES):
            wave = math.sin(self._time / FRAME * style.bounce[0] + i) * style.bounce[1]
            pose = list(self._poses[i])
            pose[1] += wave
            shown = i in self.at if self._is_versus else i == self.at[self._choosing]
            way = Vector3(0.32 if i < len(STYLES) / 2 else -0.32, 0, 1).normalize()
            place = Vector3((i - (len(STYLES) - 1) / 2) * self.APART, 0, 0.45 if shown else 0)
            found.append((Body(tuple(pose), place, way, style.build), style, style.colors[0]))
        return found

    def _pair(self) -> list:
        """The two who were chosen, face to face."""
        found = []
        for i, (style, color, sign) in enumerate(zip(self.styles, colors_of(self.styles), (-1, 1))):
            pose = list(style.stance)
            pose[1] += math.sin(self._time / FRAME * style.bounce[0] + i) * style.bounce[1]
            found.append((Body(tuple(pose), Vector3(0.85 * sign, 0, 0), Vector3(-sign, 0, 0), style.build), style, color))
        return found

    @property
    def _view(self) -> Eye:
        if not self.is_placing:
            return self._eye
        turn = 0.55 * math.sin(self._time * 0.22)
        place = Vector3(math.sin(turn) * 6.6, 1.75, math.cos(turn) * 6.6)
        return Eye(place, (Vector3(0, 1.25, 0) - place).normalize(), 46)

    def draw(self, target: Surface) -> None:
        stage = self.app.stage
        arena = arena_of(stage, PLACES[self.place_at] if self.is_placing else TEMPLE)
        self._figures.place(self._pair() if self.is_placing else self._bodies())
        stage.cast_shadows(arena.light, lambda: (arena.draw_shadow(), self._figures.draw_shadow()))
        stage.look(self._view, arena.light)
        stage.draw_sky(arena.light, self._time)
        arena.draw(self._time)
        self._figures.draw()
        if self.is_placing:
            self._draw_place(target)
            return
        title = "Choose your fighters" if self._is_versus else "Choose your fighter" if self._choosing == 0 else "Choose your opponent"
        draw_text(target, title, (target.get_width() // 2, 44), 50, GOLD, "center", True, True, True)
        for i, style in enumerate(STYLES):
            self._draw_name(target, i, style)
        if self._is_versus or self.is_set[0]:
            self._draw_card(target, 0, Rect(56, 506, 570, 152))
            self._draw_card(target, 1, Rect(654, 506, 570, 152))
        else:
            self._draw_card(target, 0, Rect(355, 506, 570, 152))
        pads = "Stick: choose     {A}: take     {B}: back"
        keys = "Player 1: A D, G to take     Player 2: arrows, Enter to take     Esc: back" if self._is_versus else "Left / Right: choose     Enter: take     Esc: back"
        draw_hint(target, self.app.pads.hint(self._keys_text(keys), pads))

    def _draw_place(self, target: Surface) -> None:
        place = PLACES[self.place_at]
        draw_text(target, "Choose the arena", (target.get_width() // 2, 44), 50, GOLD, "center", True, True, True)
        rect = Rect(0, 0, 620, 118)
        rect.midbottom = target.get_width() // 2, 656
        draw_panel(target, rect, 215)
        draw_text(target, place.name, (rect.centerx, rect.y + 30), 36, INK, "center", True, True)
        draw_text(target, place.note, (rect.centerx, rect.y + 64), 18, MUTED, "center")
        for sign in (-1, 1):
            x = rect.centerx + sign * 286
            pygame.draw.polygon(target, GOLD, ((x, rect.y + 30), (x - sign * 14, rect.y + 20), (x - sign * 14, rect.y + 40)))
        size = "small" if place.ring < 5 else "wide" if place.ring > 5.6 else "normal"
        home = ", ".join(style.name for style in STYLES if style.home is place)
        draw_text(target, f"Ring: {size}, {place.ring * 2:.1f} m     Home of {home}", (rect.centerx, rect.y + 94), 18, GOLD, "center")
        for i in range(len(PLACES)):
            pygame.draw.circle(target, GOLD if i == self.place_at else (110, 110, 124), (rect.centerx + (i - (len(PLACES) - 1) / 2) * 20, rect.y - 14), 6 if i == self.place_at else 4)
        draw_hint(target, self.app.pads.hint("Left / Right: choose     Enter: fight here     Esc: back", "Stick: choose     {A}: fight here     {B}: back"))

    @staticmethod
    def _keys_text(text: str) -> str:
        from ..controls import key_name
        left, right, take = (key_name(codes[0]) for codes in (FIRST.left, FIRST.right, FIRST.punch))
        return text.replace("A D, G", f"{left} {right}, {take}")

    def _draw_name(self, target: Surface, i: int, style: Style) -> None:
        """Under the feet: the name, and who has the mark there."""
        rect = Rect(0, 0, 166, 32)
        rect.center = 640 + (i - (len(STYLES) - 1) / 2) * 192, 466
        marks = [who for who in (0, 1) if self.at[who] == i and (self._is_versus or who == 0 and self.is_set[0] or who == self._choosing)]
        draw_panel(target, rect, 225 if marks else 150)
        draw_text(target, style.name, rect.center, 21, INK if marks else MUTED, "center", True, True)
        if self.mode == FightScene.LADDER and style.key in self.app.scores.champions:      # has beaten everybody
            draw_star(target, (rect.right - 4, rect.y + 2), 14)
        for k, who in enumerate(marks):
            pygame.draw.rect(target, self.MARKS[who], rect.inflate(6 + 8 * k, 6 + 8 * k), 3, border_radius=12)

    def _draw_card(self, target: Surface, who: int, rect: Rect) -> None:
        style = STYLES[self.at[who]]
        draw_panel(target, rect, 225)
        pygame.draw.rect(target, self.MARKS[who], rect, 3, border_radius=10)
        text = f"Player {who + 1}" if self._is_versus else ("You", "Opponent")[who]
        flag = Rect(rect.x + 16, rect.y - 14, 104, 25)
        pygame.draw.rect(target, self.MARKS[who], flag, border_radius=8)
        draw_text(target, text + (": ready" if self._is_versus and self.is_set[who] else ""), flag.center, 16, (20, 18, 28), "center", True)
        name = draw_text(target, style.name, (rect.x + 18, rect.y + 16), 32, INK, bold=True, italic=True)
        draw_text(target, style.art, (name.right + 14, rect.y + 27), 20, GOLD, bold=True)
        y = rect.y + 60
        for line in wrapped(style.story, 17, 316):
            draw_text(target, line, (rect.x + 18, y), 17, MUTED)
            y += 21
        draw_text(target, style.advice, (rect.x + 18, rect.bottom - 29), 16, INK)
        for k, (label, value) in enumerate(zip(("Speed", "Power", "Reach", "Health"), (*style.marks, round((style.health - 160) / 15)))):
            x, line = rect.right - 196, rect.y + 22 + k * 27
            draw_text(target, label, (x, line), 17, INK)
            for n in range(5):
                pygame.draw.rect(target, GOLD if n < value else (74, 74, 88), (x + 66 + n * 23, line + 5, 19, 10), border_radius=2)
