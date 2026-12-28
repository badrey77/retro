"""The large map. The battle waits while it is open."""
from __future__ import annotations

import pygame
from pygame import Rect

from ..flight import Battle
from ..gamepad import X
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size
from ..view.map import ENEMY, FRIEND, LargeMap, course, draw_craft, draw_goal, draw_site, far, wind
from .base import Scene
from .parts import GOLD, headline


class MapScene(Scene):
    is_overlay = True
    pad_keys = {**Scene.pad_keys, X: pygame.K_h}

    def __init__(self, app, battle: Battle, small, sees: float) -> None:
        super().__init__(app)
        self._small, self.map = small, LargeMap(battle, sees)
        app.audio.silence()

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_n, pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER):
                self.app.scenes.pop()
            elif event.key == pygame.K_h:
                self.app.log.shows_map = self._small.toggle()

    def draw(self, target: pygame.Surface) -> None:
        target.fill((10, 16, 28, 150))
        draw_panel(target, Rect(60, 30, 1160, 660), 245)
        target.blit(self.map.image, (80, 50))
        pygame.draw.rect(target, INK, (80, 50, LargeMap.PIXELS, LargeMap.PIXELS), 2)
        battle, x = self.map.battle, 730
        target.blit(headline("Map", 56), (x, 44))
        draw_text(target, battle.mission.place, (x, 114), fitting_size(battle.mission.place, 18, 470), MUTED)
        draw_text(target, "North is at the top", (x, 140), 18, INK, bold=True)
        heading, (distance, way), turn = course(battle.player.forward), self.map.to_goal, self.map.turn
        name = battle.mission.target_name.removeprefix("the ")
        side = "straight ahead" if abs(turn) < 5 else f"turn {'right' if turn > 0 else 'left'} by {abs(turn):.0f}°"
        rows = (("You are", self.map.whereabouts), ("You fly", f"{wind(heading)}, {round(heading) % 360:03}°"),
                (name[0].upper() + name[1:], f"{far(distance, battle.player.side)}, {wind(way)}, {round(way) % 360:03}°"), ("To get there", side))
        for i, (label, text) in enumerate(rows):
            y = 186 + i * 52
            draw_text(target, label, (x, y), 15, MUTED)
            draw_text(target, text, (x, y + 18), fitting_size(text, 22, 470, True), GOLD if i == 3 else INK, bold=True)
        north = pygame.Vector3(1, 0, 0)
        signs = ((lambda a, b: draw_craft(target, a, b, north, 13, GOLD), "you"), (lambda a, b: draw_goal(target, a, b, 9), "where the mission leads"),
                 (lambda a, b: draw_craft(target, a, b, north, 9, FRIEND), "our aircraft"), (lambda a, b: draw_craft(target, a, b, north, 9, ENEMY), "enemies: fighters only when near"),
                 (lambda a, b: draw_site(target, a, b, 5, ENEMY), "enemy ships, buildings and guns"), (lambda a, b: pygame.draw.circle(target, (120, 165, 230), (a, b), 6, 2), "airfield"))
        for i, (sign, text) in enumerate(signs):
            y = 424 + i * 30
            sign(x + 14, y)
            draw_text(target, text, (x + 42, y), 17, INK, "midleft")
        hint = self.app.pads.hint(f"N: back to the battle     H: small map {'off' if self._small.is_open else 'on'}", f"{{B}}: back to the battle     {{X}}: small map {'off' if self._small.is_open else 'on'}")
        draw_text(target, hint, (x, 640), 17, GOLD, bold=True)
