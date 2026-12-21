#!/usr/bin/env python3
"""Generates the Moon crash site: the wreck of the freighter Halcyon Drift, broken in two at the end of its skid.

Run from the repository root:  python tools/make_crash_site.py
Writes data/ctcdungeons/structure/crash_site/halcyon.nbt (128 x 40 x 64, x along the ship).

The ship came in from the west. Its skid ploughed a trench across the regolith (west end of the template) and threw a
wing into it; the hull lies along x with its engines at the west, broke open amidships and buried its nose in a
crater rim at the east end. The black portal of the dungeon (ctcdungeons:crash_site) is on the ground in the break
between the two halves, over a hidden gate. Barrels with salvage lie in the open halves and among spilled containers
on the south side.

Ground level is y = GROUND: the structure is set into the terrain at that layer (worldgen/structure/moon_crash_site).
Everything is decoration (Create Deco sheet metal and windows, concrete, Moon stone, this mod's rusty look-alikes); no
block of it is worth mining for metal or machines.
"""
import math
import os
import random

from make_placeholder_assets import DATA_VERSION, ROOT, write_nbt

OUT = os.path.join(ROOT, "data", "ctcdungeons", "structure", "crash_site", "halcyon.nbt")
SX, SY, SZ = 128, 40, 64
GROUND = 6
GATE_NBT = {"id": "ctcdungeons:dungeon_gate", "dungeon": "ctcdungeons:crash_site", "uses": "unlimited",
            "cooldown": 30}
LOOT = "ctcdungeons:chests/launch_site"

AIR = "minecraft:air"
SAND = "ad_astra:moon_sand"
STONE = "ad_astra:moon_stone"
COBBLE = "ad_astra:moon_cobblestone"
DEEP = "ad_astra:moon_deepslate"
SHEET = "createdeco:industrial_iron_sheet_metal"
ZINC = "createdeco:zinc_sheet_metal"
WINDOW = "createdeco:industrial_iron_window"
BARS = "createdeco:industrial_iron_bars"
SUPPORT = "createdeco:industrial_iron_support"
WHITE = "minecraft:white_concrete"
LIGHT = "minecraft:light_gray_concrete"
GRAY = "minecraft:gray_concrete"
ORANGE = "minecraft:orange_concrete"
SCORCH = "minecraft:black_concrete"
SOOT = "minecraft:blackstone"
BASALT = "minecraft:smooth_basalt"
DECK = "ctcdungeons:weathered_deck"
TANK = "ctcdungeons:rusty_tank"
PIPE = "ctcdungeons:rusty_pipe"

# Hull: centre line z, half width, height; the keel height along x (the nose dips into the crater rim)
CZ = 32
HALF = 9
TALL = 15
TAIL, BREAK0, BREAK1, NOSE = 30, 68, 77, 118
PORTAL_X, PORTAL_Z = 72, 32

rng = random.Random(20261220)
blocks = {}


def put(x, y, z, name, props=None, nbt=None):
    if 0 <= x < SX and 0 <= y < SY and 0 <= z < SZ:
        blocks[(x, y, z)] = (name, {k: str(v).lower() for k, v in (props or {}).items()}, nbt)


def get(x, y, z):
    entry = blocks.get((x, y, z))
    return entry[0] if entry else None


def fill(x0, y0, z0, x1, y1, z1, name, props=None):
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                put(x, y, z, name, props)


def pick(weights):
    roll = rng.uniform(0, sum(weights.values()))
    for name, weight in weights.items():
        roll -= weight
        if roll <= 0:
            return name
    return next(iter(weights))


def barrel(x, y, z):
    put(x, y, z, "minecraft:barrel", {"facing": "up"}, {"id": "minecraft:barrel", "LootTable": LOOT})


# ------------------------------------------------------------------ terrain

def ground():
    """Bedrock-free Moon ground under the whole footprint, so the template fills its own hollows."""
    for x in range(SX):
        for z in range(SZ):
            for y in range(GROUND):
                put(x, y, z, DEEP if y < 2 else STONE if y < GROUND - 1 else SAND)


def trench():
    """The skid: a furrow from the west edge to the tail, deepest in the middle, with heaped berms on both sides."""
    for x in range(0, TAIL + 6):
        s = x / (TAIL + 6)
        width = 5 + 3 * s
        depth = 1 + round(3 * math.sin(math.pi * min(1, s * 1.2)))
        wobble = round(math.sin(x * .21) * 1.2)
        for z in range(SZ):
            off = abs(z - CZ - wobble)
            if off <= width:
                cut = depth if off < width - 1 else depth - 1
                for y in range(GROUND - cut, GROUND):
                    put(x, y, z, AIR)
                put(x, GROUND - cut - 1, z, pick({SAND: 4, COBBLE: 2, BASALT: 1}))
            elif off <= width + 4:
                berm = int(2 - abs(off - width - 2) // 2) + (1 if rng.random() < .3 else 0)
                for y in range(GROUND, GROUND + berm):
                    put(x, y, z, SAND if y == GROUND + berm - 1 else COBBLE)


def crater():
    """The rim the nose ploughed into: a ridge of broken rock arcing around the east end."""
    cx, cz = NOSE + 2, CZ
    for x in range(NOSE - 14, SX):
        for z in range(SZ):
            d = math.hypot((x - cx) * 1.1, z - cz)
            if 10 <= d <= 22:
                height = round(5 * math.sin(math.pi * (d - 10) / 12)) + rng.randrange(0, 2)
                for y in range(GROUND, GROUND + height):
                    put(x, y, z, pick({STONE: 4, COBBLE: 3, SAND: 1}) if y < GROUND + height - 1 else SAND)
            elif d < 10:
                for y in range(GROUND - 2, GROUND):
                    put(x, y, z, AIR)
                put(x, GROUND - 3, z, pick({SAND: 3, BASALT: 1, SOOT: 1}))


# ------------------------------------------------------------------ the ship

def keel(x):
    """Bottom of the hull at x. The tail rests on its engines; the fore half is tilted nose down."""
    if x < BREAK0:
        return GROUND + 1 - (x - TAIL) // 18
    return GROUND - 1 - (x - BREAK1) // 7


def roll(x):
    """The fore half rolled a little to the south."""
    return 0 if x < BREAK0 else 1


def hull_section(x, taper):
    """One ring of the hull at x: an ellipse, shell one block thick, a deck inside at a third of its height."""
    base = keel(x)
    half = max(2, round(HALF * taper))
    tall = max(4, round(TALL * taper))
    torn = BREAK0 - 3 <= x <= BREAK0 or BREAK1 <= x <= BREAK1 + 3
    for z in range(CZ - half - 1, CZ + half + 2):
        for y in range(base, base + tall + 1):
            u = (z - CZ - roll(x) * (y - base) / tall * 2) / (half + .5)
            v = (y - base - tall / 2) / (tall / 2 + .5)
            r = u * u + v * v
            if r > 1:
                continue
            if r > .72:
                if torn and rng.random() < .3 + .15 * abs(x - (BREAK0 + BREAK1) / 2) / 6:
                    continue
                band = y - base
                streak = math.sin(x * .37 + z * .11) + math.sin(z * .83 - x * .05)
                if x > NOSE - 10 and rng.random() < (x - NOSE + 10) / 10:
                    mat = SCORCH if rng.random() < .7 else SOOT
                elif band > tall * .78 and streak > .9:
                    mat = SCORCH
                elif torn and rng.random() < .5:
                    mat = GRAY if rng.random() < .6 else SCORCH
                elif band == tall // 2 or band == tall // 2 + 1:
                    mat = ORANGE
                elif band == tall // 2 + 3 and x % 4 == 0 and TAIL + 4 < x < NOSE - 12:
                    mat = WINDOW
                elif x % 8 == 0 or band == tall // 2 - 3:
                    mat = LIGHT
                else:
                    mat = WHITE
                put(x, y, z, mat)
            else:
                put(x, y, z, AIR)
                if y == base + tall // 3:
                    put(x, y, z, DECK if rng.random() < .85 else AIR)


def hull():
    for x in range(TAIL, NOSE + 1):
        if BREAK0 < x < BREAK1:
            continue
        if x > NOSE - 12:
            taper = .35 + .65 * math.sqrt((NOSE - x) / 12)
        elif x < TAIL + 4:
            taper = .85 + .15 * (x - TAIL) / 4
        else:
            taper = 1
        hull_section(x, taper)
    # Bulkheads close the two halves at the break only partly: the decks inside stand open
    for x in (BREAK0, BREAK1):
        base = keel(x)
        for z in range(CZ - HALF + 1, CZ + HALF):
            for y in range(base + 1, base + TALL // 3):
                if rng.random() < .5:
                    put(x, y, z, pick({SHEET: 2, LIGHT: 1}))
    # Ribs showing through the torn ends
    for x in (BREAK0 - 1, BREAK1 + 1):
        base = keel(x)
        for i in range(-HALF, HALF + 1, 3):
            for y in range(base, base + TALL - abs(i)):
                if get(x, y, CZ + i) in (None, AIR) and rng.random() < .7:
                    put(x, y, CZ + i, SUPPORT)


def engines():
    """Three engine bells on the tail, pointing west, black with soot."""
    for dz, dy, radius in ((-5, 5, 3), (5, 5, 3), (0, 10, 4)):
        cz, cy = CZ + dz, keel(TAIL) + dy
        for x in range(TAIL - 7, TAIL + 1):
            rad = radius + (TAIL - x) // 3
            for z in range(cz - rad - 1, cz + rad + 2):
                for y in range(cy - rad - 1, cy + rad + 2):
                    d = round(math.hypot(z - cz, y - cy))
                    if d == rad:
                        put(x, y, z, SOOT if (x + y) % 3 else SHEET)
                    elif d < rad and x == TAIL:
                        put(x, y, z, BASALT)
        put(TAIL + 1, cy, cz, TANK)


def wings():
    """The north wing stands up, bent; the south wing lies broken in the trench."""
    base = keel(TAIL + 20) + TALL // 2
    for i in range(14):
        for x in range(TAIL + 14 + i // 3, TAIL + 30 - i // 2):
            z = CZ - HALF - 1 - i
            y = base + i // 2
            put(x, y, z, SHEET if (x + i) % 5 else ORANGE)
    for i in range(12):
        for x in range(6 + i // 2, 24 - i // 3):
            z = CZ + 10 + i
            y = GROUND + (1 if i < 4 else 0)
            if rng.random() < .9:
                put(x, y, z, SHEET if (x + i) % 4 else WHITE)
    # Its stump on the hull
    fill(TAIL + 16, base, CZ + HALF + 1, TAIL + 24, base, CZ + HALF + 3, SHEET)


def debris():
    """Containers spilled on the south side, hull plates and machine parts strewn along the skid."""
    for x0, z0, color, along_x in ((84, 48, "orange", True), (95, 53, "blue", False), (78, 55, "red", True),
                                   (44, 50, "cyan", True)):
        for t in range(6):
            for s in range(3):
                for y in range(GROUND, GROUND + 3):
                    x, z = (x0 + t, z0 + s) if along_x else (x0 + s, z0 + t)
                    hollow = s == 1 and y == GROUND + 1 and 0 < t < 5
                    put(x, y, z, AIR if hollow else (SHEET if t in (0, 5) else f"minecraft:{color}_concrete"))
        barrel(x0 + (2 if along_x else 1), GROUND + 1, z0 + (1 if along_x else 2))
    for _ in range(70):
        x, z = rng.randrange(2, SX - 2), rng.randrange(2, SZ - 2)
        if abs(z - CZ) <= HALF + 1 and TAIL - 8 <= x <= NOSE:
            continue
        y = GROUND
        while get(x, y, z) not in (None, AIR) and y < SY - 1:
            y += 1
        put(x, y, z, pick({SHEET: 5, WHITE: 3, ZINC: 2, TANK: 1, "ctcdungeons:rusty_gearbox": 1,
                           "ctcdungeons:rusty_shaft": 1, BARS: 1, SOOT: 1}))


def interior():
    """Salvage in the two open ends of the hull, on the decks by the break."""
    for x, z in ((BREAK0 - 4, CZ - 4), (BREAK0 - 6, CZ + 3), (BREAK1 + 4, CZ + 2)):
        y = keel(x) + TALL // 3 + 1
        barrel(x, y, z)
        put(x + 1, y, z, pick({"minecraft:spruce_planks": 1, TANK: 1}))


def portal():
    """The way in: a 3 x 3 black portal on the ground in the break, over the hidden gate, with room above it."""
    for x in range(BREAK0 + 1, BREAK1):
        for z in range(CZ - HALF, CZ + HALF + 1):
            for y in range(GROUND, SY):
                put(x, y, z, AIR)
            put(x, GROUND - 1, z, pick({SAND: 3, COBBLE: 2, SOOT: 1}))
    for i in range(3):
        for k in range(3):
            put(PORTAL_X - 1 + i, GROUND - 1, PORTAL_Z - 1 + k, "ctcdungeons:dungeon_portal", {"tile": 5 + k * 3 + i})
    put(PORTAL_X, GROUND - 2, PORTAL_Z, "ctcdungeons:dungeon_gate", None, GATE_NBT)
    # Rubble from the break lies around the portal, not on it
    for _ in range(40):
        x, z = rng.randrange(BREAK0 + 1, BREAK1), rng.randrange(CZ - HALF, CZ + HALF + 1)
        if abs(x - PORTAL_X) > 2 or abs(z - PORTAL_Z) > 2:
            put(x, GROUND, z, pick({SHEET: 3, WHITE: 2, SAND: 2, "ctcdungeons:rusty_pipe": 1}))
    for x, z in ((PORTAL_X - 3, PORTAL_Z - 3), (PORTAL_X + 3, PORTAL_Z + 3)):
        put(x, GROUND, z, "minecraft:lantern")


def check():
    assert sum(1 for name, _, _ in blocks.values() if name == "ctcdungeons:dungeon_gate") == 1
    for i in range(-1, 2):
        for k in range(-1, 2):
            assert get(PORTAL_X + i, GROUND - 1, PORTAL_Z + k) == "ctcdungeons:dungeon_portal"
            for y in range(GROUND, GROUND + 4):
                assert get(PORTAL_X + i, y, PORTAL_Z + k) in (None, AIR), (i, y, k)


def save():
    palette, index, entries = [], {}, []
    for (x, y, z), (name, props, nbt) in sorted(blocks.items(), key=lambda item: (item[0][1], item[0][2], item[0][0])):
        key = (name, tuple(sorted(props.items())))
        if key not in index:
            index[key] = len(palette)
            entry = {"Name": name}
            if props:
                entry["Properties"] = dict(props)
            palette.append(entry)
        entry = {"pos": [x, y, z], "state": index[key]}
        if nbt:
            entry["nbt"] = nbt
        entries.append(entry)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_nbt(OUT, {"DataVersion": DATA_VERSION, "size": [SX, SY, SZ], "palette": palette, "blocks": entries,
                    "entities": []})
    print(f"{os.path.relpath(OUT, ROOT)}: {len(entries)} blocks, {len(palette)} states")


def generate():
    ground()
    trench()
    crater()
    hull()
    engines()
    wings()
    debris()
    interior()
    portal()
    check()


if __name__ == "__main__":
    generate()
    save()
