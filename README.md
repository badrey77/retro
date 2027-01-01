# Retro

Nine arcade games in the style of the classics, written in Python with pygame. Graphics and sounds are made by the code.

| Game | What it is |
|---|---|
| [Pit & Glory](pit-and-glory) | Top-down racing on generated tracks, with careers, a garage, power-ups and pit stops |
| [Chase & Glory](chase-and-glory) | The same racing world in 3D, seen from behind the car, with spectacular takedowns |
| [Coast & Glory](coast-and-glory) | An open-road drive against the clock: 25 stages, five forks, ten endings |
| [Sky & Glory](sky-and-glory) | Air battles over the Channel, 1940 to 1944: two campaigns and a flight school |
| [Inglorious Fighters](inglorious-fighters) | 3D fighting, one against one: six fighters, six arenas, three buttons, and a ladder of quarrelling rivals |
| [Dust & Glory](dust-and-glory) | A shootout in the old west with the camera on rails: one story in nine chapters and thirty stages, five more modes, and an armory |
| [Rock & Glory](rock-and-glory) | Drums in a rock band, seen from the drummer's stool: eight songs, six modes, one of them for a single hand, a drum school, and a crowd that is hard to please |
| [Bananas & Glory](bananas-and-glory) | A 3D platformer: a monkey, five worlds from the jungle to the volcano, fifteen stages, and big animals that run after you |
| [Bananas & Glory 2D](bananas-and-glory-2d) | The same monkey from the side: a jungle and a cave, five levels, and the workshop they were made with |

Every folder is a game of its own, with its own README, controls and tests.

## Play

    cd sky-and-glory
    python -m venv .venv
    .venv\Scripts\pip install -r requirements.txt
    .venv\Scripts\python main.py

To pack a game into one portable Windows program, install `requirements-build.txt` as well and run `python build.py`.
