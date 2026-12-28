"""The missions of one side, with everything to know before the start."""
from __future__ import annotations

import pygame
from pygame import Rect

from ..announcer import opening, reward_line
from ..audio import Cue
from ..flight import HANDICAPS
from ..history import CAMPAIGNS, PLANES, Mission, Side
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size
from .base import Scene
from .parts import GOLD, draw_bars, draw_stars, headline, plane_portrait, wrapped


class CampaignScene(Scene):
    pad_keys = {**Scene.pad_keys, pygame.CONTROLLER_BUTTON_X: pygame.K_h}
    cues = {**Scene.cues, pygame.K_h: Cue.MOVE, pygame.K_RETURN: None, pygame.K_KP_ENTER: None, pygame.K_SPACE: None}    # depends on the mission

    def __init__(self, app, side: Side, number: int | None = None) -> None:
        super().__init__(app)
        self.side, self.missions = side, CAMPAIGNS[side]
        if number is None:    # the first one that has not been won
            number = next((m.number for m in self.missions if m.key not in app.log.stars), 1)
        self.index = number - 1
        self.plane = 0
        self._prepare()

    @property
    def mission(self) -> Mission:
        return self.missions[self.index]

    @property
    def planes(self) -> list[str]:
        return self.app.log.choice(self.mission)

    def _prepare(self) -> None:
        self.app.audio.announcer.prepare(opening(self.mission), self.mission.call, reward_line(self.mission))

    def handle(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
            self.index = (self.index + (1 if event.key in (pygame.K_DOWN, pygame.K_s) else -1)) % len(self.missions)
            self.plane = 0
            self._prepare()
        elif event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
            self.plane = (self.plane + (1 if event.key in (pygame.K_RIGHT, pygame.K_d) else -1)) % len(self.planes)
        elif event.key == pygame.K_h:
            log = self.app.log
            log.handicap = (log.handicap + 1) % len(HANDICAPS)
            log.save()
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if self.app.log.is_open(self.mission):
                from .fly import FlyScene
                self.app.audio.play(Cue.CONFIRM)
                self.app.scenes.reset(FlyScene(self.app, self.mission, self.planes[self.plane]))
            else:
                self.app.audio.play(Cue.BACK)
        elif event.key == pygame.K_ESCAPE:
            from .title import TitleScene
            if isinstance(self.app.scenes.below(self), TitleScene):
                self.app.scenes.pop()
            else:
                self.app.scenes.reset(TitleScene(self.app, self.side))

    def draw(self, target: pygame.Surface) -> None:
        target.fill((24, 40, 66, 255))
        title = headline("Royal Air Force" if self.side is Side.RAF else "Luftwaffe", 50)
        target.blit(title, (34, 10))
        log = self.app.log
        draw_stars(target, (1112, 44), 1, 13, 1)
        draw_text(target, f"{log.stars_of(self.side)} of {3 * len(self.missions)}", (1240, 30), 24, GOLD, "topright", bold=True)
        self._draw_handicap(target)
        for mission in self.missions:
            self._draw_row(target, mission)
        self._draw_mission(target)
        self._draw_plane(target)
        draw_panel(target, Rect(40, 664, 1200, 40), 175)
        hint = self.app.pads.hint("Up / Down: mission     Left / Right: aircraft     H: handicap     Enter: start     Esc: back", "Up / Down: mission     Left / Right: aircraft     {X}: handicap     {A}: start     {B}: back")
        draw_text(target, hint, (640, 684), 17, INK, "center")

    def _draw_handicap(self, target: pygame.Surface) -> None:
        rect, chosen = Rect(396, 14, 680, 58), self.app.log.handicap
        draw_panel(target, rect, 225)
        key = self.app.pads.hint("H", "{X}")
        draw_text(target, f"Handicap ({key})", (rect.x + 18, rect.y + 8), 15, GOLD, bold=True)
        draw_text(target, HANDICAPS[chosen].text, (rect.x + 18, rect.y + 30), fitting_size(HANDICAPS[chosen].text, 16, 312), INK)
        for i, level in enumerate(HANDICAPS):
            box = Rect(rect.x + 342 + i * 83, rect.y + 12, 78, 34)
            pygame.draw.rect(target, GOLD if i == chosen else (52, 60, 72), box, border_radius=7)
            draw_text(target, level.name, box.center, 17, (24, 28, 36) if i == chosen else MUTED, "center", bold=i == chosen)

    def _draw_row(self, target: pygame.Surface, mission: Mission) -> None:
        rect = Rect(40, 84 + (mission.number - 1) * 81, 340, 73)
        is_chosen, is_open = mission is self.mission, self.app.log.is_open(mission)
        draw_panel(target, rect, 240 if is_chosen else 150)
        if is_chosen:
            pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
        draw_text(target, str(mission.number), (rect.x + 30, rect.centery), 34, GOLD if is_open else MUTED, "center", bold=True, italic=True)
        draw_text(target, mission.title, (rect.x + 58, rect.y + 12), fitting_size(mission.title, 21, 268, True), INK if is_open else MUTED, bold=True)
        has_won = mission.key in self.app.log.stars
        level = f"  ({HANDICAPS[self.app.log.best.get(mission.key, 0)].name})" if has_won else ""
        draw_text(target, mission.kind + level, (rect.x + 58, rect.y + 41), fitting_size(mission.kind + level, 16, 205), MUTED)
        if is_open:
            draw_stars(target, (rect.right - 64, rect.y + 51), self.app.log.stars.get(mission.key, 0), 9)
        else:    # a padlock
            x, y = rect.right - 28, rect.y + 51
            pygame.draw.arc(target, MUTED, (x - 7, y - 14, 14, 18), 0, 3.15, 3)
            pygame.draw.rect(target, MUTED, (x - 9, y - 5, 18, 13), border_radius=3)

    def _draw_mission(self, target: pygame.Surface) -> None:
        mission, rect = self.mission, Rect(396, 84, 452, 568)
        draw_panel(target, rect, 225)
        x, y = rect.x + 22, rect.y + 16
        draw_text(target, f"Mission {mission.number}: {mission.kind}", (x, y), 18, GOLD, bold=True)
        draw_text(target, mission.title, (x, y + 24), fitting_size(mission.title, 32, 408, True), INK, bold=True, italic=True)
        draw_text(target, f"{mission.date}, {mission.clock}", (x, y + 66), 17, INK)
        draw_text(target, mission.place, (x, y + 88), 17, MUTED)
        y += 122
        for line in wrapped(mission.story, 17, 408):
            draw_text(target, line, (x, y), 17, INK)
            y += 22
        y += 12
        draw_text(target, "Main objective", (x, y), 17, GOLD, bold=True)
        y += 25
        for line in wrapped(mission.goal.text, 18, 396):
            draw_text(target, line, (x + 12, y), 18, INK, bold=True)
            y += 22
        y += 8
        draw_text(target, "Optional: one more star each", (x, y), 17, GOLD, bold=True)
        y += 25
        for goal in mission.extras:
            for line in wrapped(goal.text, 17, 396):
                draw_text(target, line, (x + 12, y), 17, INK)
                y += 21
            y += 3
        has_won = mission.key in self.app.log.stars
        y = rect.bottom - 62
        draw_text(target, "Your reward" if not has_won else "Reward, already yours", (x, y), 17, GOLD, bold=True)
        draw_text(target, PLANES[mission.reward].name, (x, y + 24), 19, INK, bold=True)

    def _draw_plane(self, target: pygame.Surface) -> None:
        rect, mission, keys = Rect(864, 84, 376, 568), self.mission, self.planes
        plane = PLANES[keys[self.plane]]
        draw_panel(target, rect, 225)
        x = rect.x + 22
        draw_text(target, "Your aircraft", (x, rect.y + 16), 18, GOLD, bold=True)
        draw_text(target, f"{self.plane + 1} of {len(keys)}", (rect.right - 22, rect.y + 17), 16, MUTED, "topright")
        target.blit(plane_portrait(self.app.stage, plane.key, (340, 200), mission.yellow_noses), (rect.x + 18, rect.y + 42))
        if len(keys) > 1:
            for way, ax in ((-1, rect.x + 16), (1, rect.right - 16)):
                pygame.draw.polygon(target, GOLD, ((ax - way * 6, rect.y + 130), (ax - way * 6, rect.y + 154), (ax + way * 8, rect.y + 142)))
        y = rect.y + 248
        draw_text(target, plane.name, (x, y), fitting_size(plane.name, 23, 332, True), INK, bold=True)
        draw_text(target, plane.note, (x, y + 31), fitting_size(plane.note, 16, 332), MUTED)
        draw_bars(target, plane.key, x, y + 64, 332)
        y += 190
        guns = "   ".join(f"{gun.count} × {gun.name}" for gun in plane.guns)
        draw_text(target, guns, (x, y), fitting_size(guns, 15, 332), INK)
        if plane.key == mission.plane:
            text, color = f"Flown that day by {mission.unit}", GOLD
        elif plane.since > mission.year:
            text, color = f"In service only from {plane.since}, just for fun", (255, 160, 90)
        else:
            text, color = f"Not the aircraft of {mission.unit}", MUTED
        for line in wrapped(text, 16, 332):
            y += 24
            draw_text(target, line, (x, y), 16, color)
        if mission.load[0]:
            y += 24
            draw_text(target, f"Carries {mission.load[1]} {mission.load[0]}s", (x, y), 16, INK)
        if not self.app.log.is_open(mission):
            draw_text(target, "Win the mission before it first", (rect.centerx, rect.bottom - 30), 17, (255, 128, 112), "center", bold=True)
