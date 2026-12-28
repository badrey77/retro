"""Entry point: python main.py"""

import sys


def compose_for_the_radio() -> None:
    """The game starts itself a second time to have the music composed."""
    from pathlib import Path

    from coast.radio import compose

    folder, rate, channels, *keys = sys.argv[2:]
    try:
        compose(Path(folder), int(rate), int(channels), keys)
    except OSError:
        pass    # the game is over, and the folder gone


def play() -> None:
    import moderngl
    import pygame

    from coast.app import Application

    try:
        game = Application()
    except (moderngl.Error, pygame.error) as problem:
        pygame.display.message_box("Coast & Glory", f"The graphics card or its driver does not offer OpenGL 3.3.\n\n{problem}", "error")
        sys.exit(1)
    game.run()


if __name__ == "__main__":
    if sys.argv[1:2] == ["--radio"]:
        compose_for_the_radio()
    else:
        play()
