# Coast & Glory

An open-road driving game against the clock, with the top down. The third game of the family, after Pit & Glory and Chase & Glory.

Twenty-five stages, five forks, ten endings, six stages per drive. Left is always the easier way, right the harder one.

| Row | Stages, from left to right |
|---|---|
| 1 | Azure Coast |
| 2 | Red Canyon, Silver Pass |
| 3 | Dune Sea, Lavender Hills, Pine Fjord |
| 4 | Salt Flats, Autumn Vale, Cherry Valley, Glacier Road |
| 5 | Golden Prairie, Coral Keys, Emerald Highlands, Misty Jungle, Crystal Lake |
| 6 | Neon City, Cosmos Bay, Sunset Beach, Carnival Harbour, Moonlit Vineyards, Starlight Castle, Ember Island, Lost Temple, Northern Lights, Cloud Summit |

Up to row 5 neighbours share a stage; each stage of row 5 has two endings of its own.

- Real hills, crests to jump over, a sea, and light that changes on the way
- Traffic that changes lanes, but always leaves a way through
- Everything is made by code: models, landscapes, sounds and music. There are no asset files.

## Playing

`python -m venv .venv`, `.venv/Scripts/pip install -r requirements.txt`, `.venv/Scripts/python main.py`. It needs OpenGL 3.3.
`python build.py` (after installing `requirements-build.txt`) packs everything into `dist/CoastAndGlory.exe`.

| | Keyboard | Gamepad |
|---|---|---|
| Drive | Arrows or WASD | Right trigger, left trigger, stick |
| Drift | Tap brake or Space in a bend | Tap A, RB or brake in a bend |
| Ability (Hopper, Bolt, Chrono) | E or Ctrl | Y or LB |
| Look back | C | X |
| Pause | Esc or P | Start |
| Next radio station, previous | T, Shift+T | Up and down on the cross |
| Radio off, all sound off, full screen | F9, M, F11 | |

### Modes

| Mode | What counts | How it ends |
|---|---|---|
| Arcade | Points | At an ending, or when the clock reaches zero |
| Time Attack | The time to an ending. A beaten rival takes 5 seconds off, a photo 2, a golden one 4 | Only at an ending |
| Survival | Points, times up to five for every kilometre without a scratch, but none below 150 km/h; 20 000 for each life left | At an ending, or with the third crash. A stage without a crash gives a life back. There is more traffic |

Each mode has a table of the ten best, with three letters for each driver. The title screen shows the tables when nobody touches it.
They are kept in `coast-and-glory-scores.json` next to the game. Scores from before there were names appear as YOU; the old file stays as `coast-and-glory-scores-old.json`.

### Cars

All are there from the start; the last one driven is remembered, and the tables show who drove what.

| Car | Best at | Ability |
|---|---|---|
| Stella | Everything a little | All-rounder |
| Spear | Top speed | Slipstream: cars ahead pull it along and fill the flow meter twice as fast |
| Sidewinder | Bends | Drift king: no speed lost in drifts, and they fill the flow meter twice as fast |
| Bison | Traffic | Bull bar: pushes cars and vans aside. Lorries and buses are still too heavy |
| Scarab | Beside the road | All-terrain: fast on grass, sand and snow, and slime does not matter |
| Hopper | Queues | Leap (button): over everything on the road |
| Bolt | Acceleration | Dash (button): a short burst far beyond its top speed |
| Chrono | Tight places | Slow motion (button): the world slows down |

### Challengers

From the second stage on, somebody wants to race to the next fork. A comic at the right of the road shows the quarrel: the dare and your answer,
then an angry loser or a laughing winner. Everyone has two quarrels, and how it ends fits how it began.

| Who | Character |
|---|---|
| Vega, the show-off | Vain, with a mighty quiff and golden sunglasses |
| Kestrel, the punk | Loud, with turquoise spikes and headphones |
| Old Baron, champion of 1962 | Noble and offended, with monocle and moustache |
| Nightjar, the phantom | Pale and spooky, with one glowing eye under a hood |
| Comet, the human cannonball | A wrestler with a mask, a red beard and a big appetite |

### The car radio

Seven stations with two songs each. The last station is remembered. A song plays for about a minute, then the other one follows.

| MHz | Station | Style | Songs |
|---|---|---|---|
| 89.3 | Café Minuit | Jazz | Slow Lane Swing, Rain on the Windscreen |
| 93.7 | Palm Island | Reggae & bossa nova | Coconut Postman, Hammock Bossa |
| 96.1 | Radio Classico | Classical | In the Hall of the Mountain King (Edvard Grieg, 1875), Convertible Waltz |
| 98.6 | Radio Mistral | Sunny pop & funk | Open Road, Night Ride |
| 101.5 | Neon FM | Synthwave | Chrome Horizon, Midnight Arcade |
| 104.0 | Thunder | Rock | Gasoline Heart, Loud and Late |
| 107.9 | Pulse | House & techno | Strobe Garden, Pistons |

The songs are composed by code while the game runs, in helper processes of their own.

### Strange things on the way

Two of four stories happen on every journey, each in three acts, one in every stage. The radio announces them. Every act seen is worth 3000 points.

| Story | Acts |
|---|---|
| The visitors | They land; they line the road and cheer; they rent saucers and drive |
| The gang war | A shootout between two cars (stay out of the middle); the police after them; a roadblock |
| The lost load | Lorries lose barrels and slime; the slime is everywhere; giant chickens |
| The Dino Park | A transport has tipped over; raptors run along; a giant stands across the road |

Slime makes the car slide, light things fly away and cost a little speed, a parked police car costs a crash.

### Rules

- **Clock** (Arcade): 75 seconds at the start; each fork adds more. The run ends when it reaches zero. Seconds left at the finish are worth 1000 points each.
- **Bends**: a fast car is pushed outwards. In sharp bends, lift, brake or drift. Steer into a drift to tighten it, steer against it to end it.
- **Flow**: near misses, drifts through bends and driving in a slipstream fill the meter. When it is full you get six seconds of extra
  speed and double points. The music gains drums and then a melody while the meter fills.
- **Near misses** in a row count more each time, up to eight times 500 points.
- **Your friend** on the right seat wants to see and do things: have a coffee in Pine Fjord, go dancing in Neon City. A card shows a picture of
  it, and before a fork a pink arrow shows which road leads there. At the board beside the road, the two of you stop for a photo (4000 points).
  Dares on the way turn the photo golden (4000 more). If you took the other road, a dare lets you make up for it.
- **The endings**: a great sight waits behind each finish, with fireworks, and then a finale of your own: a rocket launch, a ball at a castle, a balloon
  flight ... Its photo (12 000 points) is certain, whichever ending you choose.
- **The album** at the end shows all photos of the day.
- **Rivals** catch up with you from the second stage on. Be first at the big sign before the fork, or at the finish, for 10 000 points and
  five more seconds.
- **Crashes**: running into a car or a tree at speed costs three seconds and the whole meter. Touching a car sideways costs a little of both.

## How it is built

| Package | Contents |
|---|---|
| `coast/road` | `Section`, `Road`, `Spot` (a place on the road network), `Stage` and the `MAP`, `Outing`s, `Journey`, `Terrain`, `Chapter`, landscapes. No drawing. |
| `coast/drive` | `Car`, the `Model`s of the garage with their `Skill`s, `Drift`, `Traffic`, `FlowMeter`, `Passenger`, `Challenges` with the `Rival`s, `Mode`s, `Stories` with their `Act`s and `Actor`s, `Run` (the rules), drivers: keyboard, gamepad, autopilot. No drawing. |
| `coast/radio` | `Station`s, their `Track`s and the `Studio` they are recorded in, the `Broadcast` that has them composed, the `Receiver` in the car. |
| `coast/view` | OpenGL stage, meshes, `Land`, `Signs`, `Scenery`, `CrashSite`, cameras, `WorldView`, `Hud`, `ComicBook`, `Postcards` and `FINALES` painted on a `Canvas`, `Landmark`s, `Shower`, `Cast` with its `FIGURES`, the logo, the table |
| `coast/scenes` | Loading, title, garage, drive, pause, finale, game over, album, name, results |

A stage is a `Landscape` (`landscapes.py`) and a list of `Section`s, drawn by hand or made up by `winding()` from a seed (`stages.py`).
Every road with its land is a `Chapter`. `Scenery` builds the two chapters behind the next fork while the car is still on its way there,
in steps of about a millisecond, and forgets those that are out of sight.

Tests: `python -m unittest tests.test_game`
