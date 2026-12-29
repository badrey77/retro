"""Entry point: python main.py"""

import sys

from brawl import speech


def main() -> None:
    import moderngl
    import pygame

    from brawl.app import Application
    from brawl.scores import FILE, game_folder
    try:
        game = Application(scores=game_folder() / FILE)
    except (moderngl.Error, pygame.error) as problem:
        pygame.display.message_box("Inglorious Fighters", f"The graphics card or its driver does not offer OpenGL 3.3.\n\n{problem}", "error")
        sys.exit(1)
    game.run()


if __name__ == "__main__":
    if sys.argv[1:2] == [speech.FLAG]:
        sys.exit(speech.run_helper(sys.argv[2:]))
    main()
