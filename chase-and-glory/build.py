"""Packs the game into one portable file, dist/ChaseAndGlory.exe: python build.py"""
import os
import struct
from io import BytesIO
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import PyInstaller.__main__
import pygame

from racer.render.art import AppIcon

ROOT = Path(__file__).resolve().parent
SIZES = (16, 24, 32, 48, 64, 128, 256)


def write_icon(path: Path) -> None:
    """An .ico file is a small table of contents followed by one PNG per size."""
    art = AppIcon().paint()
    images = []
    for size in SIZES:
        data = BytesIO()
        pygame.image.save(pygame.transform.smoothscale(art, (size, size)), data, "icon.png")
        images.append(data.getvalue())
    offset = 6 + 16 * len(SIZES)
    table = struct.pack("<HHH", 0, 1, len(SIZES))
    for size, data in zip(SIZES, images):
        table += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    path.write_bytes(table + b"".join(images))


def main() -> None:
    pygame.init()
    pygame.display.set_mode((64, 64))
    work = ROOT / "build"
    work.mkdir(exist_ok=True)
    write_icon(work / "icon.ico")
    PyInstaller.__main__.run([
        str(ROOT / "main.py"), "--name", "ChaseAndGlory", "--onefile", "--windowed", "--noconfirm",
        "--icon", str(work / "icon.ico"), "--distpath", str(ROOT / "dist"), "--workpath", str(work),
        "--specpath", str(work), "--collect-all", "glcontext", "--exclude-module", "tkinter", "--exclude-module", "numpy", "--log-level", "WARN"])


if __name__ == "__main__":
    main()
