# Seeded Circuit

A top-down 2D racing game in Python and pygame. Every circuit is generated from a seed, and the
same seed always gives the same track.

## Run

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python main.py            # or: main.py myseed

## Controls

| Key | Action |
| --- | --- |
| Arrows / WASD | Drive (brake also reverses) |
| Space | Handbrake |
| R | Back to the last checkpoint |
| Esc / P | Pause |
| M | Mute (during a race) |
| F11 | Fullscreen |

## Structure

| Package | Responsibility | Main classes |
| --- | --- | --- |
| `racer/track` | Circuit shape, racing line, scenery | `TrackGenerator` (abstract), `HullTrackGenerator`, `TrackValidator`, `TrackFactory`, `Track` |
| `racer/entities` | Moving things and who drives them | `Entity` (abstract), `Car`, `Controller` (abstract), `KeyboardController`, `AIController` |
| `racer/race` | Rules, no drawing | `RaceSession`, `LapTracker`, `CollisionSystem` |
| `racer/render` | Drawing, no rules | `WorldView`, `Camera`, `GroundRenderer`, `Hud` and its `HudWidget`s |
| `racer/scenes` | Screens | `SceneStack`, `MenuScene`, `RaceScene`, `PauseScene`, `ResultsScene` |

`EventBus` (`racer/events.py`) connects them: collisions, laps and countdown ticks are published by
the race and picked up by audio, camera, effects and HUD. Tuning values live in `racer/config.py`.

To extend: subclass `TrackGenerator` for another track style, `Controller` for a gamepad or a
smarter opponent, `HudWidget` for more HUD, or add a `Theme` to `racer/track/theme.py`.

## Test

    .venv\Scripts\python -m unittest
