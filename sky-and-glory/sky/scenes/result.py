"""How a mission went: the objectives, the stars, the reward, and how it went in history."""
from __future__ import annotations

from collections import Counter

import pygame
from pygame import Rect

from ..audio import Cue
from ..flight import Battle, Result, State
from ..history import CAMPAIGNS, PLANES, Side
from ..ui import INK, MUTED, draw_panel, draw_text, fitting_size
from ..view.goals import BAD, GOOD, draw_state
from .base import Scene
from .parts import GOLD, headline, plane_portrait, star_points, wrapped


class ResultScene(Scene):
    pad_keys = {**Scene.pad_keys, pygame.CONTROLLER_BUTTON_X: pygame.K_r}

    def __init__(self, app, battle: Battle, plane: str, stars: int, is_new: bool) -> None:
        super().__init__(app)
        self.battle, self.mission, self.stars, self.is_new = battle, battle.mission, stars, is_new
        self._plane = plane
        self._age, self._rang = 0.0, 0
        self._counts = Counter(battle.kills).most_common(5)

    @property
    def _next(self) -> int | None:
        """The number of the mission after a victory."""
        return self.mission.number + 1 if self.stars and self.mission.number < len(CAMPAIGNS[self.mission.side]) else None

    def update(self, dt: float) -> None:
        self._age += dt
        if self._rang < self.stars and self._age > 0.7 + self._rang * 0.45:
            self._rang += 1
            self.app.audio.play(Cue.CONFIRM)

    def handle(self, event: pygame.event.Event) -> None:
        if self._age < 0.8 or event.type != pygame.KEYDOWN:
            return    # whoever is still firing should not skip this
        if event.key == pygame.K_r:
            from .fly import FlyScene
            self.app.scenes.reset(FlyScene(self.app, self.mission, self._plane))
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
            from .campaign import CampaignScene
            goes_on = event.key != pygame.K_ESCAPE and self._next
            self.app.scenes.reset(CampaignScene(self.app, self.mission.side, self._next if goes_on else self.mission.number))

    def draw(self, target: pygame.Surface) -> None:
        battle, mission = self.battle, self.mission
        target.fill((24, 40, 66, 255))
        target.blit(headline("Mission accomplished" if self.stars else "Mission failed", 54), (34, 8))
        draw_text(target, f"Mission {mission.number}: {mission.title}", (1240, 22), 22, INK, "topright", bold=True, italic=True)
        draw_text(target, f"{mission.date}, flown as {battle.handicap.name}", (1240, 50), 17, MUTED, "topright")
        self._draw_goals(target)
        self._draw_numbers(target)
        self._draw_reward(target)
        self._draw_history(target)
        draw_panel(target, Rect(40, 664, 1200, 40), 175)
        first = "next mission" if self._next else "missions"
        draw_text(target, self.app.pads.hint(f"Enter: {first}     R: fly again     Esc: all missions", f"{{A}}: {first}     {{X}}: fly again     {{B}}: all missions"), (640, 684), 17, INK, "center")

    def _draw_goals(self, target: pygame.Surface) -> None:
        rect = Rect(40, 84, 590, 256)
        draw_panel(target, rect, 225)
        for i in range(3):
            grown = min(1.0, max(0.0, (self._age - 0.7 - i * 0.45) * 5))
            x, y = rect.x + 62 + i * 82, rect.y + 48
            pygame.draw.polygon(target, (92, 102, 116), star_points(x, y, 30), 3)
            if i < self.stars and grown:
                pygame.draw.polygon(target, GOLD, star_points(x, y, 34 * grown * (1.3 - 0.3 * grown)))
        if self.battle.result is Result.DOWN:
            draw_text(target, "All your aircraft were lost", (rect.right - 22, rect.y + 36), 18, BAD, "topright", bold=True)
        y = rect.y + 96
        for objective in self.battle.objectives:
            draw_state(target, (rect.x + 34, y + 12), objective.state, 10)
            is_done = objective.state is State.DONE
            text = objective.goal.text
            draw_text(target, text, (rect.x + 58, y), fitting_size(text, 19 if objective.is_main else 18, 420, objective.is_main), INK if is_done else MUTED, bold=objective.is_main)
            draw_text(target, "Main objective" if objective.is_main else "Optional", (rect.x + 58, y + 24), 14, GOLD)
            draw_text(target, objective.progress.split("  ")[0] or ("Done" if is_done else "Failed"), (rect.right - 22, y + 2), 18, GOOD if is_done else BAD, "topright", bold=True)
            y += 52

    def _draw_numbers(self, target: pygame.Surface) -> None:
        battle, rect = self.battle, Rect(40, 352, 590, 300)
        draw_panel(target, rect, 225)
        accuracy = 100 * battle.hits / battle.shots if battle.shots else 0
        rows = [("You shot down", str(len(battle.kills))), ("Hits", f"{accuracy:.0f} %"), ("Time in the air", f"{int(battle.time) // 60}:{int(battle.time) % 60:02}"),
                ("RAF aircraft lost", str(battle.losses[Side.RAF])), ("Luftwaffe aircraft lost", str(battle.losses[Side.LUFTWAFFE]))]
        wrecks = sum(not site.is_flying for site in battle.sites)
        if self.mission.goal.kind == "destroy":
            rows.insert(1, ("Ground targets destroyed" if self.mission.kind != "Bombing" else "Ships sunk", str(wrecks)))
        for i, (label, value) in enumerate(rows):
            y = rect.y + 14 + i * 27
            draw_text(target, label, (rect.x + 22, y), 18, MUTED)
            draw_text(target, value, (rect.x + 306, y - 2), 21, INK, "topright", bold=True)
        draw_text(target, "Your victories", (rect.x + 340, rect.y + 14), 18, GOLD, bold=True)
        if not self._counts:
            draw_text(target, "None this time", (rect.x + 340, rect.y + 41), 17, MUTED)
        for i, (key, count) in enumerate(self._counts):
            name = f"{count} × {PLANES[key].name}"
            draw_text(target, name, (rect.x + 340, rect.y + 41 + i * 25), fitting_size(name, 17, 232), INK)
        for i, (key, _) in enumerate(self._counts[:3]):
            target.blit(plane_portrait(self.app.stage, key, (180, 110), self.mission.yellow_noses), (rect.x + 14 + i * 190, rect.y + 184))

    def _draw_reward(self, target: pygame.Surface) -> None:
        rect, plane = Rect(650, 84, 590, 256), PLANES[self.mission.reward]
        draw_panel(target, rect, 225)
        if self.is_new:
            glow = abs((self._age * 0.8) % 2 - 1)
            pygame.draw.rect(target, tuple(int(a + (b - a) * glow) for a, b in zip((150, 120, 40), GOLD)), rect, 3, border_radius=10)
        head = "New aircraft!" if self.is_new else "Your reward" if self.stars else "Waiting for you"
        target.blit(plane_portrait(self.app.stage, plane.key, (350, 220)), (rect.right - 362, rect.y + 4))
        if not self.stars and self.mission.reward not in self.app.log.planes(self.mission.side):
            veil = pygame.Surface((350, 220), pygame.SRCALPHA)
            veil.fill((22, 26, 32, 150))
            target.blit(veil, (rect.right - 362, rect.y + 4))
        draw_text(target, head, (rect.x + 22, rect.y + 18), 26, GOLD, bold=True, italic=True)
        for i, line in enumerate(wrapped(plane.note, 17, 200)):
            draw_text(target, line, (rect.x + 22, rect.y + 62 + i * 22), 17, MUTED)
        draw_text(target, plane.name, (rect.x + 22, rect.bottom - 42), fitting_size(plane.name, 24, 546, True), INK, bold=True)
        if not self.stars:
            draw_text(target, "Reach the main objective to get it", (rect.x + 22, rect.bottom - 68), 16, MUTED)

    def _draw_history(self, target: pygame.Surface) -> None:
        rect = Rect(650, 352, 590, 300)
        draw_panel(target, rect, 225)
        draw_text(target, "What really happened", (rect.x + 22, rect.y + 14), 22, GOLD, bold=True, italic=True)
        y = rect.y + 48
        for line in wrapped(self.mission.outcome, 17, 546):
            draw_text(target, line, (rect.x + 22, y), 17, INK)
            y += 23
        draw_text(target, "Numbers and objectives in the game are simplified.", (rect.x + 22, rect.bottom - 26), 14, MUTED)
