"""Measures how far and how high the monkey gets: python -m tools.reach
The numbers are empty tiles between two edges, with the best timing. Keep below them in a level."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.level import parse
from engine.solver import solve


def gap(wide: int, rise: int, double: bool) -> bool:
    from engine import solver
    low, high = 8, 8 + rise
    rows = []
    for r in range(24, -1, -1):
        left = "#####" if r < low else "P...." if r == low else "....."
        right = "#####" if r < high else "....F" if r == high else "....."
        rows.append(left + "." * wide + right)
    kept = solver.PLANS
    solver.PLANS = [p for p in kept if double or p.second is None]
    try:
        return solve(parse("name: gap\n---\n" + "\n".join(rows))).is_solved
    finally:
        solver.PLANS = kept


def main() -> None:
    print("landing higher by | single jump | double jump   (widest gap in tiles)")
    for rise in (-4, -2, 0, 1, 2, 3, 4, 5, 6):
        best = [max((w for w in range(0, 16) if gap(w, rise, double)), default=None) for double in (False, True)]
        print(f"{rise:17} | " + " | ".join(f"{'-' if b is None else b:>11}" for b in best))


if __name__ == "__main__":
    main()
