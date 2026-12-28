"""Entry point: python main.py"""

import sys

import moderngl
import pygame

from sky.app import Application


def main() -> None:
    try:
        game = Application()
    except (moderngl.Error, pygame.error) as problem:
        pygame.display.message_box("Sky & Glory", f"The graphics card or its driver does not offer OpenGL 3.3.\n\n{problem}", "error")
        sys.exit(1)
    game.run()


if __name__ == "__main__":
    main()
