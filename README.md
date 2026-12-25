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

## Game modes

- **Arcade**: pick up to 3 power-ups before the start; they last the whole race. Rivals bring 3 each.
- **Classic**: identical cars, no power-ups.

| Power-up | +3 | -2 |
| --- | --- | --- |
| Lightning | Speed | Road steadiness |
| Comet | Speed | Acceleration |
| Flame | Acceleration | Speed |
| Feather | Acceleration | Road steadiness |
| Rock | Road steadiness | Acceleration |
| Anchor | Road steadiness | Speed |

Stats run from 1 to 10 and start at 5. Road steadiness is grip: faster corners and fewer slides.

## Structure

| Package | Responsibility | Main classes |
| --- | --- | --- |
| `racer/track` | Circuit shape, racing line, scenery | `TrackGenerator` (abstract), `HullTrackGenerator`, `TrackValidator`, `TrackFactory`, `Track` |
| `racer/entities` | Moving things and who drives them | `Entity` (abstract), `Car`, `Controller` (abstract), `KeyboardController`, `AIController` |
| `racer/race` | Rules, no drawing | `RaceSession`, `LapTracker`, `CollisionSystem` |
| `racer/render` | Drawing, no rules | `WorldView`, `Camera`, `GroundRenderer`, `Hud` and its `HudWidget`s |
| `racer/garage.py` | Stats, power-ups, paint | `CarStats`, `PowerUp`, `Loadout`, `CarSetup` |
| `racer/modes.py` | Rules that differ per mode | `GameMode` (abstract), `ArcadeMode`, `ClassicMode` |
| `racer/scenes` | Screens | `SceneRouter`, `SceneStack`, `ModeSelectScene`, `MenuScene`, `PowerUpScene`, `RaceScene`, `PauseScene`, `ResultsScene` |

`EventBus` (`racer/events.py`) connects them: collisions, laps and countdown ticks are published by
the race and picked up by audio, camera, effects and HUD. Tuning values live in `racer/config.py`.

To extend: subclass `GameMode` for another mode, subclass `TrackGenerator` for another track style, `Controller` for a gamepad or a
smarter opponent, `HudWidget` for more HUD, or add a `Theme` to `racer/track/theme.py`.

## Test

    .venv\Scripts\python -m unittest
