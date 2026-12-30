"""Entry point: python main.py"""

import sys


def main() -> None:
    import moderngl
    import pygame

    from monkey.app import Application
    from monkey.scores import FILE, game_folder
    try:
        game = Application(scores=game_folder() / FILE)
    except (moderngl.Error, pygame.error) as problem:
        pygame.display.message_box("Bananas & Glory", f"The graphics card or its driver does not offer OpenGL 3.3.\n\n{problem}", "error")
        sys.exit(1)
    game.run()


if __name__ == "__main__":
    main()
