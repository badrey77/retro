"""Everything that can be heard: engine, effects, menu sounds and music."""
from __future__ import annotations

import math
from abc import ABC, abstractmethod
from enum import Enum, auto
from random import Random

import pygame

from .entities import Car
from .entities.status import Repairing
from .events import (CarEliminatedEvent, CarFinishedEvent, CoinCollectedEvent, CollisionEvent, CountdownEvent,
                     EventBus, HazardHitEvent, LapCompletedEvent, PartWornEvent, PowerUpUsedEvent, RepairEndedEvent,
                     TakedownEvent, TimeBonusEvent, WreckageEvent)
from .music import Soundtrack, Track
from .profiles import SoundSettings
from .race.instant import Dash, NitroBottle, Zap
from .synth import Synth


class Cue(Enum):
    """Sounds that a screen can ask for."""

    MOVE = auto()
    CONFIRM = auto()
    BACK = auto()
    BUY = auto()
    REFUSED = auto()
    SELL = auto()


class AudioSystem(ABC):
    def __init__(self) -> None:
        self.settings = SoundSettings()    # belongs to the current profile

    @abstractmethod
    def attach(self, events: EventBus, listener: Car) -> None: ...

    @abstractmethod
    def update(self, car: Car) -> None: ...

    @abstractmethod
    def silence(self) -> None: ...

    @abstractmethod
    def toggle_mute(self) -> None: ...

    @abstractmethod
    def play(self, cue: Cue) -> None: ...

    @abstractmethod
    def tick(self, track: Track) -> None:
        """Called on every frame with the music that should be playing."""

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
    def play(self, cue: Cue) -> None: pass
    def tick(self, track: Track) -> None: pass


class MixerAudio(AudioSystem):
    RATE = 22050
    ENGINE_PITCHES = tuple(48 * 1.22 ** i for i in range(8))

    MUSIC_VOLUME = 0.32
    FADE = 700    # milliseconds

    def __init__(self) -> None:
        super().__init__()
        self._rate, _, self._channels = pygame.mixer.get_init()
        engines = len(self.ENGINE_PITCHES)
        loops = [engines + i for i in range(4)]    # skid, rumble, tools and music
        pygame.mixer.set_num_channels(engines + len(loops) + 10)
        pygame.mixer.set_reserved(engines + len(loops))
        self._engine_channels = [pygame.mixer.Channel(i) for i in range(engines)]
        self._skid_channel, self._rumble_channel, self._tools_channel, self._music_channel = map(
            pygame.mixer.Channel, loops)
        self._synth = Synth(self._rate)
        self._engine_sounds = [self._engine_loop(f) for f in self.ENGINE_PITCHES]
        self._make_effects()
        self._soundtrack = Soundtrack(self._rate, self._channels)
        self._songs: dict[Track, pygame.mixer.Sound] = {}
        self._playing: Track | None = None
        self._listener: Car | None = None
        self._muted = False

    def _sound(self, samples: list[float]) -> pygame.mixer.Sound:
        return pygame.mixer.Sound(buffer=Synth.pack(samples, self._channels))

    def _make_effects(self) -> None:
        synth, sound = self._synth, self._sound
        bell, brass = (0.7, 0.0, 0.25, 0.0, 0.1), (0.5, 0.35, 0.25, 0.15, 0.1)
        skid = synth.noise(0.6, 0.0, lambda t: 0.5 * (0.6 + 0.4 * math.sin(math.tau * 900 * t)))
        self._skid = sound(skid)
        self._rumble = sound(synth.noise(0.8, 0.9, lambda t: 2.0 * (0.7 + 0.3 * math.sin(math.tau * 20 * t))))
        self._tools = sound(synth.noise(0.5, 0.1, lambda t: 0.5 * math.exp(-(t % 0.0625) * 90) * (t < 0.36)))
        thump = synth.tone(70, 0.25, 0.5)
        self._thud = sound([a + b for a, b in zip(thump, synth.noise(0.25, 0.0, lambda t: 0.5 * math.exp(-t * 18)))])
        self._make_crash_sounds()
        self._beep = sound(synth.tone(440, 0.18))
        self._go = sound(synth.tone(880, 0.45))
        self._chime = sound(synth.melody(((0, 15, 0.25), (0.09, 22, 0.4)), bell, 0.35))
        self._pickup = sound(synth.sweep(500, 1100, 0.22))
        self._whoosh = sound(synth.noise(0.7, 0.55, lambda t: 2.0 * math.sin(math.pi * t / 0.7) ** 2))
        self._zap = sound(synth.render(0.45, lambda t: 0.4 * math.exp(-t * 7) * math.copysign(1, math.sin(
            math.tau * (90 + 60 * math.sin(math.tau * 31 * t)) * t))))
        self._squeal = sound(synth.sweep(900, 520, 0.6, 0.22))
        self._power_sounds = {Dash: self._whoosh, NitroBottle: self._whoosh, Zap: self._zap}
        self._hurt = sound(synth.sweep(620, 130, 0.5))
        self._coin = sound(synth.melody(((0, 14, 0.08), (0.06, 19, 0.3)), bell, 0.32, 9))
        self._gold = sound(synth.melody(((0, 14, 0.1), (0.07, 19, 0.1), (0.14, 26, 0.5)), bell, 0.36, 6))
        self._win = sound(synth.melody(((0, -2, 0.16), (0.16, -2, 0.16), (0.32, -2, 0.16), (0.48, 3, 0.5), (0.48, 7, 0.5),
                                        (0.98, 5, 0.25), (1.23, 10, 1.0), (1.23, 7, 1.0), (1.23, 3, 1.0)), brass, 0.22, 1.6))
        self._lose = sound(synth.melody(((0, 3, 0.3), (0.28, 2, 0.3), (0.56, 0, 0.3), (0.84, -5, 0.9)), brass, 0.25, 2))
        self._cues = {
            Cue.MOVE: sound(synth.tone(620, 0.05, 0.22)),
            Cue.CONFIRM: sound(synth.melody(((0, 3, 0.08), (0.06, 10, 0.16)), bell, 0.28, 8)),
            Cue.BACK: sound(synth.melody(((0, 3, 0.08), (0.06, -4, 0.16)), bell, 0.28, 8)),
            Cue.BUY: sound(synth.melody(((0, 14, 0.07), (0.07, 14, 0.07), (0.16, 22, 0.5), (0.16, 26, 0.5)), bell, 0.28, 6)),
            Cue.SELL: sound(synth.melody(((0, 26, 0.07), (0.07, 22, 0.07), (0.14, 19, 0.07), (0.24, 14, 0.5)), bell, 0.28, 6)),
            Cue.REFUSED: sound(synth.melody(((0, -17, 0.12), (0.14, -17, 0.2)), brass, 0.3, 3)),
        }

    def _make_crash_sounds(self) -> None:
        """Long and deep, as crashes are mostly heard in slow motion."""
        synth, sound = self._synth, self._sound
        boom = synth.noise(1.6, 0.93, lambda t: 5.5 * math.exp(-t * 3.2))
        tearing = synth.noise(1.6, 0.25, lambda t: 0.75 * math.exp(-t * 4) * (0.55 + 0.45 * math.sin(math.tau * 23 * t + 3 * math.sin(math.tau * 5 * t))))
        ringing = synth.render(1.6, lambda t: 0.09 * math.exp(-t * 3) * sum(math.sin(math.tau * f * t) for f in (187, 311, 467, 683)))
        self._crash = sound([a + b + c for a, b, c in zip(boom, tearing, ringing)])
        crunch = synth.noise(0.55, 0.5, lambda t: 1.3 * math.exp(-t * 9))
        clang = synth.render(0.55, lambda t: 0.10 * math.exp(-t * 8) * sum(math.sin(math.tau * f * t) for f in (241, 397, 619)))
        self._crunch = sound([a + b for a, b in zip(crunch, clang)])
        rng, glass = Random(4), [0.0] * int(1.1 * self._rate)
        for _ in range(26):
            synth.add(glass, synth.tone(rng.uniform(2200, 5200), 0.16, 0.16), int(rng.uniform(0, 0.8) ** 1.6 * self._rate), 0.6)
        self._glass = sound(glass)

    def _engine_loop(self, frequency: float) -> pygame.mixer.Sound:
        period = round(self._rate / frequency) / self._rate   # whole samples, so the loop is click-free

        def wave(t: float) -> float:
            phase = t / period * math.tau
            return 0.4 * math.sin(phase) + 0.25 * math.sin(2 * phase + .6) + 0.15 * math.sin(4 * phase + 1.1)

        return self._sound(self._synth.render(period * 24 + 0.1 / self._rate, wave))

    def attach(self, events: EventBus, listener: Car) -> None:
        self._listener = listener
        events.subscribe(CollisionEvent, self._on_collision)
        events.subscribe(CountdownEvent, self._on_countdown)
        events.subscribe(TakedownEvent, self._on_takedown)
        events.subscribe(WreckageEvent, self._on_wreckage)
        events.subscribe(LapCompletedEvent, self._on_lap)
        events.subscribe(PowerUpUsedEvent, self._on_power_up)
        events.subscribe(CarEliminatedEvent, lambda event: self._play(self._hurt, 0.5))
        events.subscribe(PartWornEvent, self._on_wear)
        events.subscribe(TimeBonusEvent, lambda event: self._play(self._pickup, 0.4))
        events.subscribe(CoinCollectedEvent, lambda event: self._play(self._gold if event.value.gold else self._coin, 0.5))
        events.subscribe(HazardHitEvent, self._on_hazard)
        events.subscribe(RepairEndedEvent, self._on_repair_ended)
        events.subscribe(CarFinishedEvent, self._on_finish)
        for channel, sound in zip(self._engine_channels, self._engine_sounds):
            channel.play(sound, loops=-1)
            channel.set_volume(0)
        for channel, sound in ((self._skid_channel, self._skid), (self._rumble_channel, self._rumble),
                               (self._tools_channel, self._tools)):
            channel.play(sound, loops=-1)
            channel.set_volume(0)

    @property
    def _effects_audible(self) -> bool:
        return self.settings.effects and not self._muted

    def play(self, cue: Cue) -> None:
        self._play(self._cues[cue], 0.5)

    def tick(self, track: Track) -> None:
        if track not in self._songs:
            data = self._soundtrack.take(track)
            if data:
                self._songs[track] = pygame.mixer.Sound(buffer=data)
        if track is not self._playing and track in self._songs:
            self._music_channel.play(self._songs[track], loops=-1, fade_ms=self.FADE)
            self._playing = track
        audible = self.settings.music and not self._muted
        self._music_channel.set_volume(self.MUSIC_VOLUME if audible else 0)

    def _on_repair_ended(self, event: RepairEndedEvent) -> None:
        if event.car is self._listener:
            self._play(self._cues[Cue.BUY if event.is_complete else Cue.REFUSED], 0.5)

    def _on_finish(self, event: CarFinishedEvent) -> None:
        if event.car is self._listener:
            self._play(self._win if event.position == 1 else self._lose, 0.7)

    def _play(self, sound: pygame.mixer.Sound, volume: float) -> None:
        if self._effects_audible:
            channel = sound.play()
            if channel:
                channel.set_volume(volume)

    def _on_collision(self, event: CollisionEvent) -> None:
        if self._listener in event.cars:
            self._play(self._thud, min(1.0, event.impact / 350))

    def _nearness(self, car: Car) -> float:
        return max(0.0, 1 - car.position.distance_to(self._listener.position) / 1400)

    def _on_takedown(self, event: TakedownEvent) -> None:
        self._play(self._crash, 0.9 * self._nearness(event.victim))

    def _on_wreckage(self, event: WreckageEvent) -> None:
        loudness = self._nearness(event.car)
        self._play(self._crunch, loudness * (0.25 + 0.65 * event.force))
        if event.breaks_glass:
            self._play(self._glass, 0.7 * loudness)

    def _on_countdown(self, event: CountdownEvent) -> None:
        self._play(self._beep if event.remaining else self._go, 0.6)

    def _on_lap(self, event: LapCompletedEvent) -> None:
        if event.car is self._listener:
            self._play(self._chime, 0.5)

    def _on_hazard(self, event: HazardHitEvent) -> None:
        if event.car is self._listener:
            self._play(self._pickup if event.is_blocked else self._squeal, 0.6)

    def _on_wear(self, event: PartWornEvent) -> None:
        if event.car is self._listener:
            self._play(self._hurt, 0.45)

    def _on_power_up(self, event: PowerUpUsedEvent) -> None:
        if event.user is self._listener:
            self._play(self._power_sounds.get(type(event.power_up), self._pickup), 0.6)
        elif self._listener in event.hit:
            self._play(self._hurt, 0.6)

    def update(self, car: Car) -> None:
        """Crossfade between the two engine loops closest to the current revs."""
        gear_position = min(1.0, car.speed / car.spec.max_speed) * (len(self._engine_channels) - 1)
        audible = self._effects_audible
        loudness = 0.13 + 0.12 * car.controls.throttle if audible else 0.0
        for i, channel in enumerate(self._engine_channels):
            channel.set_volume(loudness * max(0.0, 1 - abs(gear_position - i)))
        skids = audible and car.is_skidding and not car.is_offroad
        self._skid_channel.set_volume(min(0.22, car.slip / 1200) if skids else 0)
        self._rumble_channel.set_volume(min(0.35, car.speed / 900) if audible and car.is_offroad else 0)
        is_repairing = any(isinstance(status, Repairing) for status in car.statuses)
        self._tools_channel.set_volume(0.35 if audible and is_repairing else 0)

    def silence(self) -> None:
        """Stop the sounds of the car. The music goes on."""
        for channel in (*self._engine_channels, self._skid_channel, self._rumble_channel, self._tools_channel):
            channel.set_volume(0)

    def toggle_mute(self) -> None:
        self._muted = not self._muted
        if self._muted:
            self.silence()
