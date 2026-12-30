"""What a stage is made of. Everything that moves by itself is a function of the time, so nothing can get out of step."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

TAU = math.tau


@dataclass(eq=False)
class Solid:
    """A box to stand on. x and z are its middle, y its top."""
    x: float
    y: float
    z: float
    w: float                      # along x
    l: float                      # along z
    h: float = 1.0
    kind: str = "ground"          # ground, stone, wood, ice, crumble, sink, move, spring, wall
    way: tuple[float, float, float] = (0.0, 0.0, 0.0)      # how far it moves to either side
    period: float = 4.0
    phase: float = 0.0
    timer: float = 0.0            # crumble: since it was stepped on; sink: how deep it is
    push: tuple[float, float, float] = (0.0, 0.0, 0.0)     # how far it moved in the last step

    CRACK, GONE = 0.55, 3.2       # seconds a crumbling one holds, and until it is back

    def __post_init__(self) -> None:
        self.home = self.x, self.y, self.z
        self.is_there = True
        self.is_loaded = False    # somebody stands on it

    def place(self, time: float) -> tuple[float, float, float]:
        if not any(self.way):
            return self.home
        s = math.sin(TAU * (time / self.period + self.phase))
        return tuple(h + w * s for h, w in zip(self.home, self.way))

    def update(self, time: float, dt: float) -> None:
        x, y, z = self.place(time)
        if self.kind == "crumble":
            if self.timer or self.is_loaded:
                self.timer += dt
            self.is_there = self.timer < self.CRACK
            if self.timer > self.GONE:
                self.timer, self.is_there = 0.0, True
        elif self.kind == "sink":
            self.timer = max(0.0, min(3.0, self.timer + (0.9 if self.is_loaded else -1.4) * dt))
            y -= self.timer
        self.push = x - self.x, y - self.y, z - self.z
        self.x, self.y, self.z = x, y, z
        self.is_loaded = False

    @property
    def front(self) -> float:
        """The edge at the far end."""
        return self.z - self.l / 2

    @property
    def back(self) -> float:
        return self.z + self.l / 2


@dataclass(eq=False)
class Vine:
    x: float
    y: float                      # where it hangs
    z: float
    long: float = 6.0
    phase: float = 0.0
    wide: float = 0.62            # the largest angle
    period: float = 3.0
    angle: float = 0.0

    def update(self, time: float) -> None:
        self.angle = self.wide * math.sin(TAU * (time / self.period + self.phase))
        self.speed = self.wide * math.cos(TAU * (time / self.period + self.phase)) * TAU / self.period

    def point(self, down: float) -> tuple[float, float, float]:
        """down: metres from where it hangs. A positive angle is ahead."""
        return self.x, self.y - math.cos(self.angle) * down, self.z - math.sin(self.angle) * down


@dataclass(eq=False)
class Pickup:
    kind: str                     # banana, gold, heart
    x: float
    y: float
    z: float
    is_taken: bool = False


@dataclass(frozen=True)
class Species:
    name: str
    radius: float
    height: float
    habit: str                    # walk, hunt, fly, hang
    can_stomp: bool = True
    can_spin: bool = True


SPECIES = {s.name: s for s in (
    Species("snake", 0.50, 0.45, "walk"), Species("boar", 0.60, 0.95, "hunt"), Species("crab", 0.50, 0.55, "walk"),
    Species("bat", 0.45, 0.50, "fly"), Species("spider", 0.55, 0.60, "hang"), Species("rat", 0.45, 0.55, "hunt"),
    Species("scorpion", 0.60, 0.60, "walk", can_stomp=False), Species("vulture", 0.55, 0.70, "fly"), Species("hyena", 0.55, 1.00, "hunt"),
    Species("penguin", 0.42, 0.95, "walk"), Species("wolf", 0.55, 1.00, "hunt"), Species("owl", 0.45, 0.70, "fly"),
    Species("lizard", 0.55, 0.50, "walk", can_spin=False), Species("raptor", 0.50, 1.25, "hunt"), Species("firebat", 0.45, 0.50, "fly"))}


@dataclass(eq=False)
class Foe:
    kind: str
    x: float
    y: float
    z: float
    way: tuple[float, float, float] = (0.0, 0.0, 0.0)
    period: float = 4.0
    phase: float = 0.0
    bounds: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)      # least and most x and z of a hunter
    heading: float = math.pi
    state: str = "calm"           # calm, angry, gone
    timer: float = 0.0
    speed: float = 0.0

    SIGHT, PACE = 8.5, 5.2

    def __post_init__(self) -> None:
        self.home, self.species = (self.x, self.y, self.z), SPECIES[self.kind]

    def reset(self) -> None:
        (self.x, self.y, self.z), self.state, self.timer = self.home, "calm", 0.0

    def update(self, time: float, dt: float, player) -> bool:
        """Whether it has just seen the monkey."""
        self.timer += dt
        if self.state == "gone":
            return False
        before = self.x, self.z
        noticed = False
        if self.species.habit == "hunt":
            noticed = self._hunt(dt, player)
        else:
            s = math.sin(TAU * (time / self.period + self.phase))
            self.x, self.y, self.z = (h + w * s for h, w in zip(self.home, self.way))
            if self.species.habit == "fly":
                self.y += 0.22 * math.sin(time * 5 + self.phase * 9)
        dx, dz = self.x - before[0], self.z - before[1]
        self.speed = math.hypot(dx, dz) / max(dt, 1e-6)
        if self.speed > 0.3:
            self.heading = turned_to(self.heading, math.atan2(dx, -dz), dt * 12)
        return noticed

    def _hunt(self, dt: float, player) -> bool:
        """Waits, and runs after everybody who comes near. It never leaves its place."""
        x0, x1, z0, z1 = self.bounds
        sees = abs(player.y - self.y) < 2.4 and x0 - 0.6 < player.x < x1 + 0.6 and z0 - 2 < player.z < z1 + 2 and math.hypot(player.x - self.x, player.z - self.z) < self.SIGHT
        noticed = sees and self.state == "calm"
        if noticed:
            self.state, self.timer = "angry", 0.0
        elif not sees:
            self.state = "calm"
        goal = (player.x, player.z) if sees else (self.home[0], self.home[2])
        dx, dz = goal[0] - self.x, goal[1] - self.z
        far = math.hypot(dx, dz)
        pace = (self.PACE if self.timer > 0.45 else 0.0) if sees else 2.0        # it needs a moment
        if far > 0.1:
            step = min(far, pace * dt)
            self.x = min(x1, max(x0, self.x + dx / far * step))
            self.z = min(z1, max(z0, self.z + dz / far * step))
        return noticed


def turned_to(heading: float, goal: float, most: float) -> float:
    off = (goal - heading + math.pi) % TAU - math.pi
    return heading + max(-most, min(most, off))


@dataclass(eq=False)
class Hazard:
    """thorns: always; jet: comes and goes; icicle: falls on whoever walks under it."""
    kind: str
    x: float
    y: float
    z: float
    radius: float = 0.55
    phase: float = 0.0
    timer: float = -1.0           # of an icicle: since it began to shake
    PERIOD, HIGH = 2.8, 5.0

    def level(self, time: float) -> float:
        """How high a jet is, from 0 to 1. Just before, it bubbles: a little more than 0."""
        t = (time / self.PERIOD + self.phase) % 1
        return 0.0 if t < 0.45 else 0.08 if t < 0.62 else min(1.0, (t - 0.62) * 12) if t < 0.92 else max(0.0, 1 - (t - 0.92) * 12)

    def bottom(self) -> float:
        """Of the icicle over its floor."""
        t = self.timer - 0.55
        return self.HIGH if t < 0 else max(0.0, self.HIGH - 11 * t * t)

    def update(self, time: float, dt: float, player) -> bool:
        """Whether an icicle has just hit the floor."""
        if self.kind != "icicle":
            return False
        if self.timer < 0:
            if math.hypot(player.x - self.x, player.z - self.z) < 2.6 and abs(player.y - self.y) < 3:
                self.timer = 0.0
            return False
        before = self.bottom()
        self.timer += dt
        if self.timer > 5:
            self.timer = -1.0
        return before > 0 >= self.bottom()

    def hurts(self, time: float, player) -> bool:
        if math.hypot(player.x - self.x, player.z - self.z) > self.radius + 0.25:
            return False
        above = player.y - self.y
        if self.kind == "thorns":
            return -0.5 < above < 0.75
        if self.kind == "jet":
            level = self.level(time)
            return level > 0.3 and -0.5 < above < 3.2 * level
        bottom = self.bottom()
        return self.timer > 0.55 and 0 < bottom < above + 1.1 and bottom + 1.4 > above


@dataclass(eq=False)
class Chaser:
    """Something big that comes after the monkey, all the way from start to end."""
    kind: str
    start: float                  # z where it wakes up
    end: float                    # z where it gives up
    pace: float = 6.1
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    state: str = "asleep"         # asleep, awake, tired
    timer: float = 0.0


@dataclass(eq=False)
class Checkpoint:
    x: float
    y: float
    z: float
    is_reached: bool = False


@dataclass(frozen=True)
class Sign:
    text: str                     # for the keyboard
    pad: str                      # for the gamepad
    z: float                      # from here on, for some metres


@dataclass(eq=False)
class Stage:
    key: str
    name: str
    theme: str
    solids: list[Solid] = field(default_factory=list)
    vines: list[Vine] = field(default_factory=list)
    pickups: list[Pickup] = field(default_factory=list)
    foes: list[Foe] = field(default_factory=list)
    hazards: list[Hazard] = field(default_factory=list)
    checkpoints: list[Checkpoint] = field(default_factory=list)
    signs: list[Sign] = field(default_factory=list)
    route: list = field(default_factory=list)      # solids and vines in the order of the way
    chaser: Chaser | None = None
    goal: tuple[float, float, float] = (0.0, 0.0, 0.0)
    par: float = 60.0             # seconds for a fast monkey

    @property
    def bananas(self) -> int:
        return sum(p.kind == "banana" for p in self.pickups)

    def way_at(self, z: float) -> tuple[float, float]:
        """x and y of the way at some place."""
        before = None
        for thing in self.route:
            if isinstance(thing, Solid) and thing.kind != "wall":
                x, y, middle = thing.home
                if thing.kind in ("ground", "ice") and abs(z - middle) <= thing.l / 2:
                    return x, y
                if middle <= z:
                    if before is None:
                        return x, y
                    t = (before[2] - z) / max(0.01, before[2] - middle)
                    return before[0] + (x - before[0]) * t, before[1] + (y - before[1]) * t
                before = thing.home
        return (before[0], before[1]) if before else (0.0, 0.0)
