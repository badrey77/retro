"""Shows a world: background, ground, everybody in it, and what flies through the air."""
from __future__ import annotations

import math
from random import Random

from art import TILE, Animator
from art.tiles import ACROSS, DOWN, LEFT, RIGHT, UP

from .level import CRUMBLE, LEDGE, SOLID, Level
from .screen import Screen
from .theme import Cast, Theme
from .world import World


class Camera:
    """Looks ahead, and follows upwards only when somebody lands, so that jumps do not rock the picture."""

    def __init__(self, level: Level, screen: Screen, zoom: float = 1.0) -> None:
        self.level, self.zoom = level, zoom
        self.half = screen.span[0] / 2 / zoom, screen.span[1] / 2 / zoom
        self.x = self.y = 0.0
        self._ahead = self._floor = 0.0
        self.shake = 0.0

    def jump_to(self, runner) -> None:
        self._ahead, self._floor = 0.0, runner.y
        self.x, self.y = self._held(runner.x * TILE, (runner.y + 2.2) * TILE)

    def update(self, dt: float, runner, x: float, y: float) -> None:
        self._ahead += (runner.vx / runner.PACE * 2.6 - self._ahead) * min(1, dt * 1.8)
        if runner.ground or runner.climbs or y < self._floor or y > self._floor + 4.5:
            self._floor += (y - self._floor) * min(1, dt * (9 if y < self._floor else 5))
        gx, gy = self._held((x + self._ahead) * TILE, (self._floor + 2.2) * TILE)
        self.x += (gx - self.x) * min(1, dt * 9)
        self.y += (gy - self.y) * min(1, dt * 7)
        self.shake = max(0.0, self.shake - dt)

    def _held(self, x: float, y: float) -> tuple[float, float]:
        """Inside the level."""
        (w, h), wide, high = self.half, self.level.width * TILE, self.level.height * TILE
        return wide / 2 if wide < 2 * w else max(w, min(wide - w, x)), h if high < 2 * h else max(h, min(high - h, y))


class View:
    def __init__(self, screen: Screen, theme: Theme, cast: Cast) -> None:
        self.screen, self.theme, self.cast = screen, theme, cast
        screen.load([*theme.sprites, *cast.sprites])

    def begin(self, world: World, zoom: float = 1.0) -> None:
        self.world, self.time = world, 0.0
        self.camera = Camera(world.level, self.screen, zoom)
        self.camera.jump_to(world.runner)
        self._random = Random(world.level.key)
        self._monkey = Animator(self.cast.rigs["monkey"], "stand")
        self._foes = [Animator(self.cast.rigs[f.kind], "calm") for f in world.foes]
        self._bits: list[list] = []
        self._squash = self._since_land = 0.0
        s = self.screen
        self._back, self._front = s.record(self._place_back), s.record(self._place_front)
        self._inks, self._bodies, self._cap_inks, self._caps, self._deep = (s.record(lambda k=k: self._place_ground(k)) for k in range(5))

    # --- what never moves ---

    def _open(self, c: int, r: int) -> bool:
        return self.world.level.cell(c, r) != SOLID

    def _place_ground(self, what: int) -> None:
        level, tiles, s = self.world.level, self.theme.tiles, self.screen
        for c in range(-3, level.width + 3):
            for r in range(-2, level.height + (8 if not 0 <= c < level.width else 2)):
                solid = lambda c, r: not 0 <= c < level.width or not self._open(c, min(level.height - 1, max(0, r)))      # goes on above and below
                if not solid(c, r):
                    continue
                around = UP * solid(c, r + 1) | RIGHT * solid(c + 1, r) | DOWN * (solid(c, r - 1) or r <= 0) | LEFT * solid(c - 1, r)
                x, y = c * TILE, r * TILE
                if what == 0 and around != 15:
                    s.sprite(tiles.inks[around], x, y)
                elif what == 1:
                    s.sprite(tiles.bodies[around, c % ACROSS, r % ACROSS], x, y)
                elif what == 4:                  # the deeper, the darker, without a border
                    deep = next((d for d in range(1, 4) if any(not solid(c + i, r + j) for i in range(-d, d + 1) for j in range(-d, d + 1))), 4)
                    if deep > 1:
                        s.sprite(self.cast.things["glow"], x + TILE / 2, y + TILE / 2, 3.6, tint=(0.13, 0.06, 0.12, 0.10 * deep - 0.05))
                elif what in (2, 3) and not around & UP:
                    cap = tiles.caps[(c * 7 + r * 3) % 3, not around & LEFT, not around & RIGHT]
                    s.placed(cap, (1, 0, 0, 1, x, y + TILE), is_ink=what == 2)

    def _floors(self):
        """Every place where something can grow."""
        level = self.world.level
        taken = {(int(t.x), int(t.y)) for t in level.things} | level.thorns | level.springs | level.vines
        for c in range(level.width):
            for r in range(1, level.height):
                if level.cell(c, r - 1) == SOLID and not level.cell(c, r) and (c, r) not in taken and (c, r) not in level.water:
                    yield c, r

    def _grow(self, in_front: bool) -> None:
        level, rand = self.world.level, Random(f"{self.world.level.key} props")
        floors, used = set(self._floors()), set()
        for c, r in sorted(floors):
            prop = rand.choices(self.theme.props, [p.weight for p in self.theme.props])[0]
            chance, x, size, flip = rand.random(), rand.uniform(0.2, 0.8), rand.uniform(0.85, 1.15), rand.random() < 0.5
            spots = {(c + i, r) for i in range(prop.wide)}
            if chance < self.theme.density and spots <= floors - used:
                used |= spots
                if prop.in_front == in_front:
                    self.screen.sprite(prop.sprite, (c + prop.wide * (x if prop.wide == 1 else 0.5)) * TILE, r * TILE - 2, size, flip=flip)
        if not in_front:
            for c in range(level.width):
                for r in range(2, level.height):
                    if level.cell(c, r) == SOLID and not level.cell(c, r - 1) and not level.cell(c, r - 2) and (c, r - 1) not in level.thorns | level.vines and rand.random() < 0.35:
                        self.screen.sprite(rand.choice(self.theme.hanging), (c + rand.uniform(0.2, 0.8)) * TILE, r * TILE + 4, rand.uniform(0.8, 1.2))

    def _place_back(self) -> None:
        self._grow(False)
        level, s = self.world.level, self.screen
        for c, r in sorted(level.vines):
            s.sprite(self.theme.vine, (c + 0.5) * TILE, r * TILE, flip=(r + c) % 2 == 1)
        for t in level.things:
            if t.kind.isdigit():
                s.sprite(self.cast.things["sign"], t.x * TILE, t.y * TILE)
        for t in level.tracks:
            for i in range(0, int(math.hypot(t.bx - t.ax, t.by - t.ay) * 2) + 1):
                k = i / max(1, int(math.hypot(t.bx - t.ax, t.by - t.ay) * 2))
                s.sprite(self.cast.things["spark"], (t.ax + (t.bx - t.ax) * k) * TILE, (t.ay + (t.by - t.ay) * k) * TILE - 12, 0.35, tint=(1, 1, 1, 0.35))

    def _place_front(self) -> None:
        level, s = self.world.level, self.screen
        for c, r in sorted(level.thorns):
            hangs = level.cell(c, r + 1) == SOLID and not level.cell(c, r - 1)
            sprite = self.theme.thorns[(c * 5 + r) % len(self.theme.thorns)]
            s.sprite(sprite, (c + 0.5) * TILE, (r + 1) * TILE + 3 if hangs else r * TILE - 3, turn=180 if hangs else 0)
        self._grow(True)

    # --- what happens ---

    def tell(self, event) -> None:
        kind, x, y, r = event.kind, event.x * TILE, event.y * TILE, self._random
        if kind in ("banana", "gold", "heart"):
            self._bits.append(["ring", x, y, 0, 0, 0.0, 0.3, 1.6, (1.0, 0.9, 0.4), 0])
            self._burst("spark", x, y, 6 if kind == "banana" else 18, 220 if kind == "banana" else 420, 0.45, 0.55, (1.0, 0.9, 0.35) if kind != "heart" else (1, 0.4, 0.5))
        elif kind in ("jump", "land"):
            self._burst("dust", x, y + 4, 5 if kind == "jump" else 7, 110, 0.35, 0.5, (1, 1, 1), flat=True)
            self._squash = 0.10 if kind == "jump" else -0.20
        elif kind == "double":
            self._bits.append(["ring", x, y, 0, 0, 0.0, 0.25, 1.2, (1, 1, 1), 0])
            self._squash = 0.16
        elif kind == "spring":
            self._squash = 0.28
            self._burst("dust", x, y, 8, 200, 0.4, 0.5, (1, 1, 1))
        elif kind == "beat":
            self._bits.append(["ring", x, y + 20, 0, 0, 0.0, 0.3, 2.2, (1, 1, 1), 0])
            self._burst("dust", x, y + 20, 10, 300, 0.5, 0.7, (1, 1, 1))
            self.camera.shake = 0.12
        elif kind == "crack":
            self._burst("dust", x, y - 10, 5, 90, 0.5, 0.4, (0.8, 0.65, 0.5))
        elif kind == "hurt":
            self.camera.shake = 0.3
            self._burst("spark", x, y + 30, 10, 320, 0.4, 0.7, (1, 0.5, 0.4))
        elif kind == "splash":
            self._burst("drop", x, y + 20, 16, 420, 0.8, 0.8, (1, 1, 1), up=1.5)
        elif kind in ("checkpoint", "done"):
            for color in ((1, 0.4, 0.45), (1, 0.85, 0.3), (0.4, 0.85, 1), (0.5, 1, 0.5)):
                self._burst("spark", x, y + 70, 9, 480, 1.0, 0.7, color, up=1.3)
        if kind in ("lost", "fell", "splash"):
            self._monkey.play("fall", again=True)

    def _burst(self, name: str, x: float, y: float, count: int, speed: float, life: float, size: float, color, flat: bool = False, up: float = 1.0) -> None:
        r = self._random
        for _ in range(count):
            a = r.uniform(0, math.pi if flat or up > 1 else math.tau)
            v = speed * r.uniform(0.3, 1)
            self._bits.append([name, x, y, math.cos(a) * v, math.sin(a) * v * (0.25 if flat else up), 0.0, life * r.uniform(0.7, 1.2), size * r.uniform(0.6, 1.1), color, 900 if name != "dust" else 0])

    # --- frames ---

    def update(self, dt: float, share: float = 1.0) -> None:
        """share: how far it is from the last step of the world to the next."""
        self.time += dt
        world, r = self.world, self.world.runner
        far = abs(r.x - world.before[0]) + abs(r.y - world.before[1]) > 1.5      # it was put somewhere else
        self._at = (r.x, r.y) if far else (world.before[0] + (r.x - world.before[0]) * share, world.before[1] + (r.y - world.before[1]) * share)
        self.camera.update(dt, r, *self._at)
        speed = abs(r.vx)
        clip = ("cheer" if world.is_done else "hurt" if world.hurt_time > 0 else "climb" if r.climbs else ("run" if speed > 0.8 else "stand") if r.ground else "spin" if r.spin > 0 else "jump" if r.vy > 1 else "fall")
        if r.spin > 0 and not r.climbs:
            clip = "spin"
        self._monkey.play(clip, 0.05 if clip in ("jump", "spin", "hurt") else 0.1)
        self._monkey.update(dt, speed / r.PACE if clip == "run" else abs(r.vy) / r.CLIMB if clip == "climb" else 1.0)
        self._squash *= math.exp(-dt * 11)
        for f, a in zip(world.foes, self._foes):
            a.play("calm" if f.mood in ("calm", "gone") else f.mood)
            a.update(dt)
        for b in self._bits:
            b[5] += dt
            b[4] -= b[9] * dt
            b[1] += b[3] * dt
            b[2] += b[4] * dt
        self._bits = [b for b in self._bits if b[5] < b[6]]

    def draw(self) -> None:
        s, cam, theme, t = self.screen, self.camera, self.theme, self.time
        s.sky(*theme.sky)
        k = cam.shake * 30
        x, y = cam.x + k * math.sin(t * 71), cam.y + k * math.sin(t * 59)
        for layer in theme.layers:
            if layer.depth <= 1:
                self._layer(layer, x, y)
        s.look(x, y, cam.zoom)
        s.replay(self._back)
        self._ledges()
        for rows in (self._inks, self._bodies, self._deep, self._cap_inks, self._caps):
            s.replay(rows)
        self._things()
        self._everybody()
        s.replay(self._front)
        self._water(x)
        self._air(x, y)
        for layer in theme.layers:
            if layer.depth > 1:
                self._layer(layer, x, y)
        s.look(x, y, cam.zoom)
        dark = self.world.level.dark
        if dark:
            s.darken((1 - dark, 1 - dark * 0.97, 1 - dark * 0.90), self._lights)

    def _lights(self) -> None:
        """What shines in a dark level."""
        world, t, glow = self.world, self.time, self.cast.things["glow"]

        def light(x: float, y: float, tiles: float, color, much: float = 1.0) -> None:
            if self._sees(x, tiles):
                self.screen.sprite(glow, x * TILE, y * TILE, tiles * TILE * 2 / glow.size[0], tint=(*color, -much))
        light(self._at[0], self._at[1] + 0.7, 6.5, (1.0, 0.92, 0.76))
        light(self._at[0], self._at[1] + 0.7, 2.4, (1.0, 0.92, 0.76), 0.5)
        for thing in world.level.things:
            if thing.kind == "*":
                for tiles, much in ((6.5 + 0.2 * math.sin(t * 2 + thing.x), 1.0), (3.0, 0.5)):
                    light(thing.x, thing.y + 0.8, tiles, (0.62, 0.95, 1.0), much)
            elif thing.kind == "F" or thing in world.reached:
                light(thing.x, thing.y + 1.4, 6.0, (1.0, 0.86, 0.55))
            elif thing.kind == "C":
                light(thing.x, thing.y + 0.8, 2.4, (1.0, 0.8, 0.6), 0.6)
        for p in world.pickups:
            if not p.is_taken:
                light(p.x, p.y, 3.2 if p.kind == "G" else 1.1, (1.0, 0.85, 0.5), 1.0 if p.kind == "G" else 0.6)
        for f in world.foes:                     # never invisible, that would be mean
            if f.mood != "gone":
                light(f.x, f.y + 0.4, 1.5, (1.0, 0.6, 0.55), 0.7)

    def _layer(self, layer, x: float, y: float) -> None:
        s, zoom = self.screen, self.camera.zoom
        half_w, half_h = s.span[0] / 2, s.span[1] / 2
        up = (y - self.camera.half[1]) * zoom
        s.look(0, 0)
        wide, shift = layer.sprite.size[0], x * zoom * layer.depth
        first = math.floor((shift - half_w) / wide)
        for i in range(first, math.floor((shift + half_w) / wide) + 1):
            s.sprite(layer.sprite, i * wide - shift, layer.y - half_h - (0 if layer.hangs else up * layer.depth * 0.6))

    def _sees(self, x: float, room: float = 3.0) -> bool:
        return abs(x * TILE - self.camera.x) < self.camera.half[0] + room * TILE

    def _ledges(self) -> None:
        s, theme, world, level = self.screen, self.theme, self.world, self.world.level
        for c in range(max(0, int((self.camera.x - self.camera.half[0]) / TILE) - 1), min(level.width, int((self.camera.x + self.camera.half[0]) / TILE) + 2)):
            for r, kind in enumerate(level.cells[c]):
                x, y = c * TILE, (r + 1) * TILE
                if kind == LEDGE:
                    s.sprite(theme.ledge[level.cell(c - 1, r) != LEDGE, level.cell(c + 1, r) != LEDGE], x, y)
                elif kind == CRUMBLE:
                    age = world.broken.get((c, r))
                    if age is None:
                        s.sprite(theme.crumble, x, y)
                    elif age < world.CRACK:
                        s.sprite(theme.crumble, x + 2.5 * math.sin(age * 90), y - 2)
                    elif age < 1.3:
                        fall = age - world.CRACK
                        s.sprite(theme.crumble, x, y - 900 * fall * fall, turn=fall * 25, tint=(1, 1, 1, 1 - fall / 0.8))
                    elif age > world.GONE - 0.4:
                        s.sprite(theme.crumble, x, y, tint=(1, 1, 1, max(0.0, min(1.0, (age - world.GONE + 0.4) / 0.4)) * 0.7))
        for raft in world.rafts:
            s.sprite(theme.raft, raft.x * TILE, raft.y * TILE)

    def _things(self) -> None:
        s, world, things, t = self.screen, self.world, self.cast.things, self.time
        for c, r in world.level.springs:
            near = abs(world.runner.x - c - 0.5) < 0.8 and 0 <= world.runner.y - r < 2.5 and world.runner.vy > 12
            s.sprite(things["o"], (c + 0.5) * TILE, r * TILE, stretch=1.25 if near else 1 + 0.03 * math.sin(t * 4 + c))
        for thing in world.level.things:
            if not self._sees(thing.x):
                continue
            x, y = thing.x * TILE, thing.y * TILE
            if thing.kind == "C":
                is_on = thing in world.reached
                s.sprite(things["C+" if is_on else "C"], x, y)
                if is_on:
                    s.sprite(things["glow"], x, y + 105, 1.5 + 0.1 * math.sin(t * 9), tint=(1.0, 0.65, 0.25, -0.55))
            elif thing.kind == "*":
                s.sprite(things["*"], x, y)
                s.sprite(things["glow"], x, y + 34, 2.0 + 0.1 * math.sin(t * 2 + thing.x), tint=(0.35, 0.9, 1.0, -0.40))
            elif thing.kind == "F":
                s.sprite(things["F"], x, y)
                s.sprite(things["glow"], x, y + 120, 2.6, tint=(1.0, 0.85, 0.35, -0.25 - 0.06 * math.sin(t * 3)))
        for p in world.pickups:
            if p.is_taken or not self._sees(p.x):
                continue
            x, y = p.x * TILE, p.y * TILE + 4 * math.sin(t * 3.2 + p.x * 0.8)
            if p.kind == "G":
                s.sprite(things["glow"], x, y, 1.7 + 0.15 * math.sin(t * 4), tint=(1.0, 0.8, 0.25, -0.6))
            s.sprite(things[p.kind], x, y, 1.0 + (0.08 * math.sin(t * 6) if p.kind == "h" else 0), turn=9 * math.sin(t * 2.3 + p.x))

    def _everybody(self) -> None:
        s, world, r, cast = self.screen, self.world, self.world.runner, self.cast
        for f, a in zip(world.foes, self._foes):
            if not self._sees(f.x):
                continue
            x, y = f.x * TILE, f.y * TILE
            if f.kind == "w":                    # its thread stays when it is gone
                s.rect(x - 1.3, y + 30, x + 1.3, f.top * TILE, (226, 232, 246), 0.85 if f.mood != "gone" else max(0.0, 0.85 - f.timer))
            if f.mood != "gone":
                a.rig.draw(s, x, y, a.pose(), a.clip, flip=f.side < 0)
            elif f.timer < 0.7:                  # it tumbles away
                a.rig.draw(s, x + r.side * 300 * f.timer, y + 480 * f.timer - 1500 * f.timer ** 2, a.pose(), a.clip, flip=f.side < 0, turn=-r.side * 500 * f.timer, tint=(1, 1, 1, 1 - f.timer / 0.7))
        if world.safe_time > 0 and world.hurt_time <= 0 and int(self.time * 16) % 2:
            return
        x, y = self._at[0] * TILE, self._at[1] * TILE
        pose = dict(self._monkey.pose())
        up = 1 + self._squash
        side = -1 if r.side < 0 else 1
        if r.spin > 0:
            side = 1 if math.cos(self.time * 34) > 0 else -1
            s.sprite(cast.things["ring"], x, y + 40, 1.5, stretch=0.5, tint=(1, 1, 1, 0.5))
        a, b, c, d = pose.get("root", (0.0, 0.0, 0.0, 1.0))
        pose["root"] = a, b, c, d * up
        self._monkey.rig.draw(s, x, y, pose, self._monkey.clip, flip=side < 0)

    def _water(self, x: float) -> None:
        s, level, t, half = self.screen, self.world.level, self.time, self.camera.half[0]
        high, low = self.theme.water
        for c in range(max(0, int((x - half) / TILE) - 1), min(level.width, int((x + half) / TILE) + 2)):
            rows = [r for r in range(level.height) if (c, r) in level.water]
            if not rows:
                continue
            top = (rows[-1] + 0.72) * TILE
            for i in range(8):
                x0 = (c + i / 8) * TILE
                y = top + 4 * math.sin(t * 2.2 + (c + i / 8) * 1.3) + 2 * math.sin(t * 3.7 - (c + i / 8) * 2.1)
                s.rect(x0, -2 * TILE, x0 + TILE / 8, y - 26, low, 0.88)
                s.rect(x0, y - 26, x0 + TILE / 8, y, high, 0.80)
                s.rect(x0, y - 3, x0 + TILE / 8, y + 1.5, (235, 255, 250), 0.85)

    def _air(self, x: float, y: float) -> None:
        s, t, things = self.screen, self.time, self.cast.things
        for name, px, py, _, _, age, life, size, color, _ in self._bits:
            k = age / life
            if name == "ring":
                s.sprite(things["ring"], px, py, 0.3 + size * k, tint=(*color, -(1 - k)))
            elif name == "spark":
                s.sprite(things["spark"], px, py, size * (1 - k), turn=k * 200, tint=(*color, 1))
            else:
                s.sprite(things[name], px, py, size * (0.6 + 0.6 * k), tint=(*color, 1 - k))
        half_w, half_h = self.camera.half
        for i in range(26):                      # they float in front of the camera and come back at the other side
            a, b = math.sin(i * 12.9898) * 43758.5453 % 1, math.sin(i * 78.233) * 43758.5453 % 1
            px = (a * 2 * half_w + 12 * t * (0.4 + b) + 30 * math.sin(t * 0.5 + i) - x * 0.25) % (2 * half_w) + x - half_w
            py = (b * 2 * half_h + 22 * math.sin(t * 0.6 + i * 2) + 8 * t) % (2 * half_h) + y - half_h
            color = tuple(c / 255 for c in self.theme.motes)
            s.sprite(things["glow"], px, py, 0.10 + 0.07 * a, tint=(*color, -(0.45 + 0.4 * math.sin(t * 1.5 + i))))
