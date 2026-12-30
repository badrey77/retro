"""The screens: title, map, stage, pause and result."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface

from . import gamepad as pad
from .game import DIFFICULTIES, KEYS, WORLDS, Bot, Controls, World, build
from .ui import ACCENT, GOLD, INK, LOSS, MUTED, draw_hint, draw_panel, draw_star, draw_stars, draw_text, wrapped

if TYPE_CHECKING:
    from .app import Application

UP, DOWN, LEFT, RIGHT, ENTER, ESCAPE = pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_ESCAPE
PAD_KEYS = {pad.UP: UP, pad.DOWN: DOWN, pad.LEFT: LEFT, pad.RIGHT: RIGHT, pad.A: ENTER, pad.START: ENTER, pad.B: ESCAPE, pad.BACK: ESCAPE}
SPACE = pygame.K_SPACE
BANANA = (255, 220, 60)


def clock(seconds: float) -> str:
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


def draw_banana(target: Surface, centre, size: float, color=BANANA, edge=(60, 40, 16)) -> None:
    outer = [(centre[0] + size * math.cos(a), centre[1] - size * 0.35 + size * math.sin(a)) for a in (0.15 + i * 0.283 for i in range(11))]
    inner = [(centre[0] + size * math.cos(a), centre[1] - size * 0.35 + size * 0.45 * math.sin(a)) for a in (2.98 - i * 0.283 for i in range(11))]
    pygame.draw.polygon(target, color, outer + inner)
    pygame.draw.polygon(target, edge, outer + inner, 2)


def draw_heart(target: Surface, centre, size: float, is_full: bool) -> None:
    x, y = centre
    points = [(x + size * 0.98 * math.sin(a) ** 3, y - size * (0.80 * math.cos(a) - 0.31 * math.cos(2 * a) - 0.12 * math.cos(3 * a) - 0.06 * math.cos(4 * a))) for a in (i * math.tau / 28 for i in range(28))]
    pygame.draw.polygon(target, (255, 70, 92) if is_full else (40, 26, 40), points)
    pygame.draw.polygon(target, (70, 10, 30) if is_full else (140, 120, 140), points, 2)


class Scene:
    is_playing = False
    music = "menu"

    def __init__(self, app: "Application") -> None:
        self.app = app

    def press(self, key: int) -> None: ...

    def lose_focus(self) -> None: ...

    def update(self, dt: float) -> None: ...

    def draw(self, target: Surface) -> None: ...


class Demo:
    """The machine plays a stage behind the menu."""

    def __init__(self, app: "Application", key: str) -> None:
        self.app, self.key = app, key
        self._begin()

    def _begin(self) -> None:
        self._world = World(build(self.key), is_god=True)
        self._bot = Bot(self._world)
        self._rest = 0.0
        self.app.show.begin(self._world)

    def update(self, dt: float) -> None:
        world, show = self._world, self.app.show
        world.update(dt, self._bot.think())
        for event in world.events:
            show.tell(event)
        world.events.clear()
        show.update(dt)
        self._rest += dt if world.is_done else 0
        if self._rest > 4 or world.time > 150:
            self._begin()

    def show(self, dim: float) -> None:
        self.app.show.draw()
        self.app.stage.dim = dim


class ListScene(Scene):
    """Rows, one of them chosen."""

    def __init__(self, app: "Application") -> None:
        super().__init__(app)
        self.row = 0

    def rows(self) -> list[str]: ...

    def choose(self) -> None: ...

    def turn(self) -> None: ...

    def back(self) -> None: ...

    def press(self, key: int) -> None:
        if key in (UP, DOWN):
            self.row = (self.row + (1 if key == DOWN else -1)) % len(self.rows())
            self.app.audio.play("move")
        elif key in (LEFT, RIGHT):
            self.turn()
        elif key in (ENTER, SPACE):
            self.app.audio.play("confirm")
            self.choose()
        elif key == ESCAPE:
            self.app.audio.play("back")
            self.back()

    def draw_rows(self, target: Surface, top: int, width: int = 380) -> None:
        for i, text in enumerate(self.rows()):
            rect = Rect(0, 0, width, 50)
            rect.midtop = target.get_width() // 2, top + i * 58
            draw_panel(target, rect, 205 if i == self.row else 150, edge=GOLD if i == self.row else None)
            draw_text(target, text, rect.center, 25, INK if i == self.row else MUTED, "center", bold=i == self.row)


class TitleScene(ListScene):
    def __init__(self, app: "Application", demo: Demo | None = None) -> None:
        super().__init__(app)
        self.demo = demo or Demo(app, "jungle-1")
        self._time = 0.0

    def rows(self) -> list[str]:
        return ["Play", f"Difficulty: {DIFFICULTIES[self.app.scores.level].name}", "How to play", "Quit"]

    def turn(self) -> None:
        if self.row == 1:
            self.app.scores.level = 1 - self.app.scores.level
            self.app.scores.save()
            self.app.audio.play("move")

    def choose(self) -> None:
        if self.row == 0:
            self.app.go(MapScene(self.app, self.demo))
        elif self.row == 1:
            self.turn()
        elif self.row == 2:
            self.app.go(HelpScene(self.app, self.demo))
        else:
            self.app.quit()

    def back(self) -> None:
        self.row = 3

    def update(self, dt: float) -> None:
        self._time += dt
        self.demo.update(dt)

    def draw(self, target: Surface) -> None:
        self.demo.show(0.72)
        x = target.get_width() // 2
        y = 120 + 5 * math.sin(self._time * 2)
        draw_text(target, "BANANAS & GLORY", (x, y), 104, BANANA, "center", is_poster=True)
        draw_text(target, "Five worlds, one monkey, and everybody is hungry", (x, y + 78), 24, INK, "center")
        self.draw_rows(target, 330)
        pads = self.app.pads
        about = "Five hearts, and slower hunters" if self.app.scores.level == 0 else "Three hearts"
        if self.row == 1:
            draw_text(target, about, (x, 580), 20, INK, "center")
        draw_hint(target, pads.hint("Up and down   Enter: choose   M: sound   F11: full screen", "Up and down   {A}: choose"))


class HelpScene(Scene):
    TEXT = (("Run", "Arrow keys or WASD", "Left stick"), ("Jump", "Space. Hold it to jump higher", "{A}. Hold it to jump higher"),
            ("Second jump", "Space again, in the air", "{A} again, in the air"), ("Spin", "X, Ctrl or Shift", "{X}, {B} or {RB}"),
            ("Vines", "Jump at one; jump again to let go", "Jump at one; {A} to let go"), ("Pause", "Esc", "{START}"))
    TIPS = ("Most animals can be jumped on or hit with a spin. Scorpions only take the spin, burning lizards only the jump.",
            "Totem poles are checkpoints. Every 25 bananas heal a heart.",
            "Each stage has three stars: for the goal, for all three golden bananas, and for a good time.",
            "The last stage of a world is a chase. Do not look back; whoever falls or is caught begins again at the totem.")

    def __init__(self, app: "Application", demo: Demo) -> None:
        super().__init__(app)
        self.demo = demo

    def press(self, key: int) -> None:
        if key in (ENTER, SPACE, ESCAPE):
            self.app.audio.play("back")
            self.app.go(TitleScene(self.app, self.demo))

    def update(self, dt: float) -> None:
        self.demo.update(dt)

    def draw(self, target: Surface) -> None:
        self.demo.show(0.45)
        draw_text(target, "HOW TO PLAY", (target.get_width() // 2, 66), 64, BANANA, "center", is_poster=True)
        draw_panel(target, Rect(190, 122, 900, 510), 205)
        y = 146
        for name, keys, buttons in self.TEXT:
            draw_text(target, name, (230, y), 24, GOLD, bold=True)
            draw_text(target, self.app.pads.hint(keys, buttons), (460, y), 24)
            y += 38
        y += 16
        for tip in self.TIPS:
            for line in wrapped(tip, 20, 820):
                draw_text(target, line, (230, y), 20, MUTED)
                y += 26
            y += 8
        draw_hint(target, self.app.pads.hint("Esc: back", "{B}: back"))


class MapScene(Scene):
    """Five worlds side by side, with three stages each."""

    WAIT = 0.35                   # before the picture behind changes

    def __init__(self, app: "Application", demo: Demo, key: str = "") -> None:
        super().__init__(app)
        key = key or next((k for k in KEYS if k not in app.scores.best), KEYS[0])
        self.world, self.number = KEYS.index(key) // 3, KEYS.index(key) % 3
        self.demo, self._since = demo, 0.0
        self._stages = {k: build(k) for k in KEYS}
        self._time = 0.0

    @property
    def key(self) -> str:
        return KEYS[self.world * 3 + self.number]

    @property
    def music(self) -> str:
        return WORLDS[self.world].key

    def press(self, key: int) -> None:
        if key in (LEFT, RIGHT):
            self.world = (self.world + (1 if key == RIGHT else -1)) % len(WORLDS)
        elif key in (UP, DOWN):
            self.number = (self.number + (1 if key == DOWN else -1)) % 3
        elif key in (ENTER, SPACE):
            is_open = self.app.scores.is_open(self.key)
            self.app.audio.play("confirm" if is_open else "back")
            if is_open:
                self.app.go(PlayScene(self.app, self.key))
            return
        elif key == ESCAPE:
            self.app.audio.play("back")
            self.app.go(TitleScene(self.app, self.demo))
            return
        else:
            return
        self._since = 0.0
        self.app.audio.play("move")

    def update(self, dt: float) -> None:
        self._time += dt
        self._since += dt
        if self._since > self.WAIT and self.demo.key != self.key:
            self.demo = Demo(self.app, self.key)
        self.demo.update(dt)

    def draw(self, target: Surface) -> None:
        self.demo.show(0.66)
        scores, x0 = self.app.scores, target.get_width() // 2
        world = WORLDS[self.world]
        draw_text(target, world.name.upper(), (x0, 58), 66, BANANA, "center", is_poster=True)
        draw_text(target, world.text, (x0, 108), 22, INK, "center")
        total = sum(scores.stars(s) for s in self._stages.values())
        draw_star(target, (1140, 42), 15, True)
        draw_text(target, f"{total} of {len(KEYS) * 3}", (1164, 42), 22, INK, "midleft")
        for i, w in enumerate(WORLDS):
            is_here = i == self.world
            rect = Rect(30 + i * 246, 400, 236, 226)
            draw_panel(target, rect, 215 if is_here else 160, edge=GOLD if is_here else None)
            draw_text(target, w.name, (rect.centerx, rect.y + 24), 23, INK if is_here else MUTED, "center", bold=True)
            for n in range(3):
                key = f"{w.key}-{n + 1}"
                row = Rect(rect.x + 10, rect.y + 48 + n * 57, rect.w - 20, 50)
                chosen, is_open = is_here and n == self.number, scores.is_open(key)
                draw_panel(target, row, 230 if chosen else 120, (120, 62, 24) if chosen else (14, 12, 24))
                draw_text(target, "Chase" if n == 2 else f"Stage {n + 1}", (row.x + 12, row.centery), 20, INK if is_open else (120, 116, 140), "midleft")
                if is_open:
                    draw_stars(target, (row.right - 46, row.centery), scores.stars(self._stages[key]), 11, 3)
                else:
                    self._lock(target, (row.right - 24, row.centery))
        self._details(target)
        draw_hint(target, self.app.pads.hint("Arrows: choose   Enter: play   Esc: back", "Cross: choose   {A}: play   {B}: back"))

    @staticmethod
    def _lock(target: Surface, centre) -> None:
        x, y = centre
        pygame.draw.circle(target, (150, 146, 170), (x, y - 5), 7, 2)
        pygame.draw.rect(target, (150, 146, 170), (x - 9, y - 3, 18, 13), border_radius=3)

    def _details(self, target: Surface) -> None:
        stage, best = self._stages[self.key], self.app.scores.best.get(self.key)
        rect = Rect(0, 0, 640, 96)
        rect.midbottom = target.get_width() // 2, 386
        draw_panel(target, rect, 205)
        draw_text(target, stage.name, (rect.centerx, rect.y + 28), 30, GOLD, "center", bold=True)
        if best:
            text = f"Bananas {best['bananas']} of {stage.bananas}     Golden {len(best['golds'])} of 3     Best time {clock(best['time'])}, star at {clock(stage.par)}"
        else:
            text = "Not finished yet" if self.app.scores.is_open(self.key) else "Finish the stage before it first"
        draw_text(target, text, (rect.centerx, rect.y + 68), 19, MUTED, "center")


class PlayScene(Scene):
    is_playing = True
    JUMP, SPIN = {pygame.KSCAN_SPACE}, {pygame.KSCAN_X, pygame.KSCAN_LCTRL, pygame.KSCAN_RCTRL, pygame.KSCAN_LSHIFT, pygame.KSCAN_RSHIFT}
    WAYS = {pygame.KSCAN_LEFT: (-1, 0), pygame.KSCAN_A: (-1, 0), pygame.KSCAN_RIGHT: (1, 0), pygame.KSCAN_D: (1, 0),
            pygame.KSCAN_UP: (0, 1), pygame.KSCAN_W: (0, 1), pygame.KSCAN_DOWN: (0, -1), pygame.KSCAN_S: (0, -1)}

    def __init__(self, app: "Application", key: str) -> None:
        super().__init__(app)
        self.key = key
        self.world = World(build(key), DIFFICULTIES[app.scores.level])
        self._controls = Controls()
        self._time = self._since_done = 0.0
        self._shout, self._shout_time = "", 9.0
        app.show.begin(self.world)

    @property
    def music(self) -> str:
        chaser = self.world.stage.chaser
        return "chase" if chaser and chaser.state == "awake" else self.world.stage.theme

    def touch(self, scancode: int) -> None:
        """A key by its place on the keyboard, so that WASD works on every layout."""
        if scancode in self.JUMP:
            self._controls.jump = True
        elif scancode in self.SPIN:
            self._controls.spin = True

    def push(self, button: int) -> None:
        if button == pad.A:
            self._controls.jump = True
        elif button in (pad.X, pad.B, pad.RB):
            self._controls.spin = True
        elif button == pad.START:
            self.press(ESCAPE)

    def press(self, key: int) -> None:
        if key in (ESCAPE, pygame.K_p):
            if not self.world.is_done:
                self.app.audio.play("back")
                self.app.go(PauseScene(self.app, self))
        elif key == ENTER and self._since_done > 0.8:
            self.app.go(ResultScene(self.app, self))

    def lose_focus(self) -> None:
        if not self.world.is_done:
            self.app.go(PauseScene(self.app, self))

    def update(self, dt: float) -> None:
        self._time += dt
        self._shout_time += dt
        c, held = self._controls, self.app.held
        c.x, c.ahead = self.app.pads.stick()
        for code, (x, ahead) in self.WAYS.items():
            if code in held:
                c.x += x
                c.ahead += ahead
        c.x, c.ahead = max(-1.0, min(1.0, c.x)), max(-1.0, min(1.0, c.ahead))
        c.holds_jump = bool(held & self.JUMP) or self.app.pads.holds(pad.A)
        world = self.world
        world.update(dt, c)
        for event in world.events:
            self.app.show.tell(event)
            self.app.audio.play(event.kind)
            is_hunted = world.stage.chaser is not None and world.stage.chaser.state == "awake"
            words = {"roar": "RUN!" if is_hunted else "", "caught": "CAUGHT!", "checkpoint": "Checkpoint", "gold": "Golden banana!", "done": "MADE IT!"}.get(event.kind)
            if words:
                self._shout, self._shout_time = words, 0.0
        world.events.clear()
        self.app.show.update(dt)
        if world.is_done:
            self._since_done += dt
            if self._since_done > 3.0:
                self.app.go(ResultScene(self.app, self))

    def draw_world(self, dim: float = 1.0) -> None:
        self.app.show.draw()
        self.app.stage.dim *= dim

    def draw(self, target: Surface) -> None:
        self.draw_world()
        world, stage = self.world, self.world.stage
        for i in range(world.difficulty.hearts):
            beats = 1 + (0.12 * math.sin(self._time * 9) if world.hearts == 1 and i == 0 else 0)
            draw_heart(target, (44 + i * 42, 44), 18 * beats, i < world.hearts)
        draw_banana(target, (46, 98), 20)
        draw_text(target, str(world.bananas), (78, 96), 32, INK, "midleft", bold=True)
        golds = [p.is_taken for p in stage.pickups if p.kind == "gold"]
        for i, is_taken in enumerate(golds):
            draw_banana(target, (1118 + i * 50, 42), 20, *((GOLD,) if is_taken else ((46, 40, 52), (232, 228, 240))))
        draw_text(target, clock(world.clock), (1240, 92), 28, INK if world.clock <= stage.par else MUTED, "midright")
        x = target.get_width() // 2
        if self._time < 3:
            fade = min(1.0, 3 - self._time)
            draw_text(target, stage.name, (x, 150), 62, BANANA, "center", is_poster=True, opacity=fade)
        if self._shout_time < 1.4:
            size = 58 if self._shout.isupper() else 36
            draw_text(target, self._shout, (x, 240), size, LOSS if self._shout in ("RUN!", "CAUGHT!") else GOLD, "center", is_poster=size > 40, bold=True,
                      opacity=min(1.0, (1.4 - self._shout_time) * 3))
        p = world.player
        sign = next((s for s in reversed(stage.signs) if s.z - 15 < p.z < s.z + 1.5), None)
        if sign and not world.is_done:
            draw_hint(target, self.app.pads.hint(sign.text, sign.pad))


class PauseScene(ListScene):
    def __init__(self, app: "Application", play: PlayScene) -> None:
        super().__init__(app)
        self.play = play
        self.music = play.music

    def rows(self) -> list[str]:
        return ["Continue", "Start again", "Map"]

    def choose(self) -> None:
        if self.row == 0:
            self.app.go(self.play)
        elif self.row == 1:
            self.app.go(PlayScene(self.app, self.play.key))
        else:
            self.app.go(MapScene(self.app, Demo(self.app, self.play.key), self.play.key))

    def back(self) -> None:
        self.app.go(self.play)

    def draw(self, target: Surface) -> None:
        self.play.draw_world(0.45)
        draw_text(target, "PAUSE", (target.get_width() // 2, 200), 84, BANANA, "center", is_poster=True)
        self.draw_rows(target, 300)


class ResultScene(ListScene):
    def __init__(self, app: "Application", play: PlayScene) -> None:
        super().__init__(app)
        self.play = play
        self.is_record = app.scores.submit(play.world)
        self._time = 0.0
        self.music = play.world.stage.theme
        at = KEYS.index(play.key)
        self.next = KEYS[at + 1] if at + 1 < len(KEYS) else ""

    def rows(self) -> list[str]:
        return (["Next stage"] if self.next else []) + ["Once more", "Map"]

    def choose(self) -> None:
        what = self.rows()[self.row]
        if what == "Map":
            self.back()
        else:
            self.app.go(PlayScene(self.app, self.next if what == "Next stage" else self.play.key))

    def back(self) -> None:
        self.app.go(MapScene(self.app, Demo(self.app, self.play.key), self.next or self.play.key))

    def update(self, dt: float) -> None:
        self._time += dt
        self.play.world.update(dt, Controls())        # the monkey goes on dancing
        self.play.world.events.clear()
        self.app.show.update(dt)

    def draw(self, target: Surface) -> None:
        self.play.draw_world(0.62)
        world, x = self.play.world, target.get_width() // 2
        stage = world.stage
        won = True, world.golds == 3, world.clock <= stage.par
        draw_text(target, stage.name, (x, 70), 64, BANANA, "center", is_poster=True)
        draw_panel(target, Rect(x - 330, 122, 660, 300), 210)
        if self.play.key == KEYS[-1]:
            draw_text(target, "The whole world has been crossed. The bananas are yours.", (x, 398), 20, GOLD, "center")
        for i, (is_won, name, text) in enumerate(zip(won, ("Goal", "Golden bananas", "Time"),
                                                     ("reached", f"{world.golds} of 3", f"{clock(world.clock)}, star at {clock(stage.par)}"))):
            y = 160 + i * 52
            grow = max(0.0, min(1.0, self._time * 3 - i))
            draw_star(target, (x - 285, y), 17 * (1 + 0.5 * math.sin(grow * math.pi)), is_won and grow > 0)
            draw_text(target, name, (x - 245, y), 25, INK, "midleft", bold=True)
            draw_text(target, text, (x + 300, y), 24, INK if is_won else MUTED, "midright")
        falls = "without starting over" if not world.falls else f"started over {world.falls} time{'s' if world.falls > 1 else ''}"
        draw_text(target, f"{world.bananas} of {stage.bananas} bananas, {world.beaten} animal{'' if world.beaten == 1 else 's'} sent away, {falls}", (x, 326), 20, MUTED, "center")
        if self.is_record:
            draw_text(target, "New best time!", (x, 362), 24, ACCENT, "center", bold=True)
        self.draw_rows(target, 446)
