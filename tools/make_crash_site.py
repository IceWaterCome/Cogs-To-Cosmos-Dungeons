#!/usr/bin/env python3
"""Generates the Moon crash site: the wreck of the freighter Halcyon Drift, broken in two at the end of its skid.

Run from the repository root:  python tools/make_crash_site.py
Writes data/ctcdungeons/structure/crash_site/halcyon.nbt (128 x 40 x 64, x along the ship).

The ship came in from the west. Its skid ploughed a trench across the regolith (west end of the template) and threw a
nozzle into it; the hull lies along x with its engines at the west, broke open amidships and buried its nose in a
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
    if x <= BREAK0:
        return GROUND + 2 - (x - TAIL) // 8
    return GROUND - 1 - (x - BREAK1) // 7


def center(x):
    """The bow slewed across the skid line and buried itself to the north."""
    return CZ if x <= BREAK0 else CZ + 5 - (x - BREAK1) // 3


def roll(x):
    """The fore half rolled a little to the south."""
    return -0.7 if x <= BREAK0 else 1.6


def hull_section(x, taper):
    """Chamfered pressure hull with external dark compression collars."""
    base = keel(x)
    half = max(2, round(HALF * taper))
    tall = max(4, round(TALL * taper))
    torn = BREAK0 - 3 <= x <= BREAK0 or BREAK1 <= x <= BREAK1 + 3
    for z in range(center(x) - half - 4, center(x) + half + 5):
        for y in range(base, base + tall + 1):
            u = (z - center(x) - roll(x) * (y - base) / tall * 2) / (half + .5)
            v = (y - base - tall / 2) / (tall / 2 + .5)
            r = max(abs(u), abs(v), (abs(u) + abs(v)) / 1.54)
            collar = (x - TAIL) % 11 in (3, 4)
            if r > (1.12 if collar else 1):
                continue
            # Diagonal shear at the fracture, plus two punctures away from the break.
            gap = BREAK0 - x if x <= BREAK0 else x - BREAK1
            wave = math.sin(z * .91 + y * .54) + math.cos(y * 1.6 - x * .33)
            if r > .84:
                tear = (v + 1) * 4 + (u if x <= BREAK0 else -u) * 4 + wave
                hole = min(math.hypot((x - 37) / 5, (z - 26) / 7),
                           math.hypot((x - 45) / 7, (z - 37) / 6),
                           math.hypot((x - 99) / 8, (z - 27) / 7))
                if gap < tear or (v > .02 and hole < 1 + wave * .15):
                    continue
                if gap < tear + 2 or (v > -.1 and hole < 1.3):
                    put(x, y, z, SOOT if wave > 0 else SHEET)
                    continue
                if torn and rng.random() < .42:
                    continue
                if torn or x > NOSE - 5:
                    mat = pick({GRAY: 4, SOOT: 3, SHEET: 2})
                elif collar:
                    mat = ORANGE if .38 < v < .64 else SHEET if r > 1 else GRAY
                elif abs(v) < .24:
                    mat = WINDOW if x % 5 and x > BREAK1 else SCORCH
                elif -.44 < v < -.24:
                    mat = ORANGE if x % 11 < 8 else LIGHT
                elif v < -.44 or (v > .72 and abs(u) < .24):
                    mat = GRAY if x % 4 else SHEET
                else:
                    mat = LIGHT if x % 11 == 5 else WHITE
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
        for z in range(center(x) - HALF + 1, center(x) + HALF):
            for y in range(base + 1, base + TALL // 3):
                if rng.random() < .5:
                    put(x, y, z, pick({SHEET: 2, LIGHT: 1}))
    # Snapped frames protruding above the surviving deck, with bent tips.
    for x, direction in ((57, 1), (63, 1), (82, -1), (88, -1)):
        for side in (-1, 1):
            base = keel(x) + 5
            length = 5 + (x + side * 2) % 8
            for h in range(length):
                bend = h // 3
                z = center(x) + side * (7 + bend)
                xx = x + direction * bend
                fill(xx, base + h, z, xx - direction, base + h, z - side, SHEET)
                put(xx, base + h, z, ORANGE if h == length - 2 else ZINC)

    # Exposed longitudinal conduits inside the missing cladding.
    for x0, x1 in ((38, 61), (84, 105)):
        for x in range(x0, x1):
            for side in (-1, 1):
                y = keel(x) + 9
                z = center(x) + side * 5
                fill(x, y, z, x, y + 1, z, TANK if x % 5 else SHEET)
                if x % 5 == 0:
                    fill(x, y - 4, z, x, y, z, SUPPORT)


def engines():
    """Three engine bells on the tail, pointing west, black with soot."""
    for dz, dy, radius in ((-5, 5, 3), (5, 5, 3), (0, 10, 4)):
        # The port nozzle broke loose and rolled into the ejecta.
        loose = dz < 0
        cz, cy = (CZ - 15, GROUND + 3) if loose else (CZ + dz, keel(TAIL) + dy)
        end = 20 if loose else TAIL
        for x in range(end - 7, end + 1):
            rad = radius + (end - x) // 3
            for z in range(cz - rad - 1, cz + rad + 2):
                for y in range(cy - rad - 1, cy + rad + 2):
                    d = round(math.hypot(z - cz, y - cy))
                    if d == rad:
                        put(x, y, z, SOOT if (x + y) % 3 else SHEET)
                    elif d < rad and x == end:
                        put(x, y, z, BASALT)
        put(end + 1, cy, cz, TANK)


def wreckage():
    """Twisted outrigger and torn structural mounts, with no solar panels."""
    for x in range(44, 57):
        for t in range(5 + (x * 7) % 4):
            y = 14 - t - (x - 44) // 5
            fill(x, y - 1, CZ + 6 + t, x, y, CZ + 6 + t, ZINC if x % 4 else SHEET)
    for x in (43, 52, 58):
        fill(x, 12, CZ - 8, x, 14, CZ - 5, SHEET)
    # Off-centre communications mast and staggered receivers.
    for x, height in ((87, 12), (91, 7)):
        y = keel(x) + TALL - 4
        fill(x - 1, y, CZ, x + 1, y + 2, CZ + 2, SHEET)
        fill(x, y + 3, CZ + 1, x, y + height, CZ + 1, BARS)
        for h in (4, 7):
            fill(x, y + h, CZ - 1, x, y + h, CZ + 3, LIGHT)
        put(x, y + height, CZ + 1, SHEET)
        put(x, y + height + 1, CZ + 1, "minecraft:redstone_torch")


def ejecta():
    """Lobes of displaced regolith banked against the low side of each hull."""
    for cx, side, length, width, height in ((39, 1, 13, 7, 5), (57, -1, 9, 5, 4),
                                            (93, 1, 14, 9, 6), (103, -1, 12, 7, 5)):
        for x in range(cx - length, cx + length + 1):
            for i in range(2, 9 + width):
                z = CZ + side * i
                dist = math.hypot((x - cx) / length, (i - 8) / width)
                depth = round(height * (1 - dist) + .45 * math.sin(x + i * 2))
                for dy in range(depth):
                    y = GROUND + dy
                    if get(x, y, z) is None:
                        put(x, y, z, SAND if dy == depth - 1 else COBBLE)


def debris():
    """Containers spilled on the south side, hull plates and machine parts strewn along the skid."""
    for x0, z0, color, along_x in ((84, 48, "orange", True), (95, 53, "gray", False), (78, 55, "light_gray", True),
                                   (44, 50, "white", True)):
        for t in range(6):
            for s in range(3):
                for y in range(GROUND, GROUND + 3):
                    x, z = (x0 + t, z0 + s) if along_x else (x0 + s, z0 + t)
                    hollow = s == 1 and y == GROUND + 1 and 0 < t < 5
                    put(x, y, z, AIR if hollow else (SHEET if t in (0, 5) else f"minecraft:{color}_concrete"))
        barrel(x0 + (2 if along_x else 1), GROUND + 1, z0 + (1 if along_x else 2))
    # Delaminated hull plates lying at different angles along the debris fan.
    for x0, z0, length, sign in ((47, 44, 10, 1), (59, 18, 7, -1), (86, 17, 11, -1), (29, 46, 6, 1)):
        for t in range(length):
            for j in range(5 - t % 3):
                z = z0 + sign * (j + t // 3)
                y = GROUND + (length - t) // 3 + j // 3
                put(x0 + t, y, z, ORANGE if j == 1 else WHITE if j else SHEET)
                if not j:
                    fill(x0 + t, GROUND, z, x0 + t, y - 1, z, SOOT)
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
        z += center(x) - CZ
        put(x, y - 1, z, DECK)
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
    # Recessed access pad and two rows of approach beacons.
    for dz in range(-19, 20):
        for dx in range(-3, 4):
            x, z = PORTAL_X + dx, PORTAL_Z + dz
            if max(abs(dx), abs(dz)) <= 1:
                continue
            fill(x, GROUND, z, x, GROUND + 4, z, AIR)
            if abs(dz) <= 3:
                put(x, GROUND - 1, z, ORANGE if abs(dx) + abs(dz) == 4 else SHEET)
            elif abs(dx) == 2 and dz % 3:
                put(x, GROUND - 1, z, LIGHT)
            if abs(dx) == 3 and abs(dz) in (3, 10, 17):
                height = 4 if abs(dz) == 3 else 1
                fill(x, GROUND, z, x, GROUND + height - 1, z, SHEET)
                put(x, GROUND + height, z, ORANGE)
                put(x, GROUND + height + 1, z, "ad_astra:orange_industrial_lamp",
                    {"face": "floor", "facing": "north"})
    # Walkable stair-stepped deck fragments on either side of the breach.
    for end, direction in ((BREAK0, -1), (BREAK1, 1)):
        for step in range(8):
            x = end + direction * step
            y = min(GROUND + step, keel(x) + TALL // 3)
            fill(x, GROUND - 1, CZ - 1, x, y, CZ + 1, SHEET)
            fill(x, y + 1, CZ - 1, x, y + 4, CZ + 1, AIR)


def settle_fragments():
    """Remove unsupported splinters after cutting the hull and clearing access paths."""
    loose = {pos for pos, (name, _, _) in blocks.items() if pos[1] >= GROUND and name != AIR}
    stack = [pos for pos in loose if pos[1] == GROUND and get(pos[0], GROUND - 1, pos[2]) not in (AIR, None)]
    while stack:
        x, y, z = stack.pop()
        if (x, y, z) not in loose:
            continue
        loose.remove((x, y, z))
        stack.extend(((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z),
                      (x, y, z + 1), (x, y, z - 1)))
    for pos in loose:
        put(*pos, AIR)


def check():
    assert sum(name == "minecraft:barrel" for name, _, _ in blocks.values()) == 7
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
    wreckage()
    ejecta()
    debris()
    interior()
    portal()
    settle_fragments()
    check()


if __name__ == "__main__":
    generate()
    save()
