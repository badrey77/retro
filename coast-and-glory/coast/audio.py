"""Everything that can be heard: engine, tyres, crashes, menu sounds and the radio."""
from __future__ import annotations

import math
import time
from abc import ABC, abstractmethod
from enum import Enum, auto
from random import Random

import pygame

from .drive import Run
from .drive.car import approach
from .events import (BumpEvent, CheckpointEvent, CountdownEvent, CrashEvent, DriftEndedEvent, FlowEvent, LandingEvent, LowTimeEvent,
                     NearMissEvent, PassengerEvent, PhotoEvent, RivalEvent, RunEndedEvent, SkillEvent, SmashEvent, SoundEvent, WreckageEvent)
from .radio import STATIONS, Broadcast, Receiver
from .synth import Synth


class Cue(Enum):
    MOVE = auto()
    CONFIRM = auto()
    BACK = auto()
    PHOTO = auto()
    FINALE = auto()
    GAME_OVER = auto()


class AudioSystem(ABC):
    def __init__(self, receiver: Receiver) -> None:
        self.receiver = receiver

    @abstractmethod
    def attach(self, run: Run) -> None: ...

    @abstractmethod
    def update(self, run: Run, dt: float) -> None:
        """The sounds of a run that is being driven."""

    @abstractmethod
    def silence(self) -> None:
        """Stop the sounds of the car. The radio goes on."""

    @abstractmethod
    def play(self, cue: Cue) -> None: ...

    @abstractmethod
    def tick(self, dt: float) -> None: ...

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def toggle_mute(self) -> None: ...

    @staticmethod
    def create(receiver: Receiver) -> "AudioSystem":
        try:
            pygame.mixer.init(MixerAudio.RATE, -16, 1, 512)
            return MixerAudio(receiver)
        except pygame.error:
            return NullAudio(receiver)


class NullAudio(AudioSystem):
    """Used when the machine has no audio device."""

    def attach(self, run: Run) -> None: pass
    def update(self, run: Run, dt: float) -> None: pass
    def silence(self) -> None: pass
    def play(self, cue: Cue) -> None: pass
    def tick(self, dt: float) -> None: self.receiver.step(dt)
    def close(self) -> None: pass
    def toggle_mute(self) -> None: pass


class MixerAudio(AudioSystem):
    RATE = 22050
    ENGINE_PITCHES = tuple(52 * 1.2 ** i for i in range(8))
    GEARS = (0.0, 0.16, 0.34, 0.55, 0.78, 1.25)    # shares of the top speed at which it shifts
    MUSIC_VOLUME, STATIC_VOLUME = 0.42, 0.07
    PLAYS_FOR = 65.0     # seconds at least, always to the end of the song

    def __init__(self, receiver: Receiver) -> None:
        super().__init__(receiver)
        self._rate, _, self._channels = pygame.mixer.get_init()
        engines = len(self.ENGINE_PITCHES)
        pygame.mixer.set_num_channels(engines + 6 + 12)
        pygame.mixer.set_reserved(engines + 6)
        self._engine_channels = [pygame.mixer.Channel(i) for i in range(engines)]
        self._skid_channel, self._rumble_channel, self._wind_channel, *self._music_channels = (pygame.mixer.Channel(engines + i) for i in range(6))
        self._synth = Synth(self._rate)
        self._engine_sounds = [self._engine_loop(f) for f in self.ENGINE_PITCHES]
        self._make_effects()
        self._make_radio_sounds()
        self._broadcast = Broadcast(self._rate, self._channels, receiver.station)
        self._songs: dict[str, list[pygame.mixer.Sound]] = {}
        self._playing, self._since = "", 0.0    # the key of the song that is heard, and when it began
        self._turned = receiver.changes
        self._wishes = [1.0, 0.0, 0.0]      # volume of the layers
        self._levels = [0.0, 0.0, 0.0]
        self._revs = 0.0
        self._is_muted = False

    def _sound(self, samples: list[float]) -> pygame.mixer.Sound:
        return pygame.mixer.Sound(buffer=Synth.pack(samples, self._channels))

    def _engine_loop(self, frequency: float) -> pygame.mixer.Sound:
        period = round(self._rate / frequency) / self._rate    # whole samples, so the loop is click-free

        def wave(t: float) -> float:
            phase = t / period * math.tau
            return 0.4 * math.sin(phase) + 0.25 * math.sin(2 * phase + .6) + 0.15 * math.sin(4 * phase + 1.1) + 0.08 * math.sin(6 * phase)

        return self._sound(self._synth.render(period * 24 + 0.1 / self._rate, wave))

    def _make_effects(self) -> None:
        synth, sound = self._synth, self._sound
        bell, brass = (0.7, 0.0, 0.25, 0.0, 0.1), (0.5, 0.35, 0.25, 0.15, 0.1)
        self._skid = sound(synth.noise(0.6, 0.0, lambda t: 0.5 * (0.6 + 0.4 * math.sin(math.tau * 900 * t))))
        self._rumble = sound(synth.noise(0.8, 0.9, lambda t: 2.0 * (0.7 + 0.3 * math.sin(math.tau * 20 * t))))
        self._wind = sound(synth.noise(1.5, 0.75, lambda t: 1.2 * (0.8 + 0.2 * math.sin(math.tau * t / 1.5))))
        thump = synth.tone(70, 0.25, 0.5)
        self._thud = sound([a + b for a, b in zip(thump, synth.noise(0.25, 0.0, lambda t: 0.5 * math.exp(-t * 18)))])
        self._pass = sound(synth.noise(0.45, 0.45, lambda t: 1.7 * math.sin(math.pi * t / 0.45) ** 3))
        self._surge = sound([a + b for a, b in zip(synth.sweep(240, 1300, 0.9, 0.22), synth.noise(0.9, 0.5, lambda t: 1.4 * math.sin(math.pi * t / 0.9) ** 2))])
        self._beep, self._go = sound(synth.tone(440, 0.18)), sound(synth.tone(880, 0.45))
        self._tick = sound(synth.tone(1320, 0.07, 0.3))
        self._chime = sound(synth.melody(((0, 10, 0.2), (0.09, 14, 0.2), (0.18, 17, 0.2), (0.27, 22, 0.7)), bell, 0.35))
        self._reward = sound(synth.melody(((0, 15, 0.12), (0.07, 22, 0.35)), bell, 0.28, 6))
        self._win = sound(synth.melody(((0, -2, 0.16), (0.16, -2, 0.16), (0.32, -2, 0.16), (0.48, 3, 0.5), (0.48, 7, 0.5), (0.98, 5, 0.25), (1.23, 10, 1.0), (1.23, 7, 1.0), (1.23, 3, 1.0)), brass, 0.22, 1.6))
        self._lose = sound(synth.melody(((0, 3, 0.3), (0.28, 2, 0.3), (0.56, 0, 0.3), (0.84, -5, 0.9)), brass, 0.25, 2))
        self._voice = sound(synth.melody(((0, 12, 0.09), (0.08, 17, 0.14)), bell, 0.25, 7))
        self._sigh = sound(synth.melody(((0, 8, 0.14), (0.13, 3, 0.26)), bell, 0.25, 5))
        self._horn = sound([a + b for a, b in zip(synth.melody(((0, 0, 0.14), (0.2, 0, 0.32)), brass, 0.2, 1), synth.melody(((0, 4, 0.14), (0.2, 4, 0.32)), brass, 0.2, 1))])
        boom = synth.noise(1.6, 0.93, lambda t: 5.5 * math.exp(-t * 3.2))
        tearing = synth.noise(1.6, 0.25, lambda t: 0.75 * math.exp(-t * 4) * (0.55 + 0.45 * math.sin(math.tau * 23 * t + 3 * math.sin(math.tau * 5 * t))))
        self._crash = sound([a + b for a, b in zip(boom, tearing)])
        crunch = synth.noise(0.55, 0.5, lambda t: 1.3 * math.exp(-t * 9))
        clang = synth.render(0.55, lambda t: 0.10 * math.exp(-t * 8) * sum(math.sin(math.tau * f * t) for f in (241, 397, 619)))
        self._crunch = sound([a + b for a, b in zip(crunch, clang)])
        rng, glass = Random(4), [0.0] * int(1.1 * self._rate)
        for _ in range(26):
            synth.add(glass, synth.tone(rng.uniform(2200, 5200), 0.16, 0.16), int(rng.uniform(0, 0.8) ** 1.6 * self._rate), 0.6)
        self._glass = sound(glass)
        self._strange = self._make_strange_sounds()
        self._cues = {Cue.GAME_OVER: sound(synth.melody(((0, 3, 0.5), (0.45, 2, 0.5), (0.9, 1, 0.5), (1.35, 0, 0.35), (1.7, -5, 0.35), (2.05, -9, 1.6), (2.05, -5, 1.6), (2.05, 0, 1.6)), bell, 0.24, 1.6)),
                      Cue.MOVE: sound(synth.tone(620, 0.05, 0.22)), Cue.CONFIRM: sound(synth.melody(((0, 3, 0.08), (0.06, 10, 0.16)), bell, 0.28, 8)),
                      Cue.PHOTO: sound([a + b for a, b in zip(synth.noise(0.32, 0.1, lambda t: 1.1 * (math.exp(-t * 70) + (t > 0.13) * math.exp(-(t - 0.13) * 60))),
                                                              synth.melody(((0.14, 19, 0.16), ), bell, 0.12, 6) + [0.0] * self._rate)]),
                      Cue.FINALE: sound(synth.melody(((0, -9, 2.6), (0.0, -2, 2.6), (0.18, 3, 2.4), (0.36, 7, 2.2), (0.54, 10, 2.0), (0.72, 15, 2.0), (0.9, 19, 2.4), (1.5, 22, 0.4), (1.7, 19, 0.4), (1.9, 27, 2.0)), bell, 0.2, 1.2)),
                      Cue.BACK: sound(synth.melody(((0, 3, 0.08), (0.06, -4, 0.16)), bell, 0.28, 8))}

    def _make_radio_sounds(self) -> None:
        synth, sound = self._synth, self._sound
        self._static = sound(synth.noise(1.2, 0.1, lambda t: 0.5 * (0.6 + 0.4 * math.sin(math.tau * 5 / 1.2 * t) * math.sin(math.tau * 40 / 1.2 * t))))
        self._jingles = {station.name: sound(synth.melody(station.jingle, (0.7, 0.0, 0.25, 0.0, 0.1), 0.25, 4)) for station in STATIONS}

    def _make_strange_sounds(self) -> dict[str, pygame.mixer.Sound]:
        """What can be heard in the stories, by the names of the SoundEvents."""
        synth, sound, rng = self._synth, self._sound, Random(8)
        cheer = [0.0] * int(0.95 * self._rate)
        for _ in range(17):
            low = rng.uniform(700, 1500)
            synth.add(cheer, synth.sweep(low, low * rng.uniform(1.2, 1.9), rng.uniform(0.09, 0.2), 0.12), int(rng.uniform(0, 0.7) * self._rate), 1)
        cluck = [0.0] * int(0.75 * self._rate)
        for at, start, end, length in ((0, 520, 380, 0.09), (0.13, 520, 380, 0.09), (0.26, 540, 390, 0.09), (0.39, 480, 980, 0.32)):
            for harmonic, loudness in ((1, 0.3), (2, 0.18), (3, 0.12)):
                synth.add(cluck, synth.sweep(start * harmonic, end * harmonic, length, loudness), int(at * self._rate), 1)
        thump = [a + b for a, b in zip(synth.sweep(74, 34, 0.5, 0.8), synth.noise(0.5, 0.95, lambda t: 3 * math.exp(-t * 9)))]
        return {
            "ufo": sound(synth.render(0.85, lambda t: 0.16 * math.sin(math.pi * t / 0.85) * sum(math.sin(math.tau * f * t + 3.2 * math.sin(math.tau * 7 / 0.85 * t)) for f in (330, 495)))),
            "cheer": sound(cheer),
            "Leap": sound([a + b for a, b in zip(synth.sweep(180, 720, 0.45, 0.4), synth.sweep(362, 1450, 0.45, 0.16))]),
            "Slow motion": sound([a + b for a, b in zip(synth.sweep(900, 110, 1.1, 0.3), synth.sweep(1350, 164, 1.1, 0.15))]),
            "shot": sound([a + b for a, b in zip(synth.noise(0.22, 0.15, lambda t: 1.0 * math.exp(-t * 34)), synth.sweep(260, 60, 0.22, 0.5))]),
            "siren": sound(synth.render(1.18, lambda t: 0.17 * min(1, t * 40, (1.18 - t) * 40) * sum(h * math.sin(math.tau * n * (585 if t < 0.59 else 440) * t) for n, h in ((1, 1), (2, 0.5), (3, 0.35))))),
            "clank": sound(synth.render(0.5, lambda t: 0.13 * math.exp(-t * 10) * sum(math.sin(math.tau * f * t) for f in (312, 503, 871, 1240)))),
            "splash": sound(synth.noise(0.4, 0.55, lambda t: 2.2 * math.sin(math.pi * min(1, t / 0.4)) ** 2 * (0.6 + 0.4 * math.sin(math.tau * 19 * t)))),
            "cluck": sound(cluck), "thump": sound(thump),
            "screech": sound(synth.render(0.6, lambda t: 0.3 * math.sin(math.pi * t / 0.6) * math.sin(math.tau * (1150 + 350 * math.sin(math.pi * t / 0.6)) * t + 5 * math.sin(math.tau * 62 * t)))),
            "roar": sound([a + b for a, b in zip(synth.noise(1.7, 0.86, lambda t: 4.5 * math.sin(math.pi * t / 1.7) ** 1.5 * (0.6 + 0.4 * math.sin(math.tau * 31 * t))),
                                                 synth.render(1.7, lambda t: 0.3 * math.sin(math.pi * t / 1.7) * math.sin(math.tau * (120 - 28 * t) * t + 2.5 * math.sin(math.tau * 33 * t))))]),
        }

    SMASHED = {"ram": "clank", "slime": "splash", "barrel": "clank", "cone": "clank", "chicken": "cluck", "raptor": "screech", "shot": "clank"}

    def attach(self, run: Run) -> None:
        listen = run.events.subscribe
        listen(SoundEvent, lambda event: self._play(self._strange[event.name], event.volume))
        listen(SkillEvent, lambda event: self._play(self._surge if event.name == "Dash" else self._strange[event.name], 0.8))
        listen(SmashEvent, lambda event: self._play(self._strange[self.SMASHED[event.kind]], 0.8) if event.kind in self.SMASHED else None)
        listen(CountdownEvent, lambda event: self._play(self._beep if event.remaining else self._go, 0.6))
        listen(LowTimeEvent, lambda event: self._play(self._tick, 0.5))
        listen(NearMissEvent, lambda event: self._play(self._pass, 0.7))
        listen(DriftEndedEvent, lambda event: self._play(self._reward, 0.45))
        listen(FlowEvent, lambda event: self._play(self._surge, 0.8))
        listen(CheckpointEvent, lambda event: self._play(self._chime, 0.7))
        listen(RunEndedEvent, lambda event: self._play(self._win if event.arrived else self._lose, 0.7))
        listen(BumpEvent, lambda event: self._play(self._thud, 0.4 + 0.6 * event.force))
        listen(LandingEvent, lambda event: self._play(self._thud, 0.25 + 0.4 * event.force))
        listen(CrashEvent, lambda event: self._play(self._crash, 0.9))
        listen(WreckageEvent, self._on_wreckage)
        listen(PassengerEvent, lambda event: self._play(self._reward if event.is_happy else self._sigh if event.is_happy is False else self._voice, 0.55))
        listen(PhotoEvent, lambda event: self.play(Cue.PHOTO))
        listen(RivalEvent, lambda event: self._play(self._horn if event.is_beaten is None else self._chime if event.is_beaten else self._sigh, 0.7))
        for channel, sound in ((*zip(self._engine_channels, self._engine_sounds), (self._skid_channel, self._skid),
                                (self._rumble_channel, self._rumble), (self._wind_channel, self._wind))):
            channel.play(sound, loops=-1)
            channel.set_volume(0)

    def _on_wreckage(self, event: WreckageEvent) -> None:
        self._play(self._crunch, 0.25 + 0.65 * event.force)
        if event.breaks_glass:
            self._play(self._glass, 0.7)

    def _play(self, sound: pygame.mixer.Sound, volume: float) -> None:
        if not self._is_muted:
            channel = sound.play()
            if channel:
                channel.set_volume(volume)

    def play(self, cue: Cue) -> None:
        self._play(self._cues[cue], 0.5)

    def update(self, run: Run, dt: float) -> None:
        car, share = run.car, run.car.speed / run.car.TOP_SPEED
        self._wishes = [1.0, 1.0 if run.flow.level > 0.3 or run.flow.is_active else 0.0, 1.0 if run.flow.is_active or run.flow.level > 0.7 else 0.0]
        audible = not self._is_muted and not run.is_wrecked
        gear = max(i for i, start in enumerate(self.GEARS[:-1]) if share >= start)
        low, high = self.GEARS[gear], self.GEARS[gear + 1]
        revs = (0.42 if gear else 0.05) + (0.58 if gear else 0.7) * (share - low) / (high - low)
        if car.is_flying:
            revs += 0.15
        self._revs = approach(self._revs, min(1.0, revs), 9, dt)
        at, loudness = max(0.0, min(1.0, self._revs * car.model.voice)) * (len(self._engine_channels) - 1), 0.12 + 0.13 * car.controls.throttle if audible else 0.0
        for i, channel in enumerate(self._engine_channels):
            channel.set_volume(loudness * max(0.0, 1 - abs(at - i)))
        self._skid_channel.set_volume(0.20 if audible and car.drift and not car.is_flying and not car.is_off_road else 0)
        self._rumble_channel.set_volume(min(0.4, car.speed / 700) if audible and car.is_off_road else 0)
        self._wind_channel.set_volume(0.22 * min(1.2, share) ** 2 if audible else 0)

    def silence(self) -> None:
        self._wishes = [1.0, 0.0, 0.0]
        for channel in (*self._engine_channels, self._skid_channel, self._rumble_channel, self._wind_channel):
            channel.set_volume(0)

    def tick(self, dt: float) -> None:
        radio = self.receiver
        radio.step(dt)
        if self._turned != radio.changes:
            self._turned, self._playing, self._levels = radio.changes, "", [0.0, 0.0, 0.0]
            self._music_channels[0].play(self._static, loops=-1)    # until the song begins
            for channel in self._music_channels[1:]:
                channel.stop()
            self._play(self._jingles[radio.station.name], 0.45)
        key = radio.song.key
        if self._playing != key:
            self._begin(key)
        elif time.perf_counter() - self._since >= self._length(key):
            radio.next_song()
        is_static = not self._playing
        for i, channel in enumerate(self._music_channels):
            self._levels[i] = approach(self._levels[i], 1.0 if is_static else self._wishes[i], 1.8, dt)
            channel.set_volume(0 if self._is_muted or not radio.is_on else self.STATIC_VOLUME if is_static else self.MUSIC_VOLUME * self._levels[i])

    def _length(self, key: str) -> float:
        once = self._songs[key][0].get_length()
        return once * math.ceil(self.PLAYS_FOR / once)

    def _begin(self, key: str) -> None:
        """Start the song as soon as it has been composed; its layers are loaded one per frame."""
        layers = self._songs.setdefault(key, [])
        if len(layers) < 3:
            if key in self._broadcast.songs:
                layers.append(pygame.mixer.Sound(buffer=self._broadcast.songs[key][len(layers)]))
                if len(layers) == 3:
                    self._broadcast.songs[key] = []    # not needed any more
            return
        self._playing, self._levels, self._since = key, [0.0, 0.0, 0.0], time.perf_counter()
        for channel, layer in zip(self._music_channels, layers):
            channel.play(layer, loops=-1)

    def close(self) -> None:
        self._broadcast.close()

    def toggle_mute(self) -> None:
        self._is_muted = not self._is_muted
