import unittest

from rock.game import KICK, LEVELS, SONGS, chart, drum_part, feet_and_hands
from rock.game.songs import chord_of, pitch_of, read_notes


class Notation(unittest.TestCase):
    def test_pitches(self):
        self.assertEqual((pitch_of("a4"), pitch_of("e2"), pitch_of("d#5")), (69, 40, 75))
        self.assertEqual((chord_of("Em"), chord_of("D"), chord_of("F#")), ((40, True), (50, False), (42, False)))

    def test_every_line_is_as_long_as_its_section(self):
        for song in SONGS:
            for number, section in enumerate(song.sections):
                with self.subTest(song=song.key, number=number, section=section.name):
                    for line in (section.vocals, section.lead, section.guitar if " " in section.guitar else ""):
                        if line:
                            self.assertEqual(read_notes(line)[1], section.bars * song.steps)
                    for line in (section.guitar, section.bass):
                        if line and " " not in line and line != "riff":
                            self.assertEqual(len(line), song.steps)
                    for line in (*section.groove.values(),):
                        self.assertEqual(len(line) % song.steps, 0)
                    for line in section.fill.values():
                        self.assertEqual(len(line), song.steps)

    def test_every_bar_of_a_melody_is_full(self):
        """No note crosses a bar line, so a slip in one bar cannot hide in the next."""
        for song in SONGS:
            for section in song.sections:
                for line in (section.vocals, section.lead):
                    for tone in read_notes(line)[0]:
                        with self.subTest(song=song.key, section=section.name, step=tone.step):
                            self.assertLessEqual(tone.step % song.steps + tone.steps, song.steps)


class Charts(unittest.TestCase):
    def test_nobody_needs_three_hands(self):
        for song in SONGS:
            for level in range(len(LEVELS)):
                for step, (feet, hands) in feet_and_hands(chart(song, level)).items():
                    with self.subTest(song=song.key, level=level, bar=step // song.steps, step=step % song.steps):
                        self.assertLessEqual(feet, 1)
                        self.assertLessEqual(hands, 2)

    def test_levels_grow(self):
        for song in SONGS:
            easy, medium, hard = (set(chart(song, level)) for level in range(3))
            self.assertLess(easy, medium)
            self.assertLess(medium, hard)
            self.assertEqual(hard, set(drum_part(song)))

    def test_easy_takes_one_hand(self):
        for song in SONGS:
            for step, (_, hands) in feet_and_hands(chart(song, 0)).items():
                with self.subTest(song=song.key, bar=step // song.steps, step=step % song.steps):
                    self.assertLessEqual(hands, 1)

    def test_the_foot_is_not_faster_than_a_thumb(self):
        for song in SONGS:
            for level, least in enumerate((0.38, 0.19, 0.095)):
                kicks = [s.time for s in chart(song, level) if s.lane is KICK]
                self.assertGreaterEqual(min(b - a for a, b in zip(kicks, kicks[1:])), least, (song.key, level))

    def test_length(self):
        for song in SONGS:
            self.assertTrue(75 < song.end < 150, (song.key, song.end))


if __name__ == "__main__":
    unittest.main()
