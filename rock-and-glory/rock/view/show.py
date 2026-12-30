"""The whole picture: hall, lights, band, crowd and kit, all in time with the song."""
from __future__ import annotations

import math

from ..game import CRASH, LANES, Grade, Lane, Song
from .band import BAND, FLOOR, PIT, Crowd
from .kit import Kit
from .mesh import MeshBuilder
from .stage import Eye, Mesh, Stage, placed, turned

HOUSE = (255, 170, 90), (120, 140, 255), (255, 90, 120)       # lights when no song is played
GLORY = (60, 190, 255), (190, 215, 255), (90, 90, 255)


def _tint(color, loud: float) -> tuple[float, float, float]:
    return color[0] / 255 * loud, color[1] / 255 * loud, color[2] / 255 * loud


class Show:
    """Made once; every performance takes place in it."""

    TRUSS = [(x, 3.7, -13.0) for x in (-7.0, -4.2, -1.4, 1.4, 4.2, 7.0)]

    def __init__(self, stage: Stage) -> None:
        self.stage, self.kit, self.crowd = stage, Kit(stage), Crowd(stage)
        self._hall = Mesh(stage, self._build_hall())
        beam = MeshBuilder()
        beam.lathe([(0.05, 0.0, (255,) * 3), (0.42, 3.0, (120,) * 3), (0.90, 7.0, (40,) * 3), (1.5, 12.0, (0,) * 3)], 28, 1.0, 1.0)
        self._beam = Mesh(stage, beam)
        bulb = MeshBuilder()
        bulb.ball((900, 900, 900), 1.0, 1.0, detail=6)
        self._bulb = Mesh(stage, bulb)
        self.reset(None)

    def reset(self, song: Song | None) -> None:
        self.song, self.time, self.joy, self.glory, self._crash, self._clock = song, 0.0, 0.5, 0.0, 9.0, 0.0

    @staticmethod
    def _build_hall() -> MeshBuilder:
        b = MeshBuilder()
        for i in range(20):                     # the planks of the stage
            shade = (46, 38, 34) if i % 2 else (40, 33, 30)
            b.box((-8 + i * 0.8, FLOOR - 0.1, -6.9), (-7.2 + i * 0.8, FLOOR, 2.0), shade, shine=0.35)
        b.box((-1.5, FLOOR, -1.75), (1.6, -0.02, 2.0), (22, 22, 27), shine=0.2)      # the riser
        b.box((-1.42, -0.02, -1.68), (1.52, 0.0, 2.0), (74, 24, 28), shine=0.0)      # and its carpet
        for x in range(12):
            b.box((-1.38 + x * 0.255, -0.24, -1.765), (-1.28 + x * 0.255, -0.20, -1.75), (255, 190, 110), 0, 1)
        b.box((-8, PIT, -7.0), (8, FLOOR, -6.9), (16, 16, 20))
        b.box((-26, PIT - 0.1, -34), (26, PIT, -6.9), (26, 26, 32), shine=0.1)
        b.box((-26, PIT, -34.2), (26, 10, -34), (40, 38, 52), shine=0.0)
        b.box((-26, 1.2, -34.0), (26, 2.1, -30.0), (34, 30, 40), shine=0.0)          # the balcony
        for x in range(-12, 13):
            b.box((x * 1.9 - 0.25, 1.95, -29.99), (x * 1.9 + 0.25, 2.02, -29.95), (255, 176, 96), 0, 1)
        for side in (-1, 1):
            b.box((side * 26 - 0.1, PIT, -34), (side * 26 + 0.1, 10, 2), (34, 32, 46), shine=0.0)
            b.box((side * 15 - 0.5, 0.35, -33.98), (side * 15 + 0.5, 0.75, -33.9), (60, 255, 130), 0, 1)
            for k in range(3):                  # loudspeakers at the edge of the stage
                x = side * 6.6
                b.box((x - 0.6, FLOOR + k * 0.92, -6.6), (x + 0.6, FLOOR + 0.88 + k * 0.92, -5.7), (20, 20, 24), shine=0.3)
            x = side * 1.9                      # amplifiers
            for k in range(2):
                b.box((x - 0.36, FLOOR + k * 0.62, -2.2), (x + 0.36, FLOOR + 0.60 + k * 0.62, -1.85), (24, 23, 26), shine=0.4)
                b.box((x - 0.33, FLOOR + 0.50 + k * 0.62, -1.849), (x + 0.33, FLOOR + 0.56 + k * 0.62, -1.84), (176, 140, 72), shine=0.8)
            b.box((x + side * 0.24, FLOOR + 1.15, -1.848), (x + side * 0.27, FLOOR + 1.18, -1.83), (255, 40, 40), 0, 1)
        for x in (-3.6, -1.2, 1.4, 3.8):        # monitors
            b.box((x - 0.36, FLOOR, -6.5), (x + 0.36, FLOOR + 0.34, -6.1), (26, 26, 30), shine=0.3)
        b.box((-9, 3.82, -13.08), (9, 3.90, -12.92), (90, 94, 104), shine=0.8)
        b.box((-9, 4.18, -13.08), (9, 4.26, -12.92), (90, 94, 104), shine=0.8)
        for i in range(36):
            b.box((-9 + i * 0.5, 3.88, -13.02), (-8.95 + i * 0.5, 4.2, -12.98), (80, 84, 94), shine=0.6)
        return b

    # --- what happens ---

    def strike(self, lane: Lane, grade: Grade) -> None:
        self.kit.strike(lane, grade not in (Grade.STRAY, Grade.MISS), grade is Grade.PERFECT)
        if lane is CRASH:
            self._crash = 0.0

    def update(self, dt: float, time: float, joy: float, is_glorious: bool, coming: list[Lane]) -> None:
        """joy: how much the crowd likes it."""
        self.time = time
        self._clock += dt
        self._crash += dt
        self.joy += (joy - self.joy) * min(1, dt * 2)
        self.glory += (is_glorious - self.glory) * min(1, dt * 6)
        self.kit.update(dt, coming)

    @property
    def beat(self) -> float:
        """Counted from the first bar; the crowd and the lights follow it."""
        return (self.time - self.song.start) / self.song.beat if self.song else self._clock * 1.6

    # --- pictures ---

    def eye(self) -> Eye:
        beat, shake = self.beat, self.kit.kick_shake
        nod = 0.006 * math.cos(beat * math.tau)
        x = 0.02 * math.sin(beat * math.pi / 8)
        return Eye((x, 1.55 + nod - 0.004 * shake, 0.72), (x * 0.5, 0.93 + nod * 0.4 - 0.006 * shake, -1.2), 60.0, 0.006 * math.sin(beat * math.pi / 4))

    def draw(self, notes=(), approach: float = 1.5, shows_notes: bool = True, lanes=LANES) -> None:
        song, beat, glory = self.song, self.beat, self.glory
        section = song.section_at(self.time) if song and beat >= 0 else None
        energy = (section.loud if section else 0.55) * (0.7 + 0.3 * self.joy)
        colors = [tuple(a + (b - a) * glory for a, b in zip(x, y)) for x, y in zip(song.lights if song else HOUSE, GLORY)]
        pulse, bar = math.exp(-(beat % 1) * 3.2), int(beat // 4)
        burst = math.exp(-self._crash * 4)
        a, b, c = (colors[(bar + i) % 3] for i in range(3))
        loud = energy * (0.6 + 0.6 * pulse) + 0.5 * burst
        lamps = [((-0.5, 2.7, 0.9), 1.5, _tint((255, 236, 214), 0.62)), ((0.9, 2.4, -1.9), 1.3, _tint(a, 0.42 + 0.34 * loud)), ((-1.5, 2.3, -1.8), 1.3, _tint(b, 0.42 + 0.34 * loud)),
                 ((-3.4, 3.2, -2.2), 2.6, _tint(a, 2.4 * loud)), ((3.4, 3.2, -2.2), 2.6, _tint(b, 2.4 * loud)), ((0, 3.3, -2.6), 2.8, _tint((255, 240, 220), 0.8 + 0.4 * loud)),
                 ((-6, 4.6, -12), 5.0, _tint(a, 2.6 * loud)), ((6, 4.6, -12), 5.0, _tint(b, 2.6 * loud)), ((0, 5.0, -20), 7.0, _tint(c, 2.6 * loud)), ((0, 2.0, -7.4), 2.6, _tint(c, 0.9 * loud))]
        haze = tuple(sum(k[i] for k in colors) / 765 * 0.055 * (0.6 + 0.5 * loud) for i in range(3))
        stage = self.stage
        stage.look(self.eye(), (0.075, 0.072, 0.095), haze, 22.0, lamps)
        self._hall.draw([placed((0, 0, 0))])
        self.crowd.draw(beat, self.joy)
        rods, balls, boxes = [], [], []
        for figure in BAND:
            is_active = section is not None and (figure.role != "singer" or bool(section.vocals)) and (figure.role != "keys" or section.organ)
            figure.add(rods, balls, boxes, beat, energy, is_active)
        self.kit.rod.draw(rods)
        self.kit.ball.draw(balls)
        self.kit.box.draw(boxes)
        self.kit.draw(tuple(int(v) for v in colors[0]))
        self._draw_beams(beat, loud, (a, b, c))
        if shows_notes:
            self.kit.draw_notes(notes, self.time, approach, glory, lanes)
        stage.flash = 0.35 * burst + 0.25 * glory * pulse

    def _draw_beams(self, beat: float, loud: float, colors) -> None:
        stage = self.stage
        stage.translucent(is_light=True)
        self._bulb.draw([placed((x, y - 0.12, z), 0.10, colors[i % 2], 1.0) for i, (x, y, z) in enumerate(self.TRUSS)])
        beams = []
        for i, (x, y, z) in enumerate(self.TRUSS):
            swing = math.sin(beat * math.pi / 8 + i * 0.9)
            beams.append(turned((x, y - 0.12, z), (-x * 0.06 + 0.55 * swing, -0.55 - 0.15 * math.cos(beat * math.pi / 8 + i), 0.9), 1.0, colors[i % 2], 0.10 * loud))
        for i, x in enumerate((-4.6, -2.2, 2.2, 4.6)):          # from the edge of the stage, upwards
            swing = math.sin(beat * math.pi / 4 + i * 1.7)
            beams.append(turned((x, FLOOR, -6.7), (0.4 * swing - x * 0.04, 1.0, -0.35), 1.0, colors[2], 0.13 * loud))
        self._beam.draw(beams)
        self.crowd.draw_lights(beat, 0.05 + 0.05 * self.joy)
        stage.opaque()
