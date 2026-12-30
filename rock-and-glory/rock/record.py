"""The band goes into the studio: from the notation of a song to its sound, without the drums."""
from __future__ import annotations

import numpy as np

from . import synth
from .game.chart import Stroke
from .game.songs import Section, Song, Tone, chord_of, read_notes, read_pattern
from .synth import RATE, hertz

TAIL = 3.0       # seconds after the last bar


def _tones(section: Section, song: Song, line: str, is_bass: bool) -> list[Tone]:
    """Guitar or bass, as notes: written out, or a pattern on the chords."""
    if " " in line:
        return read_notes(line)[0]
    found = []
    for bar, chord in enumerate(section.chords.split()):
        root, _ = chord_of(chord)
        for start, steps, is_muted in read_pattern(line):
            found.append(Tone(bar * song.steps + start, steps, root, is_muted, not is_muted and not is_bass))
    return found


class Recording:
    def __init__(self, song: Song) -> None:
        self.song = song
        self.size = int((song.end + TAIL) * RATE)
        self._step = song.beat / song.steps_per_beat

    def _bus(self) -> np.ndarray:
        return np.zeros(self.size, np.float32)

    def _put(self, bus: np.ndarray, samples: np.ndarray, time: float, loud: float) -> None:
        at = max(0, int(time * RATE))
        part = samples[:self.size - at]
        bus[at:at + len(part)] += part * loud

    def _sections(self):
        first = 0
        for section in self.song.sections:
            yield section, first
            first += section.bars * self.song.steps

    def _length(self, steps: float) -> float:
        return round(steps * self._step, 4)

    def guitars(self) -> tuple[np.ndarray, np.ndarray]:
        """Played twice, left and right, never quite the same."""
        rng, sides = np.random.default_rng(5), []
        for detune, late in ((-0.045, 0.0), (0.05, 0.009)):
            bus = self._bus()
            for section, first in self._sections():
                for tone in _tones(section, self.song, section.guitar, False):
                    time = self.song.time_of(first + tone.step) + late + rng.uniform(0, 0.005)
                    for extra, loud in ((0, 1.0), (7, 0.8), (12, 0.6)) if tone.is_power else ((0, 1.1),):
                        note = synth.string(hertz(tone.pitch + extra + detune), self._length(tone.steps), tone.is_muted)
                        self._put(bus, note, time, loud * section.loud)
            sides.append(synth.shaped(np.tanh(5.5 * bus), synth.cabinet))
        return sides[0], sides[1]

    def bass(self) -> np.ndarray:
        bus = self._bus()
        for section, first in self._sections():
            is_riff = section.bass == "riff"
            for tone in _tones(section, self.song, section.guitar if is_riff else section.bass, True):
                note = synth.string(hertz(tone.pitch - 12), self._length(tone.steps) * 0.96, False, 0.12)
                self._put(bus, note, self.song.time_of(first + tone.step), 1.0)
        return synth.shaped(np.tanh(1.8 * bus), synth.band(38, 1900, 2))

    def organ(self) -> np.ndarray:
        """Long chords, in the middle of everything."""
        bus = self._bus()
        for section, first in self._sections():
            if not section.organ:
                continue
            long = self._length(self.song.steps)
            t = synth.times(long + 0.05)
            for bar, chord in enumerate(section.chords.split()):
                root, is_minor = chord_of(chord)
                mix = np.zeros_like(t)
                for interval in (12, 15 if is_minor else 16, 19, 24):
                    f = hertz(root + interval)
                    for k, loud in ((1, 1.0), (2, 0.55), (3, 0.35), (4, 0.18), (6, 0.08)):
                        mix += loud * np.sin(synth.TAU * f * k * t + 0.9 * np.sin(synth.TAU * 5.6 * t) * k * 0.12)
                self._put(bus, synth.soft_ends(mix, 0.03, 0.05), self.song.time_of(first + bar * self.song.steps), 0.25)
        return bus

    def _phrases(self, tones: list[Tone]) -> list[list[Tone]]:
        """Notes that are sung in one breath."""
        phrases: list[list[Tone]] = []
        for tone in tones:
            if phrases and phrases[-1][-1].step + phrases[-1][-1].steps == tone.step:
                phrases[-1].append(tone)
            else:
                phrases.append([tone])
        return phrases

    def _curve(self, phrase: list[Tone], glide: float, vibrato: float, shift: float = 0.0) -> np.ndarray:
        """The frequency at every sample of a phrase: it slides from note to note and trembles on the long ones."""
        start = phrase[0].step
        count = int(self._length(phrase[-1].step + phrase[-1].steps - start) * RATE)
        pitch, tremble = np.zeros(count, np.float32), np.zeros(count, np.float32)
        before = phrase[0].pitch - 1.0
        for tone in phrase:
            a = int(self._length(tone.step - start) * RATE)
            b = min(count, a + int(self._length(tone.steps) * RATE) + 2)
            t = np.arange(b - a, dtype=np.float32) / RATE
            pitch[a:b] = tone.pitch + (before - tone.pitch) * np.exp(-t / glide)
            tremble[a:b] = vibrato * np.clip((t - 0.18) * 4, 0, 1) * np.sin(synth.TAU * 5.5 * t)
            before = tone.pitch
        return hertz_all(pitch + tremble + shift)

    @staticmethod
    def _sing(curve: np.ndarray, marks: list[tuple[int, str]]) -> np.ndarray:
        loud = np.ones(len(curve), np.float32)
        for at, _ in marks[1:]:             # every new note is touched again
            a, b = max(0, at - 900), min(len(loud), at + 1300)
            loud[a:b] *= 1 - 0.45 * np.hanning(b - a)
        return synth.soft_ends(synth.voice(curve, marks) * loud, 0.03, 0.09)

    def vocals(self) -> tuple[np.ndarray, np.ndarray]:
        """The singer, and somebody who joins in for the chorus."""
        voice, choir = self._bus(), self._bus()
        order = "ah", "oh", "eh", "ah", "ee", "oh"
        sung: dict[tuple, np.ndarray] = {}          # the second chorus is the first one again
        for section, first in self._sections():
            for phrase in self._phrases(read_notes(section.vocals)[0]):
                time = self.song.time_of(first + phrase[0].step)
                parts = [(0.0, 0.0, 0.5, voice)]
                if section.name == "Chorus":
                    parts += [(-12, 0.012, 0.22, choir), (0.10, 0.02, 0.22, choir), (-0.12, 0.026, 0.22, choir)]
                for shift, late, share, bus in parts:
                    key = shift, *phrase
                    if key not in sung:
                        marks = [(int(self._length(n.step - phrase[0].step) * RATE), order[int(n.step * 5 + n.pitch) % len(order)]) for n in phrase]
                        sung[key] = self._sing(self._curve(phrase, 0.028, 0.28, shift), marks)
                    self._put(bus, sung[key], time + late, share)
        return voice, choir

    def lead(self) -> np.ndarray:
        bus = self._bus()
        for section, first in self._sections():
            for phrase in self._phrases(read_notes(section.lead)[0]):
                loud = np.ones(int(self._length(phrase[-1].step + phrase[-1].steps - phrase[0].step) * RATE), np.float32)
                for n in phrase:                    # the pick
                    a = int(self._length(n.step - phrase[0].step) * RATE)
                    b = min(len(loud), a + int(self._length(n.steps) * RATE))
                    t = np.arange(b - a, dtype=np.float32) / RATE
                    loud[a:b] = 0.55 + 0.75 * np.exp(-t * 5)
                note = synth.solo(self._curve(phrase, 0.012, 0.35)) * loud
                self._put(bus, synth.soft_ends(note, 0.004, 0.06), self.song.time_of(first + phrase[0].step), 1.0)
        bus = synth.shaped(np.tanh(2.6 * bus), synth.cabinet)
        echo = int(self.song.beat * 0.75 * RATE)
        for share in (0.30, 0.12):
            bus[echo:] += share * bus[:-echo].copy()
        return bus

    def mix(self) -> np.ndarray:
        """Two channels, not louder than one."""
        left, right = self.guitars()
        bass, organ, solo = self.bass(), self.organ(), self.lead()
        voice, choir = self.vocals()
        middle = 0.42 * bass + 0.10 * organ + 0.21 * solo + 0.40 * voice + 0.26 * choir
        send = 0.10 * organ + 0.20 * solo + 0.34 * voice + 0.34 * choir
        wet = synth.room(send, 1.7, 61), synth.room(send, 1.7, 62)
        out = np.stack((middle + 0.27 * left + 0.09 * right + 0.45 * wet[0], middle + 0.09 * left + 0.27 * right + 0.45 * wet[1]), 1)
        peak = float(np.percentile(np.abs(out), 99.5))
        peak = max(peak, 1e-3)
        out = np.tanh(out / peak * 0.85) * 0.52
        click = synth.stereo(synth.drum_kit()["+"], 0)
        for beat in range(4 + 4 * self.song.bars * self.song.has_clicks):
            at = int((self.song.start - (4 - beat) * self.song.beat) * RATE)
            out[at:at + len(click)] += click * (0.8 if beat < 4 else 0.45)
        fade = int(0.8 * RATE)
        out[-fade:] *= np.linspace(1, 0, fade)[:, None]
        return out.astype(np.float32)


def hertz_all(pitch: np.ndarray) -> np.ndarray:
    return 440 * np.exp2((pitch - 69) / 12)


def with_drums(mix: np.ndarray, strokes: list[Stroke], loud: float) -> np.ndarray:
    """What the player does not have to play is played by the record."""
    out, kit = mix.copy(), synth.drum_kit()
    sounds = {}
    for s in strokes:
        key = "H" if s.is_open else s.drum.letter
        if key not in sounds:
            sounds[key] = (synth.stereo(kit[key], synth.PAN[key]) * loud).astype(np.float32)
        at = int(s.time * RATE)
        part = sounds[key][:len(out) - at]
        out[at:at + len(part)] += part
    return np.tanh(out)
