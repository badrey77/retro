"""The screens: title, level choice, game, pause and result."""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface

from engine.bot import Bot
from engine.level import THEMES
from engine.runner import Controls
from engine.world import World

from . import gamepad as pad
from .ui import ACCENT, GOLD, INK, LOSS, MUTED, draw_hint, draw_panel, draw_star, draw_stars, draw_text, wrapped

if TYPE_CHECKING:
    from .app import Application

UP, DOWN, LEFT, RIGHT, ENTER, ESCAPE = pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_ESCAPE
PAD_KEYS = {pad.UP: UP, pad.DOWN: DOWN, pad.LEFT: LEFT, pad.RIGHT: RIGHT, pad.A: ENTER, pad.START: ENTER, pad.B: ESCAPE, pad.BACK: ESCAPE}
SPACE = pygame.K_SPACE
BANANA = (255, 220, 60)
WORLDS = {"jungle": ("The Jungle", "Everything is green, and most of it is hungry"), "cave": ("The Cave", "Mind the ceiling. The ceiling minds you")}


def clock(seconds: float) -> str:
    return f"{int(seconds // 60)}:{seconds % 60:04.1f}"


class Scene:
    is_playing = False
    music = "menu"

    def __init__(self, app: "Application") -> None:
        self.app = app

    def press(self, key: int) -> None: ...

    def push(self, button: int) -> None: ...

    def touch(self, scancode: int) -> None: ...

    def lose_focus(self) -> None: ...

    def update(self, dt: float) -> None: ...

    def draw(self, target: Surface) -> None: ...

    def shown(self) -> tuple | None:
        """The world that can be seen, and its view."""
        part = getattr(self, "play", None) or getattr(self, "demo", None)
        return part.shown() if part else None


class Demo:
    """The machine plays a level behind the menu."""

    PATIENCE = 7.0                # seconds without getting farther

    def __init__(self, app: "Application", key: str) -> None:
        self.app, self.key = app, key
        self._begin()

    def _begin(self) -> None:
        self._world = World(self.app.levels[self.key], is_god=True)
        self._bot = Bot(self._world)
        self._rest, self._far = 0.0, 0.0
        self.app.view(self.key).begin(self._world)

    def update(self, dt: float) -> None:
        world, view = self._world, self.app.view(self.key)
        share = world.update(dt, self._bot.think())
        for event in world.events:
            view.tell(event)
        world.events.clear()
        view.update(dt, share)
        self._rest = 0.0 if world.runner.x > self._far + 0.5 else self._rest + dt
        self._far = max(self._far, world.runner.x) if not self._rest else self._far
        if self._rest > (3.0 if world.is_done else self.PATIENCE):
            self._begin()

    def shown(self) -> tuple:
        return self._world, self.app.view(self.key)

    def show(self, dim: float) -> None:
        self.app.view(self.key).draw()
        self.app.screen.dim = dim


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
            rect = Rect(0, 0, width, 48)
            rect.midtop = target.get_width() // 2, top + i * 55
            draw_panel(target, rect, 215 if i == self.row else 160, edge=GOLD if i == self.row else None)
            draw_text(target, text, rect.center, 24, INK if i == self.row else MUTED, "center", bold=i == self.row)


class TitleScene(ListScene):
    def __init__(self, app: "Application", demo: Demo | None = None) -> None:
        super().__init__(app)
        self.demo = demo or Demo(app, next(iter(app.levels)))
        self._time = 0.0

    def rows(self) -> list[str]:
        return ["Play", f"Difficulty: {'Relaxed' if self.app.scores.is_relaxed else 'Normal'}", f"Sound: {'off' if self.app.audio.is_muted else 'on'}", "How to play", "Quit"]

    def turn(self) -> None:
        if self.row == 1:
            self.app.scores.is_relaxed = not self.app.scores.is_relaxed
            self.app.scores.save()
        elif self.row == 2:
            self.app.toggle_sound()
        self.app.audio.play("move")

    def choose(self) -> None:
        if self.row == 0:
            self.app.go(MapScene(self.app, self.demo))
        elif self.row in (1, 2):
            self.turn()
        elif self.row == 3:
            self.app.go(HelpScene(self.app, self.demo))
        else:
            self.app.quit()

    def back(self) -> None:
        self.row = len(self.rows()) - 1

    def update(self, dt: float) -> None:
        self._time += dt
        self.demo.update(dt)

    def draw(self, target: Surface) -> None:
        self.demo.show(0.72)
        x = target.get_width() // 2
        y = 130 + 5 * math.sin(self._time * 2)
        draw_text(target, "BANANAS & GLORY", (x, y), 112, BANANA, "center", is_poster=True)
        draw_text(target, "The monkey again, this time from the side", (x, y + 82), 24, INK, "center")
        self.draw_rows(target, 312)
        if self.row == 1:
            draw_text(target, "Five hearts" if self.app.scores.is_relaxed else "Three hearts", (x, 606), 20, INK, "center")
        draw_hint(target, self.app.pads.hint("Up and down   Enter: choose   M: sound   F11: full screen", "Up and down   {A}: choose"))


class HelpScene(Scene):
    TEXT = (("Run", "Arrow keys or WASD", "Left stick or cross"), ("Jump", "Space. Hold it to jump higher", "{A}. Hold it to jump higher"),
            ("Second jump", "Space again, in the air", "{A} again, in the air"), ("Spin", "X, Ctrl or Shift", "{X}, {B} or {RB}"),
            ("Vines", "Up and down; Space to let go", "Up and down; {A} to let go"), ("Pause", "Esc", "{START}"))
    TIPS = ("Most animals can be jumped on or hit with a spin. Whoever wears violet spikes only takes the spin.",
            "Totem poles are checkpoints. Losing the last heart leads back to the last one.",
            "Each level has three stars: for the goal, for all three golden bananas, and for a good time. The golden ones may be collected over several runs.")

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
        draw_text(target, "HOW TO PLAY", (target.get_width() // 2, 76), 64, BANANA, "center", is_poster=True)
        draw_panel(target, Rect(190, 138, 900, 476), 215)
        y = 162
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
    """The worlds side by side, with their levels."""

    WAIT = 0.35                   # before the picture behind changes

    def __init__(self, app: "Application", demo: Demo, key: str = "") -> None:
        super().__init__(app)
        self.worlds = [(t, [k for k, level in app.levels.items() if level.theme == t]) for t in THEMES]
        self.worlds = [(t, k) for t, k in self.worlds if k]
        everything = [k for _, ks in self.worlds for k in ks]
        key = key or next((k for k in everything if k not in app.scores.best and app.scores.is_open(k)), everything[0])
        self.world = next(i for i, (_, ks) in enumerate(self.worlds) if key in ks)
        self.number = self.worlds[self.world][1].index(key)
        self.demo, self._since = demo, 0.0

    @property
    def key(self) -> str:
        return self.worlds[self.world][1][self.number]

    @property
    def music(self) -> str:
        return tune_of(self.app.levels[self.key])

    def press(self, key: int) -> None:
        if key in (LEFT, RIGHT):
            self.world = (self.world + (1 if key == RIGHT else -1)) % len(self.worlds)
            self.number = min(self.number, len(self.worlds[self.world][1]) - 1)
        elif key in (UP, DOWN):
            self.number = (self.number + (1 if key == DOWN else -1)) % len(self.worlds[self.world][1])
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
        self._since += dt
        if self._since > self.WAIT and self.demo.key != self.key:
            self.demo = Demo(self.app, self.key)
        self.demo.update(dt)

    def draw(self, target: Surface) -> None:
        self.demo.show(0.7)
        scores, x0 = self.app.scores, target.get_width() // 2
        name, text = WORLDS[self.worlds[self.world][0]]
        draw_text(target, name.upper(), (x0, 62), 68, BANANA, "center", is_poster=True)
        draw_text(target, text, (x0, 114), 22, INK, "center")
        draw_star(target, (1120, 42), 15, True)
        draw_text(target, f"{sum(map(scores.stars, self.app.levels.values()))} of {len(self.app.levels) * 3}", (1144, 42), 22, INK, "midleft")
        n = len(self.worlds)
        wide = min(430, (1240 - 20 * (n - 1)) // n)
        high = 58 + 57 * max(len(ks) for _, ks in self.worlds)
        for i, (theme, ks) in enumerate(self.worlds):
            is_here = i == self.world
            rect = Rect(x0 - (n * wide + (n - 1) * 20) // 2 + i * (wide + 20), 650 - high, wide, high)
            draw_panel(target, rect, 220 if is_here else 170, edge=GOLD if is_here else None)
            draw_text(target, WORLDS[theme][0], (rect.centerx, rect.y + 25), 23, INK if is_here else MUTED, "center", bold=True)
            for k, key in enumerate(ks):
                row = Rect(rect.x + 10, rect.y + 50 + k * 57, rect.w - 20, 50)
                chosen, is_open = is_here and k == self.number, scores.is_open(key)
                draw_panel(target, row, 235 if chosen else 130, (120, 62, 24) if chosen else (14, 12, 24))
                draw_text(target, f"{k + 1}   {self.app.levels[key].name}", (row.x + 14, row.centery), 20, INK if is_open else (130, 126, 150), "midleft")
                if is_open:
                    draw_stars(target, (row.right - 46, row.centery), scores.stars(self.app.levels[key]), 11, 3)
                else:
                    self._lock(target, (row.right - 24, row.centery))
        self._details(target, 650 - high - 14)
        draw_hint(target, self.app.pads.hint("Arrows: choose   Enter: play   Esc: back", "Cross: choose   {A}: play   {B}: back"))

    @staticmethod
    def _lock(target: Surface, centre) -> None:
        x, y = centre
        pygame.draw.circle(target, (150, 146, 170), (x, y - 5), 7, 2)
        pygame.draw.rect(target, (150, 146, 170), (x - 9, y - 3, 18, 13), border_radius=3)

    def _details(self, target: Surface, bottom: int) -> None:
        level, best = self.app.levels[self.key], self.app.scores.best.get(self.key)
        rect = Rect(0, 0, 700, 46)
        rect.midbottom = target.get_width() // 2, bottom
        draw_panel(target, rect, 205)
        if best:
            text = f"Bananas {best['bananas']} of {len(level.of('b'))}     Golden {len(best['golds'])} of 3     Best time {clock(best['time'])}, star at {clock(level.par)}"
        else:
            text = f"Not finished yet     Star at {clock(level.par)}" if self.app.scores.is_open(self.key) else "Finish the level before it first"
        draw_text(target, text, rect.center, 19, INK, "center")


def tune_of(level) -> str:
    return "dark" if level.dark > 0.3 else level.theme


class PlayScene(Scene):
    is_playing = True
    JUMP, SPIN = {pygame.KSCAN_SPACE}, {pygame.KSCAN_X, pygame.KSCAN_LCTRL, pygame.KSCAN_RCTRL, pygame.KSCAN_LSHIFT, pygame.KSCAN_RSHIFT}
    WAYS = {pygame.KSCAN_LEFT: (-1, 0), pygame.KSCAN_A: (-1, 0), pygame.KSCAN_RIGHT: (1, 0), pygame.KSCAN_D: (1, 0),
            pygame.KSCAN_UP: (0, 1), pygame.KSCAN_W: (0, 1), pygame.KSCAN_DOWN: (0, -1), pygame.KSCAN_S: (0, -1)}      # by their place, so that it is ZQSD on a French keyboard

    def __init__(self, app: "Application", key: str) -> None:
        super().__init__(app)
        self.key, self.view = key, app.view(key)
        self.world = World(app.levels[key], app.scores.hearts)
        self.music, self.beaten = tune_of(self.world.level), 0
        self._controls = Controls()
        self._time = self._since_done = 0.0
        self._shout, self._shout_time = "", 9.0
        self.view.begin(self.world)

    def shown(self) -> tuple:
        return self.world, self.view

    def touch(self, scancode: int) -> None:
        if scancode in self.JUMP:
            self._controls.jump = True
        elif scancode in self.SPIN:
            self._controls.spin = True

    def push(self, button: int) -> None:
        if button == pad.A:
            self._controls.jump = True
            self.press(ENTER)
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
        x, up = self.app.pads.stick()
        x *= 1.25                                # a stick is seldom held quite level
        for code, (dx, dy) in self.WAYS.items():
            if code in held:
                x, up = x + dx, up + dy
        c.x, c.up = max(-1.0, min(1.0, x)), max(-1.0, min(1.0, up))
        c.holds = bool(held & self.JUMP) or self.app.pads.holds(pad.A)
        world, audio = self.world, self.app.audio
        share = world.update(dt, c)
        for event in world.events:
            self.view.tell(event)
            audio.play("hiss" if event.kind == "growl" and event.what == "w" else event.kind)
            self.beaten += event.kind == "beat"
            words = {"checkpoint": "Checkpoint", "gold": f"Golden banana {sum(world.golds)} of 3", "done": "MADE IT!", "lost": "Back to the totem"}.get(event.kind)
            if words:
                self._shout, self._shout_time = words, 0.0
        world.events.clear()
        self.view.update(dt, share)
        if world.is_done:
            self._since_done += dt
            if self._since_done > 3.0:
                self.app.go(ResultScene(self.app, self))

    def draw_world(self, dim: float = 1.0) -> None:
        self.view.draw()
        self.app.screen.dim = dim

    def draw(self, target: Surface) -> None:
        self.draw_world()
        world, s, things = self.world, self.app.screen, self.view.cast.things
        w, h = s.span
        s.look(0, 0)
        for i in range(world.most_hearts):
            beats = 1 + (0.12 * math.sin(self._time * 9) if world.hearts == 1 and i == 0 else 0)
            s.sprite(things["h"], -w / 2 + 48 + i * 44, h / 2 - 44, beats, tint=(1, 1, 1, 1) if i < world.hearts else (0.15, 0.12, 0.2, 0.6))
        s.sprite(things["b"], -w / 2 + 50, h / 2 - 98, 1.0)
        for i, is_taken in enumerate(world.golds):
            s.sprite(things["G"], w / 2 - 54 - (2 - i) * 66, h / 2 - 46, 0.9, tint=(1, 1, 1, 1) if is_taken else (0.30, 0.30, 0.42, 0.65))
        draw_text(target, str(world.bananas), (70, 81), 30, INK, "midleft", bold=True)
        draw_text(target, clock(world.clock), (1250, 86), 26, INK if world.clock <= world.level.par else MUTED, "midright")
        x = target.get_width() // 2
        if self._time < 2.6:
            draw_text(target, world.level.name, (x, 170), 72, BANANA, "center", is_poster=True, opacity=min(1.0, (2.6 - self._time) * 2))
        if self._shout_time < 1.5:
            is_loud = self._shout.isupper()
            draw_text(target, self._shout, (x, 250), 84 if is_loud else 36, LOSS if "Back" in self._shout else GOLD, "center", is_poster=is_loud, bold=not is_loud, opacity=min(1.0, (1.5 - self._shout_time) * 3))
        r = world.runner
        sign = next((t.kind for t in world.level.things if t.kind.isdigit() and abs(t.x - r.x) < 3 and abs(t.y - r.y) < 3), None)
        if sign and not world.is_done:
            text = world.level.signs[sign]
            self._sign(target, self.app.pads.hint(text, world.level.pad_signs.get(sign, text)))

    @staticmethod
    def _sign(target: Surface, text: str) -> None:
        lines = wrapped(text, 24, 760)
        rect = Rect(0, 0, 820, 24 + 32 * len(lines))
        rect.midbottom = target.get_width() // 2, 690
        draw_panel(target, rect, 225, (62, 36, 30), (214, 152, 92))
        for i, line in enumerate(lines):
            draw_text(target, line, (rect.centerx, rect.y + 28 + i * 32), 24, INK, "center")


class PauseScene(ListScene):
    def __init__(self, app: "Application", play: PlayScene) -> None:
        super().__init__(app)
        self.play, self.music = play, play.music

    def rows(self) -> list[str]:
        return ["Continue", "Start again", f"Sound: {'off' if self.app.audio.is_muted else 'on'}", "Levels"]

    def turn(self) -> None:
        if self.row == 2:
            self.app.toggle_sound()

    def choose(self) -> None:
        if self.row == 0:
            self.app.go(self.play)
        elif self.row == 1:
            self.app.go(PlayScene(self.app, self.play.key))
        elif self.row == 2:
            self.turn()
        else:
            self.app.go(MapScene(self.app, Demo(self.app, self.play.key), self.play.key))

    def back(self) -> None:
        self.app.go(self.play)

    def draw(self, target: Surface) -> None:
        self.play.draw_world(0.45)
        draw_text(target, "PAUSE", (target.get_width() // 2, 200), 84, BANANA, "center", is_poster=True)
        self.draw_rows(target, 290)


class ResultScene(ListScene):
    def __init__(self, app: "Application", play: PlayScene) -> None:
        super().__init__(app)
        self.play, self.music = play, play.music
        self.is_record = app.scores.submit(play.world)
        self._time, self._shown = 0.0, 0
        keys = list(app.levels)
        at = keys.index(play.key)
        self.next = keys[at + 1] if at + 1 < len(keys) else ""
        self.golds = len(app.scores.best[play.key]["golds"])

    @property
    def won(self) -> tuple[bool, bool, bool]:
        return True, self.golds == 3, self.play.world.clock <= self.play.world.level.par

    def rows(self) -> list[str]:
        return (["Next level"] if self.next else []) + ["Once more", "Levels"]

    def choose(self) -> None:
        what = self.rows()[self.row]
        if what == "Levels":
            self.back()
        else:
            self.app.go(PlayScene(self.app, self.next if what == "Next level" else self.play.key))

    def back(self) -> None:
        self.app.go(MapScene(self.app, Demo(self.app, self.play.key), self.next or self.play.key))

    def update(self, dt: float) -> None:
        self._time += dt
        while self._shown < 3 and self._time > 0.35 + self._shown * 0.35:
            if self.won[self._shown]:
                self.app.audio.play("star")
            self._shown += 1
        share = self.play.world.update(dt, Controls())       # the monkey goes on dancing
        self.play.world.events.clear()
        self.play.view.update(dt, share)

    def draw(self, target: Surface) -> None:
        self.play.draw_world(0.6)
        world, x = self.play.world, target.get_width() // 2
        level, now = world.level, sum(world.golds)
        draw_text(target, level.name, (x, 74), 68, BANANA, "center", is_poster=True)
        draw_panel(target, Rect(x - 330, 132, 660, 290), 215)
        golden = f"{now} of 3" + (f", {self.golds} in all runs" if self.golds > now else "")
        for i, (is_won, name, text) in enumerate(zip(self.won, ("Goal", "Golden bananas", "Time"), ("reached", golden, f"{clock(world.clock)}, star at {clock(level.par)}"))):
            y = 172 + i * 52
            grow = max(0.0, min(1.0, (self._time - 0.35 - i * 0.35) * 4))
            draw_star(target, (x - 285, y), 17 * (1 + 0.5 * math.sin(grow * math.pi)), is_won and grow > 0)
            draw_text(target, name, (x - 245, y), 25, INK, "midleft", bold=True)
            draw_text(target, text, (x + 300, y), 24, INK if is_won else MUTED, "midright")
        lost = "" if not world.lost else f", back to the totem {world.lost} time{'s' if world.lost > 1 else ''}"
        draw_text(target, f"{world.bananas} of {len(level.of('b'))} bananas, {self.play.beaten} animal{'' if self.play.beaten == 1 else 's'} sent away{lost}", (x, 334), 20, MUTED, "center")
        if self.is_record:
            draw_text(target, "New best time!", (x, 372), 24, ACCENT, "center", bold=True)
        elif not self.next:
            draw_text(target, "That was the last level. For now.", (x, 372), 20, GOLD, "center")
        self.draw_rows(target, 444)
