"""Shots, bells, breaking glass. Every sound is made from formulas."""
from __future__ import annotations

import math
import threading
from enum import Enum, auto

import pygame

from . import announcer as lines
from . import music
from .announcer import Announcer
from .game import BlastEvent, BreakEvent, CatchEvent, CueEvent, EnemyShotEvent, HitEvent, Person, ShotEvent, ThudEvent
from .synth import Synth


class Cue(Enum):
    MOVE = auto()
    CONFIRM = auto()
    BACK = auto()


class Audio:
    """Silent when the machine has no audio device."""

    RATE = 22050
    MUSIC = 1        # its channel; 0 belongs to the announcer
    TUNES = {"ride": (music.ride, 0.42), "showdown": (music.showdown, 0.55), "night": (music.night, 0.50),
             "train": (music.train, 0.42), "hooves": (music.hooves, 0.42), "crickets": (music.crickets, 0.5),
             "ragtime": (music.ragtime, 0.42), "charge": (music.charge, 0.46), "cave": (music.cave, 0.55), "cart": (music.cart, 0.5), "water": (music.water, 0.5), "wind": (music.wind, 0.5)}
    AROUND = 2       # the channel of what is always to be heard at a place

    def __init__(self) -> None:
        self.is_on = self._is_muted = False
        self.is_rapid = False          # the player has a Gatling gun
        self.arm = "colt"              # what the player shoots with
        self.announcer = Announcer(False)
        self._tunes: dict[str, bytes] = {}
        self._wanted, self._playing = {self.MUSIC: "", self.AROUND: ""}, {self.MUSIC: "", self.AROUND: ""}
        try:
            pygame.mixer.init(self.RATE, -16, 1, 512)
        except pygame.error:
            return
        self.is_on = True
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(3)
        self._make()
        self.announcer = Announcer(True)
        self._channels = pygame.mixer.get_init()[2]
        self._thread = threading.Thread(target=self._compose, daemon=True)
        self._thread.start()

    def _compose(self) -> None:
        for name, (tune, _) in self.TUNES.items():
            self._tunes[name] = Synth.pack(tune(Synth(self.RATE)), self._channels)

    def _sound(self, samples: list[float]) -> pygame.mixer.Sound:
        return pygame.mixer.Sound(buffer=Synth.pack(samples, pygame.mixer.get_init()[2]))

    def _shot(self, seconds: float, loud: float, low: float, dull: float, seed: int) -> pygame.mixer.Sound:
        """A crack, a thump, and the houses that throw it back."""
        s = Synth(self.RATE)
        crack = s.noise(seconds, dull, lambda t: 1.5 * math.exp(-t * 42), seed)
        roar = s.noise(seconds, 0.86, lambda t: 2.0 * math.exp(-t * 11), seed + 1)
        thump = s.render(seconds, lambda t: 0.9 * math.sin(math.tau * (low * t + low * 0.05 * (1 - math.exp(-t * 30)))) * math.exp(-t * 17))
        dry = [math.tanh(1.8 * (a + b + c)) * loud for a, b, c in zip(crack, roar, thump)]
        for delay, share in ((0.13, 0.20), (0.27, 0.12)):
            shift = int(delay * self.RATE)
            dry = [v + (dry[i - shift] * share if i >= shift else 0.0) for i, v in enumerate(dry)]
        return self._sound(dry)

    def _make(self) -> None:
        s = Synth(self.RATE)
        n = s.noise
        self._fire = [self._shot(0.75, 0.80, 74 + 7 * i, 0.10, 3 + i * 2) for i in range(3)]
        self._enemy = [self._shot(0.80, 0.50, 60 + 6 * i, 0.55, 23 + i * 2) for i in range(2)]
        self._click = self._sound(n(0.05, 0.2, lambda t: 0.5 * math.exp(-t * 120), 31))
        turn = [0.0] * int(0.60 * self.RATE)
        for i in range(6):
            s.add(turn, n(0.035, 0.25, lambda t: 0.5 * math.exp(-t * 130), 40 + i), int((0.04 + i * 0.062) * self.RATE), 0.7)
        s.add(turn, n(0.08, 0.5, lambda t: 0.9 * math.exp(-t * 60), 50), int(0.48 * self.RATE), 1.0)
        self._reload = self._sound(turn)
        self._ping = [self._sound(s.render(0.42, lambda t, f=f: 0.24 * math.sin(math.tau * (f * t - f * 0.55 * t * t)) * math.exp(-t * 7) * min(1, t * 300))) for f in (2300, 2900, 1900)]
        self._wood = self._sound([a + b for a, b in zip(n(0.20, 0.5, lambda t: 0.9 * math.exp(-t * 32), 61), s.render(0.20, lambda t: 0.4 * math.sin(math.tau * 190 * t) * math.exp(-t * 30)))])
        self._glass = self._sound([a + b for a, b in zip(n(0.5, 0.02, lambda t: 0.45 * math.exp(-t * 16), 62), s.render(0.5, lambda t: sum(0.10 * math.sin(math.tau * f * t) * math.exp(-t * d) for f, d in ((3100, 12), (4170, 17), (5230, 14), (2470, 20)))))])
        self._boom = self._sound([math.tanh(2.4 * (a + b)) * 0.9 for a, b in zip(n(1.8, 0.93, lambda t: 5.0 * math.exp(-t * 3.2) * min(1, t * 200), 63), s.render(1.8, lambda t: 0.9 * math.sin(math.tau * (46 * t + 4 * (1 - math.exp(-t * 12)))) * math.exp(-t * 4)))])
        self._thud = self._sound([a + b for a, b in zip(n(0.3, 0.88, lambda t: 1.3 * math.exp(-t * 20), 64), s.render(0.3, lambda t: 0.6 * math.sin(math.tau * 62 * t) * math.exp(-t * 18)))])
        self._hurt = self._sound([math.tanh(2 * (a + b)) * 0.7 for a, b in zip(n(0.45, 0.80, lambda t: 1.4 * math.exp(-t * 12), 65), s.sweep(210, 70, 0.45, 0.7))])
        self._bell = self._sound(s.render(3.4, lambda t: 0.17 * min(1, t * 300) * sum(a * math.sin(math.tau * f * t) * math.exp(-t * d) for f, a, d in ((196, 1.0, 0.9), (392, 0.8, 1.2), (466, 0.7, 1.6), (588, 0.6, 1.9), (784, 0.5, 2.6), (1180, 0.3, 4.0)))))
        self._life = self._sound(s.melody(((0, 3, 0.16), (0.09, 7, 0.16), (0.18, 12, 0.36)), (0.7, 0.2, 0.1), 0.35))
        self._special = self._sound(s.melody(((0, 12, 0.12), (0.07, 19, 0.26)), (0.7, 0.2, 0.1), 0.26))
        self._shame = self._sound(s.sweep(300, 130, 0.5, 0.35))
        self._heart = self._sound(s.render(0.5, lambda t: 0.8 * math.sin(math.tau * 52 * t) * (math.exp(-t * 26) + (0.7 * math.exp(-(t - 0.2) * 26) if t > 0.2 else 0))))
        self._feint = self._sound(n(0.10, 0.12, lambda t: 0.8 * math.exp(-t * 70) + (0.7 * math.exp(-(t - 0.05) * 90) if t > 0.05 else 0), 67))
        self._whistle = self._sound(s.render(1.7, lambda t: 0.13 * min(1, t * 9, (1.7 - t) * 4) * sum(math.sin(math.tau * f * t + 0.8 * math.sin(t * 34)) for f in (523, 622, 784)) * (0.35 if 0.42 < t < 0.52 else 1)))
        self._fanfare = self._sound(s.melody(((0, 0, 0.3), (0.2, 3, 0.3), (0.4, 7, 0.3), (0.6, 12, 0.7), (1.1, 10, 0.3), (1.3, 12, 1.2)), (0.6, 0.35, 0.25, 0.15), 0.32, 2.2))
        self._cues = {Cue.MOVE: self._click, Cue.CONFIRM: self._sound(n(0.10, 0.35, lambda t: 0.7 * math.exp(-t * 50), 66)), Cue.BACK: self._sound(s.sweep(420, 240, 0.12, 0.2))}
        self._turn = 0
        self._heavy = {"dragoon": self._shot(0.95, 0.88, 56, 0.24, 71), "coach": self._shot(1.05, 0.95, 48, 0.40, 73), "yellow": self._shot(0.80, 0.80, 92, 0.05, 75)}
        self._coin = self._sound([a + b for a, b in zip(s.melody(((0, 24, 0.10), (0.08, 29, 0.42)), (0.6, 0.1, 0.25), 0.22), n(0.6, 0.2, lambda t: 0.25 * math.exp(-t * 60), 77))])
        self._perfect = self._sound(s.melody(((0, 7, 0.14), (0.10, 12, 0.14), (0.20, 16, 0.14), (0.30, 19, 0.55)), (0.65, 0.3, 0.2), 0.30))
        self._rapid = [self._shot(0.28, 0.55, 92 + 9 * i, 0.12, 83 + i * 2) for i in range(3)]
        self._cannon = self._shot(1.4, 0.9, 40, 0.80, 91)
        self._fuse = self._sound(n(0.7, 0.05, lambda t: 0.32 * min(1, t * 20) * math.exp(-t * 2.5), 92))
        self._flames = self._sound([math.tanh(v) * 0.8 for v in n(1.3, 0.90, lambda t: 3.2 * min(1, t * 5) * math.exp(-t * 2.6), 93)])
        self._crash = self._sound([math.tanh(2 * (a + b)) * 0.8 for a, b in zip(n(0.8, 0.86, lambda t: 2.4 * math.exp(-t * 7), 94), n(0.8, 0.3, lambda t: 0.5 * math.exp(-t * 14), 95))])
        self._thunder = self._sound([math.tanh(v) * 0.75 for v in n(2.6, 0.965, lambda t: 9.0 * min(1, t * 14) * math.exp(-t * 1.5) * (0.6 + 0.4 * math.sin(t * 17) * math.sin(t * 7)), 96)])

    # --- the action ---

    def show(self, event) -> None:
        if not self.is_on:
            return
        self._turn += 1
        if isinstance(event, ShotEvent):
            if event.is_extra:
                return
            self._play(self._rapid[self._turn % 3] if self.is_rapid else self._heavy.get(self.arm) or self._fire[self._turn % 3], 0.6 if self.is_rapid else 0.8)
            if event.stuff == "iron" or event.stuff in ("dust", "wood") and self._turn % 3 == 0:
                self._play(self._ping[self._turn % 3], 0.5)
            elif event.stuff == "wood":
                self._play(self._wood, 0.5)
        elif isinstance(event, EnemyShotEvent):
            self._play(self._enemy[self._turn % 2], 0.9)
        elif isinstance(event, CatchEvent):
            self._play(self._ping[0] if event.key == "switch" else self._crash if event.key == "rock" else self._special, 0.8)
        elif isinstance(event, HitEvent):
            if event.part == "friend":
                self._play(self._shame, 0.9)
            elif event.part != Person.BODY:
                self._play(self._special, 0.8)
        elif isinstance(event, BreakEvent):
            self._play(self._glass if event.prop.kind.stuff == "glass" else self._wood, 0.8)
        elif isinstance(event, BlastEvent):
            self._play(self._boom if event.reach > 0 else self._glass, 1.0)
        elif isinstance(event, ThudEvent):
            self._play(self._thud, 0.8)
        elif isinstance(event, CueEvent):
            self._cue(event.key)

    def _cue(self, key: str) -> None:
        sound = {"click": self._click, "reload": self._reload, "hurt": self._hurt, "life": self._life, "bell": self._bell, "foul": self._shame, "won": self._fanfare, "heart": self._heart, "feint": self._feint, "whistle": self._whistle,
                 "cannon": self._cannon, "fuse": self._fuse, "fire": self._flames, "crash": self._crash, "thunder": self._thunder, "perfect": self._perfect, "hurry": self._heart}.get(key)
        if sound:
            self._play(sound, 0.9)
        if key == "draw":
            self._play(self._bell, 0.9)
            self.announcer.say(lines.DRAW)

    def _play(self, sound: pygame.mixer.Sound, volume: float) -> None:
        if not self._is_muted:
            channel = sound.play()
            if channel:
                channel.set_volume(volume)

    def play(self, cue: Cue) -> None:
        if self.is_on:
            self._play(self._cues[cue], 1.0)

    def coin(self) -> None:
        if self.is_on:
            self._play(self._coin, 0.9)

    # --- music ---

    def tune(self, name: str) -> None:
        """What should be heard from now on; an empty name is silence."""
        self._wanted[self.MUSIC] = name

    def around(self, name: str) -> None:
        """The sound of a place: a train, hooves, the night."""
        self._wanted[self.AROUND] = {"night": "crickets"}.get(name, name)

    def update(self, dt: float) -> None:
        self.announcer.update(dt)
        if not self.is_on:
            return
        for number in (self.MUSIC, self.AROUND):
            self._keep_playing(number, "" if self._is_muted else self._wanted[number])

    def _keep_playing(self, number: int, wanted: str) -> None:
        channel = pygame.mixer.Channel(number)
        if wanted == self._playing[number] or wanted and wanted not in self._tunes:      # still being composed
            return
        if self._playing[number]:
            channel.fadeout(350)
        if wanted:
            sound = self._tunes[wanted]
            if not isinstance(sound, pygame.mixer.Sound):
                sound = self._tunes[wanted] = pygame.mixer.Sound(buffer=sound)
            channel.stop()
            channel.play(sound, -1, fade_ms=300)
            channel.set_volume(self.TUNES[wanted][1])
        self._playing[number] = wanted

    def toggle_mute(self) -> None:
        self._is_muted = not self._is_muted
        self.announcer.is_muted = self._is_muted
        if self.is_on and self._is_muted:
            pygame.mixer.stop()

    def close(self) -> None:
        self.announcer.close()
