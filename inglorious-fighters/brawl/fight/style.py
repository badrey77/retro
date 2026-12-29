"""Who fights: temper, body and the moves behind the buttons."""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

from ..places import BEACH, GARDEN, HALL, HARBOUR, ROOFTOP, TEMPLE, Place
from . import poses as p
from .moves import MOVES, Move
from .skeleton import Build, Pose


@dataclass(frozen=True)
class Style:
    key: str
    name: str
    art: str
    story: str
    advice: str
    health: int
    forward: float
    backward: float
    build: Build
    stance: Pose
    bounce: tuple[float, float]          # how fast and how deep the body moves while waiting
    colors: tuple[tuple[int, int, int], tuple[int, int, int]]      # the second one if both players choose the same
    commands: dict[str, str]             # what to press: the move
    grabs: float                         # how much the computer likes to throw
    marks: tuple[int, int, int]          # speed, power, reach from 1 to 5
    home: Place = TEMPLE

    @cached_property
    def sections(self) -> list[tuple[str, list[tuple[str, tuple[Move, ...]]]]]:
        """The list of moves: title of a section, then what to press and which moves follow each other."""
        found: dict[str, list] = {title: [] for title in SECTIONS}
        for keys, title in ((NORMAL, "Normal moves"), (UNIQUE, "Unique moves"), (SPECIAL, "Special moves"), (THROWS, "Throws")):
            for key in keys:
                if key in self.commands:
                    move = MOVES[self.commands[key]]
                    found[title].append((key, (move,)))
                    self._follow(found[title if title == "Unique moves" else "Combos"], key, (move,))
        return [(title, rows) for title, rows in found.items() if rows]

    def _follow(self, rows: list, pressed: str, moves: tuple[Move, ...]) -> None:
        for button, key in moves[-1].follow.items():
            longer = f"{pressed} > {button}", (*moves, MOVES[key])
            rows.append(longer)
            self._follow(rows, *longer)

    @property
    def moves(self) -> list[Move]:
        """Every one of them once."""
        return list({move.key: move for _, rows in self.sections for _, moves in rows for move in moves}.values())


# What to press. f: towards the opponent, d: down, d/f: both at once, a > b: one after the other, P, K, G: the buttons
NORMAL = "P", "K", "f+P", "f+K", "d+P", "d+K", "jump, P", "jump, K", "d+P, enemy down"
UNIQUE = "d/f+P", "d/f+K"
SPECIAL = "d > f+P", "d > f+K", "f > f+P", "f > f+K"
THROWS = "G+P", "f+G+P"
SECTIONS = "Normal moves", "Unique moves", "Special moves", "Combos", "Throws"
COMMON = {"d+P": "low_punch", "d+K": "sweep", "jump, P": "air_punch", "jump, K": "air_kick", "d+P, enemy down": "stamp"}

REN = Style("ren", "Ren", "Karate", "Thrown out of his dojo for asking who had taken the club money.", "No weakness, no gift. A good start.",
            200, 1.9, 1.6, Build(), p.STANCE, (0.085, 0.012), ((214, 52, 44), (52, 104, 220)),
            {**COMMON, "P": "jab", "K": "kick", "f+P": "elbow", "f+K": "side", "d/f+P": "palm", "d/f+K": "snap", "d > f+P": "upper", "f > f+P": "lunge", "f > f+K": "leap", "G+P": "throw"}, 0.28, (3, 3, 3), TEMPLE)
MARA = Style("mara", "Mara", "Kickboxing", "Lost her title because her opponent's manager also paid the judges.", "Fast, strong kicks, little health.",
             178, 2.35, 2.0, Build(0.97, 0.92), p.MARA_STANCE, (0.19, 0.020), ((20, 168, 150), (156, 74, 206)),
             {**COMMON, "P": "m_jab", "K": "m_kick", "f+P": "m_elbow", "f+K": "m_axe", "d+K": "m_low",
              "d/f+P": "m_body", "d/f+K": "m_mid", "d > f+P": "m_knee", "f > f+P": "m_super", "f > f+K": "m_flyknee", "G+P": "m_clinch"}, 0.18, (5, 2, 3), ROOFTOP)
BRUNO = Style("bruno", "Bruno", "Wrestling", "Was meant to lose every Saturday. One Saturday he forgot.", "Slow, but heavy. Get close and throw.",
              224, 1.6, 1.3, Build(1.07, 1.24), p.BRUNO_STANCE, (0.06, 0.014), ((232, 146, 36), (72, 150, 78)),
              {**COMMON, "P": "b_chop", "K": "b_boot", "f+P": "b_charge", "f+K": "b_drop",
               "d/f+P": "b_gut", "d/f+K": "b_knee", "d > f+P": "b_lariat", "f > f+P": "b_rush", "f > f+K": "b_runboot", "G+P": "b_suplex", "f+G+P": "b_swing"}, 0.5, (1, 5, 4), HALL)
VERA = Style("vera", "Vera", "Boxing", "Was paid to lose, kept the money, and won.", "Never kicks: both buttons are fists.",
             196, 2.1, 1.9, Build(1.0, 0.98), p.VERA_STANCE, (0.17, 0.022), ((240, 192, 44), (232, 92, 150)),
             {**COMMON, "P": "v_jab", "K": "v_right", "f+P": "v_step", "f+K": "v_hay", "d+K": "v_foul", "jump, K": "air_punch",
              "d/f+P": "v_body", "d/f+K": "v_solar", "d > f+P": "v_upper", "f > f+P": "v_gazelle", "f > f+K": "v_screw", "G+P": "v_dirty"}, 0.16, (4, 4, 2), HARBOUR)
NILO = Style("nilo", "Nilo", "Capoeira", "Danced at a wedding. The groom wanted a word, then a doctor.", "Wheels, flips, low sweeps. Hard to read.",
             186, 2.0, 1.9, Build(1.02, 1.02), p.NILO_STANCE, (0.075, 0.034), ((240, 236, 224), (96, 176, 240)),
             {**COMMON, "P": "n_slap", "K": "n_kick", "f+P": "n_elbow", "f+K": "n_wheel", "d+K": "n_sweep",
              "d/f+P": "n_head", "d/f+K": "n_push", "d > f+P": "n_upper", "d > f+K": "n_flip", "f > f+P": "n_dive", "f > f+K": "n_roll", "G+P": "n_monkey"}, 0.16, (4, 3, 4), BEACH)
WEN = Style("wen", "Madam Wen", "Kung fu", "Runs a tea house. Those who came for protection money wash the cups.", "Quick palms. Shows guests out of the ring.",
            182, 1.9, 2.0, Build(0.95, 0.92), p.WEN_STANCE, (0.06, 0.010), ((128, 74, 178), (58, 160, 124)),
            {**COMMON, "P": "w_palm", "K": "w_crane", "f+P": "w_spear", "f+K": "w_side", "d+K": "w_cut",
             "d/f+P": "w_rise", "d/f+K": "w_toe", "d > f+P": "w_phoenix", "f > f+P": "w_tiger", "f > f+K": "w_leap", "G+P": "w_turn", "f+G+P": "w_out"}, 0.34, (4, 2, 3), GARDEN)
STYLES = REN, MARA, BRUNO, VERA, NILO, WEN
