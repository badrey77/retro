"""How people stand, run, aim and fall. The right hand holds the gun."""
import math

from .skeleton import FLOOR, blend, pose

L, R = (0.20, FLOOR, -0.15), (-0.16, FLOOR, 0.17)
STAND = pose(hip=(0, 0.90, 0), lh=(0.06, 0.86, -0.27), rh=(0.06, 0.86, 0.27), lf=(0.03, FLOOR, -0.12), rf=(-0.03, FLOOR, 0.12))
AIM = pose(STAND, hip=(0, 0.86, 0), yaw=-22, lean=3, nod=4, lh=(0.02, 0.92, -0.33), rh=(0.60, 1.36, 0.30), lf=L, rf=R, re=(0, -1, 0.5))
KICK = pose(AIM, lean=-3, rh=(0.52, 1.52, 0.30))
CROUCH = pose(STAND, hip=(-0.05, 0.42, 0), lean=26, nod=-8, lh=(0.30, 0.62, -0.18), rh=(0.26, 0.74, 0.22), lf=(0.22, FLOOR, -0.14), rf=(-0.30, FLOOR, 0.15))
KNEEL_AIM = pose(AIM, hip=(-0.02, 0.50, 0), rh=(0.60, 1.02, 0.30), lh=(0.16, 0.58, -0.28), lf=(0.30, FLOOR, -0.14), rf=(-0.42, FLOOR, 0.15))
HANDS_UP = pose(STAND, lean=-3, lh=(0.10, 1.74, -0.36), rh=(0.10, 1.74, 0.36), le=(0, -0.3, -1), re=(0, -0.3, 1))
SURRENDER = pose(HANDS_UP, hip=(-0.08, 0.50, 0), nod=10, lh=(0.10, 1.32, -0.36), rh=(0.10, 1.32, 0.36), lf=(-0.30, FLOOR, -0.12), rf=(-0.30, FLOOR, 0.12))
OUCH = pose(AIM, yaw=-40, lean=10, lh=(0.24, 1.10, 0.10), rh=(0.18, 1.02, 0.20))
HIT = pose(STAND, hip=(-0.12, 0.84, 0), yaw=20, lean=-20, nod=-26, lh=(0.24, 1.24, -0.46), rh=(0.22, 1.40, 0.48), rf=(-0.30, FLOOR, 0.16))
FALLING = pose(HIT, hip=(-0.25, 0.55, 0), lean=-10, pitch=-52, lh=(0.24, 1.10, -0.55), rh=(0.20, 1.16, 0.55), lf=(0.30, 0.22, -0.18), rf=(0.10, 0.14, 0.18))
LYING = pose(STAND, hip=(-0.35, 0.17, 0), lean=-4, nod=-6, pitch=-90, lh=(-0.23, 0.28, -0.62), rh=(-0.23, 0.42, 0.60), lf=(-0.19, -0.66, -0.16), rf=(-0.23, -0.70, 0.17))
TUMBLE = pose(HIT, hip=(0.10, 0.80, 0), lean=30, pitch=60, lh=(0.50, 1.40, -0.50), rh=(0.50, 1.30, 0.50), lf=(0.10, 0.20, -0.20), rf=(-0.20, 0.30, 0.20))
FACE_DOWN = pose(STAND, hip=(0.40, 0.17, 0), lean=4, nod=-10, pitch=90, lh=(0.55, 0.50, -0.55), rh=(0.55, 0.62, 0.50), lf=(0.42, -0.66, -0.16), rf=(0.38, -0.70, 0.17))
COWER = pose(CROUCH, lean=34, nod=24, lh=(0.14, 0.98, -0.12), rh=(0.14, 0.98, 0.12))
DUEL = pose(STAND, hip=(0, 0.87, 0), yaw=-14, lean=4, nod=2, lh=(0.08, 0.90, -0.34), rh=(0.12, 0.92, 0.36), lf=(0.14, FLOOR, -0.22), rf=(-0.10, FLOOR, 0.22), re=(-0.6, -0.4, 1))
DUEL_ITCHY = pose(DUEL, rh=(0.14, 0.95, 0.33), lean=5)
HELD = pose(STAND, lean=-6, nod=-8, lh=(0.12, 1.20, -0.20), rh=(0.12, 1.20, 0.20))
HOLDS = pose(AIM, hip=(0, 0.88, 0), yaw=-8, lh=(0.34, 1.26, 0.16), rh=(0.48, 1.46, 0.36))

CALM = pose(STAND, lh=(0.20, 1.10, -0.02), rh=(0.22, 1.14, 0.04), nod=2)
SIT = pose(HANDS_UP, hip=(0, 0.50, 0), lh=(0.12, 1.36, -0.36), rh=(0.12, 1.36, 0.36), lf=(0.42, FLOOR, -0.12), rf=(0.42, FLOOR, 0.12))
CARDS = pose(SIT, lh=(0.40, 0.98, -0.12), rh=(0.40, 1.00, 0.14), nod=10, lean=8)
DRIVES = pose(STAND, lean=8, lh=(0.42, 1.10, -0.24), rh=(0.42, 1.10, 0.24))
THROW = pose(AIM, lean=-12, rh=(-0.30, 1.62, 0.34), lh=(0.40, 1.20, -0.24))
THROWN = pose(AIM, lean=18, rh=(0.62, 1.30, 0.14), lh=(0.00, 1.00, -0.34))
SADDLE = pose(STAND, hip=(0, 1.56, 0), lean=8, lh=(0.34, 1.78, -0.08), rh=(0.24, 1.70, 0.24), lf=(0.16, 0.82, -0.36), rf=(0.16, 0.82, 0.36))
SADDLE_UP = pose(SADDLE, lean=0, lh=(0.10, 2.40, -0.36), rh=(0.10, 2.40, 0.36))
SADDLE_AIM = pose(SADDLE, lean=4, rh=(0.56, 2.04, 0.28))


def turned_aim(angle: float) -> tuple:
    """In the saddle, with the chest and the gun turned to the right by so many degrees."""
    a = math.radians(angle)
    x, y, z = 0.56, 2.04, 0.20
    return pose(SADDLE_AIM, twist=angle * 0.75, rh=(x * math.cos(a) - z * math.sin(a), y, x * math.sin(a) + z * math.cos(a)))


def run(phase: float, is_armed: bool = True) -> tuple:
    """Phase 0 to 1 is one stride with each foot."""
    a = phase * math.tau
    s, c = math.sin(a), math.cos(a)
    return pose(STAND, hip=(0, 0.86 + 0.035 * abs(s), 0), yaw=9 * s, lean=14, nod=-8, lh=(0.12 - 0.30 * s, 1.02 + 0.10 * abs(s), -0.26), rh=(0.24 + 0.16 * s, 1.12, 0.26) if is_armed else (0.12 + 0.30 * s, 1.02 + 0.10 * abs(s), 0.26),
                lf=(0.44 * s, FLOOR + 0.24 * max(0.0, c), -0.10), rf=(-0.44 * s, FLOOR + 0.24 * max(0.0, -c), 0.10))


# with straight legs, for those who only talk
UPRIGHT = pose(STAND, hip=(0, 1.02, 0), lh=(0.05, 0.96, -0.27), rh=(0.05, 0.96, 0.27), lf=(0.02, FLOOR, -0.11), rf=(-0.02, FLOOR, 0.11))
EASY = pose(UPRIGHT, lh=(0.20, 1.20, -0.02), rh=(0.22, 1.24, 0.04), nod=2)
UP = pose(UPRIGHT, lean=-3, lh=(0.10, 1.86, -0.36), rh=(0.10, 1.86, 0.36), le=(0, -0.3, -1), re=(0, -0.3, 1))


def walk(phase: float) -> tuple:
    """Without haste, upright."""
    a = phase * math.tau
    s, c = math.sin(a), math.cos(a)
    return pose(UPRIGHT, hip=(0, 0.985 + 0.022 * abs(c), 0), yaw=5 * s, lean=3, lh=(0.08 - 0.17 * s, 0.94 + 0.03 * abs(s), -0.27), rh=(0.08 + 0.17 * s, 0.94 + 0.03 * abs(s), 0.27),
                lf=(0.27 * s, FLOOR + 0.10 * max(0.0, c), -0.10), rf=(-0.27 * s, FLOOR + 0.10 * max(0.0, -c), 0.10))


_WORDS = (pose(UPRIGHT, rh=(0.36, 1.27, 0.20), nod=3, lean=2), pose(UPRIGHT, rh=(0.30, 1.39, 0.34), lh=(0.14, 1.05, -0.28), nod=-3, yaw=-6), pose(UPRIGHT, rh=(0.34, 1.19, 0.30), lh=(0.34, 1.19, -0.28), nod=4), pose(UPRIGHT, rh=(0.12, 1.03, 0.28), lh=(0.32, 1.29, -0.24), nod=-2, yaw=6))


def talk(time: float) -> tuple:
    """The hands go along with the words."""
    beat = time / 0.85
    i, t = int(beat), min(1.0, (beat % 1) / 0.6)
    return blend(_WORDS[i % 4], _WORDS[(i + 1) % 4], t * t * (3 - 2 * t))


def cheer(phase: float) -> tuple:
    s = abs(math.sin(phase * math.pi))
    return pose(UPRIGHT, hip=(0, 0.96 + 0.05 * s, 0), lean=-4, nod=-8, lh=(0.12, 1.68 + 0.22 * s, -0.30), rh=(0.12, 1.90 - 0.22 * s, 0.30), le=(0, -0.3, -1), re=(0, -0.3, 1))
