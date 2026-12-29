"""Everything the fighters can do. All times are frames, sixty to a second."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from . import poses as p
from .skeleton import Pose


class Level(Enum):
    HIGH = "high"       # goes over whoever crouches
    MID = "mid"         # cannot be guarded crouching
    LOW = "low"         # cannot be guarded standing
    GROUND = "ground"   # only for somebody who lies there
    THROW = "throw"     # cannot be guarded at all


@dataclass(frozen=True)
class Move:
    key: str
    name: str
    back: Pose                   # drawing back
    strike: Pose                 # held while the move can hit
    startup: int                 # frames before it can hit
    active: int
    recovery: int
    tip: str                     # the joint that hits
    level: Level
    damage: int
    on_hit: int = 4              # who can move first afterwards, and by how many frames
    on_guard: int = -4
    push: float = 1.8            # metres per second
    lift: float = 0.0            # throws into the air
    falls: bool = False          # knocks down
    step: float = 0.0            # metres forward until it hits
    before: tuple[tuple[float, Pose], ...] = ()    # poses on the way to the hit, 0 to 1
    after: tuple[tuple[float, Pose], ...] = ()     # and on the way back
    ends_low: bool = False
    ends_down: bool = False      # the attacker lies on the ground afterwards
    is_heavy: bool = False
    follow: dict[str, str] = field(default_factory=dict)    # button, or direction and button -> next move of a combination

    @property
    def total(self) -> int:
        return self.startup + self.active + self.recovery

    @property
    def guard_frames(self) -> int:
        """The same as on_guard, with the time to get up again."""
        return self.on_guard - (46 if self.ends_down else 0)


HIGH, MID, LOW, GROUND, THROW = Level
ROUND = dict(before=((0.36, p.KICK_LIFT), (0.70, p.KICK_BACK)), after=((0.12, p.KICK_THROUGH), (0.36, p.KICK_FOLD), (0.68, p.KICK_DOWN)))
STRAIGHT_OUT = dict(before=((0.36, p.SIDE_LIFT), (0.68, p.SIDE_BACK)), after=((0.12, p.SIDE), (0.38, p.SIDE_BACK), (0.70, p.SIDE_DOWN)))
AROUND = dict(before=((0.46, p.SWEEP_BACK), (0.78, p.SWEEP_ROUND)), after=((0.18, p.SWEEP_THROUGH), (0.55, p.SWEEP_FOLD)))
MOVES = {move.key: move for move in (
    Move("jab", "Jab", p.JAB_BACK, p.JAB, 9, 2, 13, "left hand", HIGH, 8, 4, 1, 1.5, step=0.10, follow={"P": "straight", "K": "kick2"}),
    Move("straight", "Straight", p.STRAIGHT_BACK, p.STRAIGHT, 9, 2, 15, "right hand", HIGH, 9, 4, -1, 1.6, step=0.16, follow={"P": "hook", "K": "kick2"}),
    Move("hook", "Body hook", p.HOOK_BACK, p.HOOK, 11, 3, 20, "left hand", MID, 13, 4, -8, 2.6, step=0.18, is_heavy=True),
    Move("kick2", "Finishing kick", p.KICK_BACK, p.KICK, 13, 3, 24, "right foot", HIGH, 20, 0, -9, 3.4, 2.6, True, 0.12, **ROUND, is_heavy=True),
    Move("kick", "Roundhouse", p.KICK_BACK, p.KICK, 14, 3, 22, "right foot", HIGH, 20, 6, -5, 2.8, step=0.12, **ROUND, is_heavy=True),
    Move("elbow", "Elbow", p.ELBOW_BACK, p.ELBOW, 13, 3, 18, "left elbow", MID, 15, 6, -4, 2.4, step=0.55, is_heavy=True, follow={"P": "reverse"}),
    Move("side", "Side kick", p.SIDE_BACK, p.SIDE, 17, 3, 22, "right foot", MID, 21, 2, -7, 4.6, 1.8, True, 0.30, **STRAIGHT_OUT, is_heavy=True),
    Move("low_punch", "Low punch", p.LOW_PUNCH_BACK, p.LOW_PUNCH, 11, 2, 13, "left hand", LOW, 6, 3, -4, 1.4, step=0.08, ends_low=True),
    Move("sweep", "Sweep", p.SWEEP_BACK, p.SWEEP, 21, 4, 27, "right foot", LOW, 14, 0, -15, 1.4, 1.9, True, 0.12, **AROUND, ends_low=True, is_heavy=True),
    Move("upper", "Uppercut", p.UPPER_BACK, p.UPPER, 16, 3, 27, "right hand", MID, 17, 0, -14, 1.1, 5.4, True, 0.52, is_heavy=True),
    Move("stamp", "Ground punch", p.STAMP_BACK, p.STAMP, 20, 3, 22, "right hand", GROUND, 10, 0, 0, 0.4, step=0.40, ends_low=True, is_heavy=True),
    Move("air_kick", "Flying kick", p.JUMP, p.AIR_KICK, 6, 12, 8, "right foot", MID, 19, 0, -8, 3.4, 2.4, True, is_heavy=True),
    Move("air_punch", "Diving punch", p.JUMP, p.AIR_PUNCH, 6, 12, 8, "right hand", MID, 13, 8, -4, 2.0),
    Move("throw", "Overhead throw", p.GRAB, p.GRAB, 8, 2, 24, "right hand", THROW, 34),
    Move("reverse", "Reverse punch", p.REVERSE_BACK, p.REVERSE, 12, 3, 20, "right hand", MID, 14, 6, -9, 2.6, step=0.26, is_heavy=True),
    Move("palm", "Rising palm", p.PALM_BACK, p.PALM, 13, 3, 17, "right hand", MID, 12, 5, -5, 1.6, step=0.28, follow={"P": "backfist"}),
    Move("backfist", "Backfist", p.BACKFIST_BACK, p.BACKFIST, 11, 3, 20, "left hand", HIGH, 15, 5, -6, 2.4, step=0.26, is_heavy=True),
    Move("snap", "Front snap kick", p.SNAP_LIFT, p.SNAP, 14, 3, 20, "right foot", MID, 13, 5, -7, 1.6, step=0.16,
         before=((0.62, p.SNAP_LIFT),), after=((0.12, p.SNAP), (0.40, p.SNAP_LIFT), (0.70, p.KICK_DOWN)), follow={"K": "snap2"}),
    Move("snap2", "Second kick, high", p.KICK_BACK, p.KICK, 13, 3, 24, "right foot", HIGH, 17, 0, -11, 3.2, 2.4, True, 0.30,
         ((0.60, p.KICK_BACK),), ROUND["after"], is_heavy=True),
    Move("lunge", "Lunging punch", p.LUNGE_BACK, p.LUNGE, 16, 3, 24, "right hand", MID, 23, 0, -10, 4.2, 1.8, True, 1.25, is_heavy=True),
    Move("leap", "Leaping side kick", p.LEAP_UP, p.LEAP, 19, 4, 25, "right foot", MID, 25, 0, -13, 4.4, 2.0, True, 1.45,
         ((0.30, p.SQUAT), (0.68, p.LEAP_UP)), ((0.16, p.LEAP), (0.50, p.SQUAT)), is_heavy=True),
    # Mara
    Move("m_body", "Body blow", p.BODY_BACK, p.BODY, 12, 2, 15, "left hand", MID, 10, 5, -3, 1.3, step=0.26, follow={"P": "m_over"}),
    Move("m_over", "Overhand", p.OVERHAND_BACK, p.OVERHAND, 12, 3, 20, "right hand", MID, 15, 5, -8, 2.4, step=0.24, is_heavy=True),
    Move("m_mid", "Body kick", p.KICK_BACK, p.BODY_KICK, 13, 3, 19, "right foot", MID, 13, 5, -6, 1.5, step=0.18, **ROUND, follow={"K": "m_high"}),
    Move("m_push", "Push kick", p.PUSH_LIFT, p.PUSH, 13, 3, 20, "right foot", MID, 12, 6, -8, 1.4, step=0.24,
         before=((0.60, p.PUSH_LIFT),), after=((0.14, p.PUSH), (0.44, p.PUSH_LIFT)), follow={"K": "m_spin"}),
    Move("m_super", "Superman punch", p.FLY_UP, p.SUPERMAN, 17, 3, 23, "right hand", MID, 21, 0, -9, 3.6, 1.8, True, 1.35,
         ((0.25, p.SQUAT), (0.66, p.FLY_UP)), ((0.16, p.SUPERMAN), (0.52, p.SQUAT)), is_heavy=True),
    Move("m_flyknee", "Flying knee", p.FLY_UP, p.FLYING_KNEE, 16, 5, 25, "right knee", MID, 22, 0, -12, 2.2, 3.2, True, 1.50,
         ((0.28, p.SQUAT), (0.64, p.FLY_UP)), ((0.20, p.FLYING_KNEE), (0.54, p.SQUAT)), is_heavy=True),
    Move("m_jab", "Jab", p.JAB_BACK, p.JAB, 8, 2, 12, "left hand", HIGH, 7, 4, 1, 1.4, step=0.12, follow={"P": "m_cross", "K": "m_high", "f+K": "m_push"}),
    Move("m_cross", "Cross", p.STRAIGHT_BACK, p.STRAIGHT, 9, 2, 14, "right hand", HIGH, 8, 4, -1, 1.5, step=0.18, follow={"K": "m_high"}),
    Move("m_high", "High kick", p.KICK_BACK, p.KICK, 12, 3, 22, "right foot", HIGH, 18, 0, -8, 3.2, 2.6, True, 0.20, **ROUND, is_heavy=True),
    Move("m_kick", "Fast roundhouse", p.KICK_BACK, p.KICK, 12, 3, 20, "right foot", HIGH, 16, 5, -4, 1.8, step=0.16, **ROUND, is_heavy=True, follow={"K": "m_spin"}),
    Move("m_spin", "Spinning heel kick", p.SPIN_BACK, p.SPIN, 17, 3, 26, "left foot", MID, 22, 0, -11, 3.6, 2.4, True, 0.42,
         ((0.40, p.SPIN_STEP), (0.72, p.SPIN_BACK)), ((0.12, p.SPIN), (0.52, p.SPIN_DOWN), (0.86, p.SPIN_END)), is_heavy=True),
    Move("m_elbow", "Elbow", p.ELBOW_BACK, p.ELBOW, 12, 3, 17, "left elbow", MID, 13, 6, -4, 2.2, step=0.60, is_heavy=True),
    Move("m_axe", "Axe kick", p.AXE_UP, p.AXE, 21, 4, 22, "right foot", MID, 23, 0, -8, 1.0, 1.8, True, 0.40,
         ((0.30, p.KICK_LIFT), (0.72, p.AXE_UP)), ((0.26, p.AXE_DOWN), (0.55, p.KICK_DOWN)), is_heavy=True),
    Move("m_low", "Low kick", p.LOW_KICK_BACK, p.LOW_KICK, 14, 3, 18, "right foot", LOW, 10, 3, -7, 1.2, step=0.14,
         before=((0.55, p.LOW_KICK_BACK),), after=((0.14, p.LOW_KICK), (0.48, p.LOW_KICK_BACK))),
    Move("m_knee", "Rising knee", p.KNEE_BACK, p.KNEE, 15, 4, 25, "right knee", MID, 16, 0, -13, 1.0, 5.2, True, 0.80, is_heavy=True),
    Move("m_clinch", "Clinch and knees", p.GRAB, p.GRAB, 8, 2, 24, "right hand", THROW, 30),
    # Bruno
    Move("b_gut", "Gut punch", p.GUT_BACK, p.GUT, 14, 3, 17, "right hand", MID, 13, 6, -5, 1.4, step=0.30, follow={"P": "b_hammer"}),
    Move("b_hammer", "Double hammer", p.HAMMER_BACK, p.HAMMER, 15, 3, 25, "right hand", MID, 19, 0, -12, 1.6, 1.5, True, 0.34, is_heavy=True),
    Move("b_knee", "Knee lift", p.LIFT_KNEE_BACK, p.LIFT_KNEE, 15, 3, 21, "right knee", MID, 17, 6, -8, 2.0, step=0.55, is_heavy=True),
    Move("b_rush", "Bull rush", p.RUSH_BACK, p.RUSH, 18, 6, 27, "head", MID, 25, 0, -14, 5.2, 1.7, True, 1.60, is_heavy=True),
    Move("b_runboot", "Running big boot", p.BOOT_LIFT, p.BOOT, 20, 4, 26, "right foot", MID, 24, 0, -12, 4.6, 2.0, True, 1.35,
         ((0.62, p.BOOT_LIFT),), ((0.16, p.BOOT), (0.50, p.BOOT_LIFT)), is_heavy=True),
    Move("b_chop", "Chop", p.CHOP_BACK, p.CHOP, 11, 3, 15, "left hand", HIGH, 11, 4, -1, 1.5, step=0.12, follow={"P": "b_chop2"}),
    Move("b_chop2", "Overhand chop", p.CHOP2_BACK, p.CHOP2, 12, 3, 17, "right hand", HIGH, 13, 5, -3, 1.6, step=0.20, is_heavy=True, follow={"P": "b_head", "f+P": "b_charge"}),
    Move("b_head", "Headbutt", p.HEAD_BACK, p.HEAD_HIT, 14, 3, 24, "head", MID, 18, 0, -10, 2.8, 2.0, True, 0.42, is_heavy=True),
    Move("b_boot", "Big boot", p.BOOT_LIFT, p.BOOT, 17, 3, 23, "right foot", MID, 20, 2, -9, 4.0, step=0.16,
         before=((0.60, p.BOOT_LIFT),), after=((0.16, p.BOOT), (0.50, p.BOOT_LIFT)), is_heavy=True),
    Move("b_charge", "Shoulder charge", p.CHARGE_BACK, p.CHARGE, 17, 5, 23, "left shoulder", MID, 22, 0, -9, 5.0, 1.8, True, 0.95, is_heavy=True),
    Move("b_drop", "Dropkick", p.DROP_TUCK, p.DROP, 20, 5, 30, "right foot", MID, 22, 0, -20, 5.2, 2.0, True, 0.75,
         ((0.35, p.SQUAT), (0.72, p.DROP_TUCK)), ((0.18, p.DROP), (0.58, p.LYING)), ends_down=True, is_heavy=True),
    Move("b_lariat", "Lariat", p.LARIAT_BACK, p.LARIAT, 17, 4, 25, "right hand", MID, 25, 0, -12, 1.4, 3.6, True, 0.60, is_heavy=True),
    Move("b_suplex", "Suplex", p.GRAB, p.GRAB, 8, 2, 24, "right hand", THROW, 38),
    Move("b_swing", "Giant swing", p.GRAB, p.GRAB, 9, 2, 26, "right hand", THROW, 46),
    # Vera
    Move("v_jab", "Jab", p.JAB_BACK, p.JAB, 8, 2, 11, "left hand", HIGH, 7, 5, 2, 1.3, step=0.14, follow={"P": "v_cross", "K": "v_right"}),
    Move("v_cross", "Cross", p.STRAIGHT_BACK, p.STRAIGHT, 9, 2, 14, "right hand", HIGH, 8, 5, 0, 1.4, step=0.18, follow={"P": "v_left", "K": "v_shovel"}),
    Move("v_left", "Left hook", p.LEFT_HOOK_BACK, p.LEFT_HOOK, 11, 3, 18, "left hand", HIGH, 12, 5, -5, 2.0, step=0.18, is_heavy=True, follow={"P": "v_finish"}),
    Move("v_finish", "Finishing right", p.RIGHT_HOOK_BACK, p.RIGHT_HOOK, 13, 3, 24, "right hand", HIGH, 17, 0, -10, 3.4, 2.2, True, 0.24, is_heavy=True),
    Move("v_right", "Right hook", p.RIGHT_HOOK_BACK, p.RIGHT_HOOK, 13, 3, 19, "right hand", HIGH, 16, 6, -4, 2.2, step=0.24, is_heavy=True, follow={"K": "v_liver"}),
    Move("v_liver", "Liver blow", p.BODY_BACK, p.BODY, 13, 3, 22, "left hand", MID, 16, 8, -9, 1.6, step=0.24, is_heavy=True),
    Move("v_step", "Straight to the body", p.STEP_IN_BACK, p.STEP_IN, 13, 3, 17, "left hand", MID, 14, 5, -4, 2.0, step=0.60, follow={"P": "v_shovel"}),
    Move("v_hay", "Haymaker", p.HAYMAKER_BACK, p.HAYMAKER, 22, 4, 25, "right hand", MID, 27, 0, -11, 4.4, 2.4, True, 0.55, is_heavy=True),
    Move("v_foul", "Below the belt", p.FOUL_BACK, p.FOUL, 16, 3, 20, "right hand", LOW, 13, 5, -10, 1.0, step=0.24, is_heavy=True),
    Move("v_body", "Body jab", p.BODY_BACK, p.BODY, 11, 2, 15, "left hand", MID, 9, 5, -2, 1.2, step=0.24, follow={"P": "v_shovel", "K": "v_right"}),
    Move("v_shovel", "Shovel hook", p.SHOVEL_BACK, p.SHOVEL, 12, 3, 22, "right hand", MID, 15, 5, -8, 2.2, step=0.24, is_heavy=True),
    Move("v_solar", "Solar plexus", p.GUT_BACK, p.REVERSE, 15, 3, 20, "right hand", MID, 17, 8, -7, 1.6, step=0.34, is_heavy=True, follow={"K": "v_left2"}),
    Move("v_left2", "Hook upstairs", p.LEFT_HOOK_BACK, p.LEFT_HOOK, 12, 3, 23, "left hand", HIGH, 15, 0, -10, 3.0, 2.2, True, 0.22, is_heavy=True),
    Move("v_upper", "Uppercut", p.UPPER_BACK, p.UPPER, 14, 3, 27, "right hand", MID, 17, 0, -14, 1.0, 5.3, True, 0.52, is_heavy=True),
    Move("v_gazelle", "Gazelle hook", p.GAZELLE_UP, p.GAZELLE, 16, 3, 23, "left hand", MID, 22, 0, -9, 3.4, 2.0, True, 1.40,
         ((0.25, p.SQUAT), (0.66, p.GAZELLE_UP)), ((0.16, p.GAZELLE), (0.52, p.SQUAT)), is_heavy=True),
    Move("v_screw", "Corkscrew", p.LUNGE_BACK, p.CORKSCREW, 18, 3, 24, "right hand", MID, 25, 0, -12, 4.8, 1.8, True, 1.30, is_heavy=True),
    Move("v_dirty", "Dirty clinch", p.GRAB, p.GRAB, 8, 2, 24, "right hand", THROW, 32),
    # Nilo
    Move("n_slap", "Slap", p.SLAP_BACK, p.SLAP, 10, 2, 14, "right hand", HIGH, 8, 4, 0, 1.4, step=0.16, follow={"P": "n_back", "K": "n_armada"}),
    Move("n_back", "Back of the hand", p.SLAP2_BACK, p.SLAP2, 10, 3, 17, "left hand", HIGH, 9, 4, -3, 1.6, step=0.16, follow={"K": "n_wheel2"}),
    Move("n_kick", "Hammer kick", p.KICK_BACK, p.KICK, 13, 3, 21, "right foot", HIGH, 17, 5, -5, 2.0, step=0.18, **ROUND, is_heavy=True, follow={"K": "n_armada"}),
    Move("n_armada", "Armada", p.SPIN_BACK, p.SPIN, 17, 3, 27, "left foot", MID, 20, 0, -12, 3.4, 2.4, True, 0.42,
         ((0.40, p.SPIN_STEP), (0.72, p.SPIN_BACK)), ((0.12, p.SPIN), (0.52, p.SPIN_DOWN), (0.86, p.WHEEL_END)), is_heavy=True),
    Move("n_elbow", "Elbow", p.ELBOW_BACK, p.ELBOW, 13, 3, 18, "left elbow", MID, 13, 6, -4, 2.2, step=0.58, is_heavy=True),
    Move("n_wheel", "Wheel kick", p.WHEEL_BACK, p.WHEEL, 20, 4, 24, "left foot", MID, 23, 0, -9, 3.0, 2.6, True, 0.34,
         ((0.40, p.WHEEL_STEP), (0.74, p.WHEEL_BACK)), ((0.14, p.WHEEL), (0.50, p.WHEEL_THROUGH), (0.86, p.WHEEL_END)), is_heavy=True),
    Move("n_wheel2", "Wheel kick, second", p.WHEEL_BACK, p.WHEEL, 18, 4, 26, "left foot", MID, 20, 0, -12, 3.0, 2.4, True, 0.44,
         ((0.40, p.WHEEL_STEP), (0.74, p.WHEEL_BACK)), ((0.14, p.WHEEL), (0.50, p.WHEEL_THROUGH), (0.86, p.WHEEL_END)), is_heavy=True),
    Move("n_sweep", "Low sweep", p.SWEEP_BACK, p.RASTEIRA, 17, 4, 24, "right foot", LOW, 11, 3, -12, 1.2, step=0.16,
         before=((0.44, p.SWEEP_BACK), (0.76, p.RASTEIRA_ROUND)), after=((0.18, p.RASTEIRA), (0.55, p.SWEEP_FOLD)), ends_low=True, follow={"K": "n_lowwheel"}),
    Move("n_lowwheel", "Low wheel", p.WHEEL_BACK, p.WHEEL_LOW, 18, 4, 28, "left foot", LOW, 14, 0, -16, 1.4, 2.0, True, 0.30,
         ((0.40, p.WHEEL_STEP), (0.74, p.WHEEL_BACK)), ((0.14, p.WHEEL_LOW), (0.50, p.WHEEL_THROUGH), (0.86, p.WHEEL_END)), is_heavy=True),
    Move("n_head", "Headbutt", p.CABECADA_BACK, p.CABECADA, 13, 3, 19, "head", MID, 14, 6, -6, 2.4, step=0.44, is_heavy=True, follow={"P": "n_back"}),
    Move("n_push", "Blessing", p.PUSH_LIFT, p.PUSH, 14, 3, 20, "right foot", MID, 14, 4, -7, 3.2, step=0.22,
         before=((0.60, p.PUSH_LIFT),), after=((0.14, p.PUSH), (0.44, p.PUSH_LIFT)), follow={"K": "n_armada"}),
    Move("n_upper", "Rising elbow", p.UPPER_BACK, p.UPPER, 16, 3, 27, "right hand", MID, 15, 0, -14, 1.0, 5.0, True, 0.50, is_heavy=True),
    Move("n_flip", "Flip kick", p.FLIP_UP, p.FLIP, 16, 4, 34, "right foot", MID, 21, 0, -20, 1.2, 5.0, True, 0.36,
         ((0.40, p.SQUAT), (0.72, p.FLIP_UP)), ((0.34, p.FLIP_OVER), (0.62, p.FLIP_DOWN), (0.80, p.FLIP_END)), is_heavy=True),
    Move("n_dive", "Diving headbutt", p.CABECADA_BACK, p.CABECADA, 17, 5, 25, "head", MID, 21, 0, -12, 4.2, 1.8, True, 1.40, is_heavy=True),
    Move("n_roll", "Rolling heels", p.ROLL_OVER, p.ROLL_HIT, 24, 5, 28, "right foot", MID, 27, 0, -13, 2.4, 2.0, True, 1.15,
         ((0.26, p.ROLL_DIVE), (0.66, p.ROLL_OVER)), ((0.34, p.ROLL_DOWN), (0.66, p.ROLL_END)), is_heavy=True),
    Move("n_monkey", "Over the feet", p.GRAB, p.GRAB, 8, 2, 24, "right hand", THROW, 33),
    # Madam Wen
    Move("w_palm", "Palm", p.WEN_PALM_BACK, p.WEN_PALM, 9, 2, 13, "left hand", HIGH, 7, 4, 1, 1.4, step=0.12, follow={"P": "w_palm2", "K": "w_crane2"}),
    Move("w_palm2", "Second palm", p.WEN_PALM2_BACK, p.WEN_PALM2, 9, 2, 15, "right hand", HIGH, 8, 4, -1, 1.5, step=0.16, follow={"P": "w_double", "K": "w_cut"}),
    Move("w_double", "Double palm", p.DOUBLE_BACK, p.DOUBLE, 13, 3, 23, "right hand", MID, 16, 0, -8, 5.4, 1.6, True, 0.30, is_heavy=True),
    Move("w_crane", "Crane kick", p.CRANE_LIFT, p.CRANE, 13, 3, 21, "right foot", HIGH, 18, 5, -5, 2.4, step=0.16,
         before=((0.62, p.CRANE_LIFT),), after=((0.14, p.CRANE), (0.44, p.CRANE_LIFT)), is_heavy=True),
    Move("w_crane2", "Crane kick, second", p.CRANE_LIFT, p.CRANE, 13, 3, 24, "right foot", HIGH, 17, 0, -9, 3.0, 2.4, True, 0.22,
         ((0.62, p.CRANE_LIFT),), ((0.14, p.CRANE), (0.44, p.CRANE_LIFT)), is_heavy=True),
    Move("w_spear", "Spear hand", p.SPEAR_BACK, p.SPEAR, 13, 3, 18, "left hand", MID, 14, 5, -5, 1.8, step=0.62, follow={"P": "w_double"}),
    Move("w_side", "Side kick", p.SIDE_BACK, p.SIDE, 16, 3, 22, "right foot", MID, 19, 2, -7, 4.6, 1.8, True, 0.30, **STRAIGHT_OUT, is_heavy=True),
    Move("w_cut", "Cutting kick", p.CUT_LIFT, p.CUT, 13, 3, 18, "right foot", LOW, 9, 3, -7, 0.9, step=0.12,
         before=((0.58, p.CUT_LIFT),), after=((0.14, p.CUT), (0.46, p.CUT_LIFT))),
    Move("w_rise", "Lifting palm", p.PALM_BACK, p.PALM, 12, 3, 17, "right hand", MID, 11, 5, -4, 1.6, step=0.28, follow={"P": "w_fan"}),
    Move("w_fan", "Closing fan", p.BACKFIST_BACK, p.BACKFIST, 11, 3, 19, "left hand", HIGH, 14, 5, -5, 2.2, step=0.26, is_heavy=True, follow={"P": "w_double"}),
    Move("w_toe", "Toe kick", p.SNAP_LIFT, p.SNAP, 13, 3, 19, "right foot", MID, 12, 5, -6, 1.6, step=0.16,
         before=((0.62, p.SNAP_LIFT),), after=((0.12, p.SNAP), (0.40, p.SNAP_LIFT), (0.70, p.KICK_DOWN)), follow={"K": "w_crane2"}),
    Move("w_phoenix", "Phoenix rises", p.PHOENIX_BACK, p.PHOENIX, 15, 4, 26, "right hand", MID, 16, 0, -13, 1.0, 5.3, True, 0.50, is_heavy=True),
    Move("w_tiger", "Tiger leap", p.TIGER_UP, p.TIGER, 18, 4, 24, "right hand", MID, 22, 0, -11, 4.6, 1.8, True, 1.45,
         ((0.28, p.SQUAT), (0.68, p.TIGER_UP)), ((0.16, p.TIGER), (0.52, p.SQUAT)), is_heavy=True),
    Move("w_leap", "Flying crane", p.LEAP_UP, p.LEAP, 18, 4, 25, "right foot", MID, 23, 0, -13, 4.0, 2.0, True, 1.45,
         ((0.30, p.SQUAT), (0.68, p.LEAP_UP)), ((0.16, p.LEAP), (0.50, p.SQUAT)), is_heavy=True),
    Move("w_turn", "Turning throw", p.GRAB, p.GRAB, 8, 2, 24, "right hand", THROW, 34),
    Move("w_out", "Show to the door", p.GRAB, p.GRAB, 9, 2, 26, "right hand", THROW, 24),
)}
