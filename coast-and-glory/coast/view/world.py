"""Everything that can be seen of a journey."""
from __future__ import annotations

import math
from itertools import chain
import time
from collections.abc import Iterator
from random import Random
from time import perf_counter

from pygame import Surface, Vector3
import pygame

from ..color import mix
from ..drive import Phase, Run, Vehicle
from ..drive.car import approach
from ..drive.traffic import TrafficCar
from ..events import BumpEvent, CrashEvent, FlowEvent, LandingEvent, SoundEvent
from ..road import Air, Chapter, Journey, Road, Spot, ease
from ..road.terrain import Terrain
from ..ui import font
from .camera import ArrivalCamera, ChaseCamera
from .cars import CarFleet
from .cast import Cast
from .effects import Effects
from .land import PIECE, Land
from .landmarks import Landmark
from .mesh import MeshBuilder
from .panorama import REACH, PanoramaPainter
from .comic import ComicBook
from .postcards import Postcards
from .signs import Signs
from .stage import Eye, Mesh, Stage, flatten, placed
from .wreck import CarKit, CrashSite


class Site:
    """One chapter with all its pictures and meshes. Usable once build() has come to its end."""

    def __init__(self, road: Road, stage: Stage, postcards: Postcards) -> None:
        self.road, self._stage = road, stage
        self.chapter = Chapter(road)
        self.land = Land(self.chapter, stage)
        self.signs = Signs(self.chapter, stage, postcards)
        self.skyline = None
        self.landmark: Landmark | None = None
        self.is_ready = False
        self._work = self._build()

    def _build(self) -> Iterator[None]:
        yield from self.chapter.build()
        picture = yield from PanoramaPainter(self.road.landscape).paint()
        yield
        self.skyline = yield from self._stage.ring(picture)
        yield from self.signs.build()
        yield from self.land.build()
        if self.road.goal:
            self.landmark = Landmark(self.chapter, self._stage)
            yield
        self.is_ready = True

    def build(self, seconds: float) -> bool:
        """Work on it for a while. Returns whether it is ready."""
        end = perf_counter() + seconds
        while not self.is_ready and perf_counter() < end:
            next(self._work, None)
        return self.is_ready


class Scenery:
    """The land that can be seen, and the land that soon will be. It gets built ahead of the car and removed behind it."""

    FADING = 1900.0          # length of road in which the skyline of a stage appears or goes
    DAWNING = 3600.0         # and in which the light changes
    AHEAD, BEHIND = 9600.0, 700.0
    PARTING = 6000.0         # behind a fork, the other road can be seen for so long
    BUDGET, RUSH = 0.0016, 0.007    # seconds per frame for building; the second when the fork comes close
    CLOSE = 14500.0

    def __init__(self, journey: Journey, stage: Stage) -> None:
        self.journey, self._stage = journey, stage
        self.postcards = Postcards()
        self.comics = ComicBook()
        self._painting = chain(self.postcards.prepare(), self.comics.prepare())
        self._sites: dict[Road, Site] = {}
        plain = MeshBuilder()
        plain.face([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], (255, 255, 255), 1)
        self._plain = Mesh(stage, plain)
        wave = MeshBuilder()
        wave.face([(-1, 0, 0), (0, 0, -1), (1, 0, 0), (0, 0, 1)], (255, 255, 255), 1, 1)
        self._wave = Mesh(stage, wave)
        rng = Random(5)
        self._waves = [(rng.random(), rng.random(), rng.uniform(0, math.tau), rng.uniform(0.6, 1.5)) for _ in range(190)]

    def site(self, road: Road) -> Site:
        """Ready for use, whatever it takes."""
        site = self._sites.setdefault(road, Site(road, self._stage, self.postcards) if road not in self._sites else None)
        site.build(math.inf)
        return site

    def load(self, seconds: float) -> bool:
        """The pictures and the first stage. Returns whether they are ready."""
        until = time.perf_counter() + seconds
        for _ in self._painting:
            if time.perf_counter() > until:
                return False
        first = self.journey.first
        if first not in self._sites:
            self._sites[first] = Site(first, self._stage, self.postcards)
        return self._sites[first].build(seconds)

    def follow(self, spot: Spot) -> None:
        """Build a little of what comes next, and forget what is gone."""
        road, first = spot.road, self.journey.first
        near = {road, *road.branches}
        if road.parent and spot.distance < self.PARTING:
            near |= {road.parent, road.sibling}
        for old in [old for old in self._sites if old not in near and old is not first and old.parent is not first]:
            del self._sites[old]
        self.site(road)
        for branch in road.branches:
            if branch not in self._sites:
                self._sites[branch] = Site(branch, self._stage, self.postcards)
            if not self._sites[branch].is_ready:
                self._sites[branch].build(self.RUSH if road.length - spot.distance < self.CLOSE else self.BUDGET)
                break

    def ground(self, spot: Spot) -> float:
        """The height of the land at a place, or of the road if the land is not there yet."""
        site, place = self._sites.get(spot.road), spot.place
        if not site or not site.is_ready:
            return place.y
        probe = site.chapter.terrain.probe(place.x, place.z)
        if probe is None:
            return place.y
        height = site.chapter.terrain.facet_height(place.x, place.z) if probe.edge > 300 else probe.height
        return probe.height if height is None else height

    def terrain(self, road: Road) -> Terrain:
        return self.site(road).chapter.terrain

    def air(self, spot: Spot) -> Air:
        road = spot.road
        return road.parent.air.towards(road.air, ease(spot.distance / self.DAWNING)) if road.parent else road.air

    def _visible(self, spot: Spot) -> list[tuple[Site, int]]:
        """The pieces of road around a place, the closest first; where the way is still open, on both sides of the fork."""
        road, low, high = spot.road, spot.travelled - self.BEHIND, spot.travelled + self.AHEAD
        roads = [road, *(road.branches if spot.distance + self.AHEAD > road.length else ())]
        if road.parent and spot.distance < self.PARTING:
            roads += [road.parent, road.sibling]
        found = []
        for one in roads:
            site = self._sites.get(one)
            if site and site.is_ready:
                found += [(one.begins_at + i * PIECE, n, site, i) for n, i in enumerate(site.land.pieces(low - one.begins_at, high - one.begins_at))]
        found.sort(key=lambda entry: entry[0])
        return [(site, i) for _, _, site, i in found]

    def _plain_height(self, spot: Spot) -> float:
        road = spot.road
        _, _, t = road.blend(spot.distance)
        return road.low if t >= 1 else road.parent.low + (road.low - road.parent.low) * t

    def draw(self, spot: Spot, eye: Eye, air: Air, time: float, since: float) -> list[tuple[Site, int]]:
        road, stage = spot.road, self._stage
        presence = ease((road.length - spot.distance) / self.FADING) if road.forks else 1.0
        dawn, stars = 1.0, float(road.landscape.stars)
        if road.parent:
            presence = min(presence, ease(spot.distance / self.FADING))
            dawn = ease(spot.distance / self.DAWNING)
            stars = road.parent.landscape.stars * (1 - dawn) + stars * dawn
        stage.draw_sky(air, self.site(road).skyline, REACH, presence, road.direction, stars)
        own, before, t = road.blend(spot.distance)
        self._plain.draw_at(flatten([placed((eye.place.x, self._plain_height(spot), eye.place.z), (15000, 0, 0), right=(0, 0, 15000),
                                            color=mix(before.plain, own.plain, t))]))
        pieces = self._visible(spot)
        for site, i in pieces:
            site.land.draw(i)
        for site in {id(site): site for site, _ in pieces}.values():
            site.signs.draw(spot)
            if site.landmark and site.road is road and road.goal - spot.distance < self.AHEAD:
                site.landmark.draw(time, since)
        return pieces

    @staticmethod
    def draw_shadows(pieces: list[tuple[Site, int]]) -> None:
        for site, i in pieces[:8]:
            site.land.draw_shadows(i)

    def draw_waves(self, spot: Spot, eye: Eye, time: float) -> None:
        if not spot.road.landscape.has_sea:
            return
        size, places, level = 5200.0, [], self._plain_height(spot) + 1.5
        for a, b, shift, scale in self._waves:
            x = eye.place.x + ((a * size - eye.place.x) % size) - size / 2
            z = eye.place.z + ((b * size - eye.place.z) % size) - size / 2
            glint = math.sin(time * 1.3 + shift)
            if glint > 0:
                edge = max(0.0, 1 - math.hypot(x - eye.place.x, z - eye.place.z) / (size / 2))
                places.append(placed((x, level, z), (46 * scale, 0, 10), right=(-2, 0, 3.4 * scale), opacity=0.55 * glint * min(1.0, edge * 3)))
        self._wave.draw_at(flatten(places))


class WorldView:
    def __init__(self, run: Run, scenery: Scenery, stage: Stage) -> None:
        self._run, self._scenery, self._stage = run, scenery, stage
        self.camera = ChaseCamera()
        self._arrival: ArrivalCamera | None = None
        self._fleet = CarFleet(stage)
        self._effects = Effects(run, stage)
        self._cast = Cast(run, stage, scenery.ground)
        self.crash_site = CrashSite(run.events, self._effects, scenery.terrain, stage)
        CarKit.of(run.car.vehicle)    # now, rather than in the middle of a crash
        self.looks_back = False
        self._time = 0.0
        self._flash = self._arrived_for = 0.0
        self._white: Surface | None = None
        self._calm: Surface | None = None
        self._names: dict[str, object] = {}
        self._was_wrecked = False
        self._wreck_eye: Vector3 | None = None
        shadow, lamp, beam = MeshBuilder(), MeshBuilder(), MeshBuilder()
        beam.pool()
        self._beam = Mesh(stage, beam)
        shadow.face([(-1, 0, -.7), (-.8, 0, -1), (.8, 0, -1), (1, 0, -.7), (1, 0, .7), (.8, 0, 1), (-.8, 0, 1), (-1, 0, .7)], (0, 0, 0), glow=1)
        lamp.blob((0, 0, 0), 1, (255, 255, 255), 1, 1, detail=0)
        self._shadow, self._lamp = Mesh(stage, shadow), Mesh(stage, lamp)
        for kind, strength in ((BumpEvent, 3.5), (LandingEvent, 2.5), (FlowEvent, 2.0)):
            run.events.subscribe(kind, lambda event, s=strength: self.camera.shake(s))
        run.events.subscribe(CrashEvent, self._on_crash)
        run.events.subscribe(SoundEvent, lambda event: self.camera.shake(2.6 * event.volume) if event.name == "thump" else None)

    def _on_crash(self, event: CrashEvent) -> None:
        self.crash_site.begin(event, self._run.car, self._run.car.model.paint)
        self._wreck_eye = self.camera.eye(self._run.car).place
        self._flash = 0.6

    def update(self, dt: float) -> None:
        self._time += dt
        self._flash = max(0.0, self._flash - 2.5 * dt)
        if self._run.phase is Phase.ARRIVED:
            if not self._arrival and (landmark := self._scenery.site(self._run.car.spot.road).landmark):
                self._arrival = ArrivalCamera(self.camera.eye(self._run.car), landmark.place)
            if self._arrival:
                self._arrival.update(dt)
            self._arrived_for += dt
            self._effects.celebrate(self._run.car.spot, self._run.car.spot.road.stage.ending.colors, dt)
        if self._was_wrecked and not self._run.is_wrecked:
            self._flash = 0.9    # a cut
            self.camera = ChaseCamera()
        self._was_wrecked = self._run.is_wrecked
        self._scenery.follow(self._run.car.spot)
        self.camera.update(self._run.car, dt)
        self._effects.update(dt)
        self.crash_site.update(dt)
        self._cast.prepare()
        if self._run.is_wrecked and self.crash_site.wreck:
            body, eye = self.crash_site.wreck.body, self._wreck_eye
            flat = Vector3(body.place.x - eye.x, 0, body.place.z - eye.z)
            if flat.length() > 120:
                step = flat - flat.normalize() * 120
                eye += step * min(1.0, 4 * dt)
            eye.y = approach(eye.y, body.place.y + 30, 3, dt)

    def eye(self) -> Eye:
        if self._run.is_wrecked and self.crash_site.wreck:
            target = self.crash_site.wreck.body.place
            return Eye(Vector3(self._wreck_eye), (target - self._wreck_eye).normalize(), 56)
        if self._arrival:
            return self._arrival.eye(self._run.car)
        return self.camera.eye(self._run.car, self.looks_back)

    def draw(self, eye: Eye | None = None) -> None:
        run, stage, eye = self._run, self._stage, eye or self.eye()
        spot = run.car.spot
        air = self._scenery.air(spot)
        stage.look(eye, air)
        shadows, lamps = self._gather()
        pieces = self._scenery.draw(spot, eye, air, self._time, self._arrived_for)
        self._fleet.draw_solid()
        self._cast.draw_solid()
        self.crash_site.draw_solid()
        stage.translucent()
        self._scenery.draw_waves(spot, eye, self._time)
        self._scenery.draw_shadows(pieces)
        self._draw_beams(air.night)
        self._effects.draw_marks()
        self._shadow.draw_at(flatten(shadows))
        self.crash_site.draw_shadows()
        self._lamp.draw_at(flatten(lamps))
        self._cast.draw_shine()
        self._draw_name(eye)
        self._effects.draw()
        self.crash_site.draw_shine()

    def _draw_beams(self, night: float) -> None:
        """The headlights on the road."""
        car, beams = self._run.car, []
        if night < 0.1 or self._run.is_wrecked:
            return
        for ahead, long, wide, strength in ((260, 225, 80, 0.040), (190, 140, 48, 0.035)):
            spot = car.spot.moved(ahead)
            forward, up, right = spot.road.axes(spot.distance, car.turned)
            beams.append(placed(spot.place + up * 1.4, forward * long, up, right * wide, (255, 240, 200), strength * night))
        self._beam.draw_at(flatten(beams))

    def _draw_name(self, eye: Eye) -> None:
        """Above the rival, always large enough to be read."""
        rival = self._run.challenges.rival
        if not rival or not (gap := self._run.car.spot.to(rival.spot)) or not -300 < gap[0] < 6000:
            return
        if rival.who.name not in self._names:
            art = Surface((256, 72), pygame.SRCALPHA)
            pygame.draw.rect(art, (20, 24, 34, 215), (0, 0, 256, 54), border_radius=14)
            pygame.draw.polygon(art, (20, 24, 34, 215), ((112, 54), (144, 54), (128, 72)))
            words = font(40, True).render(rival.who.name, True, rival.who.color)
            art.blit(words, words.get_rect(center=(128, 28)))
            self._names[rival.who.name] = self._stage.texture(art)
        place = rival.spot.place
        width = max(34.0, place.distance_to(eye.place) * 0.11)
        self._stage.draw_sign(self._names[rival.who.name], place + Vector3(0, 17 + width * 0.16, 0), width, width * 0.28)

    def _gather(self) -> tuple[list, list]:
        run, shadows, lamps = self._run, [], []
        self._fleet.clear()
        for other in run.traffic.cars:
            gap = run.car.spot.to(other.spot)
            if gap and -400 < gap[0] < 7000:
                self._add_traffic(other, shadows, lamps)
        self._cast.gather(self._time, shadows, lamps)
        car = run.car
        if not run.is_wrecked:
            place, axes = car.spot.place, car.spot.road.axes(car.spot.distance, car.turned)
            self._fleet.add(car.vehicle, car.model.paint, place + Vector3(0, car.jump + 0.2, 0), axes, steer=car.steer - (car.drift.side * 1.3 if car.drift else 0),
                            roll=car.roll, lean=car.lean, dive=car.dive)
            shadows.append(self._shade(car.vehicle, place, axes, 1 / (1 + car.jump / 40)))
            if car.controls.brake:
                lamps += self._pair(place + Vector3(0, car.jump, 0), axes, -23.6, 7.2, 5.6, (255, 60, 40), 2.6)
        return shadows, lamps

    def _add_traffic(self, car: TrafficCar, shadows: list, lamps: list) -> None:
        place, axes = car.spot.place, car.spot.road.axes(car.spot.distance, car.turned)
        above = Vector3(0, 0.2, 0)
        if car.vehicle is Vehicle.SAUCER:
            place, axes = self._cast.saucer(car, self._time, lamps)
        elif car.vehicle is Vehicle.POLICE:
            self._cast.siren(place, axes, self._time + car.color[0] + car.spot.lateral * 0.01, lamps, self._run.car.spot.to(car.spot)[0] < 60)
        self._fleet.add(car.vehicle, car.color, place + above, axes, roll=car.roll)
        shadows.append(self._shade(car.vehicle, car.spot.place, car.spot.road.axes(car.spot.distance, car.turned), 1.0))
        if car.blinks and self._time * 2.6 % 1 < 0.55:
            half, wide = car.vehicle.length / 2, car.vehicle.width / 2
            for along in (-half, half):
                lamps.append(placed(place + axes[0] * along + axes[2] * wide * car.blinks + axes[1] * 6, (2.6, 0, 0), (0, 2.6, 0), (0, 0, 2.6), (255, 176, 40), 0.95))

    @staticmethod
    def _shade(vehicle, place: Vector3, axes, strength: float) -> tuple:
        forward, up, right = axes
        return placed(place + up * 0.9, forward * (vehicle.length / 2 + 4), up, right * (vehicle.width / 2 + 4), opacity=0.42 * strength)

    @staticmethod
    def _pair(place: Vector3, axes, along: float, aside: float, above: float, color, size: float) -> list:
        return [placed(place + axes[0] * along + axes[2] * aside * side + axes[1] * above, (size, 0, 0), (0, size, 0), (0, 0, size), color, 0.7) for side in (-1, 1)]

    def _draw_calm(self, target: Surface, strength: float) -> None:
        """Slow motion: a cool frame around the picture."""
        if self._calm is None:
            wide, tall = target.get_size()
            small = Surface((64, 36), pygame.SRCALPHA)
            for x in range(64):
                for y in range(36):
                    far = math.hypot((x - 31.5) / 32, (y - 17.5) / 18)
                    small.set_at((x, y), (110, 90, 230, int(190 * max(0.0, min(1.0, far - 0.55)))))
            self._calm = pygame.transform.smoothscale(small, (wide, tall))
        self._calm.set_alpha(int(255 * max(0.0, strength)))
        target.blit(self._calm, (0, 0))

    def draw_rush(self, target: Surface) -> None:
        """Streaks at the edge of the picture at top speed, and the flash of a cut."""
        car = self._run.car
        if car.skill and car.skill.pace < 1 and car.skill.is_active:
            self._draw_calm(target, min(1.0, car.skill.left * 6, (car.skill.LASTS - car.skill.left) * 8))
        if (self._run.flow.is_active or car.is_dashing) and not self._run.is_wrecked:
            rng, middle = Random(int(self._time * 40)), pygame.Vector2(target.get_rect().center)
            for _ in range(26):
                way = pygame.Vector2(1, 0).rotate(rng.uniform(0, 360))
                near = rng.uniform(430, 640)
                pygame.draw.line(target, (214, 244, 255, 120), middle + way * near, middle + way * (near + rng.uniform(60, 190)), 2)
        if self._flash > 0:
            self._white = self._white or Surface(target.get_size(), pygame.SRCALPHA)
            self._white.fill((255, 250, 240, int(230 * self._flash)))
            target.blit(self._white, (0, 0))
