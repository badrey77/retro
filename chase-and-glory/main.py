"""Entry point: python main.py [seed]"""
import sys

import moderngl
import pygame

from racer.app import Application

if __name__ == "__main__":
    try:
        game = Application(seed=sys.argv[1] if len(sys.argv) > 1 else None)
    except (moderngl.Error, pygame.error) as problem:
        pygame.display.message_box("Chase & Glory", f"The graphics card or its driver does not offer OpenGL 3.3.\n\n{problem}", "error")
        sys.exit(1)
    game.run()
