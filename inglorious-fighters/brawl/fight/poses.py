"""The poses of all fighters. The left side is in front."""
import math

from .skeleton import FLOOR, PLACES, pose

L, R = (0.27, FLOOR, -0.13), (-0.27, FLOOR, 0.16)      # the feet in the stance

STANCE = pose(hip=(0, 0.85, 0), yaw=38, lean=7, twist=-6, nod=4, lh=(0.43, 1.27, -0.10), rh=(0.23, 1.22, 0.10), lf=L, rf=R)
GUARD = pose(STANCE, hip=(-0.05, 0.82, 0), lean=4, nod=14, lh=(0.33, 1.47, -0.10), rh=(0.29, 1.42, 0.08))
CROUCH = pose(STANCE, hip=(-0.05, 0.47, 0), lean=24, nod=-14, lh=(0.40, 0.86, -0.13), rh=(0.25, 0.82, 0.12))
CROUCH_GUARD = pose(CROUCH, lean=18, nod=6, lh=(0.36, 1.00, -0.10), rh=(0.31, 0.93, 0.08))
JUMP = pose(STANCE, hip=(0, 0.90, 0), lean=16, lh=(0.40, 1.22, -0.26), rh=(0.24, 1.10, 0.26), lf=(0.18, 0.42, -0.12), rf=(-0.14, 0.34, 0.14))
SQUAT = pose(STANCE, hip=(0, 0.66, 0), lean=20, lh=(0.20, 0.90, -0.28), rh=(0.02, 0.88, 0.30))
DASH = pose(STANCE, hip=(0.06, 0.78, 0), lean=22, lf=(0.42, 0.16, -0.12), rf=(-0.36, 0.13, 0.14))
BACKSTEP = pose(STANCE, hip=(-0.06, 0.80, 0), lean=-6, lf=(0.20, 0.15, -0.12), rf=(-0.42, 0.12, 0.15))

# punches
JAB_BACK = pose(STANCE, yaw=30, lh=(0.30, 1.30, -0.12))
JAB = pose(STANCE, hip=(0.10, 0.83, 0), yaw=58, lean=10, lh=(1.05, 1.42, 0.00), rh=(0.20, 1.26, 0.14), lf=(0.36, FLOOR, -0.12))
STRAIGHT_BACK = pose(JAB, yaw=44, lh=(0.62, 1.36, -0.05), rh=(0.10, 1.26, 0.16))
STRAIGHT = pose(STANCE, hip=(0.16, 0.81, 0), yaw=-22, lean=12, twist=-14, lh=(0.24, 1.26, -0.20), rh=(1.15, 1.41, 0.00), lf=(0.40, FLOOR, -0.13), rf=(-0.22, FLOOR + 0.03, 0.15))
HOOK_BACK = pose(STRAIGHT, yaw=-30, hip=(0.16, 0.72, 0), lean=16, lh=(0.10, 1.02, -0.30), rh=(0.42, 1.28, 0.10))
HOOK = pose(STANCE, hip=(0.20, 0.82, 0), yaw=62, lean=8, lh=(0.86, 1.18, 0.05), rh=(0.18, 1.26, 0.12), lf=(0.44, FLOOR, -0.12), le=(0, 0.2, -1))
ELBOW_BACK = pose(STANCE, hip=(0.10, 0.78, 0), yaw=20, lh=(0.24, 1.30, 0.02), lf=(0.44, FLOOR + 0.05, -0.12), le=(0.3, 0, -1))
ELBOW = pose(STANCE, hip=(0.28, 0.76, 0), yaw=70, lean=14, lh=(0.36, 1.24, 0.14), rh=(0.24, 1.16, 0.20), lf=(0.62, FLOOR, -0.10), rf=(-0.24, FLOOR, 0.16), le=(1, 0.1, 0))
UPPER_BACK = pose(STANCE, hip=(0.06, 0.58, 0), yaw=48, lean=24, lh=(0.36, 1.06, -0.14), rh=(0.02, 0.66, 0.26))
UPPER = pose(STANCE, hip=(0.20, 0.92, 0), yaw=-26, lean=-6, twist=-10, nod=-14, lh=(0.10, 1.10, -0.26), rh=(0.62, 1.72, 0.02), lf=(0.40, FLOOR, -0.12), rf=(-0.10, FLOOR + 0.07, 0.14))
LOW_PUNCH_BACK = pose(CROUCH, yaw=30, lh=(0.28, 0.84, -0.14))
LOW_PUNCH = pose(CROUCH, hip=(0.08, 0.45, 0), yaw=58, lean=26, lh=(1.05, 0.82, 0.00), rh=(0.20, 0.84, 0.14))
STAMP_BACK = pose(STANCE, hip=(0.10, 0.74, 0), lean=20, rh=(0.24, 1.42, 0.16), lh=(0.40, 1.02, -0.16))
STAMP = pose(STANCE, hip=(0.22, 0.46, 0), yaw=-10, lean=62, rh=(0.86, 0.22, 0.02), lh=(0.36, 0.60, -0.26), lf=(0.44, FLOOR, -0.16))

# kicks
# The left foot stays where it is while the body moves over it, and turns with the hips.
# roundhouse: the knee comes up first, then the hips turn, the shin snaps out, folds again and only then goes down
KICK_LIFT = pose(STANCE, hip=(0.10, 0.86, -0.03), yaw=22, lean=3, lh=(0.40, 1.28, -0.16), rh=(0.24, 1.20, 0.16), lf=(0.23, FLOOR, -0.12), rf=(-0.12, 0.40, 0.28), pivot=-20)
KICK_BACK = pose(STANCE, hip=(0.14, 0.90, -0.05), yaw=-22, lean=-8, tilt=-8, lh=(0.38, 1.30, -0.20), rh=(0.20, 1.12, 0.26), lf=(0.19, FLOOR, -0.11), rf=(0.14, 0.94, 0.52), pivot=-58)
KICK = pose(STANCE, hip=(0.17, 0.92, -0.04), yaw=-70, lean=-22, tilt=-12, twist=16, lh=(0.30, 1.30, -0.20), rh=(-0.08, 0.98, 0.32), lf=(0.15, FLOOR, -0.10), rf=(1.02, 1.42, 0.02), pivot=-100)
KICK_THROUGH = pose(KICK, yaw=-80, rf=(0.94, 1.36, -0.24), pivot=-104)
KICK_FOLD = pose(STANCE, hip=(0.14, 0.90, -0.05), yaw=-46, lean=-10, tilt=-8, lh=(0.36, 1.28, -0.18), rh=(0.12, 1.10, 0.26), lf=(0.15, FLOOR, -0.10), rf=(0.24, 0.80, 0.34), pivot=-80)
KICK_DOWN = pose(STANCE, hip=(0.05, 0.86, -0.02), yaw=14, lean=4, lh=(0.40, 1.26, -0.14), rh=(0.22, 1.18, 0.14), lf=(0.17, FLOOR, -0.11), rf=(-0.16, 0.24, 0.25), pivot=-26)
# side kick: the knee to the chest, then the heel straight out
SIDE_LIFT = pose(STANCE, hip=(0.10, 0.86, -0.02), yaw=12, lean=6, lf=(0.18, FLOOR, -0.11), rf=(0.02, 0.44, 0.20), pivot=-24)
SIDE_BACK = pose(STANCE, hip=(0.12, 0.89, -0.04), yaw=-38, lean=-6, lh=(0.38, 1.26, -0.16), rh=(0.20, 1.18, 0.14), lf=(0.10, FLOOR, -0.10), rf=(0.42, 0.88, 0.14), pivot=-64)
SIDE = pose(STANCE, hip=(0.20, 0.90, -0.03), yaw=-68, lean=-28, lh=(0.30, 1.22, -0.20), rh=(-0.08, 1.06, 0.18), lf=(0.02, FLOOR, -0.08), rf=(1.18, 1.04, 0.02), pivot=-104)
SIDE_DOWN = pose(STANCE, hip=(0.05, 0.86, -0.02), yaw=10, lean=6, lf=(0.12, FLOOR, -0.11), rf=(-0.10, 0.26, 0.20), pivot=-26)
# sweep: down on the left leg, the right one swings round close to the floor
SWEEP_BACK = pose(CROUCH, hip=(0.02, 0.42, -0.04), yaw=26, lean=26, lh=(0.36, 0.72, -0.26), rh=(0.08, 0.50, 0.34), lf=(0.16, FLOOR, -0.12), rf=(-0.14, 0.13, 0.62), pivot=-20)
SWEEP_ROUND = pose(CROUCH, hip=(0.07, 0.39, -0.04), yaw=-22, lean=18, lh=(0.32, 0.72, -0.25), rh=(-0.08, 0.38, 0.36), lf=(0.13, FLOOR, -0.12), rf=(0.60, 0.13, 0.68), pivot=-62)
SWEEP = pose(CROUCH, hip=(0.10, 0.38, -0.02), yaw=-64, lean=10, lh=(0.28, 0.72, -0.24), rh=(-0.22, 0.30, 0.34), lf=(0.10, FLOOR, -0.12), rf=(1.02, 0.13, 0.04), pivot=-96)
SWEEP_THROUGH = pose(SWEEP, yaw=-92, rf=(0.72, 0.13, -0.52), pivot=-112)
SWEEP_FOLD = pose(CROUCH, hip=(0.02, 0.44, 0), yaw=-30, lean=18, lf=(0.14, FLOOR, -0.12), rf=(0.30, 0.17, 0.26), pivot=-60)
AIR_KICK = pose(JUMP, hip=(0.10, 0.92, 0), yaw=-40, lean=-16, lh=(0.30, 1.30, -0.26), rh=(-0.12, 1.06, 0.28), lf=(0.12, 0.52, -0.12), rf=(1.06, 0.84, 0.04))
AIR_PUNCH = pose(JUMP, yaw=-24, lean=30, rh=(0.90, 0.92, 0.02), lh=(0.16, 1.30, -0.26))

# throwing
GRAB = pose(STANCE, hip=(0.16, 0.80, 0), yaw=4, lean=14, lh=(0.72, 1.32, -0.17), rh=(0.72, 1.32, 0.17), lf=(0.40, FLOOR, -0.13))
HOLD = pose(GRAB, hip=(0.12, 0.76, 0), lh=(0.46, 1.30, -0.16), rh=(0.46, 1.30, 0.16))
LIFT = pose(GRAB, hip=(0.06, 0.88, 0), lean=-10, lh=(0.16, 1.84, -0.17), rh=(0.16, 1.84, 0.17), nod=-20)
SLAM = pose(GRAB, hip=(-0.04, 0.78, 0), lean=-34, lh=(-0.44, 1.50, -0.20), rh=(-0.44, 1.50, 0.20), nod=-10, rf=(-0.34, FLOOR, 0.18))
HELD = pose(STANCE, yaw=10, lean=-6, nod=-10, lh=(0.40, 1.24, -0.22), rh=(0.38, 1.24, 0.22))
CARRIED = pose(STANCE, hip=(0, 0.85, 0), yaw=0, lean=-14, nod=-22, lh=(0.24, 1.48, -0.42), rh=(0.20, 1.46, 0.42), lf=(0.30, 0.20, -0.16), rf=(0.02, 0.10, 0.16))

# being hit
HIT_HIGH = pose(STANCE, hip=(-0.12, 0.82, 0), yaw=16, lean=-24, nod=-34, lh=(0.30, 1.12, -0.34), rh=(0.12, 1.02, 0.34), rf=(-0.36, FLOOR, 0.16))
HIT_MID = pose(STANCE, hip=(-0.24, 0.74, 0), yaw=10, lean=44, nod=8, lh=(0.32, 0.96, -0.10), rh=(0.26, 0.90, 0.10), rf=(-0.40, FLOOR, 0.16))
HIT_LOW = pose(STANCE, hip=(-0.08, 0.68, 0), yaw=26, lean=30, tilt=10, nod=6, lh=(0.36, 0.88, -0.24), rh=(0.20, 0.96, 0.26))
GUARD_HIT = pose(GUARD, hip=(-0.14, 0.78, 0), lean=-4, lh=(0.24, 1.46, -0.08), rh=(0.21, 1.42, 0.08))
CROUCH_GUARD_HIT = pose(CROUCH_GUARD, hip=(-0.14, 0.45, 0), lean=10)
FLYING = pose(STANCE, hip=(0, 0.85, 0), yaw=4, lean=-12, nod=-20, pitch=-50, lh=(0.36, 1.50, -0.44), rh=(0.30, 1.46, 0.46), lf=(0.36, 0.30, -0.18), rf=(0.12, 0.12, 0.18))
LYING = pose(STANCE, hip=(-0.10, 0.17, 0), yaw=0, lean=-4, nod=-6, pitch=-90, lh=(0.02, 0.28, -0.62), rh=(0.02, 0.40, 0.62), lf=(0.06, -0.66, -0.16), rf=(0.02, -0.70, 0.17))
RISING = pose(CROUCH, hip=(-0.16, 0.40, 0), lean=30, lh=(0.30, 0.56, -0.24), rh=(-0.30, 0.16, 0.32), rf=(-0.40, FLOOR, 0.14))
TUMBLE = pose(FLYING, pitch=-20, lh=(0.40, 1.55, -0.50), rh=(0.36, 1.55, 0.50))

# afterwards
CHEER_LOW = pose(STANCE, hip=(0, 0.84, 0), yaw=14, lean=4, lh=(0.16, 0.92, -0.26), rh=(0.34, 1.26, 0.16), lf=(0.10, FLOOR, -0.17), rf=(-0.12, FLOOR, 0.17))
CHEER = pose(CHEER_LOW, hip=(0, 0.89, 0), yaw=6, lean=-6, nod=-10, rh=(0.12, 2.05, 0.24), lh=(0.10, 0.98, -0.24))
BOW = pose(STANCE, hip=(-0.06, 0.88, 0), yaw=0, lean=40, nod=20, lh=(0.24, 0.72, -0.18), rh=(0.22, 0.72, 0.18), lf=(0.03, FLOOR, -0.13), rf=(-0.03, FLOOR, 0.13))
READY = pose(STANCE, hip=(0, 0.90, 0), yaw=0, lean=0, nod=0, lh=(0.10, 0.92, -0.26), rh=(0.10, 0.92, 0.26), lf=(0.03, FLOOR, -0.13), rf=(-0.03, FLOOR, 0.13))


def turned(base: tuple, angle: float, **fields) -> tuple:
    """The whole body on its spot turned to the right, hands and feet with it."""
    a = math.radians(angle)
    values = {"yaw": base[PLACES["yaw"]][0] + angle}
    for name in ("lh", "rh", "lf", "rf"):
        x, y, z = base[PLACES[name]]
        values[name] = (x * math.cos(a) - z * math.sin(a), y, x * math.sin(a) + z * math.cos(a))
    return pose(base, **{**values, **fields})


# --- Mara, kickboxing ---
MARA_STANCE = pose(STANCE, hip=(0, 0.89, 0), yaw=32, lean=3, twist=-4, nod=6, lh=(0.38, 1.42, -0.12), rh=(0.22, 1.40, 0.10), lf=(0.22, FLOOR, -0.12), rf=(-0.22, FLOOR + 0.02, 0.15))
# after a roundhouse the body turns on: right foot down in front, back to the opponent, then the left heel
SPIN_STEP = pose(turned(MARA_STANCE, -165), hip=(0.16, 0.84, 0), lean=6, rf=(0.26, FLOOR, -0.02), lf=(0.02, 0.16, -0.10), pivot=-150, pivot2=-150)
SPIN_BACK = pose(turned(MARA_STANCE, -225), hip=(0.20, 0.88, 0), lean=-4, rf=(0.22, FLOOR, 0.0), lf=(0.34, 0.74, -0.04), pivot=-200, pivot2=-200)
SPIN = pose(turned(MARA_STANCE, -286), hip=(0.24, 0.90, 0), lean=-22, rf=(0.20, FLOOR, 0.04), lf=(1.16, 1.18, 0.0), pivot=-280, pivot2=-250)
SPIN_DOWN = pose(turned(MARA_STANCE, -330), hip=(0.12, 0.86, 0), lf=(0.40, 0.36, -0.10), rf=(0.02, FLOOR, 0.10), pivot=-340, pivot2=-330)
SPIN_END = pose(MARA_STANCE, yaw=32 - 360, pivot=-360, pivot2=-360)
AXE_UP = pose(MARA_STANCE, hip=(0.12, 0.92, -0.03), yaw=0, lean=-14, lh=(0.32, 1.30, -0.26), rh=(0.02, 1.14, 0.32), lf=(0.16, FLOOR, -0.09), rf=(0.52, 1.66, 0.12), pivot=-46)
AXE = pose(MARA_STANCE, hip=(0.20, 0.88, -0.03), yaw=-14, lean=-4, lh=(0.32, 1.28, -0.24), rh=(0.00, 1.06, 0.30), lf=(0.12, FLOOR, -0.09), rf=(1.00, 1.16, 0.02), pivot=-52)
AXE_DOWN = pose(MARA_STANCE, hip=(0.18, 0.84, -0.02), yaw=0, lean=8, lf=(0.12, FLOOR, -0.10), rf=(0.74, 0.30, 0.06), pivot=-40)
LOW_KICK_BACK = pose(MARA_STANCE, hip=(0.10, 0.84, -0.04), yaw=8, lean=4, rh=(0.10, 1.20, 0.26), lf=(0.19, FLOOR, -0.11), rf=(-0.06, 0.34, 0.46), pivot=-36)
LOW_KICK = pose(MARA_STANCE, hip=(0.16, 0.82, -0.04), yaw=-58, lean=-6, tilt=-8, rh=(-0.08, 1.00, 0.30), lf=(0.15, FLOOR, -0.10), rf=(1.00, 0.36, 0.02), pivot=-86)
KNEE_BACK = pose(MARA_STANCE, hip=(0.02, 0.78, 0), yaw=30, lean=16, lh=(0.56, 1.40, -0.10), rh=(0.52, 1.36, 0.12), rf=(-0.30, 0.16, 0.18))
KNEE = pose(MARA_STANCE, hip=(0.30, 0.98, 0), yaw=-24, lean=-18, lh=(0.40, 1.12, -0.18), rh=(0.20, 1.02, 0.26), lf=(0.18, FLOOR + 0.04, -0.08), rf=(0.30, 0.74, 0.08), pivot=-40)
CLINCH = pose(GRAB, hip=(0.10, 0.82, 0), lean=12, lh=(0.56, 1.44, -0.10), rh=(0.56, 1.44, 0.10))
CLINCH_BACK = pose(CLINCH, hip=(-0.04, 0.82, 0), lean=20, rf=(-0.50, 0.14, 0.16))
CLINCH_KNEE = pose(CLINCH, hip=(0.22, 0.92, 0), yaw=-20, lean=-10, lh=(0.44, 1.24, -0.12), rh=(0.44, 1.24, 0.12), rf=(0.24, 0.66, 0.08), pivot=-30)

# --- Bruno, wrestling ---
BRUNO_STANCE = pose(STANCE, hip=(0, 0.79, 0), yaw=14, lean=17, twist=0, nod=0, lh=(0.50, 1.12, -0.27), rh=(0.46, 1.06, 0.27), lf=(0.20, FLOOR, -0.21), rf=(-0.20, FLOOR, 0.25))
CHOP_BACK = pose(BRUNO_STANCE, yaw=-20, twist=-14, lean=8, lh=(0.30, 1.40, 0.16))
CHOP = pose(BRUNO_STANCE, hip=(0.12, 0.79, 0), yaw=44, twist=16, lean=12, lh=(0.98, 1.36, -0.02), rh=(0.20, 1.06, 0.30), lf=(0.34, FLOOR, -0.20), le=(0, 0.4, -1))
CHOP2_BACK = pose(BRUNO_STANCE, yaw=46, twist=20, lean=6, rh=(0.04, 1.62, 0.40), lh=(0.42, 1.12, -0.24))
CHOP2 = pose(BRUNO_STANCE, hip=(0.18, 0.77, 0), yaw=-30, twist=-18, lean=18, rh=(1.02, 1.30, 0.02), lh=(0.20, 1.02, -0.32), lf=(0.38, FLOOR, -0.20))
HEAD_BACK = pose(BRUNO_STANCE, hip=(0.02, 0.80, 0), yaw=6, lean=-16, nod=-18, lh=(0.50, 1.34, -0.22), rh=(0.50, 1.34, 0.22))
HEAD_HIT = pose(BRUNO_STANCE, hip=(0.26, 0.76, 0), yaw=2, lean=46, nod=22, lh=(0.36, 1.00, -0.34), rh=(0.36, 1.00, 0.34), lf=(0.44, FLOOR, -0.20))
BOOT_LIFT = pose(BRUNO_STANCE, hip=(0.08, 0.86, -0.04), yaw=4, lean=4, lh=(0.40, 1.18, -0.34), rh=(0.20, 1.10, 0.38), lf=(0.18, FLOOR, -0.14), rf=(0.34, 0.66, 0.14), pivot=-20)
BOOT = pose(BRUNO_STANCE, hip=(0.18, 0.89, -0.04), yaw=-12, lean=-20, lh=(0.24, 1.16, -0.44), rh=(-0.04, 1.02, 0.46), lf=(0.12, FLOOR, -0.13), rf=(1.06, 1.12, 0.03), pivot=-34)
CHARGE_BACK = pose(BRUNO_STANCE, hip=(-0.06, 0.68, 0), yaw=40, lean=24, lh=(0.24, 0.92, 0.02), rh=(0.02, 0.86, 0.30))
CHARGE = pose(BRUNO_STANCE, hip=(0.30, 0.70, 0), yaw=78, lean=6, tilt=-26, nod=10, lh=(0.32, 0.92, 0.22), rh=(0.16, 0.92, 0.30), lf=(0.62, FLOOR, -0.12), rf=(-0.30, FLOOR + 0.04, 0.16), le=(0.5, -1, 0))
LARIAT_BACK = pose(BRUNO_STANCE, hip=(0.02, 0.72, 0), yaw=52, twist=24, lean=12, rh=(-0.40, 1.10, 0.52), lh=(0.46, 1.10, -0.20))
LARIAT = pose(BRUNO_STANCE, hip=(0.26, 0.84, 0), yaw=-34, twist=-24, lean=4, rh=(0.98, 1.33, 0.06), lh=(0.00, 1.00, -0.42), lf=(0.46, FLOOR, -0.18), re=(0, 0.2, 1))
DROP_TUCK = pose(BRUNO_STANCE, hip=(0.10, 1.00, 0), yaw=4, lean=10, pitch=-36, lh=(0.36, 1.40, -0.44), rh=(0.36, 1.40, 0.44), lf=(0.42, 0.74, -0.12), rf=(0.42, 0.74, 0.12))
DROP = pose(BRUNO_STANCE, hip=(0.22, 1.02, 0), yaw=0, lean=-4, pitch=-80, lh=(0.24, 1.52, -0.60), rh=(0.24, 1.52, 0.60), lf=(0.24, 0.14, -0.10), rf=(0.24, 0.14, 0.10))
SWING_LOW = pose(BRUNO_STANCE, hip=(0.02, 0.62, 0), yaw=0, lean=44, lh=(0.56, 0.50, -0.14), rh=(0.56, 0.50, 0.14), lf=(0.10, FLOOR, -0.24), rf=(-0.10, FLOOR, 0.24))
SWING = pose(BRUNO_STANCE, hip=(-0.06, 0.76, 0), yaw=0, lean=-16, lh=(0.52, 1.00, -0.12), rh=(0.52, 1.00, 0.12), lf=(0.08, FLOOR, -0.26), rf=(-0.10, FLOOR, 0.26))
SWUNG = pose(LYING, hip=(-0.02, 0.20, 0), lh=(0.00, 0.72, -0.46), rh=(0.00, 0.72, 0.46), lf=(0.02, -0.66, -0.09), rf=(0.02, -0.66, 0.09))

# --- unique and special moves ---
# Ren
PALM_BACK = pose(STANCE, hip=(0.08, 0.70, 0), yaw=44, lean=16, lh=(0.42, 1.18, -0.14), rh=(0.04, 0.92, 0.22), lf=(0.34, FLOOR, -0.12))
PALM = pose(STANCE, hip=(0.20, 0.76, 0), yaw=-24, twist=-12, lean=12, lh=(0.22, 1.18, -0.22), rh=(1.08, 1.18, 0.00), lf=(0.44, FLOOR, -0.13), rf=(-0.22, FLOOR + 0.02, 0.15))
BACKFIST_BACK = pose(PALM, yaw=-34, twist=-20, lh=(0.24, 1.40, 0.16), rh=(0.40, 1.14, 0.10), le=(0.2, 0.2, -1))
BACKFIST = pose(STANCE, hip=(0.18, 0.82, 0), yaw=64, twist=10, lean=6, lh=(1.04, 1.45, -0.02), rh=(0.18, 1.20, 0.18), lf=(0.42, FLOOR, -0.12), le=(0, 0.3, -1))
REVERSE_BACK = pose(ELBOW, yaw=48, lh=(0.60, 1.24, -0.06), rh=(0.02, 1.04, 0.22))
REVERSE = pose(STRAIGHT, hip=(0.22, 0.76, 0), rh=(1.12, 1.18, 0.00))
SNAP_LIFT = pose(STANCE, hip=(0.10, 0.88, -0.04), yaw=14, lean=2, lf=(0.20, FLOOR, -0.12), rf=(0.40, 0.68, 0.12), pivot=-14)
SNAP = pose(STANCE, hip=(0.16, 0.90, -0.04), yaw=-10, lean=-16, lh=(0.32, 1.26, -0.22), rh=(0.06, 1.08, 0.28), lf=(0.16, FLOOR, -0.11), rf=(1.02, 1.12, 0.03), pivot=-28)
LUNGE_BACK = pose(STANCE, hip=(0.02, 0.74, 0), yaw=54, lean=14, lh=(0.52, 1.24, -0.10), rh=(-0.10, 1.02, 0.22), lf=(0.40, 0.18, -0.12))
LUNGE = pose(STANCE, hip=(0.30, 0.62, 0), yaw=-24, twist=-14, lean=12, lh=(0.16, 1.00, -0.26), rh=(1.24, 1.16, 0.00), lf=(0.68, FLOOR, -0.13), rf=(-0.36, FLOOR + 0.03, 0.16))
LEAP_UP = pose(STANCE, hip=(0.10, 1.12, 0), yaw=-14, lean=8, lh=(0.40, 1.50, -0.18), rh=(0.16, 1.40, 0.18), lf=(0.16, 0.62, -0.12), rf=(0.36, 0.92, 0.12))
LEAP = pose(STANCE, hip=(0.20, 1.20, 0), yaw=-62, lean=-20, lh=(0.34, 1.54, -0.22), rh=(-0.08, 1.36, 0.22), lf=(0.24, 0.70, -0.14), rf=(1.18, 1.22, 0.02))
# Mara
BODY_BACK = pose(MARA_STANCE, hip=(0.04, 0.74, 0), yaw=-8, twist=-10, lean=16, lh=(0.14, 1.00, -0.30), rh=(0.28, 1.36, 0.10), le=(0, 0, -1))
BODY = pose(MARA_STANCE, hip=(0.18, 0.76, 0), yaw=56, twist=8, lean=14, lh=(0.88, 1.10, 0.04), rh=(0.22, 1.30, 0.12), lf=(0.40, FLOOR, -0.12), le=(0, 0.1, -1))
OVERHAND_BACK = pose(MARA_STANCE, hip=(0.12, 0.80, 0), yaw=48, lean=4, rh=(0.06, 1.62, 0.26), lh=(0.42, 1.30, -0.12), lf=(0.34, FLOOR, -0.12), re=(0, 0.3, 1))
OVERHAND = pose(MARA_STANCE, hip=(0.24, 0.76, 0), yaw=-32, twist=-14, lean=22, rh=(1.04, 1.28, 0.00), lh=(0.24, 1.26, -0.20), lf=(0.46, FLOOR, -0.13), re=(0, 0.5, 1))
BODY_KICK = pose(KICK, rf=(1.04, 1.14, 0.02), lean=-16)
PUSH_LIFT = pose(MARA_STANCE, hip=(0.10, 0.89, -0.04), yaw=12, lean=2, lf=(0.18, FLOOR, -0.11), rf=(0.40, 0.76, 0.12), pivot=-14)
PUSH = pose(MARA_STANCE, hip=(0.20, 0.91, -0.04), yaw=-10, lean=-20, lh=(0.32, 1.28, -0.24), rh=(0.04, 1.12, 0.30), lf=(0.14, FLOOR, -0.10), rf=(1.08, 1.08, 0.02), pivot=-28)
FLY_UP = pose(MARA_STANCE, hip=(0.10, 1.06, 0), yaw=40, lean=10, lh=(0.46, 1.60, -0.14), rh=(0.04, 1.54, 0.20), lf=(0.26, 0.52, -0.12), rf=(0.10, 0.60, 0.14))
SUPERMAN = pose(MARA_STANCE, hip=(0.20, 1.12, 0), yaw=-24, twist=-14, lean=26, lh=(0.24, 1.46, -0.24), rh=(1.18, 1.44, 0.00), lf=(0.26, 0.46, -0.10), rf=(-0.46, 0.62, 0.14))
FLYING_KNEE = pose(MARA_STANCE, hip=(0.24, 1.16, 0), yaw=-20, lean=-12, lh=(0.42, 1.42, -0.20), rh=(0.16, 1.26, 0.28), lf=(0.02, 0.44, -0.12), rf=(0.26, 0.90, 0.08))
# Bruno
GUT_BACK = pose(BRUNO_STANCE, hip=(0.04, 0.68, 0), yaw=46, twist=14, lean=20, rh=(-0.14, 0.92, 0.36), lh=(0.48, 1.08, -0.22))
GUT = pose(BRUNO_STANCE, hip=(0.20, 0.72, 0), yaw=-24, twist=-14, lean=20, rh=(0.98, 1.00, 0.02), lh=(0.22, 0.98, -0.32), lf=(0.40, FLOOR, -0.20))
HAMMER_BACK = pose(BRUNO_STANCE, hip=(0.10, 0.88, 0), yaw=4, lean=-12, nod=-10, lh=(0.12, 1.86, -0.07), rh=(0.12, 1.86, 0.07), lf=(0.30, FLOOR, -0.20))
HAMMER = pose(BRUNO_STANCE, hip=(0.22, 0.70, 0), yaw=2, lean=40, lh=(0.96, 1.00, -0.06), rh=(0.96, 1.00, 0.06), lf=(0.42, FLOOR, -0.20))
LIFT_KNEE_BACK = pose(BRUNO_STANCE, hip=(0.00, 0.78, 0), yaw=24, lean=14, lh=(0.62, 1.28, -0.16), rh=(0.60, 1.26, 0.16), rf=(-0.30, 0.16, 0.22))
LIFT_KNEE = pose(BRUNO_STANCE, hip=(0.24, 0.88, 0), yaw=-16, lean=6, lh=(0.46, 1.02, -0.22), rh=(0.44, 1.00, 0.24), lf=(0.18, FLOOR, -0.14), rf=(0.28, 0.62, 0.10), pivot=-24)
RUSH_BACK = pose(BRUNO_STANCE, hip=(0.00, 0.68, 0), yaw=6, lean=38, lh=(0.30, 0.84, -0.34), rh=(0.26, 0.84, 0.34), lf=(0.30, 0.16, -0.18))
RUSH = pose(BRUNO_STANCE, hip=(0.24, 0.66, 0), yaw=0, lean=66, nod=-20, lh=(0.50, 0.72, -0.40), rh=(0.50, 0.72, 0.40), lf=(0.50, FLOOR, -0.18), rf=(-0.44, FLOOR + 0.04, 0.20))

# --- Vera, boxing: only the hands ---
VERA_STANCE = pose(STANCE, hip=(0, 0.82, 0), yaw=30, lean=12, twist=-4, nod=8, lh=(0.36, 1.40, -0.11), rh=(0.24, 1.38, 0.10), lf=(0.25, FLOOR, -0.14), rf=(-0.24, FLOOR + 0.03, 0.17))
LEFT_HOOK_BACK = pose(VERA_STANCE, hip=(0.12, 0.79, 0), yaw=-16, twist=-14, lh=(0.14, 1.32, -0.36), rh=(0.28, 1.40, 0.10), le=(0, 0, -1))
LEFT_HOOK = pose(VERA_STANCE, hip=(0.20, 0.83, 0), yaw=66, twist=12, lean=8, lh=(0.80, 1.43, 0.06), rh=(0.18, 1.40, 0.14), lf=(0.42, FLOOR, -0.12), le=(0, 0.1, -1))
RIGHT_HOOK_BACK = pose(VERA_STANCE, hip=(0.06, 0.78, 0), yaw=56, twist=12, rh=(0.02, 1.30, 0.40), lh=(0.36, 1.42, -0.10), re=(0, 0, 1))
RIGHT_HOOK = pose(VERA_STANCE, hip=(0.20, 0.82, 0), yaw=-38, twist=-16, lean=9, rh=(0.88, 1.42, -0.04), lh=(0.24, 1.40, -0.16), lf=(0.38, FLOOR, -0.13), rf=(-0.18, FLOOR + 0.05, 0.16), re=(0, 0.1, 1))
SHOVEL_BACK = pose(VERA_STANCE, hip=(0.12, 0.68, 0), yaw=44, twist=10, lean=18, rh=(0.02, 0.88, 0.30), lh=(0.40, 1.34, -0.12))
SHOVEL = pose(VERA_STANCE, hip=(0.24, 0.80, 0), yaw=-26, twist=-14, lean=8, rh=(0.88, 1.18, 0.02), lh=(0.22, 1.36, -0.18), lf=(0.42, FLOOR, -0.13), rf=(-0.16, FLOOR + 0.05, 0.15))
FOUL_BACK = pose(VERA_STANCE, hip=(0.04, 0.60, 0), yaw=46, lean=26, rh=(0.00, 0.74, 0.30), lh=(0.36, 1.14, -0.12))
FOUL = pose(VERA_STANCE, hip=(0.18, 0.56, 0), yaw=-24, twist=-12, lean=28, rh=(0.94, 0.70, 0.02), lh=(0.26, 1.10, -0.18), lf=(0.42, FLOOR, -0.14), rf=(-0.26, FLOOR + 0.04, 0.16))
HAYMAKER_BACK = pose(VERA_STANCE, hip=(-0.04, 0.78, 0), yaw=70, twist=22, lean=2, rh=(-0.42, 1.34, 0.46), lh=(0.44, 1.32, -0.16), re=(-0.5, 0, 1))
HAYMAKER = pose(VERA_STANCE, hip=(0.28, 0.78, 0), yaw=-48, twist=-24, lean=18, rh=(1.04, 1.34, -0.06), lh=(0.06, 1.20, -0.36), lf=(0.48, FLOOR, -0.14), rf=(-0.20, FLOOR + 0.07, 0.16), re=(0, 0.4, 1))
STEP_IN_BACK = pose(VERA_STANCE, hip=(0.10, 0.74, 0), yaw=16, lh=(0.24, 1.26, -0.14), lf=(0.42, 0.14, -0.12))
STEP_IN = pose(VERA_STANCE, hip=(0.26, 0.74, 0), yaw=62, lean=14, lh=(1.16, 1.22, 0.0), rh=(0.24, 1.34, 0.14), lf=(0.58, FLOOR, -0.12), rf=(-0.24, FLOOR + 0.03, 0.16))
GAZELLE_UP = pose(VERA_STANCE, hip=(0.08, 1.02, 0), yaw=-20, twist=-12, lean=10, lh=(0.08, 1.44, -0.38), rh=(0.28, 1.56, 0.10), lf=(0.28, 0.44, -0.12), rf=(-0.14, 0.40, 0.14), le=(0, 0, -1))
GAZELLE = pose(VERA_STANCE, hip=(0.22, 1.00, 0), yaw=68, twist=14, lean=10, lh=(0.88, 1.46, 0.05), rh=(0.20, 1.54, 0.14), lf=(0.44, 0.24, -0.10), rf=(-0.36, 0.36, 0.14), le=(0, 0.1, -1))
CORKSCREW = pose(LUNGE, hip=(0.30, 0.70, 0), rh=(1.24, 1.34, 0.0), lh=(0.22, 1.20, -0.22), lean=16)
SHORT_BACK = pose(CLINCH, hip=(0.02, 0.74, 0), yaw=40, lean=12, rh=(0.06, 0.92, 0.28))
SHORT = pose(CLINCH, hip=(0.18, 0.80, 0), yaw=-22, lean=6, rh=(0.66, 1.08, 0.04))
SHORT_UP = pose(CLINCH, hip=(0.20, 0.94, 0), yaw=-24, lean=-8, nod=-12, lh=(0.14, 1.20, -0.26), rh=(0.56, 1.72, 0.03))

# --- Nilo, capoeira: low, swaying, often upside down ---
NILO_STANCE = pose(STANCE, hip=(0, 0.71, 0), yaw=30, lean=20, twist=6, nod=-10, lh=(0.44, 1.10, 0.06), rh=(-0.06, 0.90, 0.42), lf=(0.32, FLOOR, -0.15), rf=(-0.50, FLOOR + 0.03, 0.20))
SLAP_BACK = pose(NILO_STANCE, hip=(0.08, 0.78, 0), yaw=54, twist=10, lean=8, rh=(0.02, 1.30, 0.46), lh=(0.36, 1.10, -0.16), re=(0, 0, 1))
SLAP = pose(NILO_STANCE, hip=(0.18, 0.82, 0), yaw=-30, twist=-16, lean=10, rh=(1.02, 1.42, 0.0), lh=(0.08, 1.02, -0.30), lf=(0.38, FLOOR, -0.14), rf=(-0.26, FLOOR + 0.03, 0.18), re=(0, 0.2, 1))
SLAP2_BACK = pose(NILO_STANCE, hip=(0.18, 0.80, 0), yaw=-26, twist=-18, lh=(0.24, 1.38, 0.20), rh=(0.40, 1.06, 0.14), lf=(0.38, FLOOR, -0.14), le=(0.2, 0.2, -1))
SLAP2 = pose(NILO_STANCE, hip=(0.22, 0.82, 0), yaw=60, twist=12, lean=8, lh=(1.02, 1.44, -0.02), rh=(-0.02, 1.02, 0.36), lf=(0.42, FLOOR, -0.13), le=(0, 0.3, -1))
CABECADA_BACK = pose(NILO_STANCE, hip=(0.04, 0.62, 0), yaw=6, lean=30, nod=-20, lh=(0.30, 0.94, -0.30), rh=(0.26, 0.92, 0.32))
CABECADA = pose(NILO_STANCE, hip=(0.28, 0.70, 0), yaw=2, lean=60, nod=6, lh=(0.24, 0.84, -0.42), rh=(0.20, 0.84, 0.42), lf=(0.46, FLOOR, -0.15), rf=(-0.42, FLOOR + 0.05, 0.18))
# the wheel kick: back to the opponent, both hands on the floor, the left heel comes round
WHEEL_STEP = pose(turned(NILO_STANCE, -120), hip=(0.14, 0.62, 0), lean=-30, lh=(-0.30, 0.44, 0.30), rh=(-0.36, 0.40, -0.10), rf=(0.24, FLOOR, 0.04), lf=(-0.10, 0.12, -0.44), pivot=-110, pivot2=-130)
WHEEL_BACK = pose(turned(NILO_STANCE, -200), hip=(0.16, 0.62, 0), lean=-88, nod=30, lh=(-0.42, 0.10, 0.20), rh=(-0.40, 0.10, -0.18), rf=(0.18, FLOOR, 0.02), lf=(0.40, 0.62, -0.62), pivot=-190, pivot2=-210)
WHEEL = pose(turned(NILO_STANCE, -272), hip=(0.20, 0.65, 0), lean=-92, nod=34, lh=(-0.38, 0.10, 0.18), rh=(-0.34, 0.10, -0.20), rf=(0.16, FLOOR, 0.02), lf=(1.02, 1.08, 0.0), pivot=-270, pivot2=-260)
WHEEL_LOW = pose(WHEEL, hip=(0.16, 0.50, 0), lean=-74, lf=(0.98, 0.32, 0.0))
WHEEL_THROUGH = pose(turned(NILO_STANCE, -318), hip=(0.10, 0.66, 0), lean=-40, lh=(-0.36, 0.36, -0.10), rh=(-0.30, 0.40, 0.24), rf=(0.02, FLOOR, 0.10), lf=(0.60, 0.50, 0.42), pivot=-320, pivot2=-320)
WHEEL_END = pose(NILO_STANCE, yaw=30 - 360, pivot=-360, pivot2=-360)
RASTEIRA_ROUND = pose(SWEEP_ROUND, hip=(0.05, 0.34, -0.02), lean=-14, rh=(-0.42, 0.09, 0.24), lh=(0.10, 0.70, -0.40))
RASTEIRA = pose(SWEEP, hip=(0.10, 0.33, -0.02), lean=-26, rh=(-0.44, 0.09, 0.20), lh=(0.00, 0.72, -0.40))
# forwards over the hands, the heels come down on the opponent
ROLL_DIVE = pose(NILO_STANCE, hip=(0.12, 0.76, 0), yaw=0, twist=0, lean=20, nod=30, pitch=62, lh=(0.40, 1.42, -0.18), rh=(0.40, 1.42, 0.18), lf=(0.06, 0.02, -0.12), rf=(0.10, 0.12, 0.14))
ROLL_OVER = pose(NILO_STANCE, hip=(0.22, 1.02, 0), yaw=0, twist=0, lean=0, nod=-10, pitch=162, lh=(0.22, 2.00, -0.20), rh=(0.22, 2.00, 0.20), lf=(0.34, 0.24, -0.16), rf=(0.10, 0.18, 0.16))
ROLL_HIT = pose(NILO_STANCE, hip=(0.30, 0.94, 0), yaw=0, twist=0, lean=-10, nod=-10, pitch=234, lh=(0.12, 1.88, -0.24), rh=(0.12, 1.88, 0.24), lf=(0.50, 0.24, -0.12), rf=(0.30, 0.08, 0.12))
ROLL_DOWN = pose(NILO_STANCE, hip=(0.26, 0.56, 0), yaw=0, twist=0, lean=24, pitch=316, lh=(0.36, 0.80, -0.36), rh=(0.36, 0.80, 0.36), lf=(0.62, 0.20, -0.16), rf=(0.54, 0.10, 0.16))
ROLL_END = pose(NILO_STANCE, hip=(0.02, 0.52, 0), pitch=360)
# backwards through the air, the foot leaves upwards in front
FLIP_UP = pose(NILO_STANCE, hip=(0.08, 0.98, 0), yaw=0, twist=0, lean=-6, nod=-16, pitch=-12, lh=(0.30, 1.72, -0.26), rh=(0.30, 1.72, 0.26), lf=(0.20, 0.30, -0.13), rf=(0.40, 0.58, 0.12))
FLIP = pose(NILO_STANCE, hip=(0.16, 1.14, 0), yaw=0, twist=0, lean=-14, nod=-20, pitch=-42, lh=(0.10, 1.90, -0.32), rh=(0.10, 1.90, 0.32), lf=(0.42, 0.50, -0.12), rf=(0.96, 0.92, 0.06))
FLIP_OVER = pose(NILO_STANCE, hip=(-0.06, 1.22, 0), yaw=0, twist=0, lean=0, nod=-10, pitch=-176, lh=(-0.10, 2.08, -0.26), rh=(-0.10, 2.08, 0.26), lf=(0.26, 0.60, -0.14), rf=(0.40, 0.70, 0.14))
FLIP_DOWN = pose(NILO_STANCE, hip=(-0.10, 0.86, 0), yaw=0, twist=0, lean=20, pitch=-318, lh=(0.30, 1.20, -0.40), rh=(0.30, 1.20, 0.40), lf=(0.06, 0.16, -0.14), rf=(-0.04, 0.16, 0.16))
FLIP_END = pose(NILO_STANCE, hip=(-0.04, 0.50, 0), pitch=-360)
# the throw: down on the back, feet into the belly, and over
SIT_BACK = pose(HOLD, hip=(-0.06, 0.34, 0), yaw=0, lean=6, pitch=-34, lh=(0.52, 0.72, -0.16), rh=(0.52, 0.72, 0.16), lf=(0.56, 0.16, -0.12), rf=(0.58, 0.36, 0.12))
FEET_UP = pose(LYING, hip=(-0.10, 0.17, 0), lh=(0.52, 0.52, -0.18), rh=(0.52, 0.52, 0.18), lf=(0.46, 0.10, -0.12), rf=(0.46, 0.10, 0.12))
FEET_OUT = pose(FEET_UP, lh=(0.44, 0.76, -0.22), rh=(0.44, 0.76, 0.22), lf=(0.70, 0.34, -0.12), rf=(0.70, 0.34, 0.12))

# --- Madam Wen, old kung fu: upright, open hands, one light foot in front ---
WEN_STANCE = pose(STANCE, hip=(-0.06, 0.82, 0), yaw=46, lean=0, twist=-10, nod=2, lh=(0.50, 1.28, -0.02), rh=(0.24, 1.04, 0.10), lf=(0.24, FLOOR + 0.03, -0.07), rf=(-0.22, FLOOR, 0.14))
WEN_PALM_BACK = pose(WEN_STANCE, yaw=30, lh=(0.28, 1.24, -0.10))
WEN_PALM = pose(WEN_STANCE, hip=(0.08, 0.82, 0), yaw=64, lean=6, lh=(1.03, 1.40, 0.0), rh=(0.16, 1.02, 0.16), lf=(0.36, FLOOR, -0.10))
WEN_PALM2_BACK = pose(WEN_PALM, yaw=48, rh=(0.10, 1.14, 0.18), lh=(0.60, 1.30, -0.04))
WEN_PALM2 = pose(WEN_STANCE, hip=(0.14, 0.81, 0), yaw=-20, twist=-12, lean=8, rh=(1.10, 1.40, 0.0), lh=(0.26, 1.04, -0.16), lf=(0.38, FLOOR, -0.11))
DOUBLE_BACK = pose(WEN_STANCE, hip=(0.02, 0.70, 0), yaw=12, twist=0, lean=10, lh=(0.14, 1.00, -0.24), rh=(0.14, 1.00, 0.24), lf=(0.36, FLOOR, -0.13))
DOUBLE = pose(WEN_STANCE, hip=(0.26, 0.76, 0), yaw=2, twist=0, lean=14, lh=(0.98, 1.24, -0.11), rh=(0.98, 1.24, 0.11), lf=(0.50, FLOOR, -0.14), rf=(-0.30, FLOOR + 0.02, 0.16))
SPEAR_BACK = pose(WEN_STANCE, hip=(0.06, 0.72, 0), yaw=16, lh=(0.16, 1.10, -0.10), rh=(0.34, 1.20, 0.04), lf=(0.42, 0.14, -0.10))
SPEAR = pose(WEN_STANCE, hip=(0.26, 0.70, 0), yaw=70, lean=16, lh=(1.20, 1.26, 0.0), rh=(0.02, 1.22, 0.30), lf=(0.60, FLOOR, -0.10), rf=(-0.30, FLOOR, 0.16))
CRANE_LIFT = pose(WEN_STANCE, hip=(0.08, 0.90, -0.03), yaw=8, twist=0, lean=-4, lh=(0.22, 1.72, -0.52), rh=(0.18, 1.72, 0.52), lf=(0.18, FLOOR, -0.10), rf=(0.36, 0.78, 0.10), pivot=-16)
CRANE = pose(CRANE_LIFT, hip=(0.16, 0.92, -0.03), yaw=-10, lean=-18, lh=(0.02, 1.62, -0.56), rh=(-0.06, 1.60, 0.54), lf=(0.14, FLOOR, -0.09), rf=(0.98, 1.44, 0.03), pivot=-30)
CUT_LIFT = pose(WEN_STANCE, hip=(0.08, 0.76, -0.03), yaw=10, lean=6, lf=(0.20, FLOOR, -0.11), rf=(0.24, 0.34, 0.16), pivot=-24)
CUT = pose(WEN_STANCE, hip=(0.14, 0.76, -0.03), yaw=-34, lean=-12, lh=(0.40, 1.18, -0.18), rh=(0.08, 1.06, 0.22), lf=(0.14, FLOOR, -0.10), rf=(0.98, 0.32, 0.03), pivot=-60)
PHOENIX_BACK = pose(WEN_STANCE, hip=(0.04, 0.56, 0), yaw=8, twist=0, lean=22, lh=(0.24, 0.70, -0.14), rh=(0.24, 0.70, 0.14), lf=(0.34, FLOOR, -0.13))
PHOENIX = pose(WEN_STANCE, hip=(0.22, 0.92, 0), yaw=0, twist=0, lean=-4, nod=-14, lh=(0.62, 1.70, -0.09), rh=(0.62, 1.70, 0.09), lf=(0.42, FLOOR, -0.12), rf=(-0.12, FLOOR + 0.06, 0.14))
TIGER_UP = pose(WEN_STANCE, hip=(0.08, 1.06, 0), yaw=8, twist=0, lean=14, lh=(0.24, 1.60, -0.24), rh=(0.24, 1.60, 0.24), lf=(0.26, 0.56, -0.13), rf=(0.02, 0.50, 0.14))
TIGER = pose(WEN_STANCE, hip=(0.22, 1.04, 0), yaw=0, twist=0, lean=30, lh=(1.02, 1.32, -0.12), rh=(1.02, 1.32, 0.12), lf=(0.20, 0.42, -0.12), rf=(-0.34, 0.48, 0.14))
TURN_AWAY = pose(HOLD, hip=(0.02, 0.70, 0), yaw=-10, lean=20, lh=(0.62, 1.02, -0.12), rh=(0.60, 1.00, 0.14))
TURN_END = pose(HOLD, hip=(0.10, 0.62, 0), yaw=-20, lean=34, lh=(0.62, 0.66, -0.10), rh=(0.58, 0.62, 0.14))


def mirrored(base: tuple) -> tuple:
    """Left and right exchanged."""
    values = {name: -base[PLACES[name]][0] for name in ("yaw", "tilt", "twist")}
    for name, other in (("lh", "rh"), ("rh", "lh"), ("lf", "rf"), ("rf", "lf"), ("le", "re"), ("re", "le")):
        x, y, z = base[PLACES[other]]
        values[name] = (x, y, -z)
    x, y, z = base[PLACES["hip"]]
    return pose(base, hip=(x, y, -z), **values)


# --- talking, in the panels of the comic ---
TALK = pose(READY, yaw=10, lh=(0.16, 0.90, -0.27), rh=(0.40, 1.12, 0.24))
TALK_MORE = pose(TALK, yaw=4, lean=4, rh=(0.46, 1.24, 0.14))
RAGE = pose(READY, yaw=-12, lean=13, nod=6, lh=(0.12, 0.86, -0.32), rh=(0.40, 1.36, 0.12), re=(0.2, -1, 0.5))
RAGE_MORE = pose(RAGE, lean=17, rh=(0.34, 1.50, 0.14))
POINT = pose(READY, yaw=-26, lean=7, lh=(0.08, 0.92, -0.27), rh=(0.66, 1.36, 0.06), re=(0, -1, 0.3))
FOLDED = pose(READY, yaw=4, lean=-4, nod=-6, lh=(0.25, 1.17, 0.13), rh=(0.29, 1.10, -0.14), le=(-0.1, -1, -0.8), re=(-0.1, -1, 0.8))
SHRUG = pose(READY, lean=-3, nod=-2, lh=(0.26, 1.20, -0.44), rh=(0.26, 1.20, 0.44), le=(-0.2, -1, -0.2), re=(-0.2, -1, 0.2))
LAUGH = pose(READY, hip=(0, 0.88, 0), lean=-13, nod=-16, lh=(0.20, 1.04, -0.10), rh=(0.22, 1.10, 0.10), le=(-0.3, -0.6, -1), re=(-0.3, -0.6, 1))
LAUGH_MORE = pose(LAUGH, lean=-7, nod=-10)
SORRY = pose(READY, hip=(-0.02, 0.84, 0), yaw=8, lean=20, nod=24, lh=(0.24, 0.78, -0.20), rh=(0.20, 1.02, -0.06))
KNEEL = pose(CROUCH, hip=(-0.10, 0.46, 0), yaw=6, lean=26, nod=22, lh=(0.30, 0.55, -0.16), rh=(0.16, 0.50, 0.26), lf=(0.26, FLOOR, -0.14), rf=(-0.42, FLOOR, 0.14))
