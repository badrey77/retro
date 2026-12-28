"""What the other stations play. Everybody has a style of their own."""
from __future__ import annotations

from .studio import Studio, Track, Voice, pitch_of, tune

EPIANO = Voice((0.8, 0.0, 0.34, 0.0, 0.12), 3.0)
SAW = tuple(1 / n for n in range(1, 10))
HOLLOW = (1.0, 0.0, 0.33, 0.0, 0.2, 0.0, 0.14)


# --- Neon FM: synthwave ---

class ChromeHorizon(Track):
    """Driving eighths in the bass, a hall on the snare, glittering chords."""

    TEMPO = 104
    CHORDS = "Am Am F F C C G G Am Am F F Dm Dm E E"
    BASS, PAD, GLITTER = Voice(SAW[:6], 7), Voice(SAW[:5], 0.3, 0.12), Voice(HOLLOW[:5], 10)
    LEAD = Voice(SAW[:7], 0.9, 0.02, vibrato=0.18)
    MELODY = tune("A4/6 C5/2 E5/8 | D5/4 C5/4 B4/4 C5/4 | A4/12 -/4 | C5/4 D5/4 E5/4 F5/4 | G5/6 E5/2 C5/8 | E5/4 D5/4 C5/4 D5/4 | B4/12 -/4 | B4/4 C5/4 D5/4 E5/4 |"
                  "A5/6 G5/2 E5/8 | G5/4 E5/4 D5/4 E5/4 | C5/6 D5/2 F5/8 | E5/4 D5/4 C5/4 A4/4 | D5/6 E5/2 F5/8 | A5/4 G5/4 F5/4 D5/4 | E5/12 -/4 | G#4/4 B4/4 D5/4 E5/4")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for number, start, bass, tones in self.bars():
            for at in range(0, 16, 2):
                base.play(start + at, bass + (12 if at % 8 == 6 else 0), 1.8, self.BASS, 0.22)
            for tone in tones:
                base.play(start, tone, 16.5, self.PAD, 0.05)
            for at in range(16):
                (base if at % 2 == 0 else lead).play(start + at, tones[(at * 2 + at // 4) % len(tones)] + 12 * (1 + at % 4 // 2), 1.5, self.GLITTER, 0.05)
            base.hit(kit.deep_kick, 0.42, start, (0, 8)), base.hit(kit.big_snare, 0.17, start, (4, 12))
            drums.hit(kit.deep_kick, 0.25, start, (4, 12)), drums.hit(kit.hat, 0.13, start, range(2, 16, 4)), drums.hit(kit.hat, 0.06, start, range(16))
            if number % 4 == 3:
                for beat, pitch in ((12, 190), (13, 190), (14, 140), (15, 105)):
                    drums.place(kit.tom(pitch), start + beat, 0.36)
        lead.sing(self.MELODY, self.LEAD, 0.12, echo=0.35)


class MidnightArcade(ChromeHorizon):
    """Faster, and full of coins."""

    TEMPO = 122
    CHORDS = "Dm Bb F C Dm Bb Gm A Dm Bb F C Gm Bb A A"
    LEAD = Voice(HOLLOW, 2.2, 0.004)
    MELODY = tune("D5/2 F5/2 A5/4 G5/2 F5/2 E5/4 | F5/2 D5/2 Bb4/4 D5/4 F5/4 | A5/3 G5/3 F5/2 C5/8 | E5/3 F5/3 G5/2 E5/8 | D5/2 F5/2 A5/4 G5/2 F5/2 E5/4 | F5/4 G5/4 A5/4 Bb5/4 | A5/3 G5/3 D5/2 G5/8 | E5/4 C#5/4 A4/8 |"
                  "D6/4 A5/4 F5/4 A5/4 | D6/4 Bb5/4 F5/4 Bb5/4 | C6/3 A5/3 F5/2 A5/8 | G5/3 E5/3 C5/2 E5/8 | Bb5/4 A5/4 G5/4 D5/4 | F5/4 G5/4 A5/4 Bb5/4 | A5/6 G5/2 E5/8 | C#5/4 E5/4 G5/4 A5/4")


# --- Thunder 104: rock ---

class GasolineHeart(Track):
    """A guitar through a hot amplifier. Everybody plays the riff."""

    TEMPO = 132
    CHORDS = "E E E E A A E E B A E E B A E B"
    # a fifth and an octave above the root, all from one string of harmonics half as high as the root
    POWER, CHOP = Voice((0.0, 1.0, 0.8, 0.5), 1.1, drive=2.6), Voice((0.0, 1.0, 0.8, 0.3), 13, drive=2.0)
    BASS, SOLO = Voice((1.0, 0.6, 0.4, 0.2), 3, drive=1.2), Voice((1.0, 0.5, 0.35, 0.2), 0.8, 0.008, drive=2.2, vibrato=0.35)
    RIFF = ((0, 0, 3), (3, 0, 1), (4, 3, 3), (7, 0, 1), (8, 5, 3), (11, 3, 1), (12, 0, 2), (14, -2, 2))
    MELODY = tune("E5/6 G5/2 A5/4 B5/4 | D6/4 B5/4 A5/4 G5/4 | E5/10 G5/2 A5/4 | B5/4 A5/2 G5/2 E5/8 | A5/6 C6/2 A5/4 G5/4 | E5/4 G5/4 A5/8 | B5/12 -/4 | E5/2 G5/2 A5/2 B5/2 D6/4 E6/4 |"
                  "D#6/6 B5/2 F#5/8 | C#6/6 A5/2 E5/8 | G5/4 A5/4 B5/4 G5/4 | E5/12 -/4 | B5/2 D6/2 B5/2 A5/2 F#5/8 | A5/2 C6/2 A5/2 G5/2 E5/8 | G5/4 E5/4 D5/4 E5/4 | F#5/8 B5/8")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for number, start, bass, _ in self.bars():
            for at, step, length in self.RIFF:
                base.play(start + at, bass + step, length, self.POWER if length > 1 else self.CHOP, 0.13)
                base.play(start + at, bass + step + (12 if bass + step < 28 else 0), length, self.BASS, 0.14)
            base.hit(kit.kick, 0.5, start, (0, 6, 8) if number % 2 else (0, 8, 10)), base.hit(kit.snare, 0.34, start, (4, 12))
            drums.hit(kit.hat, 0.2, start, range(0, 16, 2)), drums.hit(kit.kick, 0.4, start, (3, 14))
            if number % 8 == 0:
                drums.place(kit.crash, start, 0.22)
            if number % 4 == 3:
                for beat, pitch in ((12, 200), (13, 200), (14, 150), (15, 110)):
                    drums.place(kit.tom(pitch), start + beat, 0.42)
        lead.sing(self.MELODY, self.SOLO, 0.10, echo=0.25)


class LoudAndLate(GasolineHeart):
    """Three chords, no time."""

    TEMPO = 164
    CHORDS = "A A E E F#m F#m D D A A E E D D E E"
    RIFF = tuple((at, 0, 2 if at in (6, 14) else 1.6) for at in range(0, 16, 2))
    MELODY = tune("C#5/4 E5/4 A5/8 | G#5/4 A5/4 E5/8 | B4/4 E5/4 G#5/8 | F#5/4 G#5/4 E5/8 | A5/4 G#5/4 F#5/8 | E5/4 F#5/4 C#5/8 | D5/4 F#5/4 A5/8 | B5/4 A5/4 F#5/8 |"
                  "C#6/6 B5/2 A5/8 | E5/4 A5/4 C#6/8 | B5/6 A5/2 G#5/8 | E5/4 G#5/4 B5/8 | A5/6 F#5/2 D5/8 | F#5/4 A5/4 D6/8 | B5/12 -/4 | G#5/4 B5/4 E6/8")


# --- Café Minuit: jazz ---

class SlowLaneSwing(Track):
    """Twelve bars of blues with a walking bass."""

    TEMPO = 144
    CHORDS = "F7 Bb7 F7 F7 Bb7 Bb7 F7 D7 Gm7 C7 F7 C7"
    WALK, SAX = Voice((1.0, 0.45, 0.2, 0.1), 3.2, 0.006), Voice((0.7, 0.55, 0.45, 0.25, 0.2, 0.1), 0.7, 0.03, vibrato=0.25)
    MELODY = tune("C5/4 Eb5/2 F5/6 -/4 | Ab5/4 F5/2 D5/6 -/4 | C5/2 D5/2 F5/4 Ab5/4 F5/4 | Eb5/2 C5/10 -/4 | D5/4 F5/2 Ab5/6 -/4 | Bb5/4 Ab5/4 F5/2 D5/6 | C5/4 F5/2 A5/6 -/4 | F#5/4 A5/2 C6/6 -/4 |"
                  "Bb5/4 A5/2 G5/2 D5/4 F5/4 | E5/4 G5/2 Bb5/6 G5/4 | A5/4 F5/2 Eb5/2 C5/8 | -/4 E5/2 G5/2 Bb5/4 C6/4")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for number, start, bass, tones in self.bars():
            after = self.chords[(number + 1) % len(self.chords)][0]
            steps = sorted((tone - bass) % 12 for tone in tones)
            line = (0, steps[1], steps[2], steps[3]) if number % 2 == 0 else (12, steps[3], steps[2], None)
            for beat, step in enumerate(line):
                walked = bass + step if step is not None else after + (1 if after < bass else -1)
                base.play(start + beat * 4, walked + (12 if walked < 33 else 0), 3.8, self.WALK, 0.30)
            for at, length in ((2.67, 2.5), (8, 1.3)) if number % 2 else ((0, 1.6), (6.67, 3)):
                for tone in tones:
                    base.play(start + at, tone, length, EPIANO, 0.07)
            base.hit(kit.ride, 0.10, start, (0, 4, 6.67, 8, 12, 14.67)), base.hit(kit.hat, 0.13, start, (4, 12))
            drums.hit(kit.brush, 0.16, start, (0, 4, 8, 12)), drums.hit(kit.kick, 0.2, start, (0, 4, 8, 12)), drums.hit(kit.snare, 0.10, start, (6.67,) if number % 2 else (10.67, 14.67))
        lead.sing(self.MELODY, self.SAX, 0.15, swing=True)


class RainOnTheWindscreen(Track):
    """Late, slow, and a trumpet with a mute."""

    TEMPO = 92
    CHORDS = "Cm7 F7 Bbmaj7 Ebmaj7 Am7b5 D7 Gm7 Gm6"
    WALK, HORN = SlowLaneSwing.WALK, Voice((0.4, 0.5, 0.6, 0.45, 0.35, 0.2, 0.1), 0.6, 0.04, vibrato=0.22)
    MELODY = tune("-/4 G5/4 F5/2 Eb5/2 D5/4 | C5/4 Eb5/4 A5/8 | G5/2 F5/2 D5/8 -/4 | -/4 Bb4/4 D5/4 G5/4 | F5/2 Eb5/2 C5/4 A4/8 | -/4 F#4/4 A4/4 C5/4 | Bb4/2 A4/2 G4/8 -/4 | -/4 D5/4 E5/4 Bb4/4")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for number, start, bass, tones in self.bars():
            fifth = 6 if number == 4 else 7
            for at, step, length in ((0, 0, 7), (6.67, fifth, 1.5), (8, fifth, 6), (14.67, 12, 1.5)):
                low = bass + step
                base.play(start + at, low + (12 if low < 33 else 0), length, self.WALK, 0.27)
            for i, tone in enumerate(tones):
                base.play(start + i * 0.18, tone, 14, Voice(EPIANO.harmonics, 1.2), 0.085)
                base.play(start + 10.67 + i * 0.1, tone + (12 if i == 0 else 0), 4, EPIANO, 0.055)
            base.hit(kit.brush, 0.13, start, (0, 4, 8, 12)), base.hit(kit.hat, 0.09, start, (4, 12))
            drums.hit(kit.ride, 0.09, start, (0, 4, 6.67, 8, 12, 14.67)), drums.hit(kit.kick, 0.2, start, (0, 10.67)), drums.hit(kit.rim, 0.12, start, (12,))
        lead.sing(self.MELODY, self.HORN, 0.13, swing=True)


# --- Palm Island: reggae and bossa nova ---

class CoconutPostman(Track):
    """The guitar plays where the others do not."""

    TEMPO = 78
    CHORDS = "G C G D G C D G"
    BASS, SKANK, ORGAN = Voice((1.0, 0.35, 0.1), 2.0, 0.008), Voice((0.6, 0.5, 0.4, 0.3, 0.2), 18), Voice((0.8, 0.5, 0.0, 0.3), 6, 0.01)
    STEEL = Voice((1.0, 0.55, 0.0, 0.25), 3.5)
    MELODY = tune("B4/2 D5/2 G5/4 E5/2 D5/2 B4/4 | C5/2 E5/2 G5/4 E5/8 | B4/2 D5/2 G5/4 A5/2 G5/2 E5/4 | F#5/3 E5/3 D5/2 A4/8 | G5/2 A5/2 B5/4 G5/2 E5/2 D5/4 | E5/2 G5/2 C6/4 B5/2 A5/2 G5/4 | F#5/2 A5/2 D5/4 E5/2 F#5/2 A5/4 | G5/12 -/4")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for number, start, bass, tones in self.bars():
            low = bass + (12 if bass < 31 else 0)
            for at, step, length in ((0, 0, 3), (3, 0, 1), (4, 7, 2), (6, 4, 2), (10, 0, 2), (12, 7, 1.5), (14, 9, 1.5)):
                base.play(start + at, low + step, length, self.BASS, 0.33)
            for at in (4, 12):
                for tone in tones:
                    base.play(start + at, tone + 12, 1.3, self.SKANK, 0.11), base.play(start + at + 0.25, tone + 12, 1.0, self.SKANK, 0.05)
            for at in (2, 6, 10, 14):
                for tone in tones:
                    base.play(start + at, tone, 1.2, self.ORGAN, 0.045)
            base.hit(kit.kick, 0.42, start, (8,)), base.hit(kit.rim, 0.22, start, (8,)), base.hit(kit.hat, 0.12, start, range(0, 16, 2))
            drums.hit(kit.shaker, 0.09, start, range(16)), drums.hit(kit.tom(210), 0.17, start, (3, 10, 11)), drums.hit(kit.tom(150), 0.19, start, (6, 14)), drums.hit(kit.kick, 0.25, start, (0,))
            if number % 4 == 3:
                for beat, pitch in ((13, 300), (14, 260), (15, 220)):
                    drums.place(kit.tom(pitch), start + beat, 0.34)
        lead.sing(self.MELODY, self.STEEL, 0.17, echo=0.3)


class HammockBossa(Track):
    """A guitar, a flute, a shaker, and nothing to do."""

    TEMPO = 132
    CHORDS = "Cmaj7 Cmaj7 Dm7 G7 Em7 A7 Dm7 G7 Fmaj7 Fm6 Em7 A7 Dm7 G7 C6 G7"
    GUITAR, BASS = Voice((1.0, 0.5, 0.25, 0.12, 0.06), 5), Voice((1.0, 0.3, 0.1), 2.5, 0.006)
    FLUTE = Voice((1.0, 0.18, 0.08), 0.5, 0.05, vibrato=0.3)
    MELODY = tune("E5/6 D5/2 B4/8 | -/4 G4/2 B4/2 D5/4 E5/4 | F5/6 E5/2 C5/8 | B4/4 D5/4 F5/8 | G5/6 F#5/2 D5/8 | C#5/4 E5/4 G5/8 | F5/3 E5/3 D5/2 A4/8 | -/4 B4/4 D5/4 F5/4 |"
                  "A5/6 G5/2 E5/8 | G#5/6 F5/2 D5/8 | G5/6 E5/2 B4/8 | C#5/4 E5/4 A5/8 | F5/3 E5/3 F5/2 A5/8 | G5/3 F5/3 D5/2 B4/8 | C5/12 -/4 | -/4 B4/4 D5/4 G5/4")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for number, start, bass, tones in self.bars():
            low = bass + (12 if bass < 31 else 0)
            for at, step, length in ((0, 0, 5), (6, 7, 2), (8, 7, 5), (14, 0, 2)):
                base.play(start + at, low + step, length, self.BASS, 0.27)
            for at in (0, 3, 6, 10, 13) if number % 2 == 0 else (2, 5, 8, 12):
                for tone in tones:
                    base.play(start + at, tone, 2.6, self.GUITAR, 0.075)
            base.hit(kit.shaker, 0.07, start, range(16)), base.hit(kit.rim, 0.14, start, (0, 6, 12) if number % 2 == 0 else (4, 10))
            drums.hit(kit.kick, 0.3, start, (0, 6, 8, 14)), drums.hit(kit.hat, 0.08, start, range(0, 16, 2)), drums.hit(kit.tom(230), 0.13, start, (3, 11, 14))
        lead.sing(self.MELODY, self.FLUTE, 0.20)


# --- Pulse: house and techno ---

class StrobeGarden(Track):
    """Piano chords, a bass between the beats, hands in the air."""

    TEMPO = 124
    CHORDS = "Cm9 Cm9 Abmaj7 Bb Cm9 Cm9 Abmaj7 Bb Fm7 Fm7 Cm9 Cm9 Abmaj7 Abmaj7 Bb Bb"
    PIANO, BASS, SYNTH = Voice((1.0, 0.6, 0.35, 0.2, 0.12), 6), Voice(SAW[:4], 6), Voice(HOLLOW, 5, 0.006)
    MELODY = tune("G5/3 G5/3 Eb5/2 C5/2 -/6 | G5/3 G5/3 Bb5/2 C6/2 -/6 | G5/3 G5/3 Eb5/2 C5/2 -/6 | D5/3 F5/3 Bb5/2 F5/2 -/6")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for number, start, bass, tones in self.bars():
            for at in (0, 3, 6, 10, 13) if number % 2 == 0 else (0, 3, 6, 11, 14):
                for tone in tones:
                    base.play(start + at, tone + 12, 1.8, self.PIANO, 0.075)
            for at in (2, 6, 10, 14):
                base.play(start + at, bass + (12 if bass < 31 else 0), 1.7, self.BASS, 0.23)
            base.hit(kit.deep_kick, 0.5, start, (0, 4, 8, 12)), base.hit(kit.open_hat, 0.10, start, (2, 6, 10, 14))
            drums.hit(kit.clap, 0.26, start, (4, 12)), drums.hit(kit.hat, 0.10, start, range(16)), drums.hit(kit.shaker, 0.06, start, range(1, 16, 2))
            if number % 8 == 7:
                drums.hit(kit.snare, 0.24, start, (8, 10, 12, 13, 14, 15))
        for part in range(4):
            lead.sing(self.MELODY, self.SYNTH, 0.13, part * 64, 0, 0.4)


class Pistons(Track):
    """A machine that has learned to dance."""

    TEMPO = 134
    CHORDS = "Fm Fm Fm Fm Db Db Eb Eb Fm Fm Fm Fm Db Db C C"
    ACID, STAB = Voice(SAW, 11, drive=1.6), Voice((0.6, 0.6, 0.5, 0.4, 0.3), 9, drive=1.0)
    BELL = Voice((1.0, 0.0, 0.0, 0.4, 0.0, 0.25), 4)
    LINE = (0, 0, 12, 0, 3, 0, 12, 10, 0, 0, 7, 0, 12, 3, 0, 10)
    MELODY = tune("C6/6 Ab5/6 F5/4 | G5/6 Ab5/6 C6/4 | F6/6 C6/6 Ab5/4 | G5/6 Ab5/6 Bb5/4 | Ab5/6 F5/6 Db5/4 | F5/6 Ab5/6 Db6/4 | Bb5/6 G5/6 Eb5/4 | G5/6 Bb5/6 Eb6/4 |"
                  "C6/6 Ab5/6 F5/4 | G5/6 Ab5/6 C6/4 | F6/6 C6/6 Ab5/4 | G5/6 Ab5/6 Bb5/4 | Ab5/6 F5/6 Db5/4 | F5/6 Ab5/6 Db6/4 | E5/6 G5/6 C6/4 | G5/6 E5/6 C5/4")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        minor = {0: 0, 12: 12, 7: 7}
        for number, start, bass, tones in self.bars():
            third = min((tone - bass) % 12 for tone in tones if (tone - bass) % 12)
            for at, step in enumerate(self.LINE):
                step = minor.get(step, third if step == 3 else 7)
                base.play(start + at, bass + 12 + step, 1.2 if at % 3 else 1.8, self.ACID, 0.10 if at % 4 else 0.13)
            for at in (3, 10):
                for tone in tones:
                    base.play(start + at, tone, 1.5, self.STAB, 0.045)
            base.hit(kit.deep_kick, 0.52, start, (0, 4, 8, 12)), base.hit(kit.hat, 0.17, start, (2, 6, 10, 14))
            drums.hit(kit.clap, 0.24, start, (4, 12)), drums.hit(kit.open_hat, 0.11, start, (2, 6, 10, 14)), drums.hit(kit.rim, 0.13, start, (3, 7, 9, 14))
            if number % 8 == 7:
                drums.hit(kit.snare, 0.22, start, range(8, 16))
        lead.sing(self.MELODY, self.BELL, 0.13, echo=0.45)


# --- Radio Classico ---

class MountainKing(Track):
    """Edvard Grieg wrote it in 1875, for trolls. It works for racing, too."""

    TEMPO = 144
    CHORDS = "Bm Bm Bm Bm Bm Bm Bm Bm F# F# F# F# Bm Bm Bm Bm"
    THEME = tune("B3/2 C#4/2 D4/2 E4/2 F#4/2 D4/2 F#4/4 | F4/2 C#4/2 F4/4 E4/2 C4/2 E4/4 | B3/2 C#4/2 D4/2 E4/2 F#4/2 D4/2 F#4/2 B4/2 | A4/2 F#4/2 D4/2 F#4/2 A4/8")
    ANSWER = tune("F#4/2 G#4/2 A#4/2 B4/2 C#5/2 A#4/2 C#5/4 | D5/2 A#4/2 D5/4 C#5/2 A#4/2 C#5/4 | F#4/2 G#4/2 A#4/2 B4/2 C#5/2 A#4/2 C#5/4 | D5/2 A#4/2 D5/4 C#5/8")
    PIZZICATO, BASSOON = Voice((1.0, 0.5, 0.3, 0.15), 13), Voice((0.6, 0.8, 0.5, 0.3, 0.2), 5, 0.012)
    VIOLINS, BRASS = Voice(SAW[:8], 2.5, 0.02), Voice((0.6, 0.5, 0.45, 0.35, 0.25, 0.15), 4, 0.02)

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for part, melody in enumerate((self.THEME, self.THEME, self.ANSWER, self.THEME)):
            start = part * 64
            base.sing(melody, self.PIZZICATO, 0.26, start), base.sing(melody, self.BASSOON, 0.13, start, -12, hold=0.8)
            lead.sing(melody, self.VIOLINS, 0.09, start, 12, hold=0.8)
            if part:
                lead.sing(melody, self.VIOLINS, 0.05, start, 24, hold=0.7)
        for number, start, bass, tones in self.bars():
            low = bass + (12 if bass < 31 else 0)
            for beat in range(4):
                base.play(start + beat * 4, low + (7 if beat % 2 else 0), 2.5, self.PIZZICATO, 0.24)
                for tone in tones if number % 4 != 1 else ():    # there the melody slips a half step down
                    base.play(start + beat * 4 + 2, tone, 1.4, self.PIZZICATO, 0.07), lead.play(start + beat * 4 + 2, tone + 12, 1.2, self.BRASS, 0.035)
            drums.hit(kit.tom(82), 0.42, start, (0, 8) if number % 4 != 3 else (0, 4, 8, 10, 12, 14)), drums.hit(kit.snare, 0.10, start, (4, 12, 14, 15))
            if number % 4 == 0:
                drums.place(kit.crash, start, 0.2)


class ConvertibleWaltz(Track):
    """One, two, three. Kestrel hates it."""

    TEMPO = 176
    BAR = 12
    CHORDS = "D D A7 A7 A7 A7 D D D D G G Em A7 D D Bm Bm F#m F#m G G D D Em Em A7 A7 D A7 D D"
    LOW, STRINGS = Voice((1.0, 0.5, 0.25, 0.1), 3, 0.01), Voice(SAW[:6], 5, 0.02)
    VIOLIN, FLUTE = Voice(SAW[:7], 0.6, 0.04, vibrato=0.25), Voice((1.0, 0.2, 0.08), 2.5, 0.02)
    MELODY = tune("F#5/8 G5/4 | A5/8 F#5/4 | E5/8 F#5/4 | G5/12 | C#5/8 D5/4 | E5/8 G5/4 | F#5/12 | -/4 A4/4 D5/4 | F#5/8 G5/4 | A5/8 D6/4 | B5/12 | -/4 G5/4 B5/4 | A5/4 G5/4 E5/4 | C#5/4 E5/4 G5/4 | D5/12 | -/12 |"
                  "D6/8 C#6/4 | B5/8 F#5/4 | A5/8 G#5/4 | A5/12 | B5/8 A5/4 | G5/8 D5/4 | F#5/8 E5/4 | F#5/12 | G5/8 F#5/4 | E5/8 B4/4 | C#5/8 D5/4 | E5/12 | F#5/4 A5/4 D6/4 | C#6/4 B5/4 E5/4 | D5/12 | -/12")

    def record(self, base: Studio, drums: Studio, lead: Studio) -> None:
        kit = self.kit
        for number, start, bass, tones in self.bars():
            low = bass + (12 if bass < 31 else 0)
            base.play(start, low + (7 if number % 2 else 0), 5, self.LOW, 0.30)
            for beat in (4, 8):
                for tone in tones:
                    base.play(start + beat, tone, 2.6, self.STRINGS, 0.075)
            drums.hit(kit.tom(95), 0.3, start, (0,)), drums.hit(kit.brush, 0.10, start, (4, 8))
            for at, step in zip(range(0, 12, 2), (0, 1, 2, 1, 2, 1)):
                lead.play(start + at, tones[step % len(tones)] + 24, 1.8, self.FLUTE, 0.035)
            if number % 8 == 0:
                drums.place(kit.crash, start, 0.12)
        base.sing(self.MELODY, self.VIOLIN, 0.10), lead.sing(self.MELODY, self.VIOLIN, 0.08, shift=12)
