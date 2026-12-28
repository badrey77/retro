"""The two campaigns. Dates, units and places are historical; numbers in the air are scaled down, and goals are made for the game."""
from __future__ import annotations

from dataclasses import dataclass

from .planes import Side


@dataclass(frozen=True)
class Wave:
    """A group of aircraft of one unit."""
    plane: str
    unit: str
    count: int
    ahead: float = 0.0       # metres from the start, along the course
    aside: float = 0.0
    above: float = 0.0
    role: str = "fight"      # fight, raid, flee or strike
    hunts_bombers: float = 0.0    # share of the fighters that go for the bombers
    after: float = 0.0       # seconds until they appear; then ahead counts from the player
    comes_towards: bool = False   # against the course
    dozes: float = 0.0       # seconds until they notice the enemy


@dataclass(frozen=True)
class Goal:
    """Something to achieve.

    stop: no more than number bombers get through      deliver: at least number do
    shoot: bring down number (what: fighter, bomber, any or a type)
    destroy: number targets on the ground (what: a kind, or any)
    reach: get to the target        spare: lose no more than number aircraft (what: own or bomber)
    alive: never be shot down       hits: percent of the shots        fuel: percent left
    """
    kind: str
    text: str
    number: int = 1
    what: str = "any"
    is_personal: bool = False


@dataclass(frozen=True)
class Group:
    """Targets on the ground or at sea; places in metres north and east of the middle."""
    kind: str
    name: str
    places: tuple[tuple[float, float], ...]
    side: Side
    speed: float = 0.0


@dataclass(frozen=True)
class Mission:
    key: str
    number: int
    side: Side
    kind: str
    title: str
    date: str
    clock: str
    place: str
    target_name: str
    target: tuple[float, float]        # latitude, longitude
    comes_from: tuple[float, float]    # the start of the course: metres north and east of the target
    height: float
    unit: str
    plane: str
    story: str
    call: str       # over the radio, at the start
    goal: Goal
    extras: tuple[Goal, ...]
    waves: tuple[Wave, ...]
    reward: str
    outcome: str
    clouds: tuple[int, float, float]   # how many, lowest and highest
    weather: str = "clear"
    target_kind: str = ""              # what the bombers do: convoy, airfield, docks, ships or stream
    yellow_noses: bool = False
    limit: float = 330.0               # seconds
    fuel: float = 0.0                  # seconds at full throttle
    load: tuple[str, int] = ("", 0)    # bombs or rockets of the player's squadron
    groups: tuple[Group, ...] = ()

    @property
    def year(self) -> int:
        return int(self.date[-4:])


RAF, LUFTWAFFE = Side.RAF, Side.LUFTWAFFE
ALIVE = Goal("alive", "Do not get shot down")

_BREAD = dict(title="Convoy Bread", date="10 July 1940", clock="13:50", place="The Channel off Folkestone", target_name="the convoy", target=(51.005, 1.185),
              comes_from=(-9200, 14300), height=2500, target_kind="convoy", clouds=(46, 900, 1900), weather="showers",
              outcome="About 26 Dorniers attacked a convoy of some 25 small ships and sank at least one, the Dutch steamer Bill S. T. P. K. Higgs of No. 111 Squadron "
              "died when his Hurricane collided with a Dornier. 10 July is the day Britain counts as the start of the Battle of Britain.")
_WING = dict(date="9 August 1941", clock="late morning", place="Between Cap Gris-Nez and Dover", target=(51.140, 1.375), clouds=(26, 1500, 2600),
             outcome="Wing Commander Douglas Bader, who flew with two artificial legs, led the Tangmere Wing over France that day. His Spitfire lost its tail, he bailed out and was captured. "
             "Whether a German fighter hit him, a collision or another Spitfire by mistake is still debated.")
_DASH = dict(date="12 February 1942", clock="12:45", place="The Strait of Dover, north of Calais", target_name="the battleships", target=(51.120, 1.780), target_kind="ships",
             comes_from=(9500, -9000), height=55, clouds=(60, 420, 800), weather="winter",
             outcome="Six Swordfish under Lieutenant Commander Eugene Esmonde flew into the fire of the whole fleet and its fighters. All six were shot down, no torpedo hit, and only five of the "
             "eighteen men survived. Esmonde received the Victoria Cross. The battleships got through the Channel.",
             groups=(Group("capital", "Scharnhorst", ((700, 700),), LUFTWAFFE, 13.0), Group("capital", "Gneisenau", ((-200, -300),), LUFTWAFFE, 13.0), Group("capital", "Prinz Eugen", ((-1100, -1300),), LUFTWAFFE, 13.0),
                     Group("destroyer", "Destroyer", ((1300, -300), (500, -1200), (-500, -2100), (1900, 700)), LUFTWAFFE, 13.0)))

_RAF = (
    Mission("raf-1", 1, RAF, "Interception", unit="No. 32 Squadron", plane="hurricane",
            story="Coastal convoy CW3, code name Bread, is steaming past Dover. Radar has a large formation leaving the French coast near Calais.",
            call="Bandits ahead, coming from Calais. Go for the bombers!",
            goal=Goal("stop", "Let no more than 5 Dorniers bomb the convoy", 5), extras=(Goal("shoot", "Shoot down 2 Dorniers yourself", 2, "do17", True), ALIVE),
            waves=(Wave("do17", "KG 2", 9, role="raid"), Wave("bf110", "ZG 26", 3, -350, 0, 250), Wave("bf109", "III./JG 51", 5, -500, 500, 700),
                   Wave("hurricane", "No. 32 Squadron", 5, 6200, -900, 500, hunts_bombers=0.6, comes_towards=True), Wave("spitfire", "No. 74 Squadron", 4, 6800, 900, 700, hunts_bombers=0.4, comes_towards=True)),
            reward="spitfire", **_BREAD),
    Mission("raf-2", 2, RAF, "Defence", "The Hardest Day", "18 August 1940", "early afternoon", "Thorney Island, Sussex coast", "the airfield", (50.8165, -0.9230), (-14000, 2500), 3600,
            "No. 43 Squadron", "hurricane", "Over a hundred Stukas are crossing the Channel towards the airfields and the radar station on the Sussex coast. Frank Carey leads nine Hurricanes over Thorney Island.",
            "Stukas ahead, a whole flock of them. Tally-ho!",
            Goal("stop", "Let no more than 5 Stukas dive on the airfield", 5), (Goal("shoot", "Shoot down 4 Stukas yourself", 4, "ju87", True), Goal("spare", "Lose no more than 3 of our aircraft", 3, "own")),
            (Wave("ju87", "I./StG 77", 12, role="raid"), Wave("bf109", "II./JG 27", 6, -900, 700, 900),
             Wave("hurricane", "No. 43 Squadron", 5, 6000, -500, 300, hunts_bombers=0.6, comes_towards=True), Wave("hurricane", "No. 601 Squadron", 3, 6600, 1100, 300, hunts_bombers=0.8, comes_towards=True)),
            "spitfire2", "The escort was too far away when the Hurricanes struck. I./StG 77 lost ten of its 28 Stukas, and its commander, Hauptmann Herbert Meisel, was killed. "
            "Both sides lost more aircraft that day than on any other of the battle. Afterwards the Stukas were largely kept out of it.", (14, 1500, 2300), target_kind="airfield"),
    Mission("raf-3", 3, RAF, "Dogfight", "Battle of Britain Day", "15 September 1940", "14:35", "London", "the docks", (51.5055, 0.012), (-15500, 11000), 4300,
            "No. 603 Squadron", "spitfire", "The second big raid of the day. While the Hurricanes take the bombers, the Spitfires from Hornchurch are sent high up to deal with the escort.",
            "Snappers above the bombers. Keep them busy!",
            Goal("shoot", "Shoot down 7 Bf 109s, together with your squadron", 7, "bf109"), (Goal("shoot", "Shoot down 2 fighters yourself", 2, "fighter", True), Goal("stop", "Let no more than 7 bombers reach the docks", 7)),
            (Wave("do17", "KG 2", 6, role="raid"), Wave("he111", "KG 53", 5, -900, 0, 120, role="raid"), Wave("bf109", "JG 53", 9, 300, 600, 700),
             Wave("spitfire", "No. 603 Squadron", 6, 5600, -700, 900, comes_towards=True), Wave("hurricane", "No. 303 Squadron", 5, 6200, 600, 200, hunts_bombers=1.0, comes_towards=True)),
            "spitfire5", "The Luftwaffe lost about 58 aircraft that day, the RAF about 29. At the time, the British announced up to 185. "
            "Two days later Hitler postponed the invasion of Britain. 15 September is still Battle of Britain Day.", (40, 1300, 2300), "broken", "docks", True),
    Mission("raf-4", 4, RAF, "Escape", "Back across the Channel", unit="No. 616 Squadron", plane="spitfire5", target_name="the English coast", comes_from=(-27500, 13300), height=4200,
            story="The Tangmere Wing has been broken up in a fight over France. Your section is alone, low on ammunition and fuel, and the Messerschmitts of JG 26 are right behind you.",
            call="They are all around us. Break off and head for home!",
            goal=Goal("reach", "Reach the English coast"), extras=(Goal("shoot", "Shoot down 1 pursuer yourself", 1, "fighter", True), Goal("spare", "Lose no more than 1 of our aircraft", 1, "own")),
            waves=(Wave("spitfire5", "No. 616 Squadron", 4, role="flee"), Wave("bf109f", "JG 26", 3, -1500, 300, 500), Wave("bf109f", "JG 26", 2, -900, 2600, 500, after=45), Wave("bf109f", "JG 26", 2, 2600, -1500, 700, after=100, comes_towards=True)),
            reward="hurricane2", fuel=290, limit=420, **_WING),
    Mission("raf-5", 5, RAF, "Escort", "The Channel Dash", unit="No. 72 Squadron", plane="spitfire5",
            story="The battleships Scharnhorst and Gneisenau are breaking through the Channel in broad daylight. Six old Swordfish biplanes from Manston are to stop them with torpedoes. "
            "Only a few Spitfires have arrived to protect them.", call="Swordfish are going in. Stay with them!",
            goal=Goal("deliver", "Bring at least 2 Swordfish to the battleships", 2), extras=(Goal("shoot", "Shoot down 2 fighters yourself", 2, "fighter", True), Goal("spare", "Lose no more than 3 Swordfish", 3, "bomber")),
            waves=(Wave("swordfish", "825 Squadron", 6, role="raid"), Wave("spitfire5", "No. 72 Squadron", 6, -700, 300, 260),
                   Wave("fw190", "III./JG 26", 3, 6000, 800, 500, hunts_bombers=0.4, comes_towards=True), Wave("bf109f", "JG 2", 3, 5000, -2200, 600, hunts_bombers=0.4, after=60, comes_towards=True)),
            reward="spitfire9", **_DASH),
    Mission("raf-6", 6, RAF, "Sensitive target", "Blind the Radar", "2 June 1944", "morning", "The French coast near Dieppe", "the radar station", (49.918, 1.030), (9000, -3500), 1500,
            "No. 198 Squadron", "typhoon", "The invasion of France is only days away. The German radar stations on the coast must not see it coming. They are small and surrounded by flak. "
            "The rockets fly straight: point the nose at the target.", "Target ahead. Mind the flak!",
            Goal("destroy", "Destroy all 4 radar aerials", 4, "dish"), (Goal("destroy", "Silence 3 flak guns", 3, "flak"), ALIVE),
            (Wave("typhoon", "No. 198 Squadron", 3, role="strike"), Wave("fw190", "JG 26", 3, 3500, 2500, 900, after=75, comes_towards=True)),
            "tempest", "Rocket Typhoons destroyed radar stations all along the French coast before the invasion. The commander of No. 198 Squadron, Squadron Leader J. Niblett, "
            "was shot down by flak at the radar station near Dieppe on 2 June 1944 and killed. The landing in Normandy followed four days later.", (22, 1100, 1900), load=("rocket", 8),
            groups=(Group("dish", "Radar aerial", ((60, -160), (-120, 30), (70, 190), (-260, -120)), LUFTWAFFE), Group("hut", "Bunker", ((-60, -60), (-160, 160)), LUFTWAFFE),
                    Group("flak", "Flak gun", ((190, -300), (180, 60), (-330, 120), (-60, 340), (-220, -330)), LUFTWAFFE))),
    Mission("raf-7", 7, RAF, "Chase", "Diver, Diver!", "June 1944", "evening", "Between Dungeness and London", "London", (51.230, 0.660), (-27000, 21000), 850,
            "No. 3 Squadron", "tempest", "Flying bombs are on their way to London, with almost a ton of explosive each and no pilot. Only the fastest fighters catch them. "
            "Do not get too close when you fire: they blow up.", "Diver, diver! Flying bombs crossing the coast!",
            Goal("shoot", "Shoot down 5 flying bombs, together with your squadron", 5, "v1"), (Goal("shoot", "Shoot down 4 flying bombs yourself", 4, "v1", True), Goal("hits", "Hit with 20 % of your shots", 20)),
            (Wave("v1", "Flakregiment 155", 9, role="raid"), Wave("tempest", "No. 3 Squadron", 2, -1200, 500, 700, hunts_bombers=1.0)),
            "spitfire14", "The first flying bombs were launched at London on 13 June 1944. The Tempests of No. 150 Wing at Newchurch in Kent, led by Roland Beamont, were among the best hunters: "
            "No. 3 Squadron alone claimed 305. Some pilots tipped the bombs over with their wing.", (30, 1400, 2200), "evening", "stream", limit=400),
)

_LUFTWAFFE = (
    Mission("lw-1", 1, LUFTWAFFE, "Escort", unit="III./JG 51", plane="bf109",
            story="The Dorniers of Kampfgeschwader 2 are to bomb a convoy off Folkestone. The Bf 110s of ZG 26 stay close; you fly cover above them.",
            call="Convoy ahead. Keep the Spitfires away from the Dorniers!",
            goal=Goal("deliver", "Bring at least 6 of 9 Dorniers to the convoy", 6), extras=(Goal("shoot", "Shoot down 2 fighters yourself", 2, "fighter", True), ALIVE),
            waves=(Wave("do17", "KG 2", 9, role="raid"), Wave("bf110", "ZG 26", 3, -350, 0, 250), Wave("bf109", "III./JG 51", 5, -500, 500, 700),
                   Wave("hurricane", "No. 32 Squadron", 4, 6200, -900, 350, hunts_bombers=0.5, comes_towards=True), Wave("spitfire", "No. 74 Squadron", 4, 5000, 1500, 500, hunts_bombers=0.5, after=55, comes_towards=True)),
            reward="bf110", **_BREAD),
    Mission("lw-2", 2, LUFTWAFFE, "Sensitive target", "The Eyes of the Island", "12 August 1940", "09:30", "The radar station at Dover", "the radar station", (51.1310, 1.335), (-8500, 6500), 1700,
            "Erprobungsgruppe 210", "bf110", "The tall masts on the English coast see every formation long before it arrives. Erprobungsgruppe 210 is to blind them with bombs. "
            "The masts are hard to hit; the buildings beneath them matter more.", "Masts ahead. Go for the buildings!",
            Goal("destroy", "Destroy 3 buildings of the radar station", 3, "hut"), (Goal("destroy", "Bring down 1 mast", 1, "mast"), ALIVE),
            (Wave("bf110", "Erprobungsgruppe 210", 3, role="strike"), Wave("spitfire", "No. 54 Squadron", 3, 4000, -2500, 900, after=70, comes_towards=True)),
            "bf109f", "Erprobungsgruppe 210 under Hauptmann Walter Rubensdörffer attacked four radar stations that morning. At Dover, huts and electrical equipment were damaged, but the masts stayed up. "
            "Three stations were off the air for some hours. The Luftwaffe never understood how much Britain depended on them.", (20, 1300, 2100), load=("bomb", 6),
            groups=(Group("mast", "Mast", ((0, -95), (0, -33), (0, 33), (0, 95)), RAF), Group("hut", "Building", ((-90, -120), (-110, -20), (-80, 90), (90, -60), (100, 70)), RAF),
                    Group("flak", "Anti-aircraft gun", ((-210, -190), (-200, 200), (210, 10)), RAF))),
    Mission("lw-3", 3, LUFTWAFFE, "Dogfight", "Free Hunt", "18 August 1940", "13:55", "Near Canterbury, Kent", "Canterbury", (51.280, 1.080), (-9000, 6000), 5200,
            "III./JG 26", "bf109", "Oberleutnant Gerhard Schöpfel leads III./JG 26 ahead of the bombers. Below you, the Hurricanes of No. 501 Squadron are circling to gain height. "
            "They have not seen you. The sun is behind you.", "Hurricanes below. They have not seen us!",
            Goal("shoot", "Shoot down 4 Hurricanes, together with your Gruppe", 4, "hurricane"), (Goal("shoot", "Shoot down 3 Hurricanes yourself", 3, "hurricane", True), Goal("spare", "Lose no more than 2 of our aircraft", 2, "own")),
            (Wave("bf109", "III./JG 26", 7), Wave("hurricane", "No. 501 Squadron", 8, 1700, 200, -650, dozes=40)),
            "fw190", "Schöpfel dived on the Hurricanes near Canterbury and shot down four of them within about two minutes. One of the British pilots was killed and three were wounded.", (18, 1700, 2600)),
    Mission("lw-4", 4, LUFTWAFFE, "Escape", "The Red Light", "15 September 1940", "15:10", "The Channel, from Folkestone to Cap Gris-Nez", "the French coast", (50.872, 1.590), (22000, -27000), 3600,
            "JG 53", "bf109", "London was at the very limit of your range. The red fuel light is on, the Channel is wide, and the Spitfires know that you cannot stay and fight. "
            "Throttle back to save fuel, or dive to gain speed.", "Red light! Home, straight across the Channel!",
            Goal("reach", "Reach the French coast"), (Goal("fuel", "Arrive with 15 % of the fuel", 15), Goal("shoot", "Shoot down 1 pursuer yourself", 1, "fighter", True)),
            (Wave("bf109", "JG 53", 4, role="flee"), Wave("spitfire", "No. 41 Squadron", 3, -1300, 300, 300), Wave("spitfire", "No. 92 Squadron", 3, -900, -2000, 500, after=50), Wave("hurricane", "No. 501 Squadron", 2, 3000, 1500, 200, after=110, comes_towards=True)),
            "bf109g", "Over London, a Bf 109 had fuel for only about ten minutes of fighting. On the way back, many pilots watched the red light and the water below, and some did not make it. "
            "The short range of the 109 was one of the reasons why the Luftwaffe lost the battle.", (40, 1300, 2300), "broken", yellow_noses=True, fuel=305, limit=460),
    Mission("lw-5", 5, LUFTWAFFE, "Chase", "Hunting the Tangmere Wing", unit="II./JG 26", plane="bf109f", target_name="the English coast", comes_from=(-32000, 15500), height=4200,
            story="A wing of Spitfires has come over from Tangmere and has been scattered. The last of them are running for the English coast. Catch them before they get there.",
            call="Spitfires ahead, running for home. After them!",
            goal=Goal("shoot", "Shoot down 3 Spitfires before they reach England", 3, "spitfire5"), extras=(Goal("shoot", "Shoot down 2 yourself", 2, "spitfire5", True), ALIVE),
            waves=(Wave("bf109f", "II./JG 26", 5, 0, 0, 500), Wave("spitfire5", "Tangmere Wing", 6, 1500, 0, 0, role="flee"), Wave("spitfire5", "Tangmere Wing", 2, 2500, 1800, 600, after=60, comes_towards=True)),
            reward="bf109k", limit=420, **_WING),
    Mission("lw-6", 6, LUFTWAFFE, "Interception", "Operation Thunderbolt", unit="III./JG 26", plane="fw190",
            story="The battleships are passing Dover in daylight, with a roof of fighters above them. Now torpedo planes are coming in low over the waves. They must not get close to the ships.",
            call="Torpedo planes, very low! Stop them!",
            goal=Goal("stop", "Let no more than 2 Swordfish drop their torpedoes", 2), extras=(Goal("shoot", "Shoot down 2 Swordfish yourself", 2, "swordfish", True), Goal("shoot", "Shoot down 1 Spitfire yourself", 1, "fighter", True)),
            waves=(Wave("swordfish", "825 Squadron", 6, role="raid"), Wave("spitfire5", "No. 72 Squadron", 4, -500, 300, 260), Wave("fw190", "III./JG 26", 5, 6500, 800, 450, hunts_bombers=0.5, comes_towards=True)),
            reward="fw190d", **_DASH),
    Mission("lw-7", 7, LUFTWAFFE, "Bombing", "Ships off Dieppe", "19 August 1942", "midday", "The sea off Dieppe", "the ships", (49.985, 1.080), (-9500, 6000), 1900,
            "JG 26", "fw190", "Allied troops have landed at Dieppe and are being taken off again. The sea is full of destroyers and landing craft. The Fw 190s carry bombs. "
            "The orange circle shows where a bomb would fall.", "Ships everywhere. Pick a target and dive!",
            Goal("destroy", "Sink 4 ships", 4), (Goal("destroy", "Sink a destroyer", 1, "destroyer"), Goal("shoot", "Shoot down 1 Spitfire yourself", 1, "fighter", True)),
            (Wave("fw190", "JG 26", 4, role="strike"), Wave("fw190", "JG 2", 3, -400, 600, 700), Wave("spitfire9", "RAF Fighter Command", 3, 3500, 2500, 900, after=50, comes_towards=True), Wave("spitfire5", "RAF Fighter Command", 2, 3500, -2500, 700, after=130, comes_towards=True)),
            "me262", "The raid on Dieppe led to one of the biggest air battles of the war. The RAF lost about 106 aircraft, the Luftwaffe 48. A Fw 190 hit the destroyer HMS Berkeley with bombs, "
            "and she had to be sunk. 33 landing craft were lost, too.", (30, 1200, 2000), load=("bomb", 6),
            groups=(Group("destroyer", "Destroyer", ((900, -700), (500, 1100)), RAF, 5.0), Group("landing", "Landing craft", ((0, 0), (180, 260), (-260, 240), (-150, -330), (260, -240), (420, 330), (-430, -80), (60, 560)), RAF, 3.0),
                    Group("freighter", "Transport", ((-250, 800), (300, -900)), RAF, 3.0))),
)

CAMPAIGNS: dict[Side, tuple[Mission, ...]] = {RAF: _RAF, LUFTWAFFE: _LUFTWAFFE}
MISSIONS = _RAF + _LUFTWAFFE
FIRST_PLANES = {RAF: "hurricane", LUFTWAFFE: "bf109"}
