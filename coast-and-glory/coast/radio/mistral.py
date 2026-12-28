"""Radio Mistral: warm chords, slap bass and congas."""
from __future__ import annotations

import math
from functools import cached_property

from ..synth import Synth
from .studio import Recorder


class OpenRoad:
    """Sunny and relaxed: slap bass, warm chords, congas, and a melody for those who drive with style."""

    TEMPO = 112
    CHORDS = ((53, 60, 64, 69), (55, 59, 65, 69), (52, 59, 62, 67), (57, 60, 64, 67),
              (50, 60, 65, 69), (55, 59, 65, 71), (48, 59, 64, 67), (48, 58, 64, 69)) * 2
    MELODY = ((0, 76, 3), (3, 77, 3), (6, 76, 2), (8, 72, 6), (16, 74, 3), (19, 76, 3), (22, 74, 2), (24, 71, 7), (34, 71, 2), (36, 74, 2), (38, 79, 4),
              (42, 78, 2), (44, 79, 4), (48, 76, 10), (64, 77, 3), (67, 76, 3), (70, 74, 2), (72, 77, 6), (80, 79, 3), (83, 77, 3), (86, 74, 2),
              (88, 71, 6), (96, 72, 3), (99, 74, 3), (102, 76, 8), (112, 74, 3), (115, 72, 3), (118, 70, 8))
    BASS = (1.0, 0.55, 0.35, 0.2, 0.1)
    PAD = (0.8, 0.22, 0.08)
    KEYS = (0.8, 0.0, 0.34, 0.0, 0.12)
    LEAD = (0.7, 0.35, 0.25, 0.12, 0.08)

    def __init__(self, synth: Synth) -> None:
        self._synth = synth

    def layers(self) -> list[list[float]]:
        """Groove, drums and melody, all of the same length."""
        layers = [self._groove(), self._drums(), self._lead()]
        peak = 0.0
        for together in zip(*layers):
            loudness = abs(sum(together))
            if loudness > peak:
                peak = loudness
        return [[sample * 0.9 / peak for sample in layer] for layer in layers]

    def _recorder(self) -> Recorder:
        return Recorder(self._synth, self.TEMPO, len(self.CHORDS))

    def _groove(self) -> list[float]:
        layer = self._recorder()
        for bar, chord in enumerate(self.CHORDS):
            start, root = bar * 16, chord[0] - 12
            for at, pitch, length in ((0, 0, 3), (3, 12, 1), (6, 0, 2), (8, 7, 2), (11, 12, 1), (13, 10, 1.5), (14.5, 12, 1.5)):
                layer.note(start + at, root + pitch, length, self.BASS, 0.26, decay=6)
            for pitch in chord[1:]:
                layer.note(start, pitch, 16, self.PAD, 0.07, decay=0.6, attack=0.06)
                for at in (2, 5, 10, 12):
                    layer.note(start + at, pitch + 12, 1.6, self.KEYS, 0.045, decay=9)
            for at in range(0, 16, 2):
                layer.place(self._shaker, start + at, 0.05 if at % 4 else 0.09)
        return layer.samples

    def _drums(self) -> list[float]:
        layer = self._recorder()
        for bar in range(len(self.CHORDS)):
            start = bar * 16
            for sound, loudness, beats in ((self._kick, 0.52, (0, 6, 8, 14) if bar % 2 else (0, 7, 8)), (self._snare, 0.32, (4, 12)),
                                           (self._hat, 0.10, range(16)), (self._conga(210), 0.20, (3, 10, 11)), (self._conga(150), 0.22, (6, 14))):
                for beat in beats:
                    layer.place(sound, start + beat, loudness)
            if bar % 8 == 7:
                for beat, pitch in ((12, 260), (13, 220), (14, 180), (15, 140)):
                    layer.place(self._conga(pitch), start + beat, 0.34)
        return layer.samples

    def _lead(self) -> list[float]:
        layer = self._recorder()
        for part in (0, 128):
            for at, pitch, length in self.MELODY:
                layer.note(part + at, pitch, length + 1, self.LEAD, 0.17, decay=1.8, attack=0.012)
                layer.note(part + at + 3, pitch, length, self.LEAD, 0.05, decay=2.5, attack=0.012)    # echo
                if part:
                    layer.note(part + at, pitch - 12, length + 1, self.KEYS, 0.10, decay=2)
        for bar, chord in enumerate(self.CHORDS):
            for i, step in enumerate((1, 2, 3, 2, 1, 3, 2, 3)):
                layer.note(bar * 16 + i * 2, chord[step] + 24, 2, self.KEYS, 0.035, decay=7)
        return layer.samples

    @cached_property
    def _kick(self) -> list[float]:
        return self._synth.render(0.24, lambda t: math.sin(math.tau * (50 * t + 3 * (1 - math.exp(-t * 30)))) * math.exp(-t * 13))

    @cached_property
    def _snare(self) -> list[float]:
        return self._synth.noise(0.2, 0.2, lambda t: math.exp(-t * 20) * 1.3)

    @cached_property
    def _hat(self) -> list[float]:
        return self._synth.noise(0.05, 0.0, lambda t: math.exp(-t * 85), seed=2)

    @cached_property
    def _shaker(self) -> list[float]:
        return self._synth.noise(0.09, 0.0, lambda t: math.sin(math.pi * min(1, t / 0.09)), seed=3)

    def _conga(self, pitch: float) -> list[float]:
        return self._synth.render(0.2, lambda t: math.sin(math.tau * (pitch * t + 0.4 * (1 - math.exp(-t * 60)))) * math.exp(-t * 17))


class NightRide(OpenRoad):
    """For the evening: a steady pulse in a minor key, a deep beat and a slow, wide melody."""

    TEMPO = 104
    CHORDS = ((57, 60, 64, 71), (53, 60, 64, 69), (48, 59, 64, 67), (55, 59, 62, 69),
              (57, 60, 64, 71), (53, 57, 64, 69), (50, 60, 65, 69), (52, 59, 62, 68)) * 2
    MELODY = ((0, 76, 6), (6, 74, 2), (8, 72, 4), (12, 71, 4), (16, 72, 10), (28, 69, 4), (32, 67, 6), (38, 72, 2), (40, 76, 8), (48, 74, 12),
              (64, 76, 6), (70, 79, 2), (72, 81, 8), (80, 79, 4), (84, 76, 4), (88, 72, 8), (96, 74, 6), (102, 72, 2), (104, 69, 8), (112, 71, 6), (118, 68, 2), (120, 71, 8))
    BASS = (1.0, 0.7, 0.5, 0.35, 0.25, 0.15)
    PAD = (0.7, 0.35, 0.2, 0.1)
    LEAD = (0.8, 0.1, 0.4, 0.05, 0.2)

    def _groove(self) -> list[float]:
        layer = self._recorder()
        for bar, chord in enumerate(self.CHORDS):
            start, root = bar * 16, chord[0] - (24 if chord[0] > 52 else 12)
            for at in range(0, 16, 2):
                layer.note(start + at, root + (12 if at % 4 else 0), 1.8, self.BASS, 0.20, decay=7)
            for pitch in chord[1:]:
                layer.note(start, pitch, 17, self.PAD, 0.085, decay=0.4, attack=0.09)
            for i in range(16):
                layer.note(start + i, chord[1 + (i * 2 + i // 4) % 3] + 12, 1.2, self.KEYS, 0.03 if i % 4 else 0.045, decay=9)
        return layer.samples

    def _drums(self) -> list[float]:
        layer = self._recorder()
        for bar in range(len(self.CHORDS)):
            start = bar * 16
            for sound, loudness, beats in ((self._kick, 0.55, (0, 4, 8, 12)), (self._snare, 0.34, (4, 12)), (self._hat, 0.12, (2, 6, 10, 14)),
                                           (self._shaker, 0.05, range(16))):
                for beat in beats:
                    layer.place(sound, start + beat, loudness)
            if bar % 4 == 3:
                for beat, pitch in ((13, 170), (14, 140), (15, 110)):
                    layer.place(self._conga(pitch), start + beat, 0.34)
        return layer.samples
