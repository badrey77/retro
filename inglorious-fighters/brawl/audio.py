"""Blows, falls and the referee. Every sound is made from formulas."""
from __future__ import annotations

import math
from enum import Enum, auto

import pygame

from . import announcer as lines
from .announcer import Announcer
from .fight import CallEvent, FallEvent, GrabEvent, HitEvent, Match, StepEvent, SwingEvent
from .places import HALL
from .synth import Synth


class Cue(Enum):
    MOVE = auto()
    CONFIRM = auto()
    BACK = auto()


class Audio:
    """Silent when the machine has no audio device."""

    RATE = 22050

    def __init__(self) -> None:
        self.is_on = self._is_muted = False
        self.announcer = Announcer(False)
        try:
            pygame.mixer.init(self.RATE, -16, 1, 512)
        except pygame.error:
            return
        self.is_on = True
        pygame.mixer.set_num_channels(16)
        pygame.mixer.set_reserved(1)
        self._make()
        self.announcer = Announcer(True)

    def _sound(self, samples: list[float]) -> pygame.mixer.Sound:
        return pygame.mixer.Sound(buffer=Synth.pack(samples, pygame.mixer.get_init()[2]))

    def _blow(self, seconds: float, low: float, body: float, crack: float, seed: int) -> pygame.mixer.Sound:
        """A deep thump that falls in pitch, with a slap on top."""
        s = Synth(self.RATE)
        slap = s.noise(seconds, 0.25, lambda t: crack * math.exp(-t * 55), seed)
        meat = s.noise(seconds, 0.80, lambda t: body * 1.6 * math.exp(-t * 24), seed + 1)
        thump = s.render(seconds, lambda t: body * math.sin(math.tau * (low * t + low * 0.09 * (1 - math.exp(-t * 26)))) * math.exp(-t * 13))
        return self._sound([math.tanh(1.5 * (a + b + c)) * 0.8 for a, b, c in zip(slap, meat, thump)])

    def _make(self) -> None:
        s = Synth(self.RATE)

        def swish(seconds: float, smooth: float, loud: float, seed: int) -> pygame.mixer.Sound:
            return self._sound(s.noise(seconds, smooth, lambda t: loud * math.sin(math.pi * min(1, t / seconds)) ** 2, seed))

        self._light = [self._blow(0.22, 105 + 12 * i, 0.42, 0.50, 3 + i) for i in range(3)]
        self._heavy = [self._blow(0.40, 68 + 8 * i, 0.80, 0.62, 13 + i) for i in range(3)]
        self._guard = self._sound([a + b for a, b in zip(s.noise(0.14, 0.45, lambda t: 0.5 * math.exp(-t * 48), 5), s.tone(210, 0.14, 0.22))])
        self._swing, self._big_swing = swish(0.13, 0.55, 0.42, 7), swish(0.22, 0.70, 0.75, 8)
        self._step = self._sound(s.noise(0.09, 0.82, lambda t: 0.5 * math.exp(-t * 50), 9))
        self._fall = self._blow(0.55, 46, 0.85, 0.22, 21)
        self._grab = self._sound(s.noise(0.16, 0.6, lambda t: 0.6 * math.sin(math.pi * t / 0.16), 11))
        self._gong = self._sound(s.render(2.2, lambda t: 0.16 * min(1, t * 90) * sum(math.sin(math.tau * f * t) * math.exp(-t * d) for f, d in ((98, 1.3), (147, 1.7), (221, 2.4), (263, 3.0), (371, 4.2)))))
        self._crowd = [self._sound([a * 0.7 + b for a, b in zip(s.noise(long, 0.72, lambda t, long=long: 0.55 * min(1, t * 7) * (1 - t / long) ** 1.5 * (0.8 + 0.2 * math.sin(t * 31)), 31),
                                                              s.noise(long, 0.90, lambda t, long=long: 1.10 * min(1, t * 5) * (1 - t / long) ** 1.5, 32))]) for long in (0.9, 2.8)]
        self._cues = {Cue.MOVE: self._sound(s.tone(520, 0.06, 0.18)), Cue.CONFIRM: self._sound(s.sweep(420, 760, 0.16, 0.22)), Cue.BACK: self._sound(s.sweep(520, 300, 0.14, 0.2))}
        self._turn = 0

    # --- a fight ---

    def show(self, event, match: Match, is_quiet: bool = False) -> None:
        """is_quiet: behind the title screen, nobody calls the rounds."""
        if not self.is_on:
            return
        volume = 0.25 if is_quiet else 1.0
        self._turn = (self._turn + 1) % 3
        if match.place is HALL and not is_quiet:
            if isinstance(event, CallEvent) and event.key in ("ko", "out", "match"):
                self._play(self._crowd[1], 0.9)
            elif isinstance(event, HitEvent) and event.is_heavy and not event.is_guarded:
                self._play(self._crowd[0], 0.5)
        if isinstance(event, HitEvent):
            self._play(self._guard if event.is_guarded else (self._heavy if event.is_heavy else self._light)[self._turn], volume)
        elif isinstance(event, SwingEvent):
            self._play(self._big_swing if event.is_heavy else self._swing, volume * 0.7)
        elif isinstance(event, StepEvent):
            self._play(self._step, volume * 0.35)
        elif isinstance(event, FallEvent):
            self._play(self._fall, volume)
        elif isinstance(event, GrabEvent):
            self._play(self._grab, volume)
        elif isinstance(event, CallEvent) and not is_quiet:
            self._call(event.key, match)

    def _call(self, key: str, match: Match) -> None:
        if key in ("round", "ko"):
            self._play(self._gong, 0.7)
        text = call_text(key, match)
        if text:
            self.announcer.say(text)

    def _play(self, sound: pygame.mixer.Sound, volume: float) -> None:
        if not self._is_muted:
            channel = sound.play()
            if channel:
                channel.set_volume(volume)

    def play(self, cue: Cue) -> None:
        if self.is_on:
            self._play(self._cues[cue], 1.0)

    def prepare(self, match: Match) -> None:
        self.announcer.prepare(*(f"{fighter.name} wins!" for fighter in match.fighters))

    def toggle_mute(self) -> None:
        self._is_muted = not self._is_muted
        self.announcer.is_muted = self._is_muted
        if self.is_on and self._is_muted:
            pygame.mixer.stop()


def call_text(key: str, match: Match) -> str:
    """What the referee says, and what stands on the screen."""
    if key == "round":
        is_last = all(f.wins == match.rules.wins - 1 for f in match.fighters)
        return "Final round!" if is_last else lines.ROUNDS[min(match.round, len(lines.ROUNDS)) - 1]
    if key in ("win", "match"):
        return f"{match.winner.name} wins!"
    return {"fight": lines.FIGHT, "ko": lines.KNOCKOUT, "out": lines.OUT, "time": lines.TIME, "draw": lines.DRAW}[key]
