"""The title with a battle going on behind it, and the choice of the campaign."""
from __future__ import annotations

import gc

import pygame
from pygame import Rect

from ..flight import Battle
from ..flight.school import lessons_of
from ..history import CAMPAIGNS, MISSIONS, PLANES, Side
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size
from ..view.camera import FilmCamera
from ..view.chart import ground_of
from ..view.world import World
from .base import Scene
from .parts import GOLD, draw_stars, headline, plane_portrait


class TitleScene(Scene):
    WARM_UP = 22.0    # seconds that the battle behind has been going on already
    SHOWN = [mission for mission in MISSIONS if mission.key in ("raf-1", "raf-2", "raf-3", "lw-3", "lw-7", "raf-5")]
    SIDES = tuple(Side)
    NAMES = {Side.RAF: "Royal Air Force", Side.LUFTWAFFE: "Luftwaffe"}

    def __init__(self, app, side: Side = Side.RAF) -> None:
        super().__init__(app)
        self.side = side
        self.is_school = False     # the bar below the campaigns is chosen
        self._start(0)

    def _start(self, index: int) -> None:
        self._battle = self._world = self._camera = None
        gc.collect()    # the battle before
        mission = self.SHOWN[index]
        ground = ground_of(*mission.target)
        self._index = index
        self._battle = Battle(mission, is_land=ground.is_land, is_demo=True)
        for _ in range(int(self.WARM_UP * 20)):
            self._battle.update(0.05)
        self._world = World(self._battle, self.app.stage, ground)
        self._camera = FilmCamera(self._battle)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a, pygame.K_RIGHT, pygame.K_d):
                self.side = self.side.enemy
            elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                self.is_school = not self.is_school
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                from .campaign import CampaignScene
                from .school import SchoolScene
                self.app.scenes.push((SchoolScene if self.is_school else CampaignScene)(self.app, self.side))
            elif event.key == pygame.K_ESCAPE:
                self.app.quit()

    def update(self, dt: float) -> None:
        if self._battle.is_finished or self._battle.time > 220:
            self._start((self._index + 1) % len(self.SHOWN))
        self._battle.update(dt)
        self._camera.update(dt)
        self._world.update(dt, self._camera.eye.place)

    def draw(self, target: pygame.Surface) -> None:
        self._world.draw(self._camera.eye)
        logo = headline("SKY & GLORY", 128)
        target.blit(logo, logo.get_rect(center=(640, 130)))
        draw_text(target, "Air battles over the Channel, 1940 to 1944", (640, 222), 26, INK, "center", italic=True, shadow=True)
        for i, side in enumerate(self.SIDES):
            self._draw_card(target, side, Rect(60 + i * 590, 366, 570, 200))
        self._draw_school(target, Rect(60, 578, 1160, 60))
        draw_panel(target, Rect(60, 650, 1160, 44), 175)
        hint = self.app.pads.hint("Arrow keys: choose     Enter: go     F11: full screen     M: sound     Esc: quit", "D-pad: choose     {A}: go     {B}: quit")
        draw_text(target, hint, (80, 662), 17, INK)
        log = self.app.log
        draw_text(target, f"Your log: {log.sorties} sorties, {log.total} shot down", (1200, 662), 17, GOLD, "topright", bold=True)

    def _draw_school(self, target: pygame.Surface, rect: Rect) -> None:
        log, count = self.app.log, len(lessons_of(self.side))
        done = len(log.lessons_of(self.side))
        draw_panel(target, rect, 232 if self.is_school else 160)
        if self.is_school:
            pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
        draw_text(target, "Flight school", (rect.x + 24, rect.centery), 28, INK, "midleft", bold=True, italic=True)
        text = "New here? Learn to fly and to fight, step by step" if not log.lessons else "Turning, shooting, dogfights: practise any lesson"
        draw_text(target, text, (rect.x + 236, rect.centery), 19, GOLD if not log.lessons else MUTED, "midleft", bold=not log.lessons)
        draw_text(target, f"{done} of {count} lessons", (rect.right - 24, rect.centery), 19, INK, "midright")

    def _draw_card(self, target: pygame.Surface, side: Side, rect: Rect) -> None:
        log, missions, is_chosen = self.app.log, CAMPAIGNS[side], side is self.side and not self.is_school
        best = log.planes(side)[-1]
        draw_panel(target, rect, 232 if is_chosen else 160)
        target.blit(plane_portrait(self.app.stage, best, (290, 160)), (rect.right - 296, rect.y + 6))
        if is_chosen:
            pygame.draw.rect(target, GOLD, rect, 3, border_radius=10)
        x = rect.x + 24
        draw_text(target, "Campaign", (x, rect.y + 18), 17, GOLD, bold=True)
        draw_text(target, self.NAMES[side], (x, rect.y + 40), 32, INK, bold=True, italic=True)
        won = sum(mission.key in log.stars for mission in missions)
        draw_text(target, f"{won} of {len(missions)} missions", (x, rect.y + 92), 19, INK)
        draw_stars(target, (x + 10, rect.y + 134), 1, 10, 1)
        draw_text(target, f"{log.stars_of(side)} of {3 * len(missions)} stars", (x + 28, rect.y + 122), 19, INK)
        name = f"Your best aircraft: {PLANES[best].name}"
        draw_text(target, name, (x, rect.y + 164), fitting_size(name, 17, 522), MUTED)
