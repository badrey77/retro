"""The displays during a battle."""
from __future__ import annotations

import math

import pygame
from pygame import Rect, Surface, Vector3

from ..config import FEET, KMH, MPH
from ..flight import Aircraft, Battle, GoalEvent, MessageEvent, Objective, Site, State, lead
from ..history import Side
from ..ui import INK, MUTED, PANEL, draw_panel, draw_text, fitting_size
from .goals import GoalWindow
from .map import NORTH, MiniMap
from .stage import Eye

ENEMY, FRIEND, GOLD = (255, 104, 84), (120, 210, 255), (255, 214, 72)
LINES = (150, 255, 190)
GOOD, BAD = (130, 224, 140), (255, 112, 92)


class Hud:
    SEES = 7000.0
    MESSAGES_FROM = 128

    def __init__(self, battle: Battle, shows_goals: bool = True, shows_map: bool = True) -> None:
        self._battle = battle
        self.goals = GoalWindow(battle, shows_goals)
        self.map = MiniMap(battle, shows_map)
        self.keys = {"goals": "O", "load": "B", "leave": "Enter", "home": "G", "map": "N"}
        self.target: Aircraft | Site | None = None
        self._messages: list[list] = []
        self._hit_mark = 0.0
        self._last_hits = 0
        self._red = 0.0
        self._last_health = 1.0
        battle.events.subscribe(MessageEvent, self._on_message)
        battle.events.subscribe(GoalEvent, self._on_goal)

    def _on_message(self, event: MessageEvent) -> None:
        self._messages = [m for m in self._messages if m[0] != event.text][-3:] + [[event.text, event.is_good, 5.0]]

    def _on_goal(self, event: GoalEvent) -> None:
        self.goals.flash(event.objective)
        if not event.objective.is_main:
            is_done = event.objective.state is State.DONE
            self._on_message(MessageEvent(f"Optional objective {'done' if is_done else 'failed'}: {event.objective.goal.text}", is_done))

    def _sites(self) -> list[Site]:
        player = self._battle.player
        return [s for s in self._battle.sites if s.side is not player.side and s.is_flying and s.kind_name != "capital" and s.place.distance_to(player.place) < self.SEES]

    def _enemies(self) -> list[Aircraft | Site]:
        player, goal = self._battle.player, self._battle.mission.goal
        if goal.kind == "destroy":
            wanted = [s for s in self._sites() if goal.what in ("any", s.kind_name)]
            if self.target:    # the key changes between the ground and the air
                return self._airborne() + self._sites()
            return wanted or self._airborne()
        return self._airborne()

    def _airborne(self) -> list[Aircraft]:
        player = self._battle.player
        return [a for a in self._battle.flying(player.side.enemy) if a.place.distance_to(player.place) < self.SEES]

    def next_target(self) -> None:
        """The one nearest to the middle of the view that is not the present one."""
        player = self._battle.player
        others = [a for a in self._enemies() if a is not self.target]
        if others:
            def cost(a: Aircraft) -> float:
                way = a.place - player.place
                return way.length() * (1.6 - way.normalize().dot(player.forward))
            self.target = min(others, key=cost)

    def update(self, dt: float) -> None:
        battle, player = self._battle, self._battle.player
        if self.target and self.target.side is player.side:
            self.target = None
        if self.target and not (self.target.is_flying and self.target.place.distance_to(player.place) < self.SEES):
            self.target = None
        if not self.target:
            self.next_target()
        for message in self._messages:
            message[2] -= dt
        self._messages = [m for m in self._messages if m[2] > 0]
        self._hit_mark = 0.14 if battle.hits > self._last_hits else max(0.0, self._hit_mark - dt)
        self._last_hits = battle.hits
        self.goals.update(dt)
        self._red = min(1.0, self._red + (self._last_health - player.condition) * 5) if player.condition < self._last_health else max(0.0, self._red - dt * 1.6)
        self._last_health = player.condition

    def draw(self, target: Surface, eye: Eye, is_looking: bool, cloud: float, is_in_cockpit: bool = False) -> None:
        battle, player = self._battle, self._battle.player
        if cloud > 0:
            target.fill((*(236, 240, 243), int(215 * cloud)))
        if self._red > 0.02:
            self._draw_red(target)
        if player.is_flying:
            if not is_looking and not is_in_cockpit:
                self._draw_horizon(target, eye)
            self._draw_marks(target, eye)
            self._draw_place(target, eye)
            self._draw_impact(target, eye)
            self._draw_sights(target, eye)
            if is_in_cockpit:
                self._draw_readout(target)
            else:
                self._draw_tapes(target)
        self._draw_instruments(target)
        self._draw_mission(target)
        if player.is_flying:
            self.map.draw(target, self.keys["map"], self.SEES, self.target)
        self._draw_messages(target)

    def _draw_red(self, target: Surface) -> None:
        for i in range(5):
            pygame.draw.rect(target, (220, 40, 30, int(self._red * (150 - i * 28))), Rect(i * 12, i * 12, 1280 - i * 24, 720 - i * 24), 12)

    # --- in the sky ---

    def _draw_marks(self, target: Surface, eye: Eye) -> None:
        size, player = target.get_size(), self._battle.player
        for craft in self._battle.aircraft:
            if craft is player or not craft.is_flying:
                continue
            distance = craft.place.distance_to(player.place)
            is_enemy = craft.side is not player.side
            if distance > (self.SEES if is_enemy else 1800) or craft is self.target:
                continue
            x, y, depth = eye.project(craft.place, size)
            if depth > 5 and 0 < x < size[0] and 0 < y < size[1]:
                r = 5 if is_enemy else 3
                y -= max(12, 9000 / depth * 0.5)
                if is_enemy and craft.plane.is_bomber:
                    pygame.draw.rect(target, (*ENEMY, 220), (x - 5, y - 5, 10, 10), 2)
                else:
                    pygame.draw.polygon(target, (*(ENEMY if is_enemy else FRIEND), 220), ((x - r, y - r), (x + r, y - r), (x, y + r)))
        for site in self._sites():
            x, y, depth = eye.project(site.middle, size)
            if site is not self.target and depth > 5 and 0 < x < size[0] and 0 < y < size[1]:
                pygame.draw.rect(target, (*ENEMY, 200), (x - 5, y - 5, 10, 10), 2)
        if self.target:
            self._draw_target(target, eye, size)

    def _draw_target(self, target: Surface, eye: Eye, size: tuple[int, int]) -> None:
        battle, player, craft = self._battle, self._battle.player, self.target
        distance, name = craft.place.distance_to(player.place), battle.short(craft)
        name = name[0].upper() + name[1:]
        is_site = isinstance(craft, Site)
        x, y, depth = eye.project(craft.middle if is_site else craft.place, size)
        wide = craft.kind.radius * 1.5 if is_site else craft.plane.span
        far = f"{distance * 1.09361:,.0f} yd".replace(",", " ") if player.side is Side.RAF else f"{distance:,.0f} m".replace(",", " ")
        if depth > 5 and 30 < x < size[0] - 30 and 60 < y < size[1] - 40:
            r = max(15, min(90, wide * 0.62 * size[1] / 1.1 / depth))
            for sx in (-1, 1):
                for sy in (-1, 1):
                    pygame.draw.lines(target, ENEMY, False, ((x + sx * r, y + sy * r * 0.5), (x + sx * r, y + sy * r), (x + sx * r * 0.5, y + sy * r)), 2)
            draw_text(target, name, (x, y - r - 20), 17, ENEMY, "midtop", bold=True, shadow=True)
            draw_text(target, far, (x, y + r + 3), 15, INK, "midtop", shadow=True)
            pygame.draw.rect(target, (20, 24, 30, 170), (x - 22, y + r + 22, 44, 5))
            pygame.draw.rect(target, ENEMY, (x - 22, y + r + 22, 44 * craft.condition, 5))
        else:
            dx, dy = x - size[0] / 2, y - size[1] / 2
            if depth < 0:
                dx, dy = -dx, -dy
                if abs(dx) < 1 and abs(dy) < 1:
                    dy = 1
            angle = math.atan2(dy, dx)
            px, py = size[0] / 2 + math.cos(angle) * 205, size[1] / 2 + math.sin(angle) * 175
            tip = [(px + math.cos(angle + a) * r, py + math.sin(angle + a) * r) for a, r in ((0, 18), (2.5, 14), (-2.5, 14))]
            pygame.draw.polygon(target, ENEMY, tip)
            draw_text(target, f"{name}  {far}", (px, py + 18), 15, INK, "midtop", shadow=True)
        if distance < 900 and player.plane.guns and not (is_site and player.load_left):    # aim here to hit
            gun = player.plane.guns[0]
            point = lead(player, craft, gun.muzzle)
            px, py, pd = eye.project(point, size)
            if pd > 5:
                pygame.draw.circle(target, GOLD, (px, py), 9, 2)
                pygame.draw.circle(target, GOLD, (px, py), 2)

    def _draw_sights(self, target: Surface, eye: Eye) -> None:
        size, player = target.get_size(), self._battle.player
        x, y, depth = eye.project(player.place + player.forward * 420, size)
        if depth > 5:
            color = (255, 90, 70) if self._hit_mark else (255, 255, 255)
            pygame.draw.circle(target, (*color, 235), (x, y), 21, 2)
            for dx, dy in ((1, 0), (-1, 0), (0, 1)):
                pygame.draw.line(target, (*color, 235), (x + dx * 14, y + dy * 14), (x + dx * 28, y + dy * 28), 2)
            pygame.draw.circle(target, (*color, 235), (x, y), 2)
            if self._hit_mark:
                for dx, dy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                    pygame.draw.line(target, (255, 236, 200), (x + dx * 7, y + dy * 7), (x + dx * 14, y + dy * 14), 3)

    def _draw_place(self, target: Surface, eye: Eye) -> None:
        """Where the mission leads: a coast or a target that is still far."""
        battle, player, size = self._battle, self._battle.player, target.get_size()
        kind = battle.mission.goal.kind
        if battle.is_over or kind not in ("reach", "destroy"):
            return
        if kind == "reach":
            left = battle.distance_left
            spot = player.place + battle.raid_way * left
            spot.y = min(player.place.y, 60.0)
        else:
            spot, left = Vector3(battle.target), math.hypot(player.place.x - battle.target.x, player.place.z - battle.target.z)
            if left < 5500:
                return
        x, y, depth = eye.project(spot, size)
        if depth < 5 or not 60 < x < size[0] - 60:
            return
        y = max(130, min(size[1] - 170, y))
        pygame.draw.polygon(target, GOLD, ((x, y - 8), (x + 8, y), (x, y + 8), (x - 8, y)), 3)
        name = battle.mission.target_name.removeprefix("the ")
        draw_text(target, f"{name[0].upper()}{name[1:]}  {self._far(left)}", (x, y + 12), 16, GOLD, "midtop", bold=True, shadow=True)

    def _far(self, metres: float) -> str:
        return f"{metres / 1609.34:.1f} mi" if self._battle.player.side is Side.RAF else f"{metres / 1000:.1f} km"

    def _draw_impact(self, target: Surface, eye: Eye) -> None:
        """Where a bomb or a rocket would land now."""
        battle, player, size = self._battle, self._battle.player, target.get_size()
        if not player.load_left or player.place.y > 2500:
            return
        spot = battle.impact(player)
        distance = spot.distance_to(player.place)
        x, y, depth = eye.project(spot, size)
        if depth < 5 or distance > 4000:
            return
        is_on = any(s.side is not player.side and s.is_flying and math.hypot(s.place.x - spot.x, s.place.z - spot.z) < s.kind.radius + 12 for s in battle.sites)
        color = GOOD if is_on else (255, 160, 50)
        pygame.draw.circle(target, color, (x, y), 15, 3)
        pygame.draw.line(target, color, (x - 24, y), (x - 9, y), 3)
        pygame.draw.line(target, color, (x + 9, y), (x + 24, y), 3)
        if is_on:
            draw_text(target, f"{self.keys['load']}!", (x, y - 40), 22, color, "midtop", bold=True, shadow=True)

    # --- flight displays, next to the sight ---

    def _draw_horizon(self, target: Surface, eye: Eye) -> None:
        """Lines for every ten degrees up and down, where they really are in the sky."""
        player, size = self._battle.player, target.get_size()
        heading = math.atan2(player.forward.z, player.forward.x)
        nearest = round(math.degrees(player.rise) / 10) * 10
        for degrees in range(max(-80, nearest - 20), min(80, nearest + 20) + 1, 10):
            rise = math.radians(degrees)
            ends = []
            for aside in (-0.20, -0.075, 0.075, 0.20) if degrees == 0 else (-0.13, -0.075, 0.075, 0.13):
                turn = heading + aside / max(0.3, math.cos(rise))
                way = Vector3(math.cos(rise) * math.cos(turn), math.sin(rise), math.cos(rise) * math.sin(turn))
                ends.append(eye.project(eye.place + way * 1000, size))
            if any(depth < 100 for _, _, depth in ends):
                continue
            color = (*LINES, 210 if degrees == 0 else 130)
            for a, b in ((0, 1), (2, 3)):
                pygame.draw.line(target, color, ends[a][:2], ends[b][:2], 3 if degrees == 0 else 2)
            if degrees:
                draw_text(target, f"{degrees:+d}", (ends[3][0] + 8, ends[3][1]), 14, LINES, "midleft", shadow=True)

    def _draw_readout(self, target: Surface) -> None:
        """The dials in the cockpit show the rest."""
        player, is_raf = self._battle.player, self._battle.player.side is Side.RAF
        speed = f"{player.speed * (MPH if is_raf else KMH):.0f} {'mph' if is_raf else 'km/h'}"
        height = f"{player.place.y * (FEET if is_raf else 1):,.0f} {'ft' if is_raf else 'm'}".replace(",", " ")
        draw_panel(target, Rect(24, 596, 330, 36), 175)
        draw_text(target, speed, (40, 603), 19, BAD if player.speed < player.plane.stall * 1.5 else INK, bold=True)
        draw_text(target, height, (338, 603), 19, BAD if player.place.y < 250 else INK, "topright", bold=True)

    def _draw_tapes(self, target: Surface) -> None:
        player = self._battle.player
        is_raf = player.side is Side.RAF
        speed, height = (player.speed * MPH, player.place.y * FEET) if is_raf else (player.speed * KMH, player.place.y)
        self._draw_tape(target, 372, -1, speed, 50 if is_raf else 100, 10 if is_raf else 20, "SPEED", "mph" if is_raf else "km/h", player.speed < player.plane.stall * 1.5)
        self._draw_tape(target, 908, 1, height, 500 if is_raf else 200, 100 if is_raf else 40, "ALTITUDE", "ft" if is_raf else "m", player.place.y < 250)
        rate = round(player.velocity.y * FEET * 6) * 10 if is_raf else round(player.velocity.y)
        climb = f"{rate:+,} {'ft/min' if is_raf else 'm/s'}" if rate else "level"
        draw_text(target, "CLIMB", (924, 482), 13, MUTED, shadow=True)
        draw_text(target, climb.replace(",", " "), (924, 497), 18, INK, bold=True, shadow=True)
        draw_text(target, "LOAD", (356, 482), 13, MUTED, "topright", shadow=True)
        draw_text(target, f"{player.load:.1f} g", (356, 497), 18, GOLD if player.load > 5 else INK, "topright", bold=True, shadow=True)

    @staticmethod
    def _draw_tape(target: Surface, x: int, way: int, value: float, labelled: int, step: int, title: str, unit: str, is_bad: bool) -> None:
        """A scale that moves past a window with the exact value."""
        middle, half, dots = 360, 105, 13
        area = Surface((112, 2 * half), pygame.SRCALPHA)
        area.fill((*PANEL, 95))
        edge = 111 if way < 0 else 0
        for i in range(-9, 10):
            mark = (round(value / step) + i) * step
            y = half + (value - mark) / step * dots
            if mark < 0 or not 0 <= y < 2 * half:
                continue
            long = 14 if mark % labelled == 0 else 7
            pygame.draw.line(area, (*INK, 220), (edge, y), (edge + way * long, y), 2)
            if mark % labelled == 0 and abs(y - half) > 24:
                draw_text(area, f"{mark:,}".replace(",", " "), (edge + way * 22, y), 16, INK, "midleft" if way > 0 else "midright")
        target.blit(area, (x - 111 if way < 0 else x, middle - half))
        box = Rect(0, 0, 104, 36)
        box.midright = (x - 8, middle)
        if way > 0:
            box.midleft = (x + 8, middle)
        pygame.draw.rect(target, (12, 15, 20, 235), box, border_radius=6)
        pygame.draw.rect(target, BAD if is_bad else LINES, box, 2, border_radius=6)
        draw_text(target, f"{value:,.0f}".replace(",", " "), box.center, 26, BAD if is_bad else INK, "center", bold=True)
        draw_text(target, f"{title}  {unit}", (x - 56 if way < 0 else x + 56, middle - half - 20), 14, INK, "midtop", bold=True, shadow=True)

    # --- at the edges ---

    def _draw_instruments(self, target: Surface) -> None:
        battle, player, plane = self._battle, self._battle.player, self._battle.player.plane
        draw_panel(target, Rect(24, 638, 330, 58), 175)
        for i, (label, share, color) in enumerate((("Throttle", player.throttle, GOLD), ("Aircraft", player.condition, GOOD if player.condition > 0.6 else GOLD if player.condition > 0.32 else BAD))):
            y = 650 + i * 21
            draw_text(target, label, (40, y - 3), 15, MUTED)
            pygame.draw.rect(target, (12, 15, 20), (112, y, 226, 9), border_radius=4)
            if share > 0.01:
                pygame.draw.rect(target, color, (112, y, max(6, 226 * share), 9), border_radius=4)
        warning = "ENGINE STARVED: don't push the nose down" if player.starved else "STALLING: nose down" if player.speed < plane.stall * 1.15 else "PULL UP!" if player.is_flying and player.place.y + player.velocity.y * 4 < 60 else ""
        if warning:
            draw_text(target, warning, (640, 560), 26, BAD, "center", bold=True, shadow=True)
        has_load, rows = bool(battle.mission.load[0]), len(plane.guns) + bool(battle.mission.load[0])
        draw_panel(target, Rect(926, 696 - 30 - rows * 32 - 12, 330, 42 + rows * 32), 175)
        top = 696 - 34 - rows * 32
        draw_text(target, plane.name, (942, top), fitting_size(plane.name, 18, 230, True), INK, bold=True)
        if battle.lives:
            draw_text(target, f"{battle.lives} left", (1240, top + 1), 15, MUTED, "topright")
        for i, gun in enumerate(plane.guns):
            y, left = top + 30 + i * 32, player.rounds[i]
            draw_text(target, f"{gun.count} × {gun.name}", (942, y), 15, MUTED)
            share = left / gun.rounds / battle.handicap.ammunition
            is_free = battle.handicap.is_unlimited
            draw_text(target, "unlimited" if is_free else f"{left * gun.count:.0f}", (1240, y - 3), 17 if is_free else 21, BAD if share < 0.2 else INK, "topright", bold=True)
        if battle.can_go_home and (battle.is_short_of_ammunition or player.condition < 0.5):
            draw_text(target, f"{self.keys['home']}: fly home to rearm", (1240, top - 40), 18, GOLD, "topright", bold=True, shadow=True)
        if has_load:
            y = top + 30 + len(plane.guns) * 32
            draw_text(target, f"{'Rockets' if battle.mission.load[0] == 'rocket' else 'Bombs'}  ({self.keys['load']})", (942, y), 15, MUTED)
            draw_text(target, "unlimited" if battle.handicap.is_unlimited else str(player.load_left), (1240, y - 3), 17 if battle.handicap.is_unlimited else 21, INK if player.load_left else BAD, "topright", bold=True)

    def _draw_mission(self, target: Surface) -> None:
        self.goals.draw(target, self.keys["goals"])
        battle, mission, side = self._battle, self._battle.mission, self._battle.player.side
        draw_panel(target, Rect(24, 20, 300, 92), 175)
        draw_text(target, mission.title, (40, 26), 22, INK, bold=True, italic=True)
        draw_text(target, f"{mission.date}  {mission.clock}", (40, 54), 15, MUTED)
        draw_text(target, f"Shot down: {len(battle.kills)}", (40, 80), 18, GOLD, bold=True)
        draw_text(target, f"Mission {mission.number}", (308, 80), 15, MUTED, "topright")
        draw_panel(target, Rect(956, 20, 300, 92), 175)
        head, line, line_color, last, last_color = self._status()
        draw_text(target, head, (972, 26), 22, INK, bold=True)
        draw_text(target, line, (972, 54), 15, line_color)
        if mission.fuel:
            draw_text(target, "Fuel", (972, 82), 16, MUTED)
            share = battle.fuel_share
            pygame.draw.rect(target, (12, 15, 20), (1016, 88, 170, 9), border_radius=4)
            if share > 0.01:
                pygame.draw.rect(target, BAD if share < 0.15 else GOLD, (1016, 88, max(6, 170 * share), 9), border_radius=4)
            draw_text(target, f"{share * 100:.0f} %", (1240, 82), 16, BAD if share < 0.15 else INK, "topright", bold=True)
        else:
            draw_text(target, last, (972, 82), 16, last_color)
        self._draw_compass(target)

    def _draw_compass(self, target: Surface) -> None:
        battle = self._battle
        heading = math.degrees(math.atan2(battle.player.forward.z, battle.player.forward.x)) % 360
        north = (180 - heading) % 360 - 180    # to the right if positive
        for i in range(-4, 5):
            mark = (round(heading / 15) + i) * 15
            x = 640 + (mark - heading) * 4.2
            name = {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SW", 270: "W", 315: "NW"}.get(mark % 360)
            if name and abs(north) > 62 and (mark - heading) * north > 0 and abs(mark - heading) > 52:
                continue    # north has its place at the edge
            if name:
                draw_text(target, name, (x, 18 if name == "N" else 22), 24 if name == "N" else 18, NORTH if name == "N" else INK, "midtop", bold=True, shadow=True)
            else:
                pygame.draw.line(target, (*INK, 170), (x, 28), (x, 36), 2)
        pygame.draw.polygon(target, GOLD, ((634, 50), (646, 50), (640, 43)))
        if abs(north) > 62:    # not on the strip: point to the shorter way
            way = 1 if north > 0 else -1
            draw_text(target, "N", (640 + way * 282, 18), 24, NORTH, "midtop", bold=True, shadow=True)
            pygame.draw.polygon(target, NORTH, [(640 + way * a, b) for a, b in ((294, 25), (294, 39), (304, 32))])

    def _status(self) -> tuple[str, str, tuple, str, tuple]:
        """The three lines that matter most in this kind of mission."""
        battle, mission = self._battle, self._battle.mission
        goal, count = mission.goal, battle.main.count
        def clock(seconds: float) -> str:
            return f"{int(seconds) // 60}:{int(seconds) % 60:02}"
        if battle.has_extra_time:
            return "Mission accomplished", f"Time for the rest: {clock(battle.seconds_to_end)}", GOLD, f"{self.keys['leave']}: fly home now", INK
        time = f"Time left: {clock(battle.seconds_left)}"
        hurry = GOLD if battle.seconds_left < 45 else MUTED
        if goal.kind == "reach":
            return f"To the coast: {self._far(battle.distance_left)}", time, hurry, "", INK
        if goal.kind == "destroy":
            return f"Destroyed: {count} of {goal.number}", time, hurry, f"Target: {self._far(math.hypot(battle.player.place.x, battle.player.place.z))}", INK
        if goal.kind == "shoot":
            name = battle.name_of(goal.what)
            if name == "Flying bomb":
                return f"Flying bombs: {count} of {goal.number}", time, hurry, f"Got through: {battle.delivered}", BAD if battle.delivered else INK
            return f"{name}s down: {count} of {goal.number}", time, hurry, f"Enemies in the air: {len(battle.flying(battle.player.side.enemy))}", INK
        seconds, place = battle.seconds_to_target, mission.target_name
        when = f"over {place}!" if battle.has_bombed else f"at {place} in {clock(seconds)}"
        name = "Swordfish" if mission.target_kind == "ships" else "Bombers"
        is_bad = count > goal.number if goal.kind == "stop" else False
        is_good = count >= goal.number if goal.kind == "deliver" else False
        word = "limit" if goal.kind == "stop" else "goal"
        return f"{name}: {battle.bombers_flying}", when, GOLD if seconds < 45 else MUTED, f"Got through: {count}  ({word}: {goal.number})", BAD if is_bad else GOOD if is_good else INK

    def _draw_messages(self, target: Surface) -> None:
        for i, (text, is_good, left) in enumerate(reversed(self._messages)):
            color = INK if is_good is None else GOOD if is_good else BAD
            image = Surface((900, 30), pygame.SRCALPHA)
            draw_text(image, text, (450, 0), 22 if i == 0 else 18, color, "midtop", bold=i == 0, shadow=True)
            image.set_alpha(int(255 * min(1.0, left) * (1 - i * 0.22)))
            target.blit(image, (190, self.MESSAGES_FROM + i * 28))
