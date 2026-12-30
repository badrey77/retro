import json
import os
import tempfile
import time
import unittest
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"

import numpy as np
import pygame

from rock.app import Application
from rock.game import (ALL_LEVELS, CALM, CONCERT, CRASH, FLOOR, FOUR, HAT, LESSONS, LEVELS, MODES, PRACTICE, RELAXED, SHOW, SNARE, SONGS, STRIKES,
                       TEMPOS, TRAINING, Grade, Plan, Session, Stroke, chart, drum_part, parts)
from rock.record import Recording, with_drums
from rock.scenes import (KEYS, ONE_KEYS, LessonScene, LoadingScene, ModeScene, PartScene, PlayScene, TrainingScene, ResultScene, SongScene, SoundcheckScene, TitleScene,
                         TutorialScene)
from rock.scores import ScoreBook
from rock.view.kit import PADS


def strokes(*times, lane=SNARE):
    return [Stroke(t, lane, i) for i, t in enumerate(times)]


class Rules(unittest.TestCase):
    def test_grades(self):
        for error, grade in ((0, Grade.PERFECT), (-0.039, Grade.PERFECT), (0.06, Grade.GOOD), (-0.11, Grade.OK), (0.13, Grade.STRAY)):
            self.assertIs(Session(strokes(1.0), LEVELS[2]).hit(SNARE, 1.0 + error).grade, grade, error)

    def test_wrong_drum(self):
        session = Session(strokes(1.0), LEVELS[2])
        self.assertIs(session.hit(HAT, 1.0).grade, Grade.STRAY)
        self.assertIs(session.hit(SNARE, 1.0).grade, Grade.PERFECT)

    def test_nearest_note_counts(self):
        session = Session(strokes(1.0, 1.1), LEVELS[2])
        session.hit(SNARE, 1.09)
        self.assertEqual([n.grade for n in session.notes], [None, Grade.PERFECT])

    def test_missed(self):
        session = Session(strokes(1.0, 2.0), LEVELS[2])
        session.streak = 9
        self.assertEqual(session.update(1.11), [])
        self.assertEqual([v.grade for v in session.update(1.13)], [Grade.MISS])
        self.assertEqual(session.streak, 0)

    def test_silence_ends_every_song(self):
        for song in SONGS:
            for level in range(3):
                session = Session(chart(song, level), LEVELS[level])
                session.update(song.end + 1)
                self.assertTrue(session.is_over)

    def test_perfect_drummer(self):
        for song in SONGS:
            for level in range(3):
                session, glories = Session(chart(song, level), LEVELS[level]), 0
                for note in list(session.notes):
                    session.update(note.time)
                    glories += session.hit(note.lane, note.time).starts_glory
                self.assertEqual((session.stars, session.quality, session.is_over), (5, 1.0, False))
                self.assertEqual(session.best_streak, len(session.notes))
                self.assertGreaterEqual(glories, 1, (song.key, level))

    def test_glory(self):
        session = Session([*strokes(1.0, lane=CRASH), *strokes(2.0, 30.0)], LEVELS[0])
        session.charge = 1.0
        self.assertTrue(session.hit(CRASH, 1.0).starts_glory)
        self.assertEqual(session.multiplier, 2)
        session.update(1.0)
        session.update(12.0)
        self.assertFalse(session.is_glorious)

    def test_hammering_does_not_pay(self):
        """Hitting everything all the time must not be a way to win."""
        song = SONGS[0]
        session, at = Session(chart(song, 2), LEVELS[2]), 0.0
        while at < song.end and not session.is_over:
            session.update(at)
            for lane in PADS:
                session.hit(lane, at)
            at += 0.1
        self.assertTrue(session.is_over)


class Modes(unittest.TestCase):
    def test_relaxed_takes_one_hand_and_no_foot(self):
        for song in SONGS:
            notes = chart(song, RELAXED)
            self.assertLessEqual({s.lane for s in notes}, set(FOUR))
            self.assertGreaterEqual(min(b.time - a.time for a, b in zip(notes, notes[1:])), song.beat - 1e-6)
            part = {(s.step, s.drum) for s in drum_part(song)}
            self.assertLessEqual({(s.step, s.drum) for s in notes}, part)      # nothing is played twice
        self.assertIn(FLOOR, {s.drum for s in chart(SONGS[0], RELAXED)})       # and it still sounds like itself

    def test_either_hand_reaches_everything(self):
        for keys in ((pygame.K_s, pygame.K_d, pygame.K_f, pygame.K_SPACE), (pygame.K_j, pygame.K_k, pygame.K_l, pygame.K_SPACE)):
            self.assertEqual({ONE_KEYS[k] for k in keys}, set(FOUR))

    def test_nobody_is_booed_off_when_relaxed(self):
        for mode in (CALM, PRACTICE):
            session = Session(chart(SONGS[3], 2), LEVELS[2], mode.can_fail, mode.lives)
            session.update(SONGS[3].end + 1)
            self.assertFalse(session.is_over)

    def test_three_strikes(self):
        session = Session(strokes(1, 2, 3, 4), LEVELS[2], lives=STRIKES.lives)
        session.update(2.5)
        self.assertEqual((session.lives, session.is_over), (1, False))
        session.update(3.5)
        self.assertTrue(session.is_over)

    def test_concert(self):
        plan, before, points = Plan(CONCERT, SONGS[0], 1), None, 0
        played = []
        while plan:
            session = Session(chart(plan.record, 1), LEVELS[1], before=plan.before)
            self.assertEqual(session.points, points)
            for note in list(session.notes):
                session.hit(note.lane, note.time)
            played.append(plan.song)
            points, plan = session.points, plan.after(session)
        self.assertEqual((tuple(played), session.stars, session.quality), (SONGS, 5, 1.0))
        session.is_over = True
        self.assertIsNone(Plan(CONCERT, SONGS[0], 1).after(session))

    def test_slow(self):
        plan = Plan(PRACTICE, SONGS[0], 1, 50)
        self.assertAlmostEqual(plan.record.beat, 2 * SONGS[0].beat)
        self.assertNotEqual(plan.record.key, SONGS[0].key)

    def test_training_goes_from_slow_to_normal(self):
        for song in SONGS:
            for level in range(3):
                found = parts(song, level)
                self.assertGreaterEqual(len(found), 4)
                self.assertEqual(len({p.title for p in found}), len(found))
                for part in found:
                    songs = [s.song for s in part.steps]
                    self.assertEqual([round(100 * s.bpm / song.bpm) for s in songs], [60, 80, 100])
                    counts = {len(chart(s, level)) for s in songs}
                    self.assertEqual(len(counts), 1)           # the same notes at every speed
        self.assertEqual(TEMPOS[-1][0], 100)

    def test_every_mode_has_its_own_list(self):
        self.assertEqual(len({Plan(m, SONGS[0], 0).score_key for m in MODES}), len(MODES))
        self.assertEqual(Plan(SHOW, SONGS[0], 0).score_key, SONGS[0].key)      # results from before there were modes

    def test_lessons_can_be_played(self):
        for lesson in LESSONS:
            for step in lesson.steps:
                self.assertNotEqual(step.lane is None, step.song is None)
                if step.song:
                    notes = chart(step.song, lesson.level)
                    self.assertGreater(len(notes), 3)
                    if step.is_charged:
                        self.assertIn(CRASH, {s.lane for s in notes})
                    hands = {}
                    for s in notes:
                        hands[s.step] = hands.get(s.step, 0) + (s.lane.letter != "k")
                    self.assertLessEqual(max(hands.values()), 1 if lesson.level == RELAXED else 2)


class Scores(unittest.TestCase):
    def test_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "s.json"
            book = ScoreBook(path)
            self.assertTrue(book.submit("iron", 1, 500, 3, 80))
            self.assertFalse(book.submit("iron", 1, 400, 4, 85))
            book.set_delay(35)
            again = ScoreBook(path)
            self.assertEqual((again.of("iron", 1)["points"], again.delay, again.of("iron", 0)), (500, 35, None))
            path.write_text("[]")
            strange = ScoreBook(path)
            strange.save()
            self.assertEqual(json.loads((Path(folder) / "s-old.json").read_text()), [])


class Record(unittest.TestCase):
    def test_guide_drums_only_add_what_is_missing(self):
        song = SONGS[0]
        silence = np.zeros((int((song.end + 3) * 44100), 2), np.float32)
        part = drum_part(song)
        self.assertEqual(float(np.abs(with_drums(silence, [], 1)).max()), 0)
        first = with_drums(silence, part[:1], 1.0)
        begin = int(np.flatnonzero(np.abs(first[:, 0]) > 0.02)[0]) / 44100
        self.assertAlmostEqual(begin, part[0].time, delta=0.004)

    def test_bass_is_on_the_beat(self):
        """The sound and the chart must agree on when a bar begins."""
        song = SONGS[0]
        bass = Recording(song).bass()
        at = int(song.start * 44100)
        self.assertLess(np.abs(bass[at - 2000:at - 300]).max(), 0.06)
        self.assertGreater(np.abs(bass[at:at + 1500]).max(), 0.15)


class Screens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Application()

    @classmethod
    def tearDownClass(cls):
        cls.app.audio.close()

    def test_everything_can_be_drawn(self):
        app = self.app
        song = SONGS[0]
        session = Session(chart(song, 0), LEVELS[0])
        for n in session.notes[:60]:
            session.hit(n.lane, n.time + 0.03)
        for scene in (TitleScene(app), SongScene(app, TitleScene(app).demo), SoundcheckScene(app), ModeScene(app, TitleScene(app).demo),
                      *(SongScene(app, TitleScene(app).demo, m) for m in MODES), *(LoadingScene(app, Plan(m, song, 0)) for m in MODES),
                      PartScene(app, TitleScene(app).demo, song, 1), TrainingScene(app, song, 1, parts(song, 1), 0),
                      TutorialScene(app, TitleScene(app).demo), *(ResultScene(app, Plan(m, song, 0), session) for m in MODES)):
            app.go(scene)
            app.tick(1 / 60)
        scene.press(pygame.K_RIGHT)
        self.assertEqual(app.scores.delay, 30)
        app.scores.set_delay(0)

    def test_keys_reach_the_drums(self):
        app = self.app
        app.go(SoundcheckScene(app))
        for key in KEYS:
            app._key(key)
        self.assertEqual(app.scene.stage.session.counts[Grade.STRAY], 7)
        app._key(pygame.K_ESCAPE)
        self.assertIsInstance(app.scene, TitleScene)

    def test_all_lessons_from_beginning_to_end(self):
        """A good pupil, on a clock that runs faster than the real one."""
        app, audio = self.app, self.app.audio
        app.scores.lessons.clear()
        was_on, audio.is_on = audio.is_on, False
        clock, real = [0.0], time.perf_counter
        time.perf_counter = lambda: clock[0]
        try:
            for lesson in LESSONS:
                audio.stop()
                app.scene = scene = LessonScene(app, lesson)
                for frame in range(60 * 200):
                    clock[0] += 1 / 60
                    if scene.step.lane and frame % 20 == 0:
                        scene.strike(scene.step.lane)
                    for note in scene.stage.ahead(0.0):
                        scene.strike(note.lane)
                    scene.update(1 / 60)
                    if app.scene is not scene:
                        break
                self.assertIn(lesson.key, app.scores.lessons)
                self.assertIsInstance(app.scene, TutorialScene)
        finally:
            time.perf_counter, audio.is_on = real, was_on
            audio.stop()

    def _train(self, skill, seconds):
        """skill: which steps the pupil can play. Returns the steps in the order they came."""
        app, audio = self.app, self.app.audio
        app.scores.lessons.clear()
        was_on, audio.is_on = audio.is_on, False
        clock, real = [0.0], time.perf_counter
        time.perf_counter = lambda: clock[0]
        try:
            audio.stop()
            scene = app.scene = TrainingScene(app, SONGS[0], 1, parts(SONGS[0], 1)[:1], 1)
            seen, last = [], None
            for _ in range(60 * seconds):
                clock[0] += 1 / 60
                if scene.stage is not last:
                    seen.append(scene.at)
                    last = scene.stage
                if scene.at in skill:
                    for note in scene.stage.ahead(0.0):
                        scene.strike(note.lane)
                scene.update(1 / 60)
                if app.scene is not scene:
                    break
            return seen
        finally:
            time.perf_counter, audio.is_on = real, was_on
            audio.stop()

    def test_training(self):
        self.assertEqual(self._train({0, 1, 2}, 200), [0, 1, 2])
        self.assertIsInstance(self.app.scene, PartScene)
        self.assertEqual(self.app.scores.lessons, [parts(SONGS[0], 1)[0].key])
        self.assertEqual(self._train({0, 1}, 140)[:6], [0, 1, 2, 2, 1, 2])      # too fast twice: slower again
        self.assertEqual(self.app.scores.lessons, [])

    def test_training_by_hand(self):
        scene = self.app.scene = TrainingScene(self.app, SONGS[0], 0, parts(SONGS[0], 0), 0)
        for key, at in ((pygame.K_LEFT, 0), (pygame.K_RIGHT, 1), (pygame.K_RIGHT, 2), (pygame.K_RIGHT, 2), (pygame.K_LEFT, 1)):
            scene.press(key)
            self.assertEqual(scene.at, at)
        scene.press(pygame.K_ESCAPE)
        self.assertIsInstance(self.app.scene, PartScene)

    def test_a_lazy_pupil_stays(self):
        app, audio = self.app, self.app.audio
        was_on, audio.is_on = audio.is_on, False
        clock, real = [0.0], time.perf_counter
        time.perf_counter = lambda: clock[0]
        try:
            scene = app.scene = LessonScene(app, LESSONS[1])
            for _ in range(60 * 40):
                clock[0] += 1 / 60
                scene.update(1 / 60)
            self.assertEqual((scene.at, app.scene), (0, scene))
        finally:
            time.perf_counter, audio.is_on = real, was_on

    def test_play_pause_and_go_on(self):
        """In real time: the clock follows the sound card (the one for tests is slow), stops in a pause and goes on afterwards."""
        app, song = self.app, SONGS[3]
        app.audio.studio.want(song)
        end = time.time() + 60
        while not app.audio.is_recorded(song) and time.time() < end:
            time.sleep(0.05)
        app.go(PlayScene(app, Plan(SHOW, song, 2)))
        begin = time.perf_counter()
        while time.perf_counter() - begin < 3.0:
            app.tick(1 / 60)
        self.assertAlmostEqual(app.audio.time, pygame.mixer.music.get_pos() / 1000, delta=0.10)
        self.assertGreater(app.audio.time, 1.5)
        app._key(pygame.K_ESCAPE)
        stopped = app.audio.time
        self.assertTrue(app.scene.is_paused)
        app._key(pygame.K_SPACE)                       # not a drum now
        time.sleep(0.3)
        self.assertEqual(app.audio.time, stopped)
        app._key(pygame.K_RETURN)
        for _ in range(95):
            app.tick(1 / 60)
        self.assertFalse(app.scene.is_paused)
        begin = time.perf_counter()
        while time.perf_counter() - begin < 0.5:
            app.tick(1 / 60)
        self.assertGreater(app.audio.time, stopped + 0.1)
        self.assertAlmostEqual(app.audio.time, pygame.mixer.music.get_pos() / 1000, delta=0.10)


if __name__ == "__main__":
    unittest.main()
