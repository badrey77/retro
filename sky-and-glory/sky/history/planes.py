"""The aircraft of 1940. Speeds are true airspeeds in level flight, at the height where the type was fastest."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Side(Enum):
    RAF = "Royal Air Force"
    LUFTWAFFE = "Luftwaffe"

    @property
    def enemy(self) -> "Side":
        return Side.LUFTWAFFE if self is Side.RAF else Side.RAF


@dataclass(frozen=True)
class Gun:
    name: str
    count: int
    rounds: int       # for each gun
    rate: float       # rounds per second and gun
    muzzle: float     # m/s
    damage: float     # of one round
    offset: float     # from the middle of the aircraft
    is_cannon: bool = False


@dataclass(frozen=True)
class PlaneType:
    key: str
    name: str
    side: Side
    span: float
    length: float
    top_speed: float       # m/s
    best_height: float     # m
    climb: float           # m/s
    stall: float           # m/s, without flaps
    drag_in_turns: float   # how much speed a tight turn costs
    roll: float            # degrees per second
    toughness: float
    guns: tuple[Gun, ...] = ()
    gunner: float = 0.0    # strength of the defensive fire
    crew: int = 1
    is_bomber: bool = False
    has_carburettor: bool = False    # the early Merlin starves when the nose is pushed down
    cruise: float = 92.0
    note: str = ""
    since: int = 1940            # first year in service
    low_share: float = 0.83      # of the top speed that is left near the ground
    paint: str = "early"

    @property
    def safe_dive(self) -> float:
        return max(200.0, self.top_speed * 1.15)


BROWNING = dict(name=".303 Browning", count=8, rounds=300, rate=19.0, muzzle=745.0, damage=1.0)
MG17 = dict(name="7.92 mm MG 17", rounds=1000, rate=18.0, muzzle=755.0, damage=1.0)
MGFF = dict(name="20 mm MG FF", rate=8.8, muzzle=590.0, damage=8.0, is_cannon=True)

BROWNINGS4 = dict(name=".303 Browning", count=4, rounds=350, rate=19.0, muzzle=745.0, damage=1.0)
HISPANO = dict(name="20 mm Hispano", rate=10.0, muzzle=860.0, damage=9.0, is_cannon=True)
MG131 = dict(name="13 mm MG 131", count=2, rounds=300, rate=15.0, muzzle=750.0, damage=2.2)
MG151 = dict(name="20 mm MG 151", rate=12.0, muzzle=750.0, damage=9.0, is_cannon=True)
MK108 = dict(name="30 mm MK 108", rate=10.5, muzzle=540.0, damage=26.0, is_cannon=True)

PLANES = {plane.key: plane for plane in (
    PlaneType("spitfire", "Supermarine Spitfire Mk I", Side.RAF, 11.23, 9.12, 158, 6100, 14.2, 33, 1350, 120, 58,
              (Gun(offset=2.6, **BROWNING),), has_carburettor=True, note="Fast, and turns inside a 109"),
    PlaneType("hurricane", "Hawker Hurricane Mk I", Side.RAF, 12.19, 9.58, 146, 5300, 12.4, 32, 1330, 105, 72,
              (Gun(offset=2.2, **BROWNING),), has_carburettor=True, note="Slower, but sturdy and nimble"),
    PlaneType("bf109", "Messerschmitt Bf 109 E", Side.LUFTWAFFE, 9.87, 8.64, 157, 5000, 15.4, 39, 1950, 118, 58,
              (Gun(count=2, offset=0.2, **MG17), Gun(count=2, rounds=60, offset=2.3, **MGFF)),
              note="Climbs and dives best, turns wide"),
    PlaneType("bf110", "Messerschmitt Bf 110 C", Side.LUFTWAFFE, 16.25, 12.07, 154, 7000, 10.5, 43, 2700, 65, 95,
              (Gun(count=4, offset=0.4, **MG17), Gun(count=2, rounds=180, offset=0.3, **MGFF)), gunner=0.5, crew=2,
              note="Heavily armed, but clumsy"),
    PlaneType("ju87", "Junkers Ju 87 B Stuka", Side.LUFTWAFFE, 13.8, 11.0, 106, 4000, 6.0, 36, 1900, 70, 62,
              gunner=0.45, crew=2, is_bomber=True, cruise=78),
    PlaneType("do17", "Dornier Do 17 Z", Side.LUFTWAFFE, 18.0, 15.8, 114, 5000, 5.5, 42, 2600, 40, 105,
              gunner=0.8, crew=4, is_bomber=True, cruise=92),
    PlaneType("he111", "Heinkel He 111 H", Side.LUFTWAFFE, 22.6, 16.4, 121, 5000, 4.5, 40, 2800, 30, 130,
              gunner=0.9, crew=5, is_bomber=True, cruise=90),
    # later in the war
    PlaneType("spitfire2", "Supermarine Spitfire Mk II", Side.RAF, 11.23, 9.12, 160, 5400, 15.4, 33, 1330, 122, 62,
              (Gun(offset=2.6, **BROWNING),), has_carburettor=True, note="A Mk I with a stronger engine"),
    PlaneType("spitfire5", "Supermarine Spitfire Mk VB", Side.RAF, 11.23, 9.12, 166, 6000, 16.5, 34, 1380, 125, 64,
              (Gun(offset=3.4, **BROWNINGS4), Gun(count=2, rounds=60, offset=2.2, **HISPANO)), note="Two cannons, and a pleasure to turn", since=1941, paint="grey"),
    PlaneType("hurricane2", "Hawker Hurricane Mk IIC", Side.RAF, 12.19, 9.81, 150, 6700, 13.6, 34, 1420, 105, 78,
              (Gun(count=4, rounds=90, offset=2.4, **HISPANO),), note="Slow, with the punch of four cannons", since=1941, paint="grey"),
    PlaneType("spitfire9", "Supermarine Spitfire Mk IX", Side.RAF, 11.23, 9.47, 181, 7600, 20.0, 35, 1420, 128, 68,
              (Gun(offset=3.4, **BROWNINGS4), Gun(count=2, rounds=120, offset=2.2, **HISPANO)), note="The answer to the Fw 190", since=1942, paint="grey"),
    PlaneType("typhoon", "Hawker Typhoon Mk IB", Side.RAF, 12.67, 9.73, 184, 5800, 14.5, 39, 2200, 95, 95,
              (Gun(count=4, rounds=140, offset=2.4, **HISPANO),), note="Heavy, fast down low, hard to stop", since=1941, low_share=0.88, paint="grey"),
    PlaneType("tempest", "Hawker Tempest Mk V", Side.RAF, 12.49, 10.26, 194, 5200, 23.0, 38, 1750, 112, 92,
              (Gun(count=4, rounds=200, offset=2.4, **HISPANO),), note="The fastest of all near the ground", since=1944, low_share=0.90, paint="grey"),
    PlaneType("spitfire14", "Supermarine Spitfire Mk XIV", Side.RAF, 11.23, 9.96, 200, 7900, 25.0, 37, 1500, 125, 74,
              (Gun(offset=3.4, **BROWNINGS4), Gun(count=2, rounds=120, offset=2.2, **HISPANO)), note="Griffon engine: climbs like a rocket", since=1944, paint="grey"),
    PlaneType("bf109f", "Messerschmitt Bf 109 F", Side.LUFTWAFFE, 9.92, 8.94, 167, 5200, 18.0, 38, 1650, 125, 60,
              (Gun(count=2, rounds=500, offset=0.2, **{k: v for k, v in MG17.items() if k != "rounds"}), Gun(count=1, rounds=200, offset=0.0, **MG151)),
              note="Cleaner and better in turns than the E", since=1941, paint="grey"),
    PlaneType("bf109g", "Messerschmitt Bf 109 G-6", Side.LUFTWAFFE, 9.92, 8.95, 178, 6600, 19.0, 41, 1850, 115, 66,
              (Gun(offset=0.2, **MG131), Gun(count=1, rounds=150, offset=0.0, **MG151)), note="More power, more weight", since=1943, paint="grey"),
    PlaneType("bf109k", "Messerschmitt Bf 109 K-4", Side.LUFTWAFFE, 9.92, 8.95, 197, 7500, 23.5, 42, 1900, 112, 68,
              (Gun(offset=0.2, **MG131), Gun(count=1, rounds=65, offset=0.0, **MK108)), note="The last and fastest 109", since=1944, paint="grey"),
    PlaneType("fw190", "Focke-Wulf Fw 190 A", Side.LUFTWAFFE, 10.51, 8.95, 182, 6000, 16.5, 42, 1980, 160, 82,
              (Gun(count=2, offset=0.3, **MG17), Gun(count=4, rounds=170, offset=1.8, **MG151)), note="Rolls like nothing else, strong guns", since=1941, low_share=0.86, paint="grey"),
    PlaneType("fw190d", "Focke-Wulf Fw 190 D-9", Side.LUFTWAFFE, 10.51, 10.19, 191, 6600, 20.0, 42, 1950, 155, 80,
              (Gun(count=2, rounds=475, offset=0.3, **{k: v for k, v in MG131.items() if k not in ("count", "rounds")}), Gun(count=2, rounds=250, offset=1.6, **MG151)),
              note="The long-nosed Dora", since=1944, paint="grey"),
    PlaneType("me262", "Messerschmitt Me 262 A", Side.LUFTWAFFE, 12.51, 10.60, 242, 6000, 20.0, 50, 3300, 90, 88,
              (Gun(count=4, rounds=90, offset=0.3, **MK108),), note="A jet. Nobody catches you, but turn gently", since=1944, low_share=0.93, paint="grey"),
    PlaneType("swordfish", "Fairey Swordfish", Side.RAF, 13.87, 10.87, 62, 1500, 4.4, 24, 900, 70, 46, gunner=0.3, crew=3, is_bomber=True, cruise=50, paint="early"),
    PlaneType("v1", "V-1 flying bomb", Side.LUFTWAFFE, 5.37, 8.32, 178, 900, 2.0, 45, 2500, 40, 30, crew=0, is_bomber=True, cruise=150, since=1944, paint="grey"),
)}
