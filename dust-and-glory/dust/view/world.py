"""Everything that is to be seen, and where from."""
from __future__ import annotations

import math
from dataclasses import replace
from array import array

from pygame import Rect, Surface, Vector3

from ..game import BlastEvent, CueEvent, EnemyShotEvent, HitEvent, Person, ShotEvent, State
from ..game.ride import View
from .effects import Effects
from .far import Ghost, Mine, River, Shaft, Siege
from .figure import ARM_LOOKS, Figures
from .horse import Horses
from .light import LIGHTS, Light
from .mesh import MeshBuilder
from .stage import Eye, Mesh, Stage, placed
from .prison import Prison
from .things import Things, holds_torch
from .town import Town
from .train import Train, Wagon

UP = Vector3(0, 1, 0)
SETS = {"town": Town, "train": Train, "prison": Prison, "desert": Wagon, "mine": Mine, "shaft": Shaft, "river": River, "ghost": Ghost, "siege": Siege}
RUMBLE = {"train": 1.0, "desert": 1.4, "shaft": 1.6, "river": 0.25}
DARK = "mine", "cave", "shaft", "storm", "theatre", "night"          # where small flames can be seen to shine


class World:
    def __init__(self, stage: Stage, light: Light = Light(), place: str = "town") -> None:
        self.stage, self.light, self.mood, self.look_of = stage, light, "", ""
        self._beam: tuple | None = None
        if not hasattr(stage, "parts"):          # built once
            figures = Figures(stage)
            hand, arms = MeshBuilder(), {}
            for key, (build, _) in ARM_LOOKS.items():
                arms[key] = MeshBuilder()
                build(arms[key])
            _first_person_hand(hand)
            stage.parts = figures, Things(stage), {key: Mesh(stage, arm) for key, arm in arms.items()}, Mesh(stage, hand), Horses(stage), _own_gatling(stage)
            stage.sets = {}
        self._figures, self._things, self._arms, self._hand, self._horses, _ = stage.parts
        self.enter(place)
        self._effects = Effects(stage, self._figures)
        self._time = self._shake = 0.0
        self.has_thundered = False
        self.eye = Eye(Vector3(0, 1.6, 34), Vector3(0, 0, -1), 52)
        self.muzzle: Vector3 | None = None
        self.arm, self.turn = "colt", 0         # what the player holds; with two guns, whose turn it was
        self.noon = 1.0

    def enter(self, place: str, light: str = "", look: str = "") -> None:
        """Another place; it is built when it is needed for the first time."""
        if place not in self.stage.sets:
            self.stage.sets[place] = SETS[place](self.stage)
        self.town, self.place = self.stage.sets[place], place
        if light:
            self.light, self.mood = LIGHTS[light], light
        self.look_of = look
        if place == "ghost":
            self.town.weather = look

    def show(self, event) -> None:
        self._effects.show(event, self.muzzle)
        if isinstance(event, BlastEvent):
            self.jolt(1.6)
        elif isinstance(event, ShotEvent) and not event.is_extra:
            self.jolt(0.30)
        elif isinstance(event, CueEvent) and event.key == "hurt":
            self.jolt(1.3)

    def jolt(self, strength: float) -> None:
        self._shake = max(self._shake, strength)

    def look(self, view: View, aim: tuple[float, float] = (0.0, 0.0), sway: float = 1.0) -> None:
        """aim: where the player points, from -1 to 1. The view turns a little towards it."""
        t = self._time
        way, rumble = view.way, RUMBLE.get(self.place, 0.0) * min(1.0, sway)
        right = way.cross(UP).normalize()
        up = right.cross(way)
        x = 0.040 * aim[0] + 0.003 * sway * math.sin(t * 0.9)
        y = 0.024 * aim[1] + 0.003 * sway * math.sin(t * 1.3) + 0.014 * self._shake * math.sin(t * 87) + rumble * 0.0022 * math.sin(t * 23)
        x += 0.012 * self._shake * math.sin(t * 71 + 1)
        self.eye = Eye(view.place + up * (0.010 * sway * math.sin(t * 1.7) + 0.012 * rumble * (math.sin(t * 13) + 0.6 * math.sin(t * 19 + 1))) + right * 0.02 * rumble * math.sin(t * 4.1), (way + right * x + up * y).normalize(), view.fov)

    def ray(self, x: float, y: float) -> Vector3:
        """Through a point of the picture, both from -1 to 1."""
        eye, height = self.eye, math.tan(math.radians(self.eye.fov) / 2)
        return (eye.forward + eye.right * x * height * 16 / 9 + eye.up * y * height).normalize()

    def update(self, dt: float, own_dt: float | None = None) -> None:
        """The second time is that of the action, which may be slower."""
        self.has_thundered = self.look_of == "storm" and self._flash_time(self._time) > self._flash_time(self._time + dt)
        self._time += dt
        self._shake *= math.exp(-8 * dt)
        self._effects.update(dt if own_dt is None else own_dt)
        self.town.update(dt, self.eye.place)

    # --- weather and lamps ---

    FLASHES = 2.3          # seconds between two flashes

    def _flash_time(self, time: float) -> float:
        return (time + 0.35 * math.sin(time * 0.9)) % self.FLASHES

    @property
    def flash(self) -> float:
        """How bright the lightning is: it flickers, then fades."""
        t = self._flash_time(self._time)
        return max(math.exp(-t * 14), 0.95 * math.exp(-(t - 0.16) * 3.2) if t > 0.16 else 0.0)

    @property
    def _light_now(self) -> Light:
        light = replace(self.light, ambient=self.light.ambient + 0.42 * self.town.inside(self.eye.place))        # lamps
        if self.look_of == "storm":
            f = self.flash
            sky = tuple(tuple(round(c + (g - c) * 0.75 * f) for c, g in zip(color, (150, 160, 206))) for color in light.sky)
            light = replace(light, sky=sky, ambient=light.ambient + 0.50 * f, color=tuple(c + 0.95 * f for c in light.color), fog=tuple(round(c + 50 * f) for c in light.fog))
        elif self.look_of == "sand":
            gust = 0.5 + 0.5 * math.sin(self._time * 1.15) * math.cos(self._time * 0.43)
            light = replace(light, fog_range=(3.0, 17.0 + 13.0 * (1 - gust)))
        return light

    def _flames(self, people: list[Person], props: list, missiles) -> list[tuple[Vector3, float]]:
        if self.mood not in DARK:
            return []
        flames = [(person.body.joints["right hand"] + Vector3(0, 0.55, 0), 6.5) for person in people if holds_torch(person)]
        flames += [(place + Vector3(0, 1.2, 0), 9.0) for place in self.fires]
        flames += getattr(self.town, "flames", [])
        flames += [(missile.place, 5.0) for missile in missiles if missile.key == "dynamite"]
        if self.mood != "night":
            near = sorted((p for p in props if p.key in ("lantern", "chandelier") and not p.is_broken), key=lambda p: (p.place - self.eye.place).length_squared())
            flames += [(p.middle, 7.5 if p.key == "lantern" else 14.0) for p in near]
        return flames

    fires: list[Vector3] = []          # houses that burn

    def follow(self, people: list[Person], missiles, fires: list[Vector3]) -> None:
        """What keeps smoking and burning."""
        self.fires = fires
        self._effects.follow(people, missiles, fires)

    def _gun_look(self, aim: tuple[float, float], age: float, loading: float, high: float, hand: int = 1) -> tuple:
        """Where the revolver is: age of the last shot, share of the reload, high: 1 drawn, 0 out of sight. hand: 1 right, -1 left."""
        eye = self.eye
        kick = math.exp(-age * 9) * min(1.0, age * 60) if age < 1 else 0.0
        dip = math.sin(math.pi * loading) if loading else 0.0
        hold = eye.place + eye.forward * (0.62 - 0.07 * kick) + eye.right * (0.20 * hand + 0.10 * aim[0]) - eye.up * (0.215 - 0.05 * aim[1] + 0.13 * dip + 0.45 * (1 - high) - 0.02 * kick)
        goal = eye.place + self.ray(*aim) * 14
        way = (goal - hold).normalize()
        side = way.cross(eye.up).normalize()
        up = side.cross(way)
        a = math.radians(24 * kick - 52 * dip - 60 * (1 - high))
        way, up = way * math.cos(a) + up * math.sin(a), up * math.cos(a) - way * math.sin(a)
        b = math.radians(55 * dip - 4)
        up, side = up * math.cos(b) + side * math.sin(b), side * math.cos(b) - up * math.sin(b)
        if hand == 1 or kick:
            self.muzzle = hold + way * ARM_LOOKS[self.arm][1] + up * 0.055
        return placed(hold, way, up, side * hand)

    def raise_gun(self, aim: tuple[float, float]) -> None:
        """At once, for a shot that is fired while the hand still comes up."""
        self._gun_look(aim, 9.0, 0.0, 1.0)

    def portrait(self, person: Person, size: tuple[int, int]) -> Surface:
        """Head and shoulders, for a poster."""
        person.place, person.way = Vector3(0, 300, 0), Vector3(0.25, 0, 1).normalize()
        look = Light(fog=(222, 200, 156), ambient=0.62, color=(0.9, 0.86, 0.78), sun=(-0.5, 0.5, 0.8), fog_range=(50, 100))

        def draw() -> None:
            self.stage.look(Eye(Vector3(0.0, 301.56, 2.3), Vector3(0, -0.03, -1).normalize(), 26), look)
            self._figures.place([person])
            self._figures.draw()
        return self.stage.photo(draw, size, (222, 200, 156), Rect(0, 0, round(700 * size[0] / size[1]), 700))

    def draw(self, people: list[Person], props: list, gun: tuple | None = None, drawn: bool = True, missiles=()) -> None:
        """gun: aim, age of the last shot, share of the reload, how far it is drawn; None hides it."""
        stage, eye = self.stage, self.eye
        light = self._light_now
        lamps = [p for p in props if p.key == "lamp" and not p.is_broken]
        self._figures.place(people, drawn, self.eye.place)
        self._things.place(props, self._time, missiles, people)
        self._horses.place([p.horse for p in people if p.horse and p.horse.alone < 5 and p.state not in (State.WAITS, State.GONE)])
        reach = 10.0 if eye.fov < 30 else 19.0
        centre = eye.place + eye.forward * min(reach * 0.8, 15)
        stage.cast_shadows(light, self._draw_shadows, centre, reach)
        stage.look(eye, light)
        beam = (eye.place + eye.right * 0.25 - eye.up * 0.15, self.ray(*(gun[0] if gun else (0.0, 0.0))), 1.55) if self.look_of == "lamp" else None
        stage.shine(beam, self._flames(people, props, missiles))
        stage.draw_sky(light, self._time)
        self.town.draw(self._time, self.noon)
        self._things.draw()
        self._horses.draw()
        self._figures.draw()
        stage.shine(None, self._flames(people, props, missiles))             # the lamp shines past the hand
        if gun and self.look_of == "gatling":
            self._draw_gatling(*gun)
        elif gun:
            aim, age, loading, high = gun
            two = self.arm == "navies"
            data = array("f", self._gun_look(aim, age if not two or self.turn % 2 == 0 else 9.0, loading, high))
            if two:
                data.extend(self._gun_look(aim, age if self.turn % 2 else 9.0, loading, high, -1))
            self._arms[self.arm].draw_at(data)
            self._hand.draw_at(data)
        else:
            self.muzzle = None
        stage.translucent()
        self.town.draw_air(self._time, lamps)
        stage.opaque()
        self._effects.draw(eye)

    def show_gun(self, key: str, time: float, shift: float = 0.0) -> None:
        """In front of the camera, turning: for the armory."""
        eye = self.eye
        long = ARM_LOOKS[key][1]
        a, size = 0.55 * math.sin(time * 0.7) + 0.25, 0.42 / (long + 0.10)
        way = (eye.right * math.cos(a) - eye.forward * math.sin(a)).normalize()
        side = way.cross(eye.up).normalize()
        data = array("f")
        for lift, turn in ((0.055, 1), (-0.085, 1)) if key == "navies" else ((0.0, 1),):
            middle = eye.place + eye.forward * 1.05 + eye.right * shift + eye.up * (0.02 + lift + 0.008 * math.sin(time * 1.3))
            data.extend(placed(middle - way * (long - 0.09) / 2 * size, way * size, eye.up * size, side * size))
        self._arms[key].draw_at(data)

    def _draw_gatling(self, aim: tuple[float, float], age: float, _: float, high: float) -> None:
        """On its stand in front of the player; the barrels turn while it fires."""
        eye = self.eye
        self._spin = getattr(self, "_spin", 0.0) + 0.5 * math.exp(-age * 3)
        kick = 0.02 * math.exp(-age * 40)
        hold = eye.place + eye.forward * (0.62 - kick) - eye.up * (0.40 + 0.5 * (1 - high)) + eye.right * 0.03 * aim[0]
        way = (eye.place + self.ray(*aim) * 16 - hold).normalize()
        side = way.cross(UP).normalize()
        up = side.cross(way)
        self.muzzle = hold + way * 1.02 + up * 0.055
        base, barrels = self.stage.parts[5]
        base.draw_at(array("f", placed(hold, way, up, side)))
        c, s = math.cos(self._spin), math.sin(self._spin)
        barrels.draw_at(array("f", placed(hold, way, up * c + side * s, side * c - up * s)))

    def _draw_shadows(self) -> None:
        self.town.draw_shadow()
        self._things.draw_shadow()
        self._horses.draw_shadow()
        self._figures.draw_shadow()


def _own_gatling(stage: Stage) -> tuple[Mesh, Mesh]:
    """Along x. The barrels are apart, because they turn."""
    base, barrels = MeshBuilder(), MeshBuilder()
    steel, dark, brass = (124, 128, 142), (70, 74, 86), (208, 162, 74)
    for i in range(6):
        a = i * math.tau / 6
        y, z = 0.055 * math.cos(a), 0.055 * math.sin(a)
        barrels.cone((0.10, y, z), (1.0, y, z), 0.017, 0.016, steel, 0, 8)
    for x in (0.16, 0.55, 0.94):
        barrels.cone((x, 0, 0), (x + 0.03, 0, 0), 0.084, 0.084, brass, 0, 14)
    base.cone((-0.18, 0, 0), (0.12, 0, 0), 0.10, 0.10, brass, 0, 14)
    base.box((-0.04, 0.09, -0.028), (0.05, 0.15, 0.028), dark)
    base.box((-0.05, -0.55, -0.05), (0.05, -0.08, 0.05), dark)
    base.box((0.0, -0.10, -0.15), (0.06, 0.02, 0.15), dark)
    return Mesh(stage, base), Mesh(stage, barrels)


def _first_person_hand(m: MeshBuilder) -> None:
    skin, dark, sleeve = (222, 170, 130), (196, 144, 106), (226, 212, 178)
    m.prism([(-0.088, -0.085, -0.036), (-0.010, -0.095, -0.036), (-0.010, -0.095, 0.036), (-0.088, -0.085, 0.036)], [(-0.052, 0.022, -0.030), (0.004, 0.010, -0.030), (0.004, 0.010, 0.030), (-0.052, 0.022, 0.030)], skin)
    for i in range(3):
        y = -0.008 - i * 0.028
        m.box((-0.018 - i * 0.009, y - 0.024, -0.041), (0.030 - i * 0.009, y, 0.030), skin if i % 2 else dark, narrower=0.004)
    m.cone((0.000, 0.004, -0.030), (0.040, 0.000, -0.016), 0.011, 0.009, skin, 0, 6)
    m.cone((-0.045, 0.018, 0.028), (0.000, 0.032, 0.026), 0.013, 0.010, skin, 0, 6)
    m.cone((-0.070, -0.055, 0), (-0.140, -0.095, 0), 0.036, 0.038, dark, 0, 8)
    m.cone((-0.120, -0.085, 0), (-0.42, -0.24, 0.02), 0.052, 0.072, sleeve, 0, 9)
    m.cone((-0.115, -0.082, 0), (-0.150, -0.100, 0), 0.057, 0.058, (128, 88, 56), 0, 9)
