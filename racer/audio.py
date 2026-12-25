"""All sounds are synthesised at start-up, so the game ships without asset files."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from array import array
from random import Random

import pygame

from .entities import Car
from .events import CollisionEvent, CountdownEvent, EventBus, LapCompletedEvent


class AudioSystem(ABC):
    @abstractmethod
    def attach(self, events: EventBus, listener: Car) -> None: ...

    @abstractmethod
    def update(self, car: Car) -> None: ...

    @abstractmethod
    def silence(self) -> None: ...

    @abstractmethod
    def toggle_mute(self) -> None: ...

    @staticmethod
    def create() -> "AudioSystem":
        try:
            pygame.mixer.init(MixerAudio.RATE, -16, 1, 512)
            return MixerAudio()
        except pygame.error:
            return NullAudio()


class NullAudio(AudioSystem):
    """Used when the machine has no audio device."""

    def attach(self, events: EventBus, listener: Car) -> None: pass
    def update(self, car: Car) -> None: pass
    def silence(self) -> None: pass
    def toggle_mute(self) -> None: pass


class MixerAudio(AudioSystem):
    RATE = 22050
    ENGINE_PITCHES = tuple(48 * 1.22 ** i for i in range(8))

    def __init__(self) -> None:
        self._rate, _, self._channels = pygame.mixer.get_init()
        engines = len(self.ENGINE_PITCHES)
        pygame.mixer.set_num_channels(engines + 9)
        pygame.mixer.set_reserved(engines + 1)
        self._engine_sounds = [self._engine_loop(f) for f in self.ENGINE_PITCHES]
        self._engine_channels = [pygame.mixer.Channel(i) for i in range(engines)]
        self._skid_channel = pygame.mixer.Channel(engines)
        noise = Random(1)
        self._skid = self._render(0.6, lambda t: 0.5 * noise.uniform(-1, 1) * (0.6 + 0.4 * math.sin(math.tau * 900 * t)))
        self._thud = self._render(0.25, lambda t: math.exp(-t * 18) * (noise.uniform(-.5, .5) + math.sin(math.tau * 70 * t) * .5))
        self._beep = self._tone(440, 0.18)
        self._go = self._tone(880, 0.45)
        self._chime = self._tone(1320, 0.3)
        self._listener: Car | None = None
        self._muted = False

    def _render(self, seconds: float, wave) -> pygame.mixer.Sound:
        samples = array("h")
        for i in range(int(seconds * self._rate)):
            value = int(max(-1.0, min(1.0, wave(i / self._rate))) * 32000)
            samples.extend([value] * self._channels)
        return pygame.mixer.Sound(buffer=samples.tobytes())

    def _tone(self, frequency: float, seconds: float) -> pygame.mixer.Sound:
        return self._render(seconds, lambda t: 0.35 * math.sin(math.tau * frequency * t)
                            * min(1, t * 200) * (1 - t / seconds))

    def _engine_loop(self, frequency: float) -> pygame.mixer.Sound:
        period = round(self._rate / frequency) / self._rate   # whole samples, so the loop is click-free

        def wave(t: float) -> float:
            phase = t / period * math.tau
            return 0.4 * math.sin(phase) + 0.25 * math.sin(2 * phase + .6) + 0.15 * math.sin(4 * phase + 1.1)

        return self._render(period * 24 + 0.1 / self._rate, wave)

    def attach(self, events: EventBus, listener: Car) -> None:
        self._listener = listener
        events.subscribe(CollisionEvent, self._on_collision)
        events.subscribe(CountdownEvent, self._on_countdown)
        events.subscribe(LapCompletedEvent, self._on_lap)
        for channel, sound in zip(self._engine_channels, self._engine_sounds):
            channel.play(sound, loops=-1)
            channel.set_volume(0)
        self._skid_channel.play(self._skid, loops=-1)
        self._skid_channel.set_volume(0)

    def _play(self, sound: pygame.mixer.Sound, volume: float) -> None:
        if not self._muted:
            channel = sound.play()
            if channel:
                channel.set_volume(volume)

    def _on_collision(self, event: CollisionEvent) -> None:
        if self._listener in event.cars:
            self._play(self._thud, min(1.0, event.impact / 350))

    def _on_countdown(self, event: CountdownEvent) -> None:
        self._play(self._beep if event.remaining else self._go, 0.6)

    def _on_lap(self, event: LapCompletedEvent) -> None:
        if event.car is self._listener:
            self._play(self._chime, 0.5)

    def update(self, car: Car) -> None:
        """Crossfade between the two engine loops closest to the current revs."""
        gear_position = car.speed / car.spec.max_speed * (len(self._engine_channels) - 1)
        loudness = 0.0 if self._muted else 0.16 + 0.14 * car.controls.throttle
        for i, channel in enumerate(self._engine_channels):
            channel.set_volume(loudness * max(0.0, 1 - abs(gear_position - i)))
        audible = car.is_skidding and not car.is_offroad and not self._muted
        self._skid_channel.set_volume(min(0.22, car.slip / 1200) if audible else 0)

    def silence(self) -> None:
        for channel in (*self._engine_channels, self._skid_channel):
            channel.set_volume(0)

    def toggle_mute(self) -> None:
        self._muted = not self._muted
        if self._muted:
            self.silence()
