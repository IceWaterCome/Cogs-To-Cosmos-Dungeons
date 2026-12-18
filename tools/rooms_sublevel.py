"""Meridian substructure. Run python tools/rooms_sublevel.py to rebuild only these rooms."""
import math
from collections import deque

from dungeon_room import AIR, Room, Style

IRON = "createdeco:industrial_iron_sheet_metal"
BRASS = "createdeco:brass_sheet_metal"
COPPER = "createdeco:copper_sheet_metal"
TEAL = "minecraft:weathered_cut_copper"
RED = "minecraft:red_terracotta"
WHITE = "minecraft:smooth_stone"
DECK = "ctcdungeons:weathered_deck"
TANK = "ctcdungeons:rusty_tank"
BRICK = "minecraft:tuff_bricks"
DARK = "minecraft:deepslate_tiles"
SOOT = "minecraft:blackstone"
CHAIN = "minecraft:chain"
RAIL = "minecraft:iron_bars"
GLASS = "createdeco:industrial_iron_window"
LAMP = "ctcdungeons:dungeon_lamp"
GLOW = "minecraft:ochre_froglight"
COG = "ctcdungeons:rusty_large_cogwheel"
YELLOW = "minecraft:yellow_terracotta"
DIRECTIONS = {"north": (0, 0, -1), "east": (1, 0, 0), "south": (0, 0, 1), "west": (-1, 0, 0),
              "up": (0, 1, 0), "down": (0, -1, 0)}


class Works(Style):
    solid = BRICK

    def __init__(self, zone):
        self.zone = zone
        self.band, self.wallstone, self.light = {
            "cooling": (TEAL, BRICK, "minecraft:sea_lantern"),
            "assembly": (COPPER, "minecraft:bricks", GLOW),
            "ignition": (RED, DARK, "minecraft:shroomlight"),
        }[zone]

    def wall(self, room, x, y, z):
        k = x if z in (0, room.d-1) else z
        if y in (1, 6, 12) or k % 7 == 2:
            return IRON, None
        if y in (5, 11):
            return self.band, None
        if 7 <= y <= 9 and k % 7 in (4, 5, 6):
            return (self.light if k % 7 == 5 and y == 8 else GLASS), None
        return room.pick({self.wallstone: 13, "minecraft:cracked_deepslate_bricks": 1,
                          "minecraft:polished_tuff": 2}), None

    def floor(self, room, x, z):
        u, v = abs(x-room.w/2+.5), abs(z-room.d/2+.5)
        if min(u, v) < 2:
            return DECK, None
        if min(u, v) < 3:
            return (YELLOW if int(max(u, v)) % 6 < 3 and room.rng.random() < .78 else DARK), None
        return room.pick({BRICK: 9, "minecraft:polished_tuff": 6, "minecraft:andesite": 3,
                          "minecraft:cracked_stone_bricks": 2, "minecraft:mossy_stone_bricks": 1}), None

    def ceiling(self, room, x, z):
        return (IRON if x % 7 == 2 or z % 7 == 2 else DARK), None


def disc(x, z, radius):
    for i in range(-radius, radius+1):
        for j in range(-radius, radius+1):
            d = round(math.hypot(i, j))
            if d <= radius:
                yield x+i, z+j, d


def wheel(r, x, y, z, radius, material):
    # A deep flywheel with a recessed web and a proud hub.
    for i, j, d in disc(x, y, radius+1):
        a, b = abs(i-x), abs(j-y)
        if d == radius or d == radius+1 and (not a*b or abs(a-b) <= 1):
            r.put(i, j, z, material)
        elif d < radius and (not a*b or a == b):
            r.put(i, j, z, IRON)
    r.put(x, y, z, BRASS)
    r.put(x, y, z+1, COG, {"axis": "z"})


def lamp(r, x, y, z, length):
    r.fill(x, y-length, z, x, y-1, z, CHAIN)
    r.lantern(x, y-length-1, z)


def hall(zone, name, kind, w, h, d):
    r = Room(name, Works(zone), w, h, d, kind)
    cx, cz = w//2, d//2
    # Chamfer the corners and spring the barrel vault from projecting piers.
    for x in range(1, w-1):
        a = min(x, w-1-x)
        vault = max(0, 7-round(math.sqrt(max(0, 49-(7-min(a, 7))**2))))
        for z in range(1, d-1):
            b = min(z, d-1-z)
            if a+b <= 6:
                r.fill(x, 1, z, x, h-2, z, r.style.wallstone if a+b < 6 else IRON)
            if vault:
                r.fill(x, h-1-vault, z, x, h-2, z, r.style.wallstone)
            if a+b == 7:
                r.put(x, 3, z, r.style.band)
                if a == 3:
                    r.put(x, 4, z, LAMP)
        for z in (5, cz-5, cz+4, d-6):
            y = h-2-vault-max(0, 4-a)
            r.fill(x, y, z, x, h-2-vault, z, IRON)
            if a in (2, 3):
                r.fill(x, 1, z, x, y, z, IRON if a == 2 else r.style.wallstone)
                for k in (2, 6, y-1):
                    r.put(x, k, z, r.style.band)
            if a == 4:
                r.put(x, 4, z, LAMP)
                r.put(x, 3, z, IRON)
            if a == 7:
                lamp(r, x, y, z, 2+(z % 3))
    # Recessed blast doors, overhead colour band, inspection lights.
    for side in range(4):
        for u in range(-4, 4):
            x, z = ((cx+u, 1), (w-2, cz+u), (cx+u, d-2), (1, cz+u))[side]
            r.fill(x, 1 if u in (-4, 3) else 6, z, x, 7, z, IRON)
            r.put(x, 6, z, r.style.light if u in (-3, 2) else r.style.band)
            if u in (-4, 3):
                r.put(x, 3, z, LAMP)
        # Pipe risers follow the corners rather than running across a doorway.
        x = 1 if side < 2 else w-2
        z = 7 if side%2 else d-8
        r.pipe([(x, 1, z), (x, 10, z), (x, 10, cz)])
    # Cable drops, flaking brickwork and roof leaks cluster on one side of each hall.
    for x in (5, w-6):
        for z in (5, d-6):
            r.fill(x, 1, z, x, 3, z, IRON)
            r.put(x, 4, z, LAMP)
            r.fill(x, 5, z, x, h-3, z, CHAIN)
    for x in range(6, 14):
        z = d-3 if x < 10 else d-2
        for y in range(1, r.rng.randrange(2, 5)):
            r.put(x, y, z, r.rng.choice((BRICK, "minecraft:tuff", "minecraft:cracked_stone_bricks")))
        if zone == "cooling":
            for y in range(h-2, h-r.rng.randrange(5, 12), -1):
                r.put(x, y, z, "minecraft:oak_leaves", {"persistent": True})
        elif x % 3 == 0:
            r.fill(x, h-r.rng.randrange(6, 11), z, x, h-2, z, CHAIN)
    # Red works pennant above the north lintel, with the surface gear insignia.
    if h >= 19:
        for i in range(-4, 5):
            r.fill(cx+i, 8+abs(i)//2, 1, cx+i, 16, 1, RED)
        r.fill(cx-5, 17, 1, cx+5, 17, 1, IRON)
        wheel(r, cx, 13, 2, 2, "minecraft:calcite")
    return r


def balcony(r, east=False):
    # A real walkable maintenance route, with a broken return at the far end.
    x = r.w-6 if east else 2
    r.fill(x, 6, 5, x+3, 6, r.d-11, DECK)
    lip = x if east else x+3
    r.fill(lip, 7, 6, lip, 7, r.d-12, RAIL)
    for z in (7, r.d//2, r.d-12):
        r.put(lip, 7, z, IRON)
        r.lantern(lip, 8, z, False)
        r.put(lip, 5, z, r.style.light)
    for i in (x+1, x+2):
        for k in range(7):
            r.clear_above(i, 2+min(k, 5), r.d-5-k, 3)
        r.stairs(i, r.d-5, "north", 0, 6, "minecraft:stone_brick_stairs")


def bell(r, x, z, radius, low):
    # Nested engine bell: the inner copper liner and the hot throat are visible from below.
    for y in range(low, r.h-1):
        rad = max(2, radius-(y-low)//2) if y < low+radius*2 else max(3, radius-1)
        for i, k, d in disc(x, z, rad):
            if d == rad:
                mat = BRASS if y in (low, low+4) else IRON if y%4 else COPPER
                if y >= low+radius*2:
                    mat = RED if y%6 < 2 else WHITE
                r.put(i, y, k, mat)
            elif d == rad-1:
                r.put(i, y, k, COPPER if y%3 else DARK)
            elif y == low+4:
                r.put(i, y, k, GLOW)
    for off in (-radius, radius):
        r.pipe([(x+off, r.h-2, z), (x+off, low+3, z), (x+off, low+3, z+2)])


def tank(r, x, z, rad, height, breach=False):
    for i, k, d in disc(x, z, rad):
        for y in range(1, height+1):
            if d < rad and y not in (1, height):
                continue
            if breach and k >= z and (i-x-1)**2 + (y-height*.65)**2*.55 < 4+r.rng.random():
                continue
            mat = IRON if y in (1, 2, height//2, height) else TANK
            r.put(i, y, k, mat)
    r.fill(x-1, height+1, z-1, x+1, height+1, z+1, r.style.band)
    r.pipe([(x, height+2, z), (x, r.h-2, z)])
    r.put(x, 3, z-rad, LAMP)


def truss(r, x, z, top):
    for i in (-1, 1):
        for k in (-1, 1):
            r.fill(x+i, 1, z+k, x+i, top, z+k, IRON)
    for y in range(2, top, 4):
        r.fill(x-1, y, z-1, x+1, y, z+1, r.style.band)
        r.put(x, y+1, z+1, COG, {"axis": "z"})
    r.fill(x-1, top, z-1, x+1, top, z+1, IRON)


def hoist(r, z, height, hook):
    for x in (6, r.w-7):
        truss(r, x, z, height)
    for k in (z-1, z+1):
        r.fill(6, height, k, r.w-7, height, k, IRON)
        r.fill(6, height+3, k, r.w-7, height+3, k, COPPER)
        for x in range(6, r.w-6):
            y = height+abs(x%6-3)
            r.fill(x, max(height, y-1), k, x, y, k, BRASS)
    r.fill(hook-1, height-1, z-1, hook+1, height, z+1, IRON)
    r.fill(hook, 5, z, hook, height-2, z, CHAIN)
    r.fill(hook, 5, z, hook+1, 5, z, BRASS)
    r.put(hook+1, 6, z, YELLOW)
    lamp(r, 10, height, z+1, 2)


def pool(r, x, z, rad):
    for i, k, d in disc(x, z, rad):
        if min(abs(i-r.w//2+.5), abs(k-r.d//2+.5)) < 2:
            continue
        r.set(i, 0, k, IRON if d == rad else r.style.light if d == rad-1 and (i+k)%7 == 0 else "minecraft:water")


def cooling():
    r = hall("cooling", "flame_trench", "start", 38, 24, 38)
    bell(r, 19, 18, 6, 8)
    for x in (9, 28):
        for z in (10, 27):
            pool(r, x, z, 5)
            truss(r, x, z, 10)
            r.pipe([(x, 11, z), (x, 16, z), (19, 16, z)])
    for x in (14, 23):
        r.crates(x, 25, 2, 2, 2)
    for x in (14, 23):
        r.fill(x, 1, 19, x, 2, 19, IRON)
        r.put(x, 3, 19, LAMP)
    r.spawn(19, 25)
    r.exit(15, 22)
    r.chest(22, 1, 23)
    yield r

    r = hall("cooling", "pump_cathedral", "combat", 42, 23, 38)
    balcony(r)
    for x in (11, 30):
        for z in (10, 27):
            pool(r, x, z, 5)
            tank(r, x, z, 3, 13, x == 30 and z == 27)
        for dx in (-2, 2):
            r.pipe([(x+dx, 4, 13), (x+dx, 4, 24)])
            r.put(x+dx, 4, 18, "ctcdungeons:rusty_pump", {"facing": "south"})
    yield r

    r = hall("cooling", "turbine_lock", "combat", 44, 22, 32)
    for x in (11, 32):
        pool(r, x, 13, 6)
        for z in (10, 15):
            r.fill(x, 1, z, x, 8, z, IRON)
        r.fill(x, 8, 10, x, 8, 15, "ctcdungeons:rusty_shaft", {"axis": "z"})
        wheel(r, x, 8, 12, 6, TEAL)
    yield r

    r = hall("cooling", "broken_aqueduct", "combat", 36, 19, 42)
    for x in (9, 26):
        for z in (7, 16, 25, 34):
            truss(r, x, z, 7)
        for z in range(6, 36):
            if x == 26 and 19 <= z <= 22:
                continue
            r.fill(x-2, 8, z, x+2, 8, z, BRICK)
            for i in (-2, 2):
                r.put(x+i, 9, z, TEAL)
        r.pipe([(x, 9, 6), (x, 9, 35)])
    pool(r, 26, 21, 5)
    balcony(r)
    yield r

    r = hall("cooling", "drain_sump", "combat", 32, 17, 34)
    for x in (9, 22):
        for z in (9, 24):
            pool(r, x, z, 5)
            r.fill(x, 1, z, x, 12, z, CHAIN)
            r.fill(x-1, 13, z-1, x+1, 13, z+1, IRON)
            r.fill(x, 14, z, x, 15, z, CHAIN)
            r.fill(x-1, 1, z-1, x+1, 2, z+1, DECK)
            r.put(x, 3, z, LAMP)
    yield r


def stage(r, x, z0, z1, broken=False):
    # A horizontal booster in saddle cradles, with a torn tail and an open exhaust.
    for z in range(z0, z1+1):
        rad = 3 if z < z1-4 else max(1, (z1-z)//2+1)
        for i, y, d in disc(x, 5, rad):
            if d != rad or broken and i > x and y >= 5 and 3 < z-z0 < 10:
                continue
            mat = IRON if z < z0+2 else RED if (z-z0)%9 < 2 or z >= z1-4 else WHITE
            r.put(i, y, z, mat)
        if z in (z0+3, z1-6):
            r.fill(x-4, 1, z, x+4, 2, z, IRON)
            for i in (-4, 4):
                r.fill(x+i, 2, z, x+i, 4, z, YELLOW)
    r.fill(x, 5, z0+2, x, 5, z1-1, "ctcdungeons:rusty_shaft", {"axis": "z"})


def assembly():
    r = hall("assembly", "booster_dock", "combat", 44, 23, 42)
    stage(r, 12, 8, 33, True)
    stage(r, 32, 8, 23)
    hoist(r, 14, 15, 23)
    r.crates(30, 28, 5, 3, 3)
    balcony(r)
    yield r

    r = hall("assembly", "transfer_cranes", "combat", 40, 22, 36)
    for z, h, hook in ((10, 12, 13), (25, 15, 26)):
        hoist(r, z, h, hook)
        r.crates(hook-2, z-2, 4, 4, 3)
    for x in (10, 29):
        for z in range(4, 32):
            r.set(x, 0, z, "minecraft:spruce_planks")
            if r.free(x, 1, z):
                r.put(x, 1, z, "minecraft:rail", {"shape": "north_south"})
    yield r

    r = hall("assembly", "line_shaft", "combat", 38, 19, 40)
    for x in (9, 28):
        r.fill(x, 7, 3, x, 7, 36, "ctcdungeons:rusty_shaft", {"axis": "z"})
        for z in (7, 14, 25, 32):
            r.fill(x-2, 1, z, x-2, 7, z, IRON)
            r.fill(x-1, 7, z, x, 7, z, "ctcdungeons:rusty_gearbox", {"axis": "z"})
            r.fill(x, 4, z, x, 6, z, "ctcdungeons:rusty_shaft", {"axis": "y"})
            r.put(x, 3, z, "ctcdungeons:rusty_press")
            r.put(x, 1, z, "ctcdungeons:rusty_basin")
            wheel(r, x, 7, z+1, 3, COPPER)
    balcony(r, True)
    yield r

    r = hall("assembly", "dry_kiln", "combat", 36, 21, 36)
    for x, z in ((10, 10), (25, 25)):
        for i, k, d in disc(x, z, 5):
            if d == 5:
                for y in range(1, 12):
                    mat = IRON if y in (1, 5, 11) else "minecraft:bricks"
                    if y in (2, 3) and (i+k)%3 == 0:
                        mat = "minecraft:shroomlight"
                    r.put(i, y, k, mat)
            elif d <= 4:
                r.put(i, 11, k, COPPER)
                if d == 2:
                    r.fill(i, 12, k, i, 19, k, SOOT)
    for x, z in ((26, 9), (9, 26)):
        r.crates(x-1, z-1, 3, 3, 2)
    yield r


def console(r, x, z):
    r.fill(x-2, 1, z, x+2, 1, z, IRON)
    for i in (-2, 0, 2):
        r.put(x+i, 2, z, "minecraft:lever", {"face": "floor", "facing": "south"})
    r.put(x+1, 1, z, LAMP)
    r.put(x, 1, z+2, "minecraft:dark_oak_stairs", {"facing": "south"})


def ignition():
    r = hall("ignition", "telemetry", "combat", 40, 20, 34)
    for x in (11, 28):
        for z in (7, 12, 21, 26):
            console(r, x, z)
        r.fill(x-4, 4, 3, x+4, 12, 3, IRON)
        for dx in range(-3, 4):
            r.fill(x+dx, 5, 4, x+dx, 11, 4, "minecraft:cyan_terracotta")
            r.put(x+dx, 8+round(2*math.sin(dx)), 4, "minecraft:sea_lantern")
        r.fill(x, 13, 3, x, 18, 3, CHAIN)
    balcony(r, True)
    yield r

    r = hall("ignition", "blast_baffles", "combat", 38, 22, 42)
    for x in (10, 27):
        for z in (9, 15, 26, 32):
            for k in range(7):
                r.fill(x-3, k+1, z+k//3, x+3, k+1, z+k//3, RED if k == 5 else DARK)
            r.fill(x, 8, z+2, x, 20, z+2, CHAIN)
            r.put(x, 4, z, LAMP)
    yield r

    r = hall("ignition", "fuel_crossfeed", "combat", 42, 25, 40)
    for x in (10, 31):
        for z in (10, 29):
            tank(r, x, z, 4, 16 if x == 10 else 12, z == 29)
        for i in (-1, 1):
            r.pipe([(x+i, 5, 14), (x+i, 5, 18), (x+i, 10, 18), (x+i, 10, 25)])
    hoist(r, 20, 17, 17)
    yield r

    r = hall("ignition", "igniter_well", "combat", 34, 24, 34)
    for x in (9, 24):
        for z in (9, 24):
            bell(r, x, z, 4, 7)
            for i, k, d in disc(x, z, 4):
                r.set(i, 0, k, SOOT if d < 3 else RED if d == 4 else GLOW)
            r.fill(x-1, 1, z-1, x+1, 2, z+1, IRON)
    yield r

    r = hall("ignition", "static_fire", "boss", 46, 34, 46)
    # Monumental suspended engine and octagonal service ring, clear arena below.
    bell(r, 23, 23, 8, 13)
    for x, z, d in disc(23, 23, 21):
        if d in (8, 15, 16):
            r.set(x, 0, z, RED if d == 15 else IRON)
        if d == 11 and (x+z)%4 == 0:
            r.set(x, 0, z, LAMP)
        if 14 <= d <= 17:
            r.put(x, 10, z, DECK)
        if d == 14:
            r.put(x, 11, z, RAIL)
        if d == 16 and (x*3+z)%9 == 0:
            lamp(r, x, 10, z, 2)
    for x in (12, 34):
        for z in (12, 34):
            truss(r, x, z, 27)
            r.fill(x, 25, z, 23, 26, z, IRON)
            r.fill(23, 25, z, 23, 26, 23, IRON)
            r.pipe([(x, 27, z), (x, 29, z), (23, 29, z), (23, 29, 23)])
            r.put(x, 3, z, LAMP)
    for z in (12, 34):
        wheel(r, 23, 20, z, 5, BRASS)
        r.fill(23, 26, z, 23, 31, z, CHAIN)
    for x in (9, 37):
        r.fill(x, 1, 29, x, 10, 29, IRON)
        r.fill(x, 1, 30, x, 10, 30, "minecraft:ladder", {"facing": "south"})
        r.clear_above(x, 11, 30, 3)
    # Keep the catwalk passable outside the four trestles.
    for x, z, d in disc(23, 23, 19):
        if 17 <= d <= 19 and abs(abs(x-23)-abs(z-23)) < 7:
            r.put(x, 10, z, DECK)
    # Glazed firing booth projects from the north wall. Both ends open onto the ring.
    r.fill(15, 10, 2, 31, 10, 9, DECK)
    r.fill(15, 16, 2, 31, 16, 9, IRON)
    for x in range(16, 31):
        r.put(x, 11, 9, RED)
        r.fill(x, 12, 9, x, 15, 9, IRON if (x-16)%4 == 0 else GLASS)
        if x%4 == 1:
            r.put(x, 15, 7, GLOW)
        if x in (16, 30):
            r.fill(x, 17, 4, x, 32, 4, CHAIN)
    for x in (19, 27):
        r.fill(x-2, 11, 7, x+2, 11, 7, IRON)
        r.put(x, 12, 7, "minecraft:lever", {"face": "floor"})
        r.put(x, 11, 5, "minecraft:dark_oak_stairs", {"facing": "north"})
    for x in (15, 31):
        r.fill(x, 11, 2, x, 15, 4, IRON)
        r.fill(x, 11, 9, x, 15, 9, BRASS)
    for x in range(17, 30, 3):
        r.put(x, 9, 9, LAMP)
    # The suspended test engine scorched rings into the floor below.
    for x, z, d in disc(23, 23, 7):
        r.set(x, 0, z, SOOT if d <= 4 else r.rng.choice((DARK, "minecraft:basalt", "minecraft:cracked_deepslate_tiles")))
        if d == 6 and (x+z)%4 == 0:
            r.set(x, 0, z, GLOW)
    r.boss(23, 23)
    r.exit(23, 38)
    r.chest(19, 1, 37, "north", True)
    r.chest(27, 1, 37, "north", True)
    yield r


def caches(zone, index):
    r = hall(zone, ("silt_pit", "scrap_reclaimer", "impact_core")[index], "ore", 34, 18, 34)
    for x, z in ((9, 9), (24, 9), (9, 24), (24, 24)):
        for i, k, d in disc(x, z, 4):
            height = max(0, 4-d+r.rng.randrange(-1, 2))
            if height:
                r.fill(i, 1, k, i, height, k, r.rng.choice((SOOT, "minecraft:tuff", "minecraft:andesite")))
                if d in (2, 3) and r.rng.random() < (.59, .55, .4)[index]:
                    r.ore(i, height, k)
        r.put(x, 6, z, r.style.light)
        r.fill(x, 7, z, x, 16, z, CHAIN)
    if index == 0:
        for z in (8, 25):
            r.pipe([(2, 7, z), (6, 7, z), (6, 12, z), (31, 12, z)])
    elif index == 1:
        hoist(r, 17, 12, 17)
    else:
        bell(r, 17, 17, 5, 7)
    yield r

    r = hall(zone, ("divers_locker", "dispatch", "black_box")[index], "treasure", 30, 17, 28)
    for x in (8, 21):
        r.fill(x-2, 1, 5, x+2, 7, 5, IRON)
        wheel(r, x, 5, 6, 3, r.style.band)
        r.chest(x, 1, 8, "south", True)
        r.crates(x-2, 18, 4, 3, 2)
    if index == 0:
        pool(r, 15, 17, 6)
    elif index == 1:
        balcony(r)
    else:
        console(r, 15, 20)
    yield r


def finish(r):
    # Only place encounter markers on the same connected floor as all four doors.
    cx, cz = r.w//2, r.d//2
    def walkable(x, z):
        return r.get(x, 0, z) != "minecraft:water" and r.free(x, 1, z) and r.free(x, 2, z)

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
        if not tag.startswith("ore"):
            assert any((x+i, z+k) in seen for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1))), (r.name, tag, x, z)
            assert r.free(x, y+1, z)
    if r.kind != "start":
        spots = [(x, z) for x, z in sorted(seen) if r.standable(x, 1, z, 3)
                 and not r.near_marker(x, 1, z, 2) and min(x, z, r.w-1-x, r.d-1-z) >= 4]
        r.rng.shuffle(spots)
        chosen = []
        for _ in range({"cooling": 8, "assembly": 10, "ignition": 12}[r.style.zone]):
            spot = max(spots, key=lambda p: min(((p[0]-a)**2+(p[1]-b)**2 for a,b in chosen), default=0))
            chosen.append(spot)
            spots.remove(spot)
            r.mob(*spot)
        if r.kind in ("combat", "ore", "treasure"):
            def cover(pos):
                x, z = pos
                return sum(r.get(x+dx, 1, z+dz) != AIR for dx, dz in ((1, 0), (-1, 0), (0, -1)))

            x, z = max(((x, z) for x, z in spots if (x, z+1) in seen and not r.near_marker(x, 1, z, 2)
                        and min(abs(x-cx), abs(z-cz)) >= 3), key=cover)
            r.chest(x, 1, z)

    for (x, y, z), (name, _, _) in list(r.blocks.items()):
        if name in (TANK, DECK, RAIL):
            props = {}
            for side, (dx, dy, dz) in DIRECTIONS.items():
                if name == RAIL and dy:
                    continue
                other = r.get(x+dx, y+dy, z+dz)
                props[side] = other == name or name == RAIL and other in (IRON, BRICK)
            r.set(x, y, z, name, props)
    if r.kind == "boss":
        upper = set()
        queue = deque([(23, 6)])
        while queue:
            x, z = queue.popleft()
            if (x, z) in upper or r.get(x, 10, z) == AIR or not (r.free(x, 11, z) and r.free(x, 12, z)):
                continue
            upper.add((x, z))
            queue.extend([(x+1, z), (x-1, z), (x, z+1), (x, z-1)])
        assert {(9, 30), (37, 30)} <= upper, "Booth cut off from the arena ladders"
    r.validate()
    return r


def rooms():
    for i, (zone, group) in enumerate((("cooling", cooling), ("assembly", assembly), ("ignition", ignition))):
        for room in group():
            yield finish(room)
        for room in caches(zone, i):
            yield finish(room)


if __name__ == "__main__":
    for room in rooms():
        room.save(room.style.zone)
