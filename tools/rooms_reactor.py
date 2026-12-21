"""Rooms of the Selene Nuclear Plant (ctcdungeons:nuclear_plant). Run python tools/rooms_reactor.py.

Three zones, from the airlock inwards: turbine (turbine hall and its service rooms), fuel (fuel handling and storage)
and reactor (steam generators, control-rod drives and the breached core, where the boss waits). The builder is the
shared one in dungeon_room.py; this file only touches templates under room/{turbine,fuel,reactor}.
"""
import math
from collections import deque

from dungeon_room import AIR, Room, Style

IRON = "createdeco:industrial_iron_sheet_metal"
COPPER = "createdeco:copper_sheet_metal"
GLASS = "createdeco:industrial_iron_window"
WHITE = "minecraft:deepslate_tiles"
LIGHT = "minecraft:polished_deepslate"
GRAY = "minecraft:gray_concrete"
YELLOW = "minecraft:yellow_concrete"
BLACK = "minecraft:black_concrete"
BLACKSTONE = "minecraft:polished_blackstone_bricks"
BASALT = "minecraft:polished_basalt"
MAGMA = "minecraft:magma_block"
TANK = "ctcdungeons:rusty_tank"
DECK = "ctcdungeons:weathered_deck"
RAIL = "minecraft:iron_bars"
LAMP = "ctcdungeons:dungeon_lamp"
CHAIN = "minecraft:chain"
ROD = "minecraft:end_rod"
GREEN = "minecraft:verdant_froglight"
ORANGE = "minecraft:ochre_froglight"
POOL = "minecraft:cyan_stained_glass"
MOON = "ad_astra:moon_stone"
MOB_COUNT = {"turbine": 9, "fuel": 11, "reactor": 12}
DIRECTIONS = {"north": (0, 0, -1), "east": (1, 0, 0), "south": (0, 0, 1), "west": (-1, 0, 0),
              "up": (0, 1, 0), "down": (0, -1, 0)}


class Plant(Style):
    """Pressure hulls with illuminated service channels and zone-specific guidance strips."""
    solid = LIGHT

    def __init__(self, zone):
        self.zone = zone
        self.wallstone, self.band, self.light = {
            "turbine": (WHITE, "minecraft:cyan_concrete", "minecraft:sea_lantern"),
            "fuel": (LIGHT, "minecraft:green_concrete", GREEN),
            "reactor": (BLACKSTONE, "minecraft:orange_concrete", ORANGE),
        }[zone]
        self.solid = self.wallstone

    def wall(self, room, x, y, z):
        k = x if z in (0, room.d-1) else z
        bay = k % 8
        if bay == 0 or y in (1, 7, room.h-3):
            return IRON, None
        if y == 2 or y == room.h-4:
            return self.band, None
        if 3 <= y <= 5 and 2 <= bay <= 6:
            return (self.light if bay == 2 and y == 4 else GLASS if y == 4 else GRAY), None
        if y > 7 and bay in (3,4,5):
            return (self.light if bay == 4 and y%6 == 3 else MOON if bay == 4 else GRAY), None
        return self.wallstone, None

    def floor(self, room, x, z):
        a, b = sorted((abs(x-room.w/2+.5), abs(z-room.d/2+.5)))
        if a < 2:
            return IRON, None
        if a < 3:
            return (self.light if int(b)%6 == 2 else self.band), None
        if x%6 == 0 or z%6 == 0:
            return GRAY, None
        if self.zone == "reactor":
            return room.pick({BASALT: 6, BLACKSTONE: 4, "minecraft:blackstone": 2, MAGMA: 1}), None
        return (LIGHT if (x//6+z//6)%2 else "minecraft:deepslate_bricks"), None

    def ceiling(self, room, x, z):
        a = min(abs(x-room.w/2+.5), abs(z-room.d/2+.5))
        if a < 1 and (x+z)%12 in (0,1,2):
            return self.light, None
        if a < 3 or x%8 == 0 or z%8 == 0:
            return IRON, None
        return self.wallstone, None


def disc(x, z, radius):
    for i in range(-radius, radius+1):
        for j in range(-radius, radius+1):
            d = round(math.hypot(i, j))
            if d <= radius:
                yield x+i, z+j, d


def hall(zone, name, kind, w, h, d):
    r = Room(name, Plant(zone), w, h, d, kind)
    # Chamfered overhead frames turn the rectangular shell into a pressure hull.
    for along_x, span, depth in ((True,w,d),(False,d,w)):
        for k in range(4,span-3,8):
            for offset in range(1,7):
                for side in (offset,depth-1-offset):
                    x,z = (k,side) if along_x else (side,k)
                    bottom = 1 if offset == 1 else h-9+offset
                    r.fill(x,bottom,z,x,h-2,z,IRON)
                    r.put(x,4 if offset == 1 else bottom,z,
                          r.style.light if offset == 4 else r.style.band)
            if along_x:
                r.fill(k,h-2,6,k,h-2,d-7,IRON)
            else:
                r.fill(6,h-2,k,w-7,h-2,k,IRON)
    # Broken conduit runs and exposed lunar rock behind torn armour.
    for i in range(3):
        center = 5+(sum(map(ord,name))+i*11)%(w-10)
        z = (d-1 if i==1 else 0)
        for x in range(center-4,center+5):
            for y in range(h-10,h-2):
                dist = math.hypot(x-center,y-h+6)
                if dist + ((x*17+y*7)%5)*.35 < 4:
                    r.set(x,y,z,MOON if dist<2 else "minecraft:cracked_deepslate_tiles")
        for x in (center-2,center+1):
            depth = 2+(x+i)%5
            r.fill(x,h-depth-2,1 if z==0 else d-2,x,h-2,1 if z==0 else d-2,CHAIN)
    return r


def cylinder(r, axis, cx, cy, cz, rad, length, shell, cap=None, hollow=True):
    """A cylinder along x or z, centred at (cx, cy) in its cross-section, starting at cz along the axis."""
    for t in range(length):
        for a, b, d in disc(0, 0, rad):
            if hollow and d < rad and t not in (0, length-1):
                continue
            mat = cap if cap and t in (0, length-1) else shell
            if axis == "x":
                r.put(cz+t, cy+b, cx+a, mat)
            else:
                r.put(cx+a, cy+b, cz+t, mat)


def column(r, x, z, rad, y0, y1, shell, band=None, every=4):
    for y in range(y0, y1+1):
        for i, k, d in disc(x, z, rad):
            if d == rad:
                r.put(i, y, k, band if band and (y-y0) % every == 0 else shell)


def console(r, x, z, facing="south"):
    r.fill(x-2, 1, z, x+2, 1, z, IRON)
    r.fill(x-2, 2, z, x+2, 2, z, "minecraft:polished_andesite_slab", {"type": "bottom"})
    for i in (-2, 0, 2):
        r.put(x+i, 2, z, "minecraft:lever", {"face": "floor", "facing": facing})
    r.put(x-1, 2, z, "minecraft:redstone_lamp")
    r.put(x+1, 2, z, "minecraft:daylight_detector")


def glow_pool(r, x, z, rad):
    """A shallow, glowing coolant pool covered by glass: safe to walk on."""
    for i, k, d in disc(x, z, rad):
        if not r.interior(i, 1, k) or r.door_zone(i, 1, k):
            continue
        if d == rad:
            r.put(i, 1, k, IRON)
        else:
            r.set(i, 0, k, r.style.light)
            r.put(i, 1, k, POOL)


def casks(r, x0, z0, nx, nz, height=3):
    for i in range(nx):
        for k in range(nz):
            x, z = x0 + i*3, z0 + k*3
            for y in range(1, height+1):
                for dx in (0, 1):
                    for dz in (0, 1):
                        r.put(x+dx, y, z+dz, YELLOW if y == 2 else TANK)
            r.put(x, height+1, z, "minecraft:polished_andesite_slab", {"type": "bottom"})


def rod_rack(r, x0, z0, nx, nz):
    """Racks of glowing fuel rods in steel frames."""
    for i in range(nx):
        for k in range(nz):
            x, z = x0 + i*2, z0 + k*2
            r.put(x, 1, z, IRON)
            r.put(x, 2, z, ROD, {"facing": "up"})
            r.put(x, 3, z, ROD, {"facing": "up"})
    r.fill(x0-1, 4, z0-1, x0+nx*2-1, 4, z0-1, IRON)
    r.fill(x0-1, 4, z0+nz*2-1, x0+nx*2-1, 4, z0+nz*2-1, IRON)


def catwalk(r, x0, x1, z, y):
    r.fill(x0, y, z-1, x1, y, z+1, DECK)
    r.fill(x0, y+1, z-2, x1, y+1, z-2, RAIL)
    r.fill(x0, y+1, z+2, x1, y+1, z+2, RAIL)


def ladder(r, x, z, top, facing):
    for y in range(1, top+1):
        r.put(x, y, z, "minecraft:ladder", {"facing": facing})


def hazard_sign(r, x, y, z):
    # Yellow-black trefoil plate on a wall
    for i in (-1, 0, 1):
        for k in (-1, 0, 1):
            r.set(x+i, y+k, z, BLACK if (i == 0) != (k == 0) else YELLOW)


# ------------------------------------------------------------------ turbine zone


def turbine():
    r = hall("turbine", "airlock_hall", "start", 36, 18, 36)
    # Decontamination showers and suit lockers either side of the entry
    for x in (6, 29):
        for z in range(8, 28, 4):
            r.fill(x, 1, z, x, 3, z, IRON)
            r.put(x, 4, z, "minecraft:iron_trapdoor", {"facing": "east", "half": "top", "open": False})
    for z in (8, 27):
        r.fill(11, 1, z, 24, 1, z, "minecraft:smooth_stone_slab", {"type": "bottom"})
    glow_pool(r, 18, 9, 3)
    hazard_sign(r, 18, 11, 1)
    # Paired scanner arches over the arrival deck
    for z in (20, 27):
        for x in range(11,26):
            a = abs(x-18)
            y = 9-max(0,a-4)
            r.fill(x,1 if a==7 else y,z,x,y+1,z,IRON)
            r.put(x,y,z,r.style.light if a<5 else WHITE)
    r.spawn(18, 24)
    r.exit(14, 24)
    yield r

    r = hall("turbine", "turbine_hall", "combat", 44, 22, 42)
    for z in (11, 30):
        cylinder(r, "x", z, 6, 6, 4, 32, WHITE, cap=IRON)
        for x in range(8, 38, 6):
            for a, b, d in disc(0, 0, 5):
                if d == 5:
                    r.put(x, 6+b, z+a, IRON)
        r.fill(4, 1, z-2, 7, 9, z+2, COPPER)  # generator
        r.put(5, 10, z, LAMP)
    # Overhead crane on rails
    for x in range(2, 42):
        r.put(x, 18, 3, IRON)
        r.put(x, 18, 38, IRON)
    r.fill(26, 17, 3, 27, 17, 38, "minecraft:yellow_concrete")
    r.fill(26, 10, 20, 26, 16, 20, CHAIN)
    r.fill(25, 9, 19, 27, 9, 21, IRON)
    yield r

    r = hall("turbine", "condenser_bay", "combat", 38, 20, 38)
    for x in (9, 28):
        for z in (9, 28):
            column(r, x, z, 3, 1, 14, LIGHT, IRON)
            r.fill(x, 15, z, x, 18, z, "ctcdungeons:rusty_pipe", {"up": True, "down": True})
    for z in (9, 28):
        r.pipe([(12, 10, z), (25, 10, z)])
    glow_pool(r, 19, 19, 4)
    yield r

    r = hall("turbine", "control_room", "combat", 36, 18, 34)
    for x in (10, 25):
        for z in (8, 14, 21):
            console(r, x, z)
    # Glazed supervisor booth on the north wall, reached by ladders
    r.fill(10, 7, 2, 25, 7, 6, DECK)
    for x in range(10, 26):
        r.put(x, 8, 6, RAIL)
        r.fill(x, 9, 6, x, 11, 6, GLASS if x % 3 else IRON)
    r.fill(10, 12, 2, 25, 12, 6, IRON)
    ladder(r, 9, 4, 8, "east")
    ladder(r, 26, 4, 8, "west")
    for x in (12, 23):
        console(r, x, 4, "north")
    hazard_sign(r, 18, 10, 33)
    yield r


# ------------------------------------------------------------------ fuel zone


def fuel():
    r = hall("fuel", "spent_fuel_pool", "combat", 40, 20, 40)
    for x, z in ((11, 11), (28, 11), (11, 28), (28, 28)):
        glow_pool(r, x, z, 6)
    for x, z in ((11, 11), (28, 28)):
        rod_rack(r, x-2, z-2, 3, 3)
    catwalk(r, 3, 36, 20, 8)
    for x in (4, 35):
        r.fill(x, 1, 18, x, 7, 18, IRON)
        ladder(r, x, 17, 9, "north")
    yield r

    r = hall("fuel", "cask_store", "combat", 38, 18, 38)
    casks(r, 5, 5, 3, 3)
    casks(r, 25, 5, 3, 3)
    casks(r, 5, 25, 3, 3)
    casks(r, 25, 25, 3, 3, 2)
    r.fill(2, 14, 19, 35, 14, 19, IRON)
    r.fill(18, 8, 19, 18, 13, 19, CHAIN)
    r.fill(17, 7, 18, 19, 7, 20, YELLOW)
    yield r

    r = hall("fuel", "rod_crane", "combat", 42, 22, 40)
    for x in (6, 30):
        rod_rack(r, x, 6, 4, 4)
        rod_rack(r, x, 27, 4, 4)
    for z in (4, 35):
        r.fill(2, 17, z, 39, 17, z, IRON)
    r.fill(20, 16, 4, 21, 16, 35, YELLOW)
    r.fill(20, 9, 15, 20, 15, 15, CHAIN)
    cylinder(r, "z", 20, 7, 13, 1, 5, LIGHT, cap=IRON, hollow=False)
    yield r

    r = hall("fuel", "centrifuge_line", "combat", 40, 20, 36)
    for x in range(7, 34, 6):
        for z in (8, 27):
            column(r, x, z, 1, 1, 9, LIGHT, GREEN, 3)
            r.put(x, 10, z, IRON)
    for z in (8, 27):
        r.pipe([(5, 11, z), (35, 11, z)])
    yield r


# ------------------------------------------------------------------ reactor zone


def reactor():
    r = hall("reactor", "steam_generators", "combat", 42, 24, 42)
    for x, z in ((11, 11), (30, 11), (11, 30), (30, 30)):
        column(r, x, z, 4, 1, 18, TANK, IRON, 5)
        r.fill(x, 19, z, x, 22, z, "ctcdungeons:rusty_pipe", {"up": True, "down": True})
        for i, k, d in disc(x, z, 3):
            r.put(i, 1, k, MAGMA)
    catwalk(r, 3, 38, 21, 10)
    for x in (4, 37):
        r.fill(x, 1, 19, x, 9, 19, IRON)
        ladder(r, x, 18, 11, "north")
    yield r

    r = hall("reactor", "control_rod_drive", "combat", 40, 22, 40)
    for x in range(9, 32, 5):
        for z in range(9, 32, 5):
            if abs(x-20) < 4 and abs(z-20) < 4:
                continue
            r.fill(x, 12, z, x, 20, z, IRON)
            r.fill(x, 5, z, x, 11, z, RAIL)
            r.put(x, 4, z, ORANGE)
    glow_pool(r, 20, 20, 3)
    yield r

    r = hall("reactor", "blaze_nest", "combat", 40, 24, 40)
    # A breach in the containment: scorched floor, magma pits under grates, slag mounds
    for x, z, d in disc(20, 20, 15):
        if d <= 13 and r.rng.random() < .35:
            r.set(x, 0, z, MAGMA)
    for x, z in ((10, 10), (30, 12), (12, 29), (28, 28)):
        for i, k, d in disc(x, z, 3):
            h = max(0, 3-d+r.rng.randrange(0, 2))
            if h:
                r.fill(i, 1, k, i, h, k, r.rng.choice(("minecraft:blackstone", BASALT, MAGMA)))
    for x in range(3, 37, 6):
        r.fill(x, 14, 3, x, 21, 3, "minecraft:cracked_polished_blackstone_bricks")
    yield r


def caches(zone, index):
    r = hall(zone, ("regolith_breach", "coolant_leak", "core_seep")[index], "ore", 34, 18, 34)
    for x, z in ((9, 9), (24, 9), (9, 24), (24, 24)):
        for i, k, d in disc(x, z, 4):
            height = max(0, 4-d+r.rng.randrange(-1, 2))
            if height:
                rock = (MOON, "ad_astra:moon_cobblestone", "minecraft:blackstone")[index]
                r.fill(i, 1, k, i, height, k, r.rng.choice((rock, GRAY if index < 2 else BASALT)))
                if d in (2, 3) and r.rng.random() < .55:
                    r.ore(i, height, k)
        r.put(x, 7, z, r.style.light)
        r.fill(x, 8, z, x, 16, z, CHAIN)
    yield r

    r = hall(zone, ("shift_lockers", "isotope_vault", "core_samples")[index], "treasure", 30, 16, 28)
    for x in (8, 21):
        r.fill(x-2, 1, 4, x+2, 6, 4, IRON)
        hazard_sign(r, x, 8, 1)
        r.chest(x, 1, 7, "south", True)
    if index == 0:
        for x in range(4, 26, 2):
            r.put(x, 1, 24, "minecraft:iron_door", {"facing": "north", "half": "lower"})
            r.put(x, 2, 24, "minecraft:iron_door", {"facing": "north", "half": "upper"})
    elif index == 1:
        rod_rack(r, 11, 18, 4, 2)
    else:
        glow_pool(r, 15, 19, 3)
    yield r


def core():
    r = hall("reactor", "reactor_core", "boss", 46, 34, 46)
    # The breached pressure vessel hangs over a glowing pit; the arena is the ring around it
    for x, z, d in disc(23, 23, 6):
        r.set(x, 0, z, ORANGE if d <= 3 else MAGMA)
    # Raised crucible with a solid floor and a continuous basalt lip.
    for x,z,d in disc(23,23,4):
        r.set(x,0,z,BASALT)
        r.put(x,1,z,"minecraft:lava" if d<4 else BLACKSTONE)
    for y in range(14, 30):
        rad = 6 if y < 26 else 6 - (y-25)
        for x, z, d in disc(23, 23, rad):
            if d == rad and not (y < 19 and (x-23) > 2 and r.rng.random() < .7):
                r.put(x, y, z, IRON if y % 4 == 0 else "minecraft:cut_copper" if y % 4 == 2 else LIGHT)
    # The ruptured shell exposes incandescent fuel behind three containment rings.
    for x,z,d in disc(23,23,13):
        if d <= 3:
            r.fill(x,14,z,x,25,z,ORANGE if d<3 else "minecraft:orange_stained_glass")
        for y,radius in ((10,9),(17,11),(25,13)):
            if radius-1 <= d <= radius:
                r.put(x,y,z,IRON if d==radius else ORANGE)
                r.put(x,y+1,z,GRAY if d==radius else "minecraft:orange_stained_glass")
                if d==radius and (x==23 or z==23):
                    r.fill(x,y+2,z,x,32,z,IRON)
    # Control rods dropping into the vessel, chains to the ceiling
    for x, z in ((21, 21), (25, 21), (21, 25), (25, 25), (23, 23)):
        r.fill(x, 30, z, x, 32, z, CHAIN)
        r.fill(x, 15, z, x, 29, z, RAIL)
    # Four coolant pumps in the corners, piped to the vessel
    for x in (9, 36):
        for z in (9, 36):
            column(r, x, z, 3, 1, 12, TANK, YELLOW, 4)
            r.pipe([(x, 13, z), (x, 20, z), (23 + (5 if x > 23 else -5), 20, z),
                    (23 + (5 if x > 23 else -5), 20, 23)])
    # Inspection ring at y 12 with ladders
    for x, z, d in disc(23, 23, 21):
        if 18 <= d <= 20 and abs(abs(x-23)-abs(z-23)) < 9:
            r.put(x, 12, z, DECK)
        if d == 18 and abs(abs(x-23)-abs(z-23)) < 9:
            r.put(x, 13, z, RAIL)
    for x, facing in ((4, "south"), (41, "south")):
        r.fill(x, 1, 29, x, 12, 29, IRON)
        ladder(r, x, 30, 13, facing)
        r.clear_above(x, 13, 30, 3)
    for x, z, d in disc(23, 23, 14):
        if d == 10 and (x+z) % 3 == 0:
            r.set(x, 0, z, ORANGE)
    r.boss(23, 34)
    r.exit(23, 40)
    r.chest(19, 1, 40, "north", True)
    r.chest(27, 1, 40, "north", True)
    yield r


# ------------------------------------------------------------------ finishing


def finish(r):
    """Places the mobs and the supply chest on the floor that joins the four doors, and connects block shapes."""
    cx, cz = r.w//2, r.d//2

    def walkable(x, z):
        return r.free(x, 1, z) and r.free(x, 2, z)

    queue = deque([(cx, 1)])
    seen = set()
    while queue:
        x, z = queue.popleft()
        if (x, z) in seen or not walkable(x, z):
            continue
        seen.add((x, z))
        queue.extend([(x+1, z), (x-1, z), (x, z+1), (x, z-1)])
    assert {(cx, r.d-2), (1, cz), (r.w-2, cz)} <= seen, r.name
    for (x, y, z), tag in r.markers.items():
        if not tag.startswith("ore") and y == 1:
            assert any((x+i, z+k) in seen for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1), (0, 0))), (r.name, tag, x, z)
    if r.kind != "start":
        spots = [(x, z) for x, z in sorted(seen) if r.standable(x, 1, z, 3)
                 and r.get(x, 0, z) != MAGMA and not r.near_marker(x, 1, z, 2) and min(x, z, r.w-1-x, r.d-1-z) >= 4]
        r.rng.shuffle(spots)
        chosen = []
        for _ in range(MOB_COUNT[r.style.zone]):
            spot = max(spots, key=lambda p: min(((p[0]-a)**2+(p[1]-b)**2 for a, b in chosen), default=0))
            chosen.append(spot)
            spots.remove(spot)
            r.mob(*spot)
        if r.kind in ("combat", "ore"):
            x, z = max(((x, z) for x, z in spots if (x, z+1) in seen and not r.near_marker(x, 1, z, 2)
                        and min(abs(x-cx), abs(z-cz)) >= 3),
                       key=lambda p: sum(r.get(p[0]+dx, 1, p[1]+dz) != AIR for dx, dz in ((1, 0), (-1, 0), (0, -1))))
            r.chest(x, 1, z)
    for (x, y, z), (name, _, _) in list(r.blocks.items()):
        if name in (TANK, DECK, RAIL):
            props = {}
            for side, (dx, dy, dz) in DIRECTIONS.items():
                if name == RAIL and dy:
                    continue
                other = r.get(x+dx, y+dy, z+dz)
                props[side] = other == name or name == RAIL and other in (IRON, LIGHT, WHITE)
            r.set(x, y, z, name, props)
    r.validate()
    return r


def rooms():
    for i, (zone, group) in enumerate((("turbine", turbine), ("fuel", fuel), ("reactor", reactor))):
        for room in group():
            yield finish(room)
        for room in caches(zone, i):
            yield finish(room)
    for room in core():
        yield finish(room)


if __name__ == "__main__":
    for room in rooms():
        room.save(room.style.zone)
