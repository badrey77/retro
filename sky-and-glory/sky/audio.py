"""Engines, guns, hits, explosions and the siren of the Stukas, all made from formulas."""
from __future__ import annotations

import math
from enum import Enum, auto

import pygame
from pygame import Vector3

from .announcer import Announcer
from .flight import Battle, BombEvent, CrashEvent, FlakEvent, HitEvent, KillEvent, LaunchEvent, ShotEvent, SiteEvent
from .synth import Synth


class Cue(Enum):
    MOVE = auto()
    CONFIRM = auto()
    BACK = auto()
    WON = auto()
    LOST = auto()


class Audio:
    """Silent when the machine has no audio device."""

    RATE = 22050
    HEARS = 1600.0
    SPEEDS = (0.80, 0.90, 1.0, 1.1, 1.22)    # of the engine

    def __init__(self) -> None:
        self.is_on, self._is_muted = False, False
        self._battle: Battle | None = None
        self._since_shot = self._since_cannon = 9.0
        self.announcer = Announcer(False)
        try:
            pygame.mixer.init(self.RATE, -16, 1, 512)
        except pygame.error:
            return
        self.is_on = True
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(10)
        self._make()
        self.announcer = Announcer(True)

    def _sound(self, samples: list[float]) -> pygame.mixer.Sound:
        return pygame.mixer.Sound(buffer=Synth.pack(samples, pygame.mixer.get_init()[2]))

    def _engine(self, speed: float) -> pygame.mixer.Sound:
        """Twelve cylinders: a growl with a slow beat. Whole periods, so that the loop has no seam."""
        base = round(78 * speed)
        parts = ((1, 0.30), (2, 0.26), (3, 0.17), (4, 0.12), (6, 0.09), (9, 0.05), (12, 0.03))

        def wave(t: float) -> float:
            beat = 1 + 0.25 * math.sin(math.tau * round(base / 6) * t) + 0.10 * math.sin(math.tau * 5 * t)
            return 0.5 * math.tanh(1.7 * beat * sum(a * math.sin(math.tau * base * n * t + n * n) for n, a in parts))
        return self._sound(self._synth.render(1.0, wave))

    def _make(self) -> None:
        s = self._synth = Synth(self.RATE)
        self._engines = [self._engine(speed) for speed in self.SPEEDS]

        def bursts(per_second: int, sharp: float):
            return lambda t: math.exp(-((t * per_second) % 1.0) * sharp)
        guns = s.noise(1.0, 0.45, bursts(24, 5))
        self._guns = self._sound([0.9 * a + 0.25 * b for a, b in zip(guns, s.noise(1.0, 0.93, bursts(24, 3), 2))])
        self._cannon = self._sound([2.2 * v for v in s.noise(1.0, 0.90, bursts(9, 5), 3)])
        self._wind = self._sound([0.5 * v for v in s.noise(2.0, 0.86, lambda t: min(1, t * 8, (2 - t) * 8), 4)])
        siren = lambda t: 0.30 * math.tanh(2 * math.sin(math.tau * 520 * t + 2.0 * math.sin(math.tau * 6 * t)))
        self._siren = self._sound(s.render(1.0, siren))
        self._sounds = {
            "clank": self._sound([a + b for a, b in zip(s.noise(0.16, 0.3, lambda t: math.exp(-t * 38), 5), s.tone(840, 0.16, 0.25))]),
            "hit": self._sound(s.noise(0.09, 0.35, lambda t: 0.6 * math.exp(-t * 45), 6)),
            "blast": self._sound([2.6 * v for v in s.noise(1.6, 0.95, lambda t: min(1, t * 90) * math.exp(-t * 2.8), 7)]),
            "whoosh": self._sound(s.noise(1.1, 0.55, lambda t: 0.8 * min(1, t * 25) * math.exp(-t * 3.2), 9)),
            "drop": self._sound([a + b for a, b in zip(s.noise(0.5, 0.8, lambda t: math.exp(-t * 20), 10), s.sweep(900, 420, 0.5, 0.10))]),
            "splash": self._sound(s.noise(1.0, 0.6, lambda t: 0.6 * min(1, t * 14) * math.exp(-t * 3.5), 8))}
        brass = (0.5, 0.35, 0.28, 0.16, 0.10, 0.05)
        self._cues = {
            Cue.MOVE: self._sound(s.tone(520, 0.06, 0.18)), Cue.CONFIRM: self._sound(s.sweep(420, 760, 0.16, 0.22)), Cue.BACK: self._sound(s.sweep(520, 300, 0.14, 0.2)),
            Cue.WON: self._sound(s.melody(((0, -5, 0.2), (0.2, 0, 0.2), (0.4, 4, 0.2), (0.6, 7, 0.55), (1.1, 4, 0.18), (1.28, 7, 0.9), (0.6, 4, 0.55), (1.28, 0, 0.9)), brass, 0.22, 1.6)),
            Cue.LOST: self._sound(s.melody(((0, 0, 0.4), (0.4, -2, 0.4), (0.8, -4, 0.4), (1.2, -5, 1.2), (1.2, -12, 1.2)), brass, 0.2, 1.4))}
        self._loops = [pygame.mixer.Channel(i) for i in range(9)]    # five speeds of the engine, wind, guns, cannon, siren

    # --- a battle ---

    def attach(self, battle: Battle) -> None:
        if not self.is_on:
            return
        self._battle = battle
        for channel, sound in zip(self._loops, (*self._engines, self._wind, self._guns, self._cannon, self._siren)):
            channel.set_volume(0)
            channel.play(sound, -1)
        self._since_shot = self._since_cannon = 9.0
        events = battle.events
        events.subscribe(ShotEvent, self._on_shot)
        events.subscribe(HitEvent, self._on_hit)
        events.subscribe(KillEvent, lambda e: self._at("blast", e.target.place, 0.9))
        events.subscribe(CrashEvent, lambda e: self._at("blast" if e.is_land else "splash", e.place, 0.7))
        events.subscribe(LaunchEvent, lambda e: self._at("whoosh" if e.kind == "rocket" else "drop", e.craft.place, 0.9, 700))
        events.subscribe(SiteEvent, lambda e: self._at("blast", e.site.place, 1.0, 4000))
        events.subscribe(FlakEvent, lambda e: self._at("blast", e.place, 0.6, 700))
        events.subscribe(BombEvent, lambda e: self._at("blast", e.place, 1.0, 3500))

    def _on_shot(self, event: ShotEvent) -> None:
        if event.shooter.is_player:
            if event.is_cannon:
                self._since_cannon = 0.0
            else:
                self._since_shot = 0.0

    def _on_hit(self, event: HitEvent) -> None:
        if event.target.is_player:
            self._play("clank", 0.8)
        elif event.shooter.is_player:
            self._play("hit", 0.35)

    def _at(self, name: str, place: Vector3, volume: float, hears: float | None = None) -> None:
        if self._battle and self._battle.player:
            self._play(name, volume * max(0.0, 1 - place.distance_to(self._battle.player.place) / (hears or self.HEARS)))

    def _play(self, name: str, volume: float) -> None:
        if volume > 0.02 and not self._is_muted:
            channel = pygame.mixer.find_channel()
            if channel:
                channel.set_volume(volume)
                channel.play(self._sounds[name])

    def update(self, dt: float) -> None:
        battle = self._battle
        if not self.is_on or not battle or not battle.player:
            return
        craft = battle.player
        self._since_shot += dt
        self._since_cannon += dt
        loud = 0.0 if self._is_muted or craft.is_gone or craft.is_away else 1.0
        engine = loud * (0.05 if craft.starved else 0.16 + 0.20 * craft.throttle)
        speed = 0.82 + 0.16 * craft.throttle + 0.22 * (craft.speed / craft.plane.top_speed - 0.7)
        speed *= 0.985 if craft.plane.key == "bf109" else 1.0
        if craft.plane.key == "me262":    # no propeller: mostly a rush of air
            engine *= 0.25
        for i, own in enumerate(self.SPEEDS):    # neighbours blend into each other
            self._loops[i].set_volume(engine * max(0.0, 1 - abs(speed - own) / 0.11))
        self._loops[5].set_volume(loud * min(0.55, (craft.speed / 210) ** 2 * 0.55 * (1.7 if craft.plane.key == "me262" else 1.0)))
        self._loops[6].set_volume(loud * (0.55 if self._since_shot < 0.07 else 0.0))
        self._loops[7].set_volume(loud * (0.8 if self._since_cannon < 0.11 else 0.0))
        divers = [a.place.distance_to(craft.place) for a in battle.protected if a.is_flying and getattr(a.pilot, "state", "") == "dive"]
        self._loops[8].set_volume(loud * 0.4 * max(0.0, 1 - min(divers) / 2500) if divers else 0.0)

    def silence(self) -> None:
        if self.is_on:
            for channel in self._loops:
                channel.set_volume(0)

    def detach(self) -> None:
        self._battle = None
        if self.is_on:
            for channel in self._loops:
                channel.stop()

    def play(self, cue: Cue) -> None:
        if self.is_on and not self._is_muted:
            channel = pygame.mixer.find_channel()
            if channel:
                channel.set_volume(0.8)
                channel.play(self._cues[cue])

    def toggle_mute(self) -> None:
        self._is_muted = self.announcer.is_muted = not self._is_muted
        if self._is_muted:
            self.silence()
            self.announcer.hush()
