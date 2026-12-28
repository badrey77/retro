# Chase & Glory

*Stay close. Pull out. Pass them all.*

![Home screen](art/home.png)

Chase & Glory is a third-person arcade racing game in low-poly 3D, where every circuit is new and every coin counts.
Type any word or number and the game builds a track from it, with hills of its own, in one of eight landscapes from
sunny beaches to the slopes of a volcano. The same word always gives the same track, so you can challenge a friend
to beat your time.

You sit right behind the car. Tuck in behind a rival and the slipstream pulls you along; pull out at the right moment
and you are past. Win races, scoop up coins and spend them in the garage on 15 cars and the parts to tune them.

- A chase camera that swings through corners, a start gantry with working lamps, and rivals up close
- Slipstreaming, for you and for your rivals
- 7 modes: Arcade, Classic, Endurance, Takedown, Elimination, Time trial and Checkpoint rush
- 8 landscapes with endless circuits
- 15 cars, 3 tuning parts for each, 12 permanent power-ups and 10 pickups
- Driver profiles with picture, garage, money and records
- Everything is made by code: tracks, 3D models, artwork, sound effects and music

It is the sister of Pit & Glory, which shows the same racing from above.

Made with Python, pygame and moderngl. It needs a graphics card with OpenGL 3.3, which is nearly every PC since 2010.

## Run

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python main.py            # or: main.py myseed

## Portable version

    .venv\Scripts\python -m pip install -r requirements-build.txt
    .venv\Scripts\python build.py

This makes `dist\ChaseAndGlory.exe`, a single file for 64-bit Windows that runs without Python or anything else.
It keeps the drivers in a folder `Chase & Glory saves` beside it, so take that folder along to keep your progress.

## Controls

| Action | Keyboard | Gamepad |
| --- | --- | --- |
| Steer | Left/Right or A/D | Left stick or D-pad |
| Accelerate | Up or W | RT |
| Brake, then reverse | Down or S | LT |
| Handbrake | Space | A or RB |
| Look back | C | X |
| Back to the last checkpoint | R | Y |
| Pause | Esc or P | Menu |
| Confirm / go back in the menus | Enter / Esc | A / B |
| Garage, from the mode screen | G | Y |
| Write a name or track seed | Type | LB/RB change the letter, X adds, Y erases |
| Mute everything, during a race | M | |
| Music / sound effects, remembered per driver | F9 / F10 | |
| Fullscreen | F11 | |

Gamepads can be plugged in at any time, and the screens show the buttons of the device you used last. On a
PlayStation pad, A, B, X and Y are Cross, Circle, Square and Triangle.

## Game modes

- **Arcade**: choose up to 3 permanent power-ups, then grab instant ones on the track. Rivals use both too.
- **Classic**: identical cars, no power-ups.
- **Endurance**: 8 laps or more in a car that wears out, with a repair shop beside the track (see below).
- **Elimination**: every 15 seconds (25 for the first round) the last car is out. Instant power-ups only.
- **Time trial**: alone against the ghost of your best lap on that seed.
- **Takedown**: wreck rivals for points, with the crashes in slow motion (see below).
- **Checkpoint rush**: each checkpoint adds time to the clock, a little less every time. Dashes appear on the road.

Classic is the only mode that ignores your garage. Elsewhere rivals drive cars close to the class of yours.

### Takedown

Hit a rival hard, at about 33 km/h more than its own speed, and it is wrecked: wheels, doors, bumpers and glass fly
while the camera circles the crash in slow motion. Enter (A on a gamepad) skips the scene, and an autopilot drives your
car until you are back at the wheel. There are at least 20 seconds between two slow-motion scenes.

- Each takedown gives 4 points, 5 silver and a shot of nitro. Pushing somebody into a tree counts as well.
- Your place at the finish gives 10, 7, 5, 4, 3, 2 or 1 points. Whoever has the most points wins.
- Rivals lose their temper now and then and come for you. A wreck costs about 3 seconds, but no money.
- A shield saves you once. Titan can take much harder hits. Nobody can be wrecked in the first 4 seconds.

### Slipstream

Stay within about four car lengths behind a rival at speed, in line with it, and you gain extra thrust and up to 10%
more top speed. It works in every mode with rivals, and they use it on you too.

### Drivers

Up to 6 profiles, each with a name, picture, car color, cars, money, records and sound settings. Pick one
of the drawn pictures, or drag an image file onto the window while editing a driver. Everything is kept in
the `profiles` folder next to `main.py`, one file per driver.

### Money

Ten silver make one gold. A new driver starts with 2 gold.

- **Earn** prizes for distance, rivals beaten, wins and new records (more on Hard, less on Easy), and coins
  on the road in every mode but Time trial. Only you can take the coins, and they are yours at once.
- **Spend** it in the garage on 14 more cars (8 to 90 gold) and on 3 parts per car, with 3 levels each (4, 7.5 and
  14 gold): race engine, turbo and sport tyres. Each level adds one point to a stat.
- **Sell** any car but the Rookie with S in the garage, for half of what the car and its parts cost. It moves to
  the Sold section at the bottom of the list, where you can buy it back for the same price with all its parts.
- **Repairs** in Endurance are charged while the work is done, 5 to 12 silver for a completely broken part.
  When the money runs out, the work stops and the car drives on.

### Endurance

The diagram shows each part in green (good), orange (worn) or red (damaged).

| Part | Wears through | When damaged |
| --- | --- | --- |
| Engine | Overheating: long full throttle at high speed | Less speed and acceleration |
| Tyres | Distance and sliding, twice as fast past their service life | Much less grip |
| Brakes | Braking, above all at high speed | Longer braking |
| Suspension | Driving off the road, crashes | Slower steering, less grip |
| Bodywork | Crashes | Less speed, worse engine cooling |

Follow the blue lane with the arrows to the repair shop. Once you are in the lane, an autopilot drives
to the box of your own color, waits for the repair and gives you back the wheel on the main track. The worse
the car's state, the longer the repair takes. The lane has a speed limit.

### Special cars

Marked with a star in the garage. Rivals never have one.

| Car | Gold | Talent |
| --- | --- | --- |
| Titan | 40 | Shoves other cars aside, and crashes hardly slow it down |
| Midas | 45 | Every coin and money bag counts double |
| Nomad | 55 | Hardly slows down off the road, and wears out half as fast |
| Spectre | 75 | Drives through everything for 5 seconds at the start of each lap |
| Bolt | 90 | Free nitro at the start of each lap |

### Landscapes

Pick one on the setup screen, or leave it to the seed (Meadow, Desert or Winter). The same seed gives a
different circuit in each of the landscapes below, with records of its own.

| Landscape | Character |
| --- | --- |
| Mountain | Narrow and twisty, between firs and rocks |
| Forest | Winding, with trees close together |
| Beach | Wide and fast, with sand that slows you down |
| City | Straights and tight corners between buildings |
| Volcano | Twisty, with slippery ash beside the road |

### Permanent power-ups

Chosen before the start, active all race. Up to 3 of these 12.

| Power-up | +3 | -2 |
| --- | --- | --- |
| Lightning | Speed | Road steadiness |
| Comet | Speed | Acceleration |
| Flame | Acceleration | Speed |
| Feather | Acceleration | Road steadiness |
| Rock | Road steadiness | Acceleration |
| Anchor | Road steadiness | Speed |

| Power-up | Effect |
| --- | --- |
| Rocket | +4 speed, -1 acceleration, -2 road steadiness |
| Bull | +4 acceleration, -1 speed, -2 road steadiness |
| Spider | +4 road steadiness, -2 speed, -1 acceleration |
| Magnet | Coins fly to you |
| Clover | Boosts last half as long again |
| Armor | Crashes hardly slow you down |

Stats run from 1 to 10 and start at 5. Road steadiness is grip: faster corners and fewer slides.

### Instant power-ups

They appear at random on the road, blink and vanish after a while, and act as soon as a car touches them.

| Power-up | Effect |
| --- | --- |
| Dash | 2 s burst beyond the car's normal top speed, driven by an autopilot that takes the corners perfectly |
| Shield | Blocks the next time stop or shockwave, for up to 9 s |
| Ghost | Pass through cars and trees for 5 s |
| Time stop | Freezes every other car for 1.5 s (rare) |
| Shockwave | Pushes away and slows nearby cars |
| Nitro | 2.6 s of extra thrust and top speed, with you at the wheel |
| Zap | Slows the next car ahead and cuts its engine for a moment |
| Oil slick | Dropped behind you; the first car to touch it loses its grip |
| Money bag | 5 silver, if you are the one to take it |
| Repair kit | Endurance only: mends the two worst parts a little |

## Structure

| Package | Responsibility | Main classes |
| --- | --- | --- |
| `racer/track` | Circuit shape, racing line, scenery | `TrackGenerator` (abstract), `HullTrackGenerator`, `TrackValidator`, `TrackFactory`, `Track`, `PitLane` |
| `racer/entities` | Moving things and who drives them | `Entity` (abstract), `Car`, `Status` (abstract), `Part` (abstract), `CarCondition`, `Controller` (abstract), `KeyboardController`, `AIController` |
| `racer/race` | Rules, no drawing | `RaceSession`, `LapTracker`, `CollisionSystem`, `InstantPowerUp` (abstract), `Slipstream`, `PickupField`, `CoinField`, `HazardField` |
| `racer/gamepad.py` | Game controllers |
| `racer/view3d` | The world in 3D, no rules | `Stage` (OpenGL), `MeshBuilder`, `Relief`, `Landscape`, `CarFleet`, `ChaseCamera`, `EffectsDirector`, `WreckYard`, `RigidBody`, `ActionCamera`, `WorldView` |
| `racer/render` | Flat drawing: displays, icons, full-screen pictures | `Hud` and its `HudWidget`s, `Illustration` (abstract) |
| `racer/garage.py` | Cars, parts, stats, power-ups, paint | `CarModel`, `Upgrade`, `CarBuild`, `CarStats`, `PermanentPowerUp`, `Loadout`, `CarSetup` |
| `racer/race/modes.py`, `rules.py` | What a mode offers and how it is won | `GameMode`, `RaceRules` (both abstract) and their subclasses |
| `racer/money.py` | Silver, gold and repair bills | `Money`, `Wallet`, `RepairBill` |
| `racer/profiles.py`, `records.py` | Drivers and what is saved about them | `Profile`, `Garage`, `ProfileStore`, `RecordBook` |
| `racer/audio.py`, `music.py`, `synth.py` | Sound, all of it computed at start-up | `AudioSystem` (abstract), `Song` (abstract), `Soundtrack`, `Synth` |
| `racer/scenes` | Screens | `SceneRouter`, `SceneStack`, `TitleScene`, `IntroScene`, `ProfileSelectScene`, `ProfileEditScene`, `ModeSelectScene`, `GarageScene`, `MenuScene`, `PowerUpScene`, `RaceScene`, `PauseScene`, `ResultsScene` |

`EventBus` (`racer/events.py`) connects them: collisions, laps and countdown ticks are published by
the race and picked up by audio, camera, effects and HUD. Tuning values live in `racer/config.py`.

To extend: add a line to `CarModel` (and a `BodyShape`) for another car, subclass `Song` for more music, subclass `Boost` or `Attack` for another instant power-up (and add it to
`INSTANT_POWER_UPS`), subclass `GameMode` (and `RaceRules` if it is won differently) for another mode, subclass `TrackGenerator` for another track style, `Controller` for a gamepad or a
smarter opponent, `HudWidget` for more HUD, or add a `Theme` to `THEMES` in `racer/track/theme.py` (not to `SEEDED_THEMES`, which would change existing tracks).

## Test

    .venv\Scripts\python -m unittest
