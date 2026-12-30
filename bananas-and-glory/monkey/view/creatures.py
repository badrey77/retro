"""The monkey and all the animals, put together from balls and rods every frame, so that every joint can move."""
from __future__ import annotations

import math

from .stage import placed, rod, turned

FUR, FACE, DARK, WHITE, RED = (134, 82, 44), (236, 190, 140), (34, 26, 24), (250, 248, 240), (226, 48, 44)


class Body:
    """Turns places relative to an animal into places in the world: right, up and ahead."""

    def __init__(self, out: dict[str, list], place, heading: float, size: float = 1.0, lean: float = 0.0, roll: float = 0.0) -> None:
        self.rods, self.balls, self.cones = out["rod"], out["ball"], out["cone"]
        self._place, self._size = place, size
        self._s, self._c = math.sin(heading), math.cos(heading)
        self._ls, self._lc, self._rs, self._rc = math.sin(lean), math.cos(lean), math.sin(roll), math.cos(roll)

    def at(self, right: float, up: float, ahead: float) -> tuple[float, float, float]:
        ahead, up = ahead * self._lc + up * self._ls, up * self._lc - ahead * self._ls
        right, up = right * self._rc - up * self._rs, up * self._rc + right * self._rs
        x, y, z = self._place
        k = self._size
        return x + (right * self._c + ahead * self._s) * k, y + up * k, z + (right * self._s - ahead * self._c) * k

    def way(self, right: float, up: float, ahead: float) -> tuple[float, float, float]:
        a, b = self.at(0, 0, 0), self.at(right, up, ahead)
        return b[0] - a[0], b[1] - a[1], b[2] - a[2]

    def ball(self, place, size, color, along=None) -> None:
        """size: one number, or width, height and length. along: where its height points to."""
        k = self._size
        w, h, l = (size, size, size) if not isinstance(size, tuple) else size
        up = along or (0, 1, 0)
        if along is None and not (w == h == l):
            # lengthwise: the long axis points ahead
            self.balls.append(turned(self.at(*place), self.way(0, 0, 1), (w * k, l * k, h * k) if abs(self._s) < 0.7 else (h * k, l * k, w * k), color))
            return
        self.balls.append(turned(self.at(*place), self.way(*up), (w * k, h * k, l * k), color))

    def rod(self, a, b, radius: float, color, has_ends: bool = True) -> None:
        p, q, r = self.at(*a), self.at(*b), radius * self._size
        self.rods.append(rod(p, q, r, color))
        if has_ends:
            self.balls.append(placed(q, r, color))
            self.balls.append(placed(p, r, color))

    def cone(self, a, b, radius: float, color) -> None:
        self.cones.append(rod(self.at(*a), self.at(*b), radius * self._size, color))

    def chain(self, points, radii, color) -> None:
        for i in range(len(points) - 1):
            self.rod(points[i], points[i + 1], radii[i], color)

    def eyes(self, apart: float, up: float, ahead: float, size: float, white=WHITE, look: float = 0.6) -> None:
        for side in (-1, 1):
            self.ball((side * apart, up, ahead), size, white)
            self.ball((side * apart * 0.95, up, ahead + size * look), size * 0.62, DARK)


def monkey(out, place, heading: float, pose: str, t: float, stride: float = 0.0, speed: float = 0.0, spin: float = 0.0, reach: float = 0.0) -> None:
    """pose: stand, run, jump, fall, swing, hurt, dance. t: seconds. spin: from 0 to 1 through a whirl."""
    phase = stride * 2.5
    bob = 0.05 * abs(math.sin(phase)) if pose == "run" else 0.02 * math.sin(t * 2.4)
    lean = 0.26 * min(1, speed / 7) if pose == "run" else 0.12 if pose == "jump" else -0.10 if pose == "fall" else 0.0
    if pose == "dance":
        bob, heading = 0.22 * abs(math.sin(t * 6)), heading + 0.4 * math.sin(t * 3)
    x, y, z = place
    b = Body(out, (x, y + bob, z), heading + spin * math.tau * 2, 0.86, lean, 0.12 * math.sin(phase) if pose == "run" else 0.0)
    # legs
    for side in (-1, 1):
        swing = math.sin(phase + (0 if side > 0 else math.pi))
        if pose == "run":
            knee, foot = (side * 0.15, 0.27, 0.17 * swing + 0.05), (side * 0.15, 0.07 + 0.20 * max(0, -math.cos(phase + (0 if side > 0 else math.pi))), 0.30 * swing - 0.04)
        elif pose == "jump":
            knee, foot = (side * 0.17, 0.36, 0.20 if side > 0 else -0.02), (side * 0.17, 0.17, 0.10 if side > 0 else -0.24)
        elif pose in ("fall", "hurt"):
            knee, foot = (side * 0.20, 0.25, 0.08), (side * 0.26, 0.05, 0.02)
        elif pose == "swing":
            knee, foot = (side * 0.13, 0.33, 0.20), (side * 0.12, 0.10, 0.06)
        else:
            knee, foot = (side * 0.16, 0.25, 0.05), (side * 0.17, 0.05 - (bob if pose == "dance" and side > 0 else 0), 0.02)
        b.rod((side * 0.12, 0.46, 0), knee, 0.075, FUR)
        b.rod(knee, foot, 0.058, FUR)
        b.ball((foot[0], foot[1] - 0.01, foot[2] + 0.07), (0.075, 0.05, 0.13), FACE)
    # body
    b.ball((0, 0.60, 0), (0.215, 0.27, 0.19), FUR, (0, 1, 0))
    b.ball((0, 0.58, 0.075), (0.155, 0.20, 0.14), FACE, (0, 1, 0))
    b.ball((0, 0.80, 0.01), (0.17, 0.055, 0.16), RED, (0, 1, 0))               # the neckerchief
    b.cone((0, 0.80, -0.13), (0, 0.60, -0.23), 0.09, RED)
    # head
    nod = 0.03 * math.sin(phase * 2) if pose == "run" else 0.0
    h = 1.02 + nod
    b.ball((0, h, 0.02), (0.235, 0.225, 0.22), FUR, (0, 1, 0))
    b.ball((0, h - 0.01, 0.10), (0.185, 0.165, 0.155), FACE, (0, 1, 0))
    b.ball((0, h - 0.09, 0.19), (0.13, 0.088, 0.09), FACE, (0, 1, 0))
    b.ball((0, h - 0.045, 0.275), 0.022, DARK)
    if pose == "hurt":
        for side in (-1, 1):
            b.rod((side * 0.12, h + 0.09, 0.245), (side * 0.04, h + 0.03, 0.26), 0.014, DARK)
    else:
        b.eyes(0.075, h + 0.055, 0.205, 0.052)
    mouth = 0.030 if pose in ("jump", "fall", "hurt", "dance", "swing") else 0.010
    b.ball((0, h - 0.125, 0.262), (0.055, mouth, 0.02), (150, 40, 40), (0, 1, 0))
    for side in (-1, 1):
        b.ball((side * 0.245, h + 0.01, 0.0), (0.045, 0.085, 0.075), FUR, (0, 1, 0))
        b.ball((side * 0.262, h + 0.005, 0.018), (0.032, 0.055, 0.05), FACE, (0, 1, 0))
    for k in (-1, 0, 1):
        b.cone((k * 0.03, h + 0.19, 0.03), (k * 0.09, h + 0.33, -0.02), 0.035, FUR)
    # arms
    for side in (-1, 1):
        swing = math.sin(phase + (math.pi if side > 0 else 0))
        if spin > 0:
            elbow, hand = (side * 0.40, 0.72, 0), (side * 0.62, 0.74, 0)
        elif pose == "run":
            elbow, hand = (side * 0.29, 0.58, 0.14 * swing - 0.03), (side * 0.25, 0.52, 0.30 * swing + 0.10)
        elif pose == "jump":
            elbow, hand = (side * 0.34, 0.86, 0.05), (side * 0.36, 1.12, 0.10)
        elif pose in ("fall", "hurt"):
            wave = 0.06 * math.sin(t * 22 + side)
            elbow, hand = (side * 0.38, 0.82 + wave, 0), (side * 0.58, 0.98 + wave * 2, 0)
        elif pose == "swing":
            elbow, hand = (side * 0.20, 1.02, 0.14), (side * 0.03, 1.22 + 0.06 * side, 0.12)
        elif pose == "dance":
            up = 0.5 + 0.5 * math.sin(t * 6 + (0 if side > 0 else math.pi))
            elbow, hand = (side * 0.36, 0.80 + 0.1 * up, 0.04), (side * 0.40, 0.92 + 0.30 * up, 0.08)
        else:
            elbow, hand = (side * 0.29, 0.56, -0.02), (side * 0.27, 0.36, 0.06)
        b.rod((side * 0.17, 0.74, 0), elbow, 0.058, FUR)
        b.rod(elbow, hand, 0.048, FUR)
        b.ball(hand, 0.062, FACE)
    # the tail curls behind
    points, angle, spot = [], 2.7 if pose != "run" else 2.35, [0.0, 0.46, -0.15]
    for i in range(9):
        points.append(tuple(spot))
        angle -= 0.40 + 0.05 * math.sin(t * 3 + i * 0.5)
        spot[1] += 0.115 * math.cos(angle - 1.6 + 0.1) * (1 if i > 1 else 0.4)
        spot[2] -= 0.115 * abs(math.sin(angle - 0.6)) if i < 5 else -0.07
        spot[0] += 0.02 * math.sin(t * 2.2 + i * 0.7)
    b.chain(points, [0.042 - 0.0025 * i for i in range(9)], FUR)


BEASTS = {      # coat, belly, height of the legs, length, thickness, size of the head
    "tiger": ((238, 138, 40), (250, 236, 210), 0.78, 1.25, 0.46, 0.42), "bear": ((104, 66, 44), (150, 108, 76), 0.70, 1.20, 0.66, 0.50),
    "lion": ((222, 170, 92), (244, 214, 160), 0.80, 1.20, 0.46, 0.44), "polar bear": ((240, 244, 250), (222, 230, 240), 0.72, 1.30, 0.68, 0.48),
    "boar": ((92, 66, 54), (120, 90, 74), 0.60, 1.10, 0.62, 0.50), "hyena": ((176, 146, 104), (206, 184, 146), 0.90, 1.00, 0.44, 0.42),
    "wolf": ((132, 142, 160), (222, 228, 238), 0.85, 1.05, 0.40, 0.40), "rat": ((112, 98, 118), (176, 150, 160), 0.36, 1.00, 0.52, 0.48)}


def beast(out, kind: str, place, heading: float, stride: float, t: float, size: float, jaw: float = 0.0, is_running: bool = True) -> None:
    """Everything on four legs."""
    coat, belly, legs, long, thick, skull = BEASTS[kind]
    phase = stride * 2.0 / size
    dark = tuple(int(c * 0.55) for c in coat)
    bound = math.sin(phase) if is_running else 0.0
    b = Body(out, (place[0], place[1] + (0.12 * abs(bound)) * size, place[2]), heading, size, 0.10 * bound)
    for front in (-1, 1):
        for side in (-1, 1):
            a = phase + (0.0 if front > 0 else 2.4) + side * 0.35
            swing, lift = (math.sin(a), max(0.0, math.cos(a))) if is_running else (0.0, 0.0)
            hip = side * thick * 0.55, legs * 0.95, front * long * 0.38
            knee = side * thick * 0.60, legs * 0.50, hip[2] + 0.30 * legs * swing - 0.06 * front
            foot = side * thick * 0.60, 0.07 + 0.22 * legs * lift, hip[2] + 0.62 * legs * swing
            b.rod(hip, knee, thick * 0.26, coat)
            b.rod(knee, foot, thick * 0.19, coat)
            b.ball((foot[0], foot[1], foot[2] + 0.06), (thick * 0.23, 0.07, thick * 0.30), dark)
    y = legs + thick * 0.45
    b.ball((0, y, -long * 0.22), (thick * 0.74, thick * 0.80, long * 0.44), coat)
    b.ball((0, y + 0.04, long * 0.24), (thick * 0.80, thick * 0.88, long * 0.40), coat)
    b.ball((0, y - thick * 0.28, 0), (thick * 0.60, thick * 0.58, long * 0.52), belly)
    hx, hy, hz = 0.05 * math.sin(t * 3), y + thick * (0.55 if kind not in ("boar", "rat") else 0.12) + 0.05 * bound, long * 0.62 + skull * 0.4
    b.rod((0, y + thick * 0.2, long * 0.40), (hx, hy, hz), skull * 0.62, coat)
    if kind == "lion":
        for i in range(12):
            a = i * math.tau / 12
            b.ball((hx + math.cos(a) * skull * 0.85, hy + math.sin(a) * skull * 0.85, hz - skull * 0.25), skull * 0.42, (146, 80, 36))
    b.ball((hx, hy, hz), (skull * 0.86, skull * 0.82, skull * 0.86), coat)
    snout = {"boar": 0.95, "wolf": 1.05, "rat": 1.0, "hyena": 0.85}.get(kind, 0.72)
    b.ball((hx, hy - skull * 0.22, hz + skull * snout * 0.85), (skull * 0.46, skull * 0.32, skull * 0.55), belly)
    b.ball((hx, hy - skull * 0.42 - 0.22 * jaw * skull, hz + skull * snout * 0.70), (skull * 0.38, skull * 0.16, skull * 0.46), belly)
    if jaw > 0.1:
        b.ball((hx, hy - skull * 0.34, hz + skull * snout * 0.80), (skull * 0.32, skull * 0.22 * jaw, skull * 0.40), (150, 30, 36))
        for side in (-1, 1):
            b.cone((hx + side * skull * 0.22, hy - skull * 0.32, hz + skull * snout * 1.22), (hx + side * skull * 0.20, hy - skull * 0.62, hz + skull * snout * 1.25), skull * 0.07, WHITE)
    b.ball((hx, hy - skull * 0.08, hz + skull * snout * 1.35), skull * 0.15, DARK if kind != "boar" else (206, 130, 120))
    b.eyes(skull * 0.36, hy + skull * 0.22, hz + skull * 0.66, skull * 0.16, (255, 226, 90) if kind in ("tiger", "lion", "wolf", "hyena") else WHITE)
    for side in (-1, 1):
        if kind in ("wolf", "boar", "hyena"):
            b.cone((hx + side * skull * 0.45, hy + skull * 0.45, hz), (hx + side * skull * 0.62, hy + skull * 1.20, hz - 0.02), skull * 0.26, dark)
        else:
            b.ball((hx + side * skull * (0.62 if kind != "rat" else 0.75), hy + skull * 0.66, hz - skull * 0.1), skull * (0.26 if kind != "rat" else 0.42), dark if kind != "polar bear" else belly)
        if kind == "boar":
            b.cone((hx + side * skull * 0.36, hy - skull * 0.35, hz + skull * 0.95), (hx + side * skull * 0.55, hy + skull * 0.20, hz + skull * 1.25), skull * 0.10, WHITE)
    if kind == "tiger":
        for i in range(6):
            z = -long * 0.52 + i * long * 0.19
            wide = thick * (0.60 + 0.27 * math.sin((i + 0.8) * 0.55))
            b.ball((0, y + 0.09, z), (wide, thick * 0.80, 0.035), DARK)
        for side in (-1, 1):
            b.ball((hx + side * skull * 0.72, hy, hz + 0.05), (skull * 0.16, skull * 0.05, skull * 0.30), DARK)
    if kind == "hyena":
        for i in range(7):
            b.ball(((i % 3 - 1) * thick * 0.52, y + thick * (0.45 + 0.1 * (i % 2)), -long * 0.45 + i * long * 0.14), 0.075, DARK)
    if kind in ("boar", "hyena"):
        for i in range(6):
            b.cone((0, y + thick * 0.70, -long * 0.3 + i * long * 0.16), (0, y + thick * 1.05, -long * 0.38 + i * long * 0.16), 0.06, dark)
    tail = {"tiger": 1.1, "lion": 1.0, "rat": 1.2, "wolf": 0.7, "hyena": 0.5}.get(kind, 0.18)
    points = [(0.10 * i * math.sin(t * 4 + i * 0.6) * tail, y + thick * 0.2 + 0.05 * i * tail, -long * 0.60 - tail * 0.2 * i) for i in range(5)]
    b.chain(points, [0.07 if kind != "wolf" else 0.13] * 5, coat if kind != "rat" else (214, 150, 150))
    if kind in ("lion", "tiger"):
        b.ball(points[-1], 0.13, dark)


def dinosaur(out, place, heading: float, stride: float, t: float, size: float, jaw: float, coat=(96, 142, 66)) -> None:
    """On two legs: the big one, and its small cousins."""
    phase, pale, dark = stride * 1.7 / size, (206, 206, 140), tuple(int(c * 0.6) for c in coat)
    b = Body(out, (place[0], place[1] + 0.10 * abs(math.sin(phase)) * size, place[2]), heading, size, 0.05 * math.sin(phase * 2))
    for side in (-1, 1):
        a = phase + (0 if side > 0 else math.pi)
        hip, knee = (side * 0.30, 1.05, -0.10), (side * 0.34, 0.68, 0.20 + 0.30 * math.sin(a))
        ankle = side * 0.34, 0.30 + 0.25 * max(0, math.cos(a)), -0.05 + 0.50 * math.sin(a)
        foot = side * 0.34, max(0.05, ankle[1] - 0.24), ankle[2] + 0.12
        b.ball(hip, (0.24, 0.36, 0.30), coat, (0, 1, 0))
        b.rod(hip, knee, 0.17, coat)
        b.rod(knee, ankle, 0.11, coat)
        b.rod(ankle, foot, 0.08, dark)
        b.ball((foot[0], foot[1], foot[2] + 0.10), (0.13, 0.06, 0.22), dark)
        arm = side * 0.30, 1.28, 0.62
        b.rod((side * 0.26, 1.45, 0.45), arm, 0.06, coat)
        b.rod(arm, (side * 0.24, 1.22 + 0.05 * math.sin(t * 9), 0.80), 0.045, coat)
    b.ball((0, 1.28, 0.05), (0.40, 0.44, 0.66), coat)
    b.ball((0, 1.14, 0.12), (0.31, 0.36, 0.58), pale)
    b.rod((0, 1.45, 0.42), (0, 1.88, 0.80), 0.25, coat)
    hy, hz = 2.02, 0.98 + 0.05 * math.sin(phase * 2)
    b.ball((0, hy, hz), (0.27, 0.27, 0.32), coat)
    b.ball((0, hy + 0.02, hz + 0.36), (0.22, 0.16, 0.34), coat)
    b.ball((0, hy - 0.15 - 0.20 * jaw, hz + 0.27), (0.19, 0.09, 0.34), pale)
    if jaw > 0.1:
        b.ball((0, hy - 0.10, hz + 0.28), (0.15, 0.16 * jaw, 0.28), (170, 36, 40))
        for side in (-1, 1):
            for i in range(4):
                z = hz + 0.22 + i * 0.12
                b.cone((side * 0.15, hy - 0.07, z), (side * 0.14, hy - 0.20, z), 0.032, WHITE)
    b.eyes(0.19, hy + 0.16, hz + 0.14, 0.075, (255, 220, 60))
    points = [(0.10 * i * math.sin(t * 3 + i * 0.5), 1.28 + 0.03 * i, -0.45 - 0.30 * i) for i in range(7)]
    b.chain(points, [0.28, 0.23, 0.18, 0.14, 0.10, 0.07, 0.05], coat)
    for i in range(8):
        z = 0.45 - i * 0.24
        high = 1.66 if z > -0.4 else 1.62 - (abs(z) - 0.4) * 0.22
        b.cone((0, high - 0.06, z), (0, high + 0.17, z - 0.10), 0.08, (216, 96, 48))


def foe(out, f, t: float) -> None:
    """Any small animal."""
    size, kind = 1.0, f.kind
    place, heading = [f.x, f.y, f.z], f.heading
    if f.state == "gone":                 # it flies off and shrinks
        if f.timer > 0.5:
            return
        size, heading = 1 - f.timer * 1.7, heading + f.timer * 18
        place[1] += f.timer * 4 - f.timer ** 2 * 8
    walked = t * max(1.6, f.speed)
    if kind in BEASTS:
        beast(out, kind, place, heading, walked, t, {"rat": 0.72, "boar": 0.78, "hyena": 0.80, "wolf": 0.82}[kind] * size, 0.8 if f.state == "angry" else 0.0, f.speed > 0.3)
        return
    if kind == "raptor":
        dinosaur(out, place, heading, walked, t, 0.62 * size, 0.8 if f.state == "angry" else 0.1, (196, 92, 54))
        return
    b = Body(out, place, heading, size)
    if kind == "snake":
        coat = (206, 64, 60)
        points = [(0.17 * math.sin(t * 8 - i * 0.9), 0.11, 0.42 - i * 0.16) for i in range(9)]
        for i in range(8):
            b.rod(points[i], points[i + 1], 0.115 - 0.009 * i, coat if i % 2 else (250, 206, 74))
        x = points[0][0]
        b.rod(points[0], (x, 0.34, 0.52), 0.10, coat)
        b.ball((x, 0.40, 0.60), (0.14, 0.11, 0.19), coat)
        b.eyes(0.08, 0.48, 0.68, 0.045)
        if math.sin(t * 7) > 0:
            b.rod((0, 0.38, 0.78), (0, 0.38, 0.95), 0.012, RED, False)
    elif kind in ("scorpion", "crab"):
        coat = (182, 84, 40)
        b.ball((0, 0.22, 0), (0.26, 0.15, 0.36), coat)
        for side in (-1, 1):
            for i in range(4):
                wave = 0.08 * math.sin(t * 14 + i * 1.6 + side)
                b.rod((side * 0.20, 0.22, 0.2 - i * 0.13), (side * 0.46, 0.05 + max(0, wave), 0.26 - i * 0.18), 0.03, coat, False)
            b.rod((side * 0.2, 0.24, 0.28), (side * 0.38, 0.26, 0.56), 0.05, coat)
            b.ball((side * 0.34, 0.27, 0.70), (0.09, 0.07, 0.15), (220, 110, 50))
        tail = [(0, 0.24, -0.32), (0, 0.44, -0.52), (0, 0.70, -0.52), (0, 0.90, -0.34), (0, 0.92, -0.12)]
        b.chain(tail, [0.09, 0.08, 0.075, 0.07, 0.06], (220, 110, 50))
        b.cone((0, 0.92, -0.12), (0, 0.74, 0.08), 0.07, DARK)
        b.eyes(0.09, 0.36, 0.28, 0.05)
    elif kind in ("bat", "firebat", "vulture", "owl"):
        coat, wing, wide = {"bat": ((92, 70, 128), (132, 98, 172), 0.62), "firebat": ((230, 92, 30), (255, 170, 50), 0.62),
                            "vulture": ((74, 60, 58), (102, 84, 78), 0.95), "owl": ((236, 238, 246), (206, 214, 232), 0.72)}[kind]
        flap = math.sin(t * (13 if wide < 0.7 else 7))
        b.ball((0, 0.30, 0), (0.20, 0.23, 0.22), coat, (0, 1, 0))
        for side in (-1, 1):
            elbow, tip = (side * wide * 0.55, 0.38 + 0.22 * flap, -0.02), (side * wide * 1.15, 0.30 + 0.42 * flap, -0.14)
            b.rod((side * 0.14, 0.34, 0), elbow, 0.045, coat)
            b.rod(elbow, tip, 0.03, coat)
            for a, k in ((elbow, 0.34), (tip, 0.24), ((side * wide * 0.3, 0.36 + 0.1 * flap, 0), 0.30)):
                b.ball((a[0], a[1] - 0.02, a[2] - k * 0.6), (k * 0.7, 0.025, k), wing)
        hy = 0.52 if kind != "vulture" else 0.58
        if kind == "vulture":
            b.rod((0, 0.42, 0.14), (0, 0.56, 0.26), 0.06, (232, 150, 140))
        b.ball((0, hy, 0.18 if kind != "vulture" else 0.30), 0.155, coat if kind != "vulture" else (232, 150, 140))
        z = 0.30 if kind != "vulture" else 0.42
        b.eyes(0.065, hy + 0.04, z, 0.05, (255, 226, 90) if kind != "vulture" else WHITE)
        if kind in ("bat", "firebat"):
            for side in (-1, 1):
                b.cone((side * 0.09, hy + 0.08, 0.16), (side * 0.15, hy + 0.32, 0.14), 0.06, coat)
        else:
            b.cone((0, hy - 0.03, z + 0.02), (0, hy - 0.10, z + 0.20), 0.045, (240, 170, 50))
    elif kind == "spider":
        top = f.home[1] + 3.6
        out["rod"].append(rod(b.at(0, 0.3, 0), (f.x, max(top, f.y + 1), f.z), 0.012, (220, 220, 230)))
        b.ball((0, 0.32, -0.12), 0.30, (70, 48, 96))
        b.ball((0, 0.28, 0.22), 0.19, (112, 74, 150))
        for side in (-1, 1):
            for i in range(4):
                wave = 0.06 * math.sin(t * 6 + i)
                knee = side * 0.42, 0.52 + wave, 0.34 - i * 0.2
                b.rod((side * 0.14, 0.30, 0.2 - i * 0.08), knee, 0.03, (112, 74, 150), False)
                b.rod(knee, (side * 0.62, 0.12 + wave, 0.42 - i * 0.26), 0.022, (112, 74, 150), False)
        for k in (-1, 1):
            b.ball((k * 0.07, 0.34, 0.38), 0.05, (255, 60, 60))
    elif kind == "penguin":
        roll = 0.14 * math.sin(t * 9)
        b = Body(out, place, heading, size, 0.0, roll)
        b.ball((0, 0.44, 0), (0.27, 0.42, 0.26), (38, 44, 66), (0, 1, 0))
        b.ball((0, 0.40, 0.08), (0.21, 0.35, 0.21), WHITE, (0, 1, 0))
        b.ball((0, 0.86, 0.02), 0.19, (38, 44, 66))
        b.eyes(0.075, 0.90, 0.16, 0.045)
        b.cone((0, 0.84, 0.17), (0, 0.81, 0.36), 0.055, (255, 160, 40))
        for side in (-1, 1):
            b.ball((side * 0.30, 0.46 + 0.04 * math.sin(t * 9), 0), (0.05, 0.24, 0.12), (38, 44, 66), (side * 0.35, 1, 0))
            b.ball((side * 0.12, 0.04, 0.10), (0.09, 0.04, 0.15), (255, 160, 40))
    elif kind == "lizard":
        coat = (255, 112, 30)
        bend = [0.10 * math.sin(t * 9 - i * 0.8) for i in range(8)]
        b.ball((0, 0.22, 0.05), (0.21, 0.16, 0.38), coat)
        b.ball((0, 0.27, 0.48), (0.17, 0.13, 0.22), coat)
        b.eyes(0.11, 0.38, 0.52, 0.05)
        b.chain([(bend[i] * i * 0.4, 0.20 - i * 0.012, -0.26 - i * 0.14) for i in range(6)], [0.12, 0.10, 0.08, 0.06, 0.04, 0.03], coat)
        for side in (-1, 1):
            for front in (-1, 1):
                b.rod((side * 0.16, 0.20, front * 0.22), (side * 0.38, 0.05, front * 0.22 + 0.10 * math.sin(t * 13 + side * front)), 0.05, coat)
        for i in range(6):
            lick = 0.05 * math.sin(t * 17 + i * 2)
            out["flame"].append(rod(b.at(0, 0.32, 0.30 - i * 0.13), b.at(lick, 0.58 + lick, 0.22 - i * 0.13), 0.07, (255, 190, 60)))


def chaser(out, c, t: float, moved: float) -> None:
    jaw = 0.5 + 0.5 * math.sin(t * 6) if c.state == "awake" else 0.2
    if c.kind == "dinosaur":
        dinosaur(out, (c.x, c.y, c.z), 0.0, moved, t, 1.35, jaw)
    else:
        beast(out, c.kind, (c.x, c.y, c.z), 0.0, moved, t, 1.3 if "bear" in c.kind else 1.25, jaw, c.state == "awake")
