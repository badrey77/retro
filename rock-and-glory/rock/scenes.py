"""Everything the player can be in: title, songs, playing, pause, result, soundcheck."""
from __future__ import annotations

from typing import TYPE_CHECKING

import pygame
from pygame import Rect, Surface

from .audio import Cue
from .game import (ALL_LEVELS, CRASH, FLOOR, FOUR, HAT, KICK, LANES, LESSONS, LEVELS, MODES, RELAXED, RIDE, SHOW, SNARE, SONGS, SPEEDS, TOM, TRAINING,
                   Grade, Lane, Lesson, Mode, Plan, Session, Song, Step, Verdict, chart, parts)
from .gamepad import A, B, BACK, DOWN, LB, LEFT, LT, RB, RIGHT, RT, START, UP, X, Y
from .ui import ACCENT, GAIN, GLORY, GOLD, INK, LOSS, MUTED, draw_bar, draw_hint, draw_panel, draw_stars, draw_text, number, wrapped
from .view.kit import PADS

if TYPE_CHECKING:
    from .app import Application

KEYS = {pygame.K_s: HAT, pygame.K_d: CRASH, pygame.K_f: SNARE, pygame.K_j: TOM, pygame.K_k: RIDE, pygame.K_l: FLOOR, pygame.K_SPACE: KICK}
NAMES = {HAT: "S", CRASH: "D", SNARE: "F", TOM: "J", RIDE: "K", FLOOR: "L", KICK: "Space"}
BUTTONS = {LB: HAT, LT: CRASH, X: SNARE, Y: TOM, RB: RIDE, B: FLOOR, A: KICK, RT: KICK}
PRINTED = {HAT: "LB", CRASH: "LT", SNARE: "X", TOM: "Y", RIDE: "RB", FLOOR: "B", KICK: "A"}

# for one hand, whichever it is
ONE_KEYS = {pygame.K_s: HAT, pygame.K_d: CRASH, pygame.K_f: SNARE, pygame.K_j: HAT, pygame.K_k: CRASH, pygame.K_l: SNARE, pygame.K_SPACE: TOM}
ONE_NAMES = {HAT: "S / J", CRASH: "D / K", SNARE: "F / L", TOM: "Space"}
ONE_BUTTONS = {LB: HAT, LT: CRASH, RIGHT: SNARE, DOWN: TOM, RB: HAT, RT: CRASH, X: SNARE, A: TOM}
ONE_PRINTED = {HAT: "LB / RB", CRASH: "LT / RT", SNARE: "Right / X", TOM: "Down / A"}

MENU_CUES = {**dict.fromkeys((pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT), Cue.MOVE),
             pygame.K_RETURN: Cue.CONFIRM, pygame.K_KP_ENTER: Cue.CONFIRM, pygame.K_ESCAPE: Cue.BACK}
MENU_BUTTONS = {UP: pygame.K_UP, DOWN: pygame.K_DOWN, LEFT: pygame.K_LEFT, RIGHT: pygame.K_RIGHT,
                A: pygame.K_RETURN, START: pygame.K_RETURN, B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}
CONFIRM = pygame.K_RETURN, pygame.K_KP_ENTER

GRADE_COLORS = {Grade.PERFECT: GLORY, Grade.GOOD: GAIN, Grade.OK: GOLD, Grade.MISS: LOSS}


class Scene:
    is_playing = False                         # the keys are drums
    keys, buttons = KEYS, BUTTONS              # which drum each of them is
    cues: dict[int, Cue] = MENU_CUES
    pad_keys: dict[int, int] = MENU_BUTTONS

    def __init__(self, app: "Application") -> None:
        self.app = app

    def press(self, key: int) -> None: ...

    def strike(self, lane: Lane) -> None: ...

    def lose_focus(self) -> None: ...

    def update(self, dt: float) -> None: ...

    def draw(self, target: Surface) -> None: ...


class Performance:
    """A song on stage, with the player or a machine on the drums."""

    def __init__(self, app: "Application", song: Song | None, level: int, is_bot: bool = False, mode: Mode = SHOW, before: Session | None = None) -> None:
        self.app, self.song, self.level, self.is_bot = app, song, ALL_LEVELS[level], is_bot
        self.is_one_handed = level == RELAXED
        self.lanes = FOUR if self.is_one_handed else LANES
        strokes = chart(song, level) if song else []
        self.session = Session(strokes, self.level, mode.can_fail, mode.lives, before)
        self.verdicts: list[list] = []         # verdict, age
        app.show.reset(song)
        app.show.kit.use_one_hand(self.is_one_handed)
        app.audio.start(song, () if is_bot else strokes)

    @property
    def time(self) -> float:
        """What the player hears now."""
        return self.app.audio.time - self.app.scores.delay / 1000

    def strike(self, lane: Lane) -> Verdict:
        verdict = self.session.hit(lane, self.time)
        self.app.audio.drum(verdict.sound or lane, verdict.is_open, 1.0 if verdict.grade is not Grade.STRAY else 0.75)
        self.app.show.strike(lane, verdict.grade)
        if verdict.grade is not Grade.STRAY:
            self._tell(verdict)
        return verdict

    def _tell(self, verdict) -> None:
        """Only the last word on each drum."""
        self.verdicts = [v for v in self.verdicts if v[0].lane is not verdict.lane] + [[verdict, 0.0]]

    def update(self, dt: float) -> None:
        time, session = self.time, self.session
        if self.is_bot:
            for note in session.notes:
                if note.time > time:
                    break
                if note.grade is None:
                    session.hit(note.lane, note.time)
                    self.app.show.strike(note.lane, Grade.OK)
        for verdict in session.update(time):
            self._tell(verdict)
        for entry in self.verdicts:
            entry[1] += dt
        self.verdicts = [v for v in self.verdicts if v[1] < 0.6]
        self.app.show.update(dt, time, session.crowd, session.is_glorious, [n.lane for n in self.ahead(1.2) if n.time > time - 0.02][:4])

    def ahead(self, seconds: float) -> list:
        """The notes that are in the air, the nearest first."""
        found = []
        for note in self.session.notes:
            if note.time > self.time + seconds:
                break
            if note.grade is None:
                found.append(note)
        return found

    def draw(self, shows_notes: bool = True) -> None:
        self.app.show.draw([(n.lane, n.time) for n in self.ahead(self.level.approach)] if shows_notes else (), self.level.approach, shows_notes, self.lanes)

    def draw_keys(self, target: Surface, with_names: bool = False) -> None:
        """What to press, on every drum."""
        in_use = self.app.pads.in_use
        names = (ONE_PRINTED if in_use else ONE_NAMES) if self.is_one_handed else PRINTED if in_use else NAMES
        for lane in self.lanes:
            pad = PADS[lane]
            down = 0.055 if lane is KICK else pad.radius * 0.62
            x, y, _ = self.app.stage.project((pad.place[0], pad.place[1] - (0.02 if lane is not KICK else down), pad.place[2] + (down if lane is not KICK else 0.0)))
            text = names[lane]
            rect = Rect(0, 0, 34 if len(text) < 3 else 74 if len(text) < 6 else 104, 30)
            rect.center = int(x), min(int(y), 698)
            draw_panel(target, rect, 215, edge=lane.color)
            draw_text(target, text, rect.center, 20, INK, "center", True, shadow=False)
            if with_names:
                x, y, _ = self.app.stage.project(pad.place)
                draw_text(target, lane.name, (x, y - 4), 24, lane.color, "center", True)

    def draw_verdicts(self, target: Surface) -> None:
        for verdict, age in self.verdicts:
            pad = PADS[verdict.lane]
            x, y, _ = self.app.stage.project((pad.place[0], pad.place[1] + 0.12, pad.place[2]))
            fade = 1 - max(0.0, age - 0.25) / 0.35
            draw_text(target, verdict.grade.value, (x, y - 34 * age), 24, GRADE_COLORS[verdict.grade], "center", True, opacity=fade)
            if verdict.grade in (Grade.GOOD, Grade.OK):
                draw_text(target, "late" if verdict.error > 0 else "early", (x, y + 19 - 34 * age), 16, INK, "center", opacity=fade)


class TitleScene(Scene):
    ROWS = "Play", "Tutorials", "Soundcheck", "Timing", "Quit"

    def __init__(self, app: "Application", demo: Performance | None = None) -> None:
        super().__init__(app)
        self.row = 0
        self.demo = demo or Performance(app, None, 0, True)
        if not demo:
            self._begin()

    def _begin(self) -> bool:
        """The band plays behind the menu, as soon as there is a recording."""
        for song in SONGS:
            if self.app.audio.is_on and self.app.audio.is_recorded(song):
                self.demo = Performance(self.app, song, 2, True)
                return True
        return False

    def press(self, key: int) -> None:
        name = self.ROWS[self.row]
        if key in (pygame.K_UP, pygame.K_DOWN):
            self.row = (self.row + (1 if key == pygame.K_DOWN else -1)) % len(self.ROWS)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT) and name == "Timing":
            self.app.scores.set_delay(self.app.scores.delay + (5 if key == pygame.K_RIGHT else -5))
        elif key in CONFIRM:
            if name == "Play":
                self.app.go(ModeScene(self.app, self.demo))
            elif name == "Tutorials":
                self.app.go(TutorialScene(self.app, self.demo))
            elif name == "Soundcheck":
                self.app.go(SoundcheckScene(self.app))
            elif name == "Quit":
                self.app.quit()

    def update(self, dt: float) -> None:
        self.demo.update(dt)
        song = self.demo.song
        if not song or self.demo.time > song.end + 2:
            self._begin()

    def draw(self, target: Surface) -> None:
        self.demo.draw(False)
        draw_text(target, "ROCK & GLORY", (640, 150), 128, INK, "center", is_poster=True)
        draw_text(target, "The best seat in the house is behind the drums", (640, 236), 24, GOLD, "center")
        for i, name in enumerate(self.ROWS):
            rect = Rect(0, 0, 380, 52)
            rect.center = 640, 330 + i * 62
            is_on = i == self.row
            draw_panel(target, rect, 225 if is_on else 160, edge=ACCENT if is_on else None)
            label = f"Timing   {self.app.scores.delay:+d} ms" if name == "Timing" else name
            draw_text(target, label, rect.center, 26, INK if is_on else MUTED, "center", is_on)
        draw_hint(target, "Left and right: move the notes if your drums always come late (+) or early (−)" if self.ROWS[self.row] == "Timing"
                  else self.app.pads.hint("Arrows and Enter    M sound    F11 full screen", "{A} choose"))


class ListScene(Scene):
    """Something to choose, with the band behind it."""
    count = 0

    def __init__(self, app: "Application", demo: Performance, row: int = 0) -> None:
        super().__init__(app)
        self.demo, self.row = demo, row

    def press(self, key: int) -> None:
        if key in (pygame.K_UP, pygame.K_DOWN):
            self.row = (self.row + (1 if key == pygame.K_DOWN else -1)) % self.count
            self.look_at()
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.turn(1 if key == pygame.K_RIGHT else -1)
        elif key in CONFIRM:
            self.choose()
        elif key == pygame.K_ESCAPE:
            self.back()

    def look_at(self) -> None: ...

    def turn(self, way: int) -> None: ...

    def choose(self) -> None: ...

    def back(self) -> None:
        self.app.go(TitleScene(self.app, self.demo))

    def update(self, dt: float) -> None:
        self.demo.update(dt)
        if self.demo.song and self.demo.time > self.demo.song.end + 2:
            self.demo = Performance(self.app, self.demo.song, 2, True)

    def draw_rows(self, target: Surface, title: str, rows: list[tuple[str, str, str]]) -> None:
        """Name, text, and a word on the right."""
        draw_text(target, title, (640, 62), 64, INK, "center", is_poster=True)
        high = min(108, 560 // len(rows))
        for i, (name, text, side) in enumerate(rows):
            rect = Rect(210, 116 + i * high, 860, high - 10)
            is_on = i == self.row
            draw_panel(target, rect, 232 if is_on else 175, edge=ACCENT if is_on else None)
            color = INK if is_on else MUTED
            if high < 80:           # everything in one line
                draw_text(target, name, (rect.x + 26, rect.centery), 28, color, "midleft", True)
                draw_text(target, text, (rect.x + 300, rect.centery), 19, color, "midleft")
            else:
                draw_text(target, name, (rect.x + 26, rect.centery - 32), 30, color, bold=True)
                draw_text(target, text, (rect.x + 26, rect.centery + 7), 19, color)
            draw_text(target, side, (rect.right - 26, rect.centery), 22, GOLD, "midright", True)


class ModeScene(ListScene):
    count = len(MODES)

    def turn(self, way: int) -> None:
        if MODES[self.row].is_slow:
            scores = self.app.scores
            scores.speed = SPEEDS[(SPEEDS.index(scores.speed) + way) % len(SPEEDS)]
            scores.save()

    def choose(self) -> None:
        self.app.go(SongScene(self.app, self.demo, MODES[self.row]))

    def draw(self, target: Surface) -> None:
        self.demo.draw(False)
        self.draw_rows(target, "HOW DO YOU WANT TO PLAY?", [(m.name, m.text, f"<  {self.app.scores.speed} % speed  >" if m.is_slow else "") for m in MODES])
        draw_hint(target, "Left and right: how fast    Enter: choose    Esc: back" if MODES[self.row].is_slow
                  else self.app.pads.hint("Up and down    Enter: choose    Esc: back", "{A} choose    {B} back"))


class SongScene(ListScene):
    """Which song, and how difficult. In a concert, only how difficult."""
    count = len(SONGS)

    def __init__(self, app: "Application", demo: Performance, mode: Mode = SHOW, song: Song | None = None) -> None:
        super().__init__(app, demo, SONGS.index(song) if song else 0)
        self.mode = mode
        if mode.is_concert:
            self.count = 1
        self.look_at()

    @property
    def level(self) -> int:
        return self.app.scores.level if self.mode.level is None else self.mode.level

    @property
    def plan(self) -> Plan:
        return self._plan(SONGS[self.row])

    def _plan(self, song: Song) -> Plan:
        return Plan(self.mode, song, self.level, self.app.scores.speed if self.mode.is_slow else 100)

    def look_at(self) -> None:
        if self.mode.has_results:            # those are only recorded when they are really played
            self.app.audio.studio.want(SONGS[self.row])

    def turn(self, way: int) -> None:
        if self.mode.level is None:
            self.app.scores.level = (self.app.scores.level + way) % len(LEVELS)
            self.app.scores.save()

    def choose(self) -> None:
        self.app.go(PartScene(self.app, self.demo, SONGS[self.row], self.level) if self.mode.is_training else LoadingScene(self.app, self.plan))

    def back(self) -> None:
        self.app.go(ModeScene(self.app, self.demo, MODES.index(self.mode)))

    def draw(self, target: Surface) -> None:
        self.demo.draw(False)
        scores, mode = self.app.scores, self.mode
        draw_text(target, "TONIGHT'S SET" if mode is SHOW else mode.name.upper(), (640, 62), 64, INK, "center", is_poster=True)
        for i, song in enumerate(SONGS):
            rect = Rect(170, 104 + i * 56, 940, 49)
            is_on = i == self.row or mode.is_concert
            draw_panel(target, rect, 232 if is_on else 175, edge=song.lights[0] if is_on else None)
            color = INK if is_on else MUTED
            draw_text(target, song.title, (rect.x + 22, rect.centery), 27, color, "midleft", True)
            plan = self._plan(song)
            seconds = int(plan.record.end)
            draw_text(target, song.style, (rect.x + 290, rect.centery), 18, color, "midleft")
            draw_text(target, f"{round(plan.record.bpm)} bpm   {seconds // 60}:{seconds % 60:02d}", (rect.x + 690, rect.centery), 18, MUTED, "midright")
            if not mode.has_results or mode.is_concert:
                continue
            best = scores.of(plan.score_key, self.level)
            draw_stars(target, (rect.x + 765, rect.centery), best["stars"] if best else 0, 10)
            draw_text(target, f"{number(best['points'])}  {best['percent']} %" if best else "not played", (rect.right - 18, rect.centery), 17, GOLD if best else MUTED, "midright")
        if mode.level is None:
            for i, level in enumerate(LEVELS):
                rect = Rect(0, 0, 190, 46)
                rect.center = 640 + (i - 1) * 210, 586
                is_on = i == scores.level
                draw_panel(target, rect, 230 if is_on else 150, edge=ACCENT if is_on else None)
                draw_text(target, level.name, rect.center, 24, INK if is_on else MUTED, "center", is_on)
            text = ("One hand and one foot. The record plays the rest", "Both hands, and the foot between the beats", "Every stroke of the drum part")[scores.level]
            if mode.is_concert:
                best = scores.of(self.plan.score_key, self.level)
                text += f"    Best: {number(best['points'])}" if best else "    Not played yet"
            hint = self.app.pads.hint("Up and down: song    Left and right: level    Enter: play    Esc: back", "{A} play    {B} back")
        else:
            names = ONE_PRINTED if self.app.pads.in_use else ONE_NAMES
            draw_text(target, "    ".join(f"{lane.name}: {names[lane]}" for lane in FOUR), (640, 586), 24, GOLD, "center", True)
            text = "One hand is enough, left or right. The record plays everything else, the foot too"
            hint = self.app.pads.hint("Up and down: song    Enter: play    Esc: back", "{A} play    {B} back")
        draw_text(target, text, (640, 628), 19, INK, "center")
        draw_hint(target, hint)


class LoadingScene(Scene):
    """The song is not recorded yet, or the next one of a concert begins."""
    pad_keys = {B: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}
    BREAK = 2.5                     # seconds between the songs of a concert

    def __init__(self, app: "Application", plan: Plan) -> None:
        super().__init__(app)
        self.plan, self._time, self._is_drawn = plan, 0.0, False
        app.audio.stop()
        app.show.reset(None)
        app.audio.studio.want(plan.record)

    def press(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            leave(self.app, self.plan)

    def update(self, dt: float) -> None:
        self._time += dt
        self.app.show.update(dt, 0.0, self.plan.before.crowd if self.plan.before else 0.5, False, [])
        if self._is_drawn and self.app.audio.is_recorded(self.plan.record) and (not self.plan.before or self._time > self.BREAK):
            self.app.go(PlayScene(self.app, self.plan))

    def draw(self, target: Surface) -> None:
        self._is_drawn = True
        self.app.show.draw(shows_notes=False)
        self.app.stage.dim = 0.5
        if self.plan.mode.is_concert:
            draw_text(target, f"Song {SONGS.index(self.plan.song) + 1} of {len(SONGS)}", (640, 236), 26, MUTED, "center")
        draw_text(target, self.plan.song.title, (640, 300), 72, INK, "center", is_poster=True)
        text = "Get ready" if self.app.audio.is_recorded(self.plan.record) else "The band is tuning" + "." * (1 + int(self._time * 2) % 3)
        draw_text(target, text, (640, 372), 26, GOLD, "center")


class DrumScene(Scene):
    """Where the keys are drums."""
    is_playing = True
    cues: dict[int, Cue] = {}
    pad_keys = {START: pygame.K_ESCAPE, BACK: pygame.K_ESCAPE}


class SoundcheckScene(DrumScene):
    """No song, no points: to find out what is where."""

    def __init__(self, app: "Application") -> None:
        super().__init__(app)
        app.audio.stop()
        self.stage = Performance(app, None, 0)

    def strike(self, lane: Lane) -> None:
        self.stage.strike(lane)

    def press(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self.app.go(TitleScene(self.app))

    def update(self, dt: float) -> None:
        self.stage.update(dt)

    def draw(self, target: Surface) -> None:
        self.stage.draw()
        self.stage.draw_keys(target, True)
        draw_text(target, "SOUNDCHECK", (640, 44), 48, INK, "center", is_poster=True)
        draw_text(target, self.app.pads.hint("Hit whatever you like. Esc: back", "Hit whatever you like. {START}: back"), (640, 86), 20, MUTED, "center")


class PlayScene(DrumScene):
    ROWS = "Go on", "Start again", "Other song"
    COUNT = 0.5                    # seconds between the sticks after a pause

    def __init__(self, app: "Application", plan: Plan) -> None:
        super().__init__(app)
        self.plan, self.song = plan, plan.record
        self.stage = Performance(app, self.song, plan.level, mode=plan.mode, before=plan.before)
        if self.stage.is_one_handed:
            self.keys, self.buttons = ONE_KEYS, ONE_BUTTONS
        self.is_paused, self.row, self._count, self._over = False, 0, 0.0, 0.0

    @property
    def session(self) -> Session:
        return self.stage.session

    # --- input ---

    def strike(self, lane: Lane) -> None:
        if not self.is_paused and not self._count and not self._over:
            self.stage.strike(lane)

    def press(self, key: int) -> None:
        if self._over:
            return
        if not self.is_paused:
            if key == pygame.K_ESCAPE:
                self._pause()
            return
        if key in (pygame.K_UP, pygame.K_DOWN):
            self.row = (self.row + (1 if key == pygame.K_DOWN else -1)) % len(self.ROWS)
        elif key == pygame.K_ESCAPE or key in CONFIRM and self.row == 0:
            self._set_paused(False)
            self._count = 3 * self.COUNT
            self.app.audio.sticks()
        elif key in CONFIRM and self.row == 1:
            self.app.go(LoadingScene(self.app, self.plan.again()))
        elif key in CONFIRM:
            leave(self.app, self.plan)

    def lose_focus(self) -> None:
        if not self.is_paused and not self._over:
            self._pause()

    def _pause(self) -> None:
        self.row, self._count = 0, 0.0
        self._set_paused(True)
        self.app.audio.pause(True)

    def _set_paused(self, is_paused: bool) -> None:
        """In a pause the keys belong to the menu."""
        self.is_paused, self.is_playing = is_paused, not is_paused
        self.cues, self.pad_keys = (MENU_CUES, MENU_BUTTONS) if is_paused else ({}, DrumScene.pad_keys)

    # --- time ---

    def update(self, dt: float) -> None:
        if self.is_paused:
            return
        if self._count:
            before, self._count = self._count, max(0.0, self._count - dt)
            if not self._count:
                self.app.audio.pause(False)
            elif int(before / self.COUNT - 1e-6) != int(self._count / self.COUNT - 1e-6):
                self.app.audio.sticks()
            return
        self.stage.update(dt)
        if self.session.is_over and not self._over:
            self.app.audio.fade()
            self._over = dt
        elif self._over:
            self._over += dt
        if self._over > 2.4 or self.stage.time > self.song.end + 1.8:
            following = self.plan.after(self.session)
            self.app.go(LoadingScene(self.app, following) if following else ResultScene(self.app, self.plan, self.session))

    # --- pictures ---

    def draw(self, target: Surface) -> None:
        self.stage.draw()
        self._draw_display(target)
        if self._over:
            self.app.stage.dim = max(0.12, 1 - self._over * 0.6)
            draw_text(target, "THREE STRIKES" if self.plan.mode.lives else "BOOED OFF THE STAGE", (640, 330), 84, LOSS, "center", is_poster=True)
        elif self.is_paused:
            self.app.stage.dim = 0.3
            draw_text(target, "PAUSE", (640, 210), 84, INK, "center", is_poster=True)
            for i, name in enumerate(self.ROWS):
                rect = Rect(0, 0, 340, 52)
                rect.center = 640, 320 + i * 62
                draw_panel(target, rect, 225, edge=ACCENT if i == self.row else None)
                draw_text(target, name, rect.center, 26, INK if i == self.row else MUTED, "center", i == self.row)
        elif self._count:
            draw_text(target, str(1 + int(self._count / self.COUNT - 1e-6)), (640, 300), 160, INK, "center", is_poster=True)

    def _draw_display(self, target: Surface) -> None:
        session, song, time = self.session, self.song, self.stage.time
        self.stage.draw_keys(target)
        self.stage.draw_verdicts(target)
        pygame.draw.rect(target, (0, 0, 0, 160), (0, 0, 1280, 6))
        pygame.draw.rect(target, song.lights[0], (0, 0, int(1280 * max(0, min(1, time / song.end))), 6))
        draw_panel(target, Rect(20, 20, 236, 124), 180)
        draw_text(target, number(session.points), (36, 26), 40, INK, bold=True)
        color = GLORY if session.is_glorious else GOLD if session.multiplier > 1 else MUTED
        draw_text(target, f"x{session.multiplier}", (36, 74), 36, color, is_poster=True)
        draw_text(target, f"{session.streak} in a row", (100, 86), 20, INK if session.streak else MUTED)
        draw_bar(target, Rect(34, 122, 208, 12), session.charge, GLORY)
        draw_panel(target, Rect(1024, 20, 236, 74), 180)
        crowd = session.crowd
        draw_text(target, "The crowd", (1040, 28), 20, MUTED)
        mood = "is leaving" if crowd < 0.25 else "is waiting" if crowd < 0.5 else "likes you" if crowd < 0.8 else "loves you"
        draw_text(target, mood, (1244, 28), 20, LOSS if crowd < 0.25 else INK, "topright")
        draw_bar(target, Rect(1038, 62, 208, 16), crowd, LOSS if crowd < 0.25 else GOLD if crowd < 0.5 else GAIN)
        if self.plan.mode.lives:
            draw_panel(target, Rect(1024, 102, 236, 40), 180)
            left = max(0, session.lives)
            draw_text(target, f"{left} miss{'es' if left != 1 else ''} left", (1142, 122), 21, LOSS if left < 2 else INK, "center", True)
        before = song.start - time
        if before > 0:
            draw_text(target, song.title, (640, 150), 72, INK, "center", is_poster=True, opacity=min(1, before * 2))
            beats = before / song.beat
            if beats <= 4:
                draw_text(target, str(5 - int(-(-beats // 1))), (640, 240), 90, GOLD, "center", is_poster=True)
        elif session.is_glorious:
            draw_text(target, "GLORY!  DOUBLE POINTS", (640, 40), 36, GLORY, "center", is_poster=True)
        elif session.is_ready:
            draw_text(target, "HIT THE NEXT CRASH FOR GLORY", (640, 40), 32, GLORY, "center", is_poster=True, opacity=0.65 + 0.35 * (time * 3 % 1))


def leave(app: "Application", plan: Plan) -> None:
    """Back to the list of songs, with the band behind it."""
    app.go(SongScene(app, TitleScene(app).demo, plan.mode, None if plan.mode.is_concert else plan.song))


class ResultScene(Scene):
    def __init__(self, app: "Application", plan: Plan, session: Session) -> None:
        super().__init__(app)
        self.plan, self.session = plan, session
        self.percent = round(100 * session.quality)
        self.is_record = not session.is_over and plan.mode.has_results and app.scores.submit(plan.score_key, plan.level, session.points, session.stars, self.percent)
        self.error = round(session.mean_error * 1000)        # milliseconds
        self.is_corrected = False
        app.audio.stop()
        app.show.reset(None)

    @property
    def is_off(self) -> bool:
        """The player is always late, or always early: that is the machine and not the player."""
        return abs(self.error) >= 12 and len(self.session.errors) >= 30

    def press(self, key: int) -> None:
        if key in CONFIRM or key == pygame.K_ESCAPE:
            leave(self.app, self.plan)
        elif key == pygame.K_UP:
            self.app.go(LoadingScene(self.app, self.plan.again()))
        elif key == pygame.K_RIGHT and self.is_off and not self.is_corrected:
            self.app.scores.set_delay(self.app.scores.delay + self.error)
            self.is_corrected = True

    def update(self, dt: float) -> None:
        self.app.show.update(dt, 0.0, 0.0 if self.session.is_over else 0.5 + 0.1 * self.session.stars, False, [])

    def draw(self, target: Surface) -> None:
        self.app.show.draw(shows_notes=False)
        self.app.stage.dim = 0.55
        session = self.session
        words = "THEY WANT THEIR MONEY BACK", "A START", "NOT BAD AT ALL", "THE HALL IS SHAKING", "ENCORE! ENCORE!", "ROCK AND GLORY!"
        draw_text(target, "THE BAND NEEDS A NEW DRUMMER" if session.is_over else words[session.stars], (640, 92), 66, LOSS if session.is_over else INK, "center", is_poster=True)
        plan = self.plan
        name = f"{plan.title}, {ALL_LEVELS[plan.level].name}"
        if plan.mode.is_slow:
            name += f", {plan.speed} % speed"
        elif plan.mode.lives:
            name += f", {plan.mode.name}"
        draw_text(target, name, (640, 150), 24, MUTED, "center")
        draw_panel(target, Rect(340, 184, 600, 400), 215)
        draw_stars(target, (640, 232), 0 if session.is_over else session.stars, 27)
        draw_text(target, number(session.points), (640, 302), 58, GOLD, "center", True)
        if self.is_record:
            draw_text(target, "New record", (640, 344), 22, GAIN, "center", True)
        for i, grade in enumerate((Grade.PERFECT, Grade.GOOD, Grade.OK, Grade.MISS)):
            x = 415 + i * 150
            draw_text(target, str(session.counts[grade]), (x, 396), 36, GRADE_COLORS[grade], "center", True)
            draw_text(target, grade.value, (x, 428), 18, MUTED, "center")
        draw_text(target, f"{self.percent} % of the drum part    longest streak {session.best_streak}", (640, 478), 21, INK, "center")
        side = "late" if self.error > 0 else "early"
        if self.is_corrected:
            text, color = f"Timing is now {self.app.scores.delay:+d} ms", GAIN
        elif self.is_off:
            text, color = f"You usually hit {abs(self.error)} ms {side}. Right arrow: correct the timing", GOLD
        else:
            text, color = f"Usually {abs(self.error)} ms {side}: the timing is right" if session.errors else "", MUTED
        draw_text(target, text, (640, 524), 20, color, "center")
        draw_hint(target, self.app.pads.hint("Enter: songs    Up: play it again", "{A} songs    Up: play it again"))


class TutorialScene(ListScene):
    count = len(LESSONS)

    def choose(self) -> None:
        self.app.go(LessonScene(self.app, LESSONS[self.row]))

    def draw(self, target: Surface) -> None:
        self.demo.draw(False)
        done = self.app.scores.lessons
        self.draw_rows(target, "DRUM SCHOOL", [(f"{i + 1}.  {x.title}", x.text, "Done" if x.key in done else "") for i, x in enumerate(LESSONS)])
        draw_hint(target, self.app.pads.hint("Up and down    Enter: begin    Esc: back", "{A} begin    {B} back"))


class LessonScene(DrumScene):
    """One step after the other; whoever does not manage a step tries it again."""
    REST = 1.6                     # seconds for a word of praise
    hint = "Esc: leave the lesson", "{START}: leave the lesson"

    def __init__(self, app: "Application", lesson: Lesson) -> None:
        super().__init__(app)
        self.lesson, self.at = lesson, 0
        if lesson.level == RELAXED:
            self.keys, self.buttons = ONE_KEYS, ONE_BUTTONS
        for step in reversed(lesson.steps):
            if step.song:
                app.audio.studio.want(step.song)
        app.audio.stop()
        self._begin()

    @property
    def step(self) -> Step:
        return self.lesson.steps[self.at]

    def _begin(self) -> None:
        self.praise, self._rest, self._is_done, self._hits, self._wave = "", 0.0, False, 0, 0.0
        self._is_waiting = self.step.song is not None and not self.app.audio.is_recorded(self.step.song)
        self.stage = Performance(self.app, None if self._is_waiting else self.step.song, self.lesson.level)
        self.stage.session.can_fail = False
        self._is_glorious = False
        if self.step.is_charged:
            self.stage.session.charge = 1.0

    def press(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self._leave()

    def _leave(self) -> None:
        self.app.go(TutorialScene(self.app, TitleScene(self.app).demo, LESSONS.index(self.lesson)))

    def strike(self, lane: Lane) -> None:
        verdict = self.stage.strike(lane)
        self._is_glorious |= verdict.starts_glory
        if lane is self.step.lane and not self.praise:
            self._hits += 1
            if self._hits >= Step.TIMES:
                self._finish(True, "Yes!")

    def _finish(self, is_done: bool, praise: str) -> None:
        self._is_done, self.praise = is_done, praise
        self._rest = self.REST if self.step.song else 0.8

    def update(self, dt: float) -> None:
        if self._is_waiting:
            if self.app.audio.is_recorded(self.step.song):
                self._begin()
            self.stage.update(dt)
            return
        self.stage.update(dt)
        song, session = self.step.song, self.stage.session
        if self.praise:
            self._rest -= dt
            if self._rest <= 0:
                self._go_on()
        elif song and self.stage.time > song.end + 0.3:
            hits = sum(n.grade not in (None, Grade.MISS) for n in session.notes)
            if self.step.is_charged and not self._is_glorious:
                self._finish(False, "The crash has to be hit in time. Once more!")
            elif hits < Step.ENOUGH * len(session.notes):
                self._finish(False, f"{hits} of {len(session.notes)}. Once more, listen to the clicks!")
            else:
                self._finish(True, f"{hits} of {len(session.notes)}. " + ("Perfect!" if hits == len(session.notes) else "Well done!"))
        elif self.step.lane:
            self._wave -= dt
            if self._wave <= 0:
                self._wave = 0.7
                self.app.show.kit.point_at(self.step.lane)

    def _go_on(self) -> None:
        if not self._is_done:
            self._begin()
        elif self.at + 1 < len(self.lesson.steps):
            self.at += 1
            self._begin()
        else:
            self._end()

    def _end(self) -> None:
        self.app.scores.finish(self.lesson.key)
        self._leave()

    def draw(self, target: Surface) -> None:
        self.stage.draw()
        self.stage.draw_keys(target)
        self.stage.draw_verdicts(target)
        step, session, song = self.step, self.stage.session, self.step.song
        lines = wrapped(step.text, 24, 660)
        draw_panel(target, Rect(280, 14, 720, 52 + 30 * len(lines)), 215)
        draw_text(target, self.lesson.title, (300, 22), 19, GOLD, bold=True)
        draw_text(target, f"Step {self.at + 1} of {len(self.lesson.steps)}", (980, 22), 19, MUTED, "topright")
        for i, line in enumerate(lines):
            draw_text(target, line, (640, 64 + i * 30), 24, INK, "center")
        if self.lesson.key == "glory":
            draw_panel(target, Rect(20, 20, 236, 124), 200)
            draw_text(target, number(session.points), (36, 26), 40, INK, bold=True)
            draw_text(target, f"x{session.multiplier}", (36, 74), 36, GLORY if session.is_glorious else GOLD, is_poster=True)
            draw_text(target, f"{session.streak} in a row", (100, 86), 20)
            draw_bar(target, Rect(34, 122, 208, 12), session.charge, GLORY)
            draw_panel(target, Rect(1024, 20, 236, 74), 200)
            draw_text(target, "The crowd", (1040, 28), 20, MUTED)
            draw_bar(target, Rect(1038, 62, 208, 16), session.crowd, GAIN)
        if self.praise:
            draw_text(target, self.praise, (640, 300), 54, GAIN if self._is_done else GOLD, "center", is_poster=True)
        elif self._is_waiting:
            draw_text(target, "The band is tuning...", (640, 300), 40, GOLD, "center", is_poster=True)
        elif song and self.stage.time < song.start:
            beats = (song.start - self.stage.time) / song.beat
            if beats <= 4:
                draw_text(target, str(5 - int(-(-beats // 1))), (640, 240), 90, GOLD, "center", is_poster=True)
        elif step.lane:
            keys = (ONE_PRINTED if self.app.pads.in_use else ONE_NAMES) if self.stage.is_one_handed else PRINTED if self.app.pads.in_use else NAMES
            draw_text(target, f"{step.lane.name}:  {keys[step.lane]}", (640, 210), 46, step.lane.color, "center", is_poster=True)
        draw_text(target, self.app.pads.hint(*self.hint), (640, 82 + 30 * len(lines)), 17, MUTED, "center")      # below are the drums


class PartScene(ListScene):
    """Which part of a song to train."""

    def __init__(self, app: "Application", demo: Performance, song: Song, level: int, row: int = 0) -> None:
        super().__init__(app, demo, row)
        self.song, self.level, self.parts = song, level, parts(song, level)
        self.count = len(self.parts) + 1

    def choose(self) -> None:
        chosen = self.parts if self.row == 0 else [self.parts[self.row - 1]]
        self.app.go(TrainingScene(self.app, self.song, self.level, chosen, self.row))

    def back(self) -> None:
        self.app.go(SongScene(self.app, self.demo, TRAINING, self.song))

    def draw(self, target: Surface) -> None:
        self.demo.draw(False)
        done = self.app.scores.lessons
        rows = [("Everything", "One part after the other", f"{sum(p.key in done for p in self.parts)} of {len(self.parts)}")]
        self.draw_rows(target, f"{self.song.title}, {LEVELS[self.level].name}".upper(), rows + [(p.title, p.text, "Done" if p.key in done else "") for p in self.parts])
        draw_hint(target, self.app.pads.hint("Up and down    Enter: train    Esc: back", "{A} train    {B} back"))


class TrainingScene(LessonScene):
    """The same notes slowly, faster and at normal speed. Who fails twice gets a slower one again."""
    pad_keys = {**DrumScene.pad_keys, LEFT: pygame.K_LEFT, RIGHT: pygame.K_RIGHT}
    hint = "Left: slower    Right: faster    Esc: other part", "D-pad left: slower    right: faster    {START}: other part"

    def __init__(self, app: "Application", song: Song, level: int, chosen: list[Lesson], row: int) -> None:
        self.song, self.level, self.row, self._fails = song, level, row, 0
        self._parts = [part for part in chosen for _ in part.steps]        # the one that each step belongs to
        super().__init__(app, Lesson("training", song.title, "", tuple(step for part in chosen for step in part.steps), level))

    @property
    def _is_slowest(self) -> bool:
        return self.at == 0 or self._parts[self.at - 1] is not self._parts[self.at]

    @property
    def _is_fastest(self) -> bool:
        return self.at + 1 == len(self._parts) or self._parts[self.at + 1] is not self._parts[self.at]

    def press(self, key: int) -> None:
        if key == pygame.K_LEFT and not self._is_slowest or key == pygame.K_RIGHT and not self._is_fastest:
            self.at += 1 if key == pygame.K_RIGHT else -1
            self._fails = 0
            self.app.audio.stop()
            self._begin()
        else:
            super().press(key)

    def _go_on(self) -> None:
        if self._is_done:
            self._fails = 0
            if self._is_fastest:
                self.app.scores.finish(self._parts[self.at].key)
        else:
            self._fails += 1
            if self._fails == 2 and not self._is_slowest:
                self._fails, self.at = 0, self.at - 1
        super()._go_on()

    def _end(self) -> None:
        self._leave()

    def _leave(self) -> None:
        self.app.audio.stop()
        self.app.audio.studio.end_training()
        self.app.go(PartScene(self.app, TitleScene(self.app).demo, self.song, self.level, self.row))
