"""Where the game keeps its saved drivers."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
SAVES = "Chase & Glory saves"


def save_folder() -> Path:
    """The project's own folder during development. The packaged game is unpacked in a temporary place that
    disappears afterwards, so it saves beside its .exe, or in the user's folder if it may not write there."""
    if not getattr(sys, "frozen", False):
        return PROJECT / "profiles"
    beside = Path(sys.executable).resolve().parent
    return (beside if _is_writable(beside) else Path(os.environ.get("APPDATA") or Path.home())) / SAVES


def _is_writable(folder: Path) -> bool:
    try:
        with tempfile.TemporaryFile(dir=folder):
            return True
    except OSError:
        return False
