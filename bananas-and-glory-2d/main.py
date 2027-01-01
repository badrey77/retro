"""Entry point: python main.py [level] [--no-ide]"""

import sys


def main() -> None:
    import moderngl
    import pygame

    from game.app import Application
    from game.scores import FILE, game_folder
    names = [a for a in sys.argv[1:] if not a.startswith("-")]
    has_ide = not getattr(sys, "frozen", False) and "--no-ide" not in sys.argv      # the packed game is for players
    try:
        app = Application(scores=game_folder() / FILE, level=names[0] if names else "", has_ide=has_ide)
    except (moderngl.Error, pygame.error) as problem:
        pygame.display.message_box("Bananas & Glory 2D", f"The graphics card or its driver does not offer OpenGL 3.3.\n\n{problem}", "error")
        sys.exit(1)
    app.run()


if __name__ == "__main__":
    main()
