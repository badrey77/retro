"""The flight school: the list of lessons, the lessons in the air, and the end."""
from __future__ import annotations

import math

import pygame
from pygame import Rect, Vector3

from ..audio import Cue
from ..flight import MessageEvent
from ..flight.school import AUTHORS, SCHOOLS, Ring, School, TrainingBattle, lessons_of
from ..history import CAMPAIGNS, PLANES, Side
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size
from ..view.goals import GOOD
from ..view.hud import Hud
from ..view.stage import Eye
from .base import Scene
from .fly import FlyScene
from .parts import GOLD, headline, plane_portrait, wrapped

NAMES = {Side.RAF: "Royal Air Force", Side.LUFTWAFFE: "Luftwaffe"}


def controls(app) -> dict:
    """What the texts of the lessons call the controls, for the device in use."""
    pads, swaps = app.pads, app.log.is_inverted
    if pads.in_use:
        n = pads.names
        up, down = "the left stick up", "the left stick down"
        words = dict(left_right=("the left stick to the left", "the left stick to the right"), slower=n["LB"], faster=n["RB"], fire=n["RT"], bomb=n["LT"], next=n["X"],
                     look=n["Y"], view=n["B"], head="the right stick", map="D-pad right", home="D-pad up", easy=n["BACK"])
    else:
        up, down = "the Up arrow", "the Down arrow"
        words = dict(left_right=("the Left arrow", "the Right arrow"), slower="S", faster="W", fire="Space", bomb="B", next="T", look="Tab", view="V", head="Q and E", map="N", home="G", easy="F")
    return {**words, "climb": down if swaps else up, "dive": up if swaps else down}


def draw_tick(target: pygame.Surface, x: float, y: float, r: float = 8, color=GOOD) -> None:
    pygame.draw.lines(target, color, False, ((x - r * 0.7, y), (x - r * 0.15, y + r * 0.6), (x + r * 0.8, y - r * 0.7)), 4)


class SchoolHud(Hud):
    """Shows the lesson where a mission shows its objectives."""

    MESSAGES_FROM = 236

    def __init__(self, school: School, app) -> None:
        super().__init__(school.battle, False, app.log.shows_map)
        self._school, self._app = school, app

    def _draw_marks(self, target: pygame.Surface, eye: Eye) -> None:
        rings = self._battle.rings
        for i, ring in reversed(list(enumerate(rings[:3]))):
            self._draw_ring(target, eye, ring, i == 0)
        if rings:
            self._point_to(target, eye, rings[0].place)
        super()._draw_marks(target, eye)

    @staticmethod
    def _draw_ring(target: pygame.Surface, eye: Eye, ring: Ring, is_next: bool) -> None:
        size, side = target.get_size(), ring.way.cross(Vector3(0, 1, 0)).normalize()
        spots = [eye.project(ring.place + side * (math.cos(a) * ring.RADIUS) + Vector3(0, math.sin(a) * ring.RADIUS, 0), size) for a in (i * math.tau / 40 for i in range(41))]
        far = eye.project(ring.place, size)[2]
        wide = max(2, min(16, int(3600 / max(200.0, far)))) if is_next else 2
        for a, b in zip(spots, spots[1:]):
            if a[2] > 4 and b[2] > 4 and max(abs(v) for v in (*a[:2], *b[:2])) < 6000:
                if is_next:
                    pygame.draw.line(target, (90, 60, 10), a[:2], b[:2], wide + 3)
                pygame.draw.line(target, GOLD if is_next else (255, 240, 190, 150), a[:2], b[:2], wide)

    @staticmethod
    def _point_to(target: pygame.Surface, eye: Eye, place: Vector3) -> None:
        w, h = target.get_size()
        x, y, depth = eye.project(place, (w, h))
        if depth > 5 and 20 < x < w - 20 and 40 < y < h - 30:
            return
        dx, dy = (x - w / 2, y - h / 2) if depth > 0 else (w / 2 - x, h / 2 - y)
        angle = math.atan2(dy, dx or 1e-6)
        px, py = w / 2 + math.cos(angle) * 205, h / 2 + math.sin(angle) * 150
        pygame.draw.polygon(target, GOLD, [(px + math.cos(angle + a) * r, py + math.sin(angle + a) * r) for a, r in ((0, 22), (2.5, 17), (-2.5, 17))])

    def _draw_mission(self, target: pygame.Surface) -> None:
        school, lesson = self._school, self._school.lesson
        draw_panel(target, Rect(24, 20, 300, 92), 175)
        draw_text(target, f"Flight school: lesson {school.index + 1} of {len(school.lessons)}", (40, 26), 16, GOLD, bold=True)
        draw_text(target, lesson.title, (40, 48), fitting_size(lesson.title, 21, 268, True), INK, bold=True, italic=True)
        key = self._app.pads.hint("Enter", "D-pad down")
        draw_text(target, f"{key}: {'go on' if school.is_between else 'skip this lesson'}", (40, 84), 15, MUTED)
        count = len(lesson.steps)
        for i in range(count):
            x = 306 - (count - 1 - i) * 22
            is_done = i < school.step_index or i == school.step_index and school.progress >= 1
            pygame.draw.circle(target, GOOD if is_done else GOLD if i == school.step_index else (92, 102, 116), (x, 94), 7, 0 if is_done else 2)
        self._draw_compass(target)
        if self._battle.player.is_away:
            return
        if school.is_between:
            self._draw_rule(target)
        else:
            self._draw_step(target)

    def _draw_step(self, target: pygame.Surface) -> None:
        school, words = self._school, controls(self._app)
        step, is_done = school.step, school.progress >= 1
        source = step.full if step.full and not self._battle.player.pilot.is_easy else step.text
        text, hint = source.format(**words), step.hint.format(**words)
        rect = Rect(344, 64, 592, 104)
        draw_panel(target, rect, 215)
        pygame.draw.rect(target, GOOD if is_done else GOLD, rect, 2, border_radius=10)
        if is_done:
            draw_tick(target, rect.centerx - 76, rect.y + 46, 15)
            draw_text(target, "Well done!", (rect.centerx - 44, rect.y + 46), 28, GOOD, "midleft", bold=True)
        else:
            draw_text(target, text, (rect.centerx, rect.y + 14), fitting_size(text, 22, 560, True), INK, "midtop", bold=True)
            draw_text(target, hint, (rect.centerx, rect.y + 48), fitting_size(hint, 16, 560), MUTED, "midtop")
        pygame.draw.rect(target, (12, 15, 20), (rect.x + 24, rect.bottom - 22, rect.w - 48, 9), border_radius=4)
        if school.progress > 0.01:
            pygame.draw.rect(target, GOOD, (rect.x + 24, rect.bottom - 22, max(8, (rect.w - 48) * school.progress), 9), border_radius=4)

    def _draw_rule(self, target: pygame.Surface) -> None:
        school = self._school
        lines = wrapped(f"“{school.rule}”", 21, 540) if school.rule else []
        rect = Rect(344, 64, 592, 60 + (len(lines) * 27 + 30 if lines else 0))
        draw_panel(target, rect, 225)
        pygame.draw.rect(target, GOOD, rect, 2, border_radius=10)
        draw_tick(target, rect.centerx - 118, rect.y + 30, 13)
        draw_text(target, "Lesson complete", (rect.centerx - 92, rect.y + 30), 25, GOOD, "midleft", bold=True)
        for i, line in enumerate(lines):
            draw_text(target, line, (rect.centerx, rect.y + 56 + i * 27), 21, INK, "midtop", italic=True)
        if lines:
            draw_text(target, AUTHORS[self._battle.mission.side], (rect.centerx, rect.bottom - 26), 15, GOLD, "midtop")


class LessonScene(FlyScene):
    """In the air with the school. Everything of a mission works, only nobody wins or loses."""

    BACK_TEXT = "Back to the lessons"

    def __init__(self, app, side: Side, first: int = 0) -> None:
        self._first = first
        super().__init__(app, SCHOOLS[side])
        self._has_called, self._intro = True, 0.0
        self._cheered, self._falls, self._kept = 0, 0, 0
        self._was_easy = app.log.is_easy
        self._spoken = None
        app.audio.announcer.prepare(*(step.voice for lesson in self.school.lessons[first:] for step in lesson.steps))

    def _make_battle(self, ground) -> TrainingBattle:
        battle = TrainingBattle(self.mission, ground.is_land)
        self.school = School(battle, self._first)
        return battle

    def _make_hud(self) -> Hud:
        return SchoolHud(self.school, self.app)

    def _announce(self) -> None:
        pass    # every step has its own line

    def on_exit(self) -> None:
        if self.school.lesson.key == "full" and not self.school.is_finished:    # left in the middle of it
            self.app.log.is_easy = self._was_easy
        super().on_exit()

    def restart(self) -> Scene:
        return LessonScene(self.app, self.mission.side, self.school.index)

    def way_back(self) -> Scene:
        return SchoolScene(self.app, self.mission.side, self.school.index)

    def _leave(self) -> None:
        if self.school.lesson.key == "full":
            self.app.log.is_easy = self.battle.player.pilot.is_easy = self._was_easy
        self.school.skip()

    def _go_home(self) -> None:
        if self.battle.can_go_home or self.battle.player.is_away:
            super()._go_home()
        else:
            self.battle.events.emit(MessageEvent("You will learn that in lesson 10"))

    def _on_ammunition(self, event) -> None:
        if event.what != "load":    # new bombs come at once
            super()._on_ammunition(event)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_n:
            self.school.notes.add("map")
        super().handle(event)

    def update(self, dt: float) -> None:
        school = self.school
        if self.battle.falls != self._falls:    # a new start: the camera must not fly there
            self._falls, self._flown = self.battle.falls, None
        super().update(dt)
        school.view = self._camera.view
        if self._looks:
            school.notes.add("look")
        if self._camera.is_in_cockpit and abs(self._camera.head[0]) > 0.5 and not self._looks:
            school.notes.add("head")
        school.update(dt)
        if school.cheers > self._cheered:
            self._cheered = school.cheers
            self.app.audio.play(Cue.CONFIRM)
        if len(school.done) > self._kept:
            self._kept = len(school.done)
            self.app.log.note_lesson(self.mission.side, school.done[-1])
        if school.is_finished:
            self.app.audio.play(Cue.WON)
            self.app.scenes.reset(GraduationScene(self.app, self.mission.side, self.battle))
        elif self._spoken is not school.step:
            self._spoken = school.step
            self.app.audio.announcer.hush()
            self.app.audio.announcer.say(school.step.voice)


class SchoolScene(Scene):
    """The list of lessons."""

    def __init__(self, app, side: Side, index: int | None = None) -> None:
        super().__init__(app)
        self.side = side
        self.index = self._first_open() if index is None else index

    @property
    def lessons(self):
        return lessons_of(self.side)

    def _first_open(self) -> int:
        done = self.app.log.lessons_of(self.side)
        return next((i for i, lesson in enumerate(self.lessons) if lesson.key not in done), 0)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + (1 if event.key in (pygame.K_DOWN, pygame.K_s) else -1)) % len(self.lessons)
        elif event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
            self.side = self.side.enemy
            self.index = self._first_open()
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.app.scenes.reset(LessonScene(self.app, self.side, self.index))
        elif event.key == pygame.K_ESCAPE:
            from .title import TitleScene
            if isinstance(self.app.scenes.below(self), TitleScene):
                self.app.scenes.pop()
            else:
                self.app.scenes.reset(TitleScene(self.app, self.side))

    def draw(self, target: pygame.Surface) -> None:
        target.fill((24, 40, 66, 255))
        target.blit(headline("Flight school", 50), (34, 10))
        lessons, done, mission = self.lessons, self.app.log.lessons_of(self.side), SCHOOLS[self.side]
        draw_text(target, NAMES[self.side], (640, 32), 24, INK, "midtop", bold=True, italic=True)
        for way, x in ((-1, 500), (1, 780)):
            pygame.draw.polygon(target, GOLD, ((x - way * 6, 34), (x - way * 6, 58), (x + way * 9, 46)))
        draw_text(target, f"{sum(lesson.key in done for lesson in lessons)} of {len(lessons)} lessons", (1240, 34), 22, GOLD, "topright", bold=True)
        for i, lesson in enumerate(lessons):
            rect, is_chosen = Rect(40, 84 + i * 47, 500, 42), i == self.index
            draw_panel(target, rect, 240 if is_chosen else 150)
            if is_chosen:
                pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
            draw_text(target, str(i + 1), (rect.x + 30, rect.centery), 22, GOLD, "center", bold=True, italic=True)
            draw_text(target, lesson.title, (rect.x + 58, rect.centery), 20, INK, "midleft", bold=True)
            if lesson.key in done:
                draw_tick(target, rect.right - 28, rect.centery, 10)
        lesson, rect = lessons[self.index], Rect(560, 84, 680, 559)
        draw_panel(target, rect, 225)
        x, y = rect.x + 26, rect.y + 20
        draw_text(target, f"Lesson {self.index + 1}", (x, y), 18, GOLD, bold=True)
        draw_text(target, lesson.title, (x, y + 24), 32, INK, bold=True, italic=True)
        y += 74
        for line in wrapped(lesson.about, 19, 620):
            draw_text(target, line, (x, y), 19, INK)
            y += 25
        y += 12
        words = controls(self.app)
        for step in lesson.steps:
            text = step.text.format(**words)
            pygame.draw.circle(target, GOLD, (x + 6, y + 11), 4)
            draw_text(target, text, (x + 22, y), fitting_size(text, 18, 600), MUTED)
            y += 27
        target.blit(plane_portrait(self.app.stage, mission.plane, (340, 200)), (rect.right - 350, rect.bottom - 212))
        draw_text(target, f"You fly the {PLANES[mission.plane].name}", (x, rect.bottom - 46), 18, INK, bold=True)
        rule = lesson.rules.get(self.side)
        if rule:
            y = rect.bottom - 176
            for line in wrapped(f"“{rule}”", 18, 300):
                draw_text(target, line, (x, y), 18, INK, italic=True)
                y += 23
            for line in wrapped(AUTHORS[self.side], 14, 300):
                draw_text(target, line, (x, y + 4), 14, GOLD)
                y += 18
        draw_panel(target, Rect(40, 664, 1200, 40), 175)
        draw_text(target, self.app.pads.hint("Up / Down: lesson     Left / Right: side     Enter: start here     Esc: back", "Up / Down: lesson     Left / Right: side     {A}: start here     {B}: back"), (640, 684), 17, INK, "center")


class GraduationScene(Scene):
    def __init__(self, app, side: Side, battle: TrainingBattle) -> None:
        super().__init__(app)
        self.side = side
        self._share = 100 * battle.hits / battle.shots if battle.shots else 0
        self._age = 0.0

    def update(self, dt: float) -> None:
        self._age += dt

    def handle(self, event: pygame.event.Event) -> None:
        if self._age < 0.8 or event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            from .campaign import CampaignScene
            self.app.scenes.reset(CampaignScene(self.app, self.side))
        elif event.key == pygame.K_ESCAPE:
            self.app.scenes.reset(SchoolScene(self.app, self.side))

    def draw(self, target: pygame.Surface) -> None:
        target.fill((24, 40, 66, 255))
        lessons, done = lessons_of(self.side), self.app.log.lessons_of(self.side)
        has_all = all(lesson.key in done for lesson in lessons)
        image = headline("You have your wings!" if has_all else "End of the lessons", 72)
        target.blit(image, image.get_rect(center=(640, 96)))
        draw_panel(target, Rect(190, 170, 900, 450), 225)
        self._draw_wings(target, 640, 246, has_all)
        text = "You can fly, aim, shoot and get away. Now your squadron needs you." if has_all else f"You have finished {sum(l.key in done for l in lessons)} of {len(lessons)} lessons. The others wait for you."
        draw_text(target, text, (640, 318), 21, INK, "midtop", bold=True)
        if self._share:
            draw_text(target, f"Hits in training: {self._share:.0f} %", (640, 350), 18, GOLD, "midtop")
        draw_text(target, "Remember", (250, 396), 19, GOLD, bold=True)
        for i, line in enumerate(("Height first: climb before you attack.", "Get close, aim at the yellow circle, fire short bursts.", "Somebody behind you? Turn hard at once.", "Low on ammunition? Fly home and come back.")):
            pygame.draw.circle(target, GOLD, (258, 442 + i * 32), 4)
            draw_text(target, line, (274, 430 + i * 32), 19, INK)
        first = next((m for m in CAMPAIGNS[self.side] if m.key not in self.app.log.stars), CAMPAIGNS[self.side][0])
        draw_text(target, f"Your next mission: {first.title}, {first.date}", (640, 580), 19, INK, "midtop", italic=True)
        draw_panel(target, Rect(40, 664, 1200, 40), 175)
        draw_text(target, self.app.pads.hint("Enter: missions     Esc: lessons", "{A}: missions     {B}: lessons"), (640, 684), 17, INK, "center")

    @staticmethod
    def _draw_wings(target: pygame.Surface, x: int, y: int, is_gold: bool) -> None:
        color = GOLD if is_gold else (120, 130, 144)
        for side in (-1, 1):
            for i in range(4):
                pygame.draw.polygon(target, color, ((x + side * 34, y - 22 + i * 13), (x + side * (168 - i * 30), y - 34 + i * 15), (x + side * (156 - i * 30), y - 24 + i * 15), (x + side * 34, y - 12 + i * 13)))
        pygame.draw.circle(target, color, (x, y), 30)
        pygame.draw.circle(target, (24, 40, 66), (x, y), 24)
        points = [(x + math.sin(i * math.pi / 5) * (18 if i % 2 == 0 else 8), y - math.cos(i * math.pi / 5) * (18 if i % 2 == 0 else 8)) for i in range(10)]
        pygame.draw.polygon(target, color, points)
