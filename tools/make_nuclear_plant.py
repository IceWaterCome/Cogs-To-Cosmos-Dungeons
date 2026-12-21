"""Generates the Selene Nuclear Plant, the Moon surface site over ctcdungeons:nuclear_plant.

Run from the mod root:  python tools/make_nuclear_plant.py

Writes data/ctcdungeons/structure/nuclear_plant/selene.nbt. The site: a cracked containment dome in the middle, with
the dungeon portal on its floor over a hidden gate; two cooling towers behind it, one of them collapsed; a turbine
hall and an office block in front; a broken fence and a road to the dome door. Template y = 4 is the ground layer
(SiteStructure "ground": 4). There are no spawners here: the blaze spawner is a dungeon reward only.
"""
import math
import os
import random

from make_placeholder_assets import DATA_VERSION, ROOT, write_nbt

OUT = os.path.join(ROOT, "data", "ctcdungeons", "structure", "nuclear_plant", "selene.nbt")
SX, SY, SZ = 72, 46, 66
G = 4  # ground layer
GATE_NBT = {"id": "ctcdungeons:dungeon_gate", "dungeon": "ctcdungeons:nuclear_plant", "uses": "unlimited",
            "cooldown": 30}
LOOT = "ctcdungeons:chests/nuclear_plant"

AIR = "minecraft:air"
SAND = "ad_astra:moon_sand"
STONE = "ad_astra:moon_stone"
COBBLE = "ad_astra:moon_cobblestone"
BRICKS = "ad_astra:moon_stone_bricks"
WHITE = "minecraft:white_concrete"
LIGHT = "minecraft:light_gray_concrete"
GRAY = "minecraft:gray_concrete"
YELLOW = "minecraft:yellow_concrete"
BLACK = "minecraft:black_concrete"
IRON = "createdeco:industrial_iron_sheet_metal"
WINDOW = "createdeco:industrial_iron_window"
BARS = "minecraft:iron_bars"
BLACKSTONE = "minecraft:polished_blackstone_bricks"
LAMP = "minecraft:ochre_froglight"
GREEN = "minecraft:verdant_froglight"
PIPE = "ctcdungeons:rusty_pipe"
TANK = "ctcdungeons:rusty_tank"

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


def disc(cx, cz, radius):
    for u in range(-radius - 1, radius + 2):
        for v in range(-radius - 1, radius + 2):
            d = math.hypot(u, v)
            if d <= radius + .5:
                yield cx + u, cz + v, d


def chest(x, y, z, facing):
    put(x, y, z, "minecraft:chest", {"facing": facing, "type": "single", "waterlogged": False},
        {"id": "minecraft:chest", "LootTable": LOOT})


# ------------------------------------------------------------------ ground


def ground():
    for x in range(SX):
        for z in range(SZ):
            edge = min(x, SX - 1 - x, z, SZ - 1 - z)
            corner = min(x, SX - 1 - x) + min(z, SZ - 1 - z)
            if corner < 10:
                continue  # rounded corners: the terrain takes over
            fill(x, 0, z, x, G - 1, z, STONE)
            top = SAND
            if edge > 3 and math.sin(x * .3) + math.cos(z * .25) < -1.3:
                top = COBBLE
            put(x, G, z, top)
            fill(x, G + 1, z, x, G + 30, z, AIR)
    # Concrete apron under the plant and a road to the dome door
    for x in range(6, 66):
        for z in range(8, 58):
            if rng.random() < .88:
                put(x, G, z, rng.choice((LIGHT, LIGHT, GRAY, "minecraft:light_gray_concrete_powder")))
    for z in range(36, SZ):
        for x in range(32, 41):
            put(x, G, z, GRAY if x in (32, 40) else BLACK if x == 36 and z % 4 < 2 else LIGHT)
    # Fence: posts and bars with gaps (meteorites, time)
    for x in range(4, SX - 4):
        for z in (4, SZ - 5):
            fence(x, z, gap=32 <= x <= 40 and z == SZ - 5)
    for z in range(4, SZ - 4):
        for x in (4, SX - 5):
            fence(x, z)


def fence(x, z, gap=False):
    if gap or rng.random() < .18:
        return
    if (x + z) % 6 == 0:
        fill(x, G + 1, z, x, G + 3, z, IRON)
        if rng.random() < .3:
            put(x, G + 4, z, LAMP)
    else:
        for y in range(G + 1, G + 1 + rng.choice((1, 2, 2, 3))):
            put(x, y, z, BARS)


# ------------------------------------------------------------------ cooling towers


def tower(cx, cz, collapsed):
    base, waist, top_r, height = 9, 6, 7, 38
    for y in range(G + 1, G + height):
        t = (y - G) / height
        rad = waist + (base - waist) * (1 - t / .7) ** 2 if t < .7 else waist + (top_r - waist) * ((t - .7) / .3)
        rad = round(rad)
        for x, z, d in disc(cx, cz, rad):
            if abs(d - rad) > .5:
                continue
            if collapsed and y > G + 16 + 10 * (1 + math.sin(math.atan2(z - cz, x - cx) * 2)) / 2 \
                    and math.atan2(z - cz, x - cx) > -.6:
                continue
            if y <= G + 3 and (math.degrees(math.atan2(z - cz, x - cx)) % 30) < 10:
                continue  # air inlets around the foot
            put(x, y, z, GRAY if y % 7 == 0 else LIGHT if y % 7 == 1 else WHITE)
    if collapsed:
        for x, z, d in disc(cx + 4, cz + 7, 7):
            h = max(0, round(4 - d * .6 + rng.random() * 2))
            if h and get(x, G, z) is not None:
                fill(x, G + 1, z, x, G + h, z, rng.choice((WHITE, LIGHT, GRAY, COBBLE)))
    # Steam pipes from the tower foot towards the dome
    return


# ------------------------------------------------------------------ containment dome


DX, DZ, DR = 36, 27, 11


def dome():
    for y in range(G + 1, G + 27):
        h = y - G
        rad = DR if h <= 13 else round(math.sqrt(max(0, DR * DR - (h - 13) ** 2 * .75)))
        if rad <= 0:
            continue
        for x, z, d in disc(DX, DZ, rad):
            shell = abs(d - rad) <= .5 or (h > 13 and d <= rad and (h == 26 or abs(d - rad) <= 1))
            if not shell:
                continue
            # The breach: torn open towards the north-east, high up
            if h > 12 and (x - DX) > 2 and (z - DZ) < -1 and math.hypot(x - DX - 6, z - DZ + 6) < 7 - (h - 13) * .1:
                continue
            put(x, y, z, YELLOW if h == 3 else WHITE if h % 6 else LIGHT)
    # Floor, pressure vessel ring, lights
    for x, z, d in disc(DX, DZ, DR - 1):
        put(x, G, z, BLACKSTONE if d > 4 else "minecraft:polished_blackstone")
        if abs(d - (DR - 3)) < .5 and (x + z) % 5 == 0:
            put(x, G, z, LAMP)
    for x, z, d in disc(DX, DZ, 4):
        if abs(d - 4) <= .5 and rng.random() < .75 and not (abs(x - DX) <= 1 and z > DZ):
            fill(x, G + 1, z, x, G + rng.choice((1, 2, 3)), z, IRON)
    # Inner crane ring and support columns
    for x, z, d in disc(DX, DZ, DR - 1):
        if abs(d - (DR - 1)) <= .5:
            put(x, G + 12, z, IRON)
    for ang in range(0, 360, 45):
        x = DX + round(math.cos(math.radians(ang)) * (DR - 1))
        z = DZ + round(math.sin(math.radians(ang)) * (DR - 1))
        fill(x, G + 1, z, x, G + 11, z, GRAY)
    # Fallen debris from the breach
    for x, z, d in disc(DX + 5, DZ - 5, 3):
        if d <= 3 and rng.random() < .6:
            fill(x, G + 1, z, x, G + rng.choice((1, 1, 2)), z, rng.choice((WHITE, LIGHT, COBBLE)))
    # Door on the south side
    fill(DX - 2, G + 1, DZ + DR - 1, DX + 2, G + 5, DZ + DR + 1, AIR)
    fill(DX - 3, G + 6, DZ + DR, DX + 3, G + 6, DZ + DR + 1, IRON)
    for x in (DX - 3, DX + 3):
        fill(x, G + 1, DZ + DR + 1, x, G + 5, DZ + DR + 1, IRON)
        put(x, G + 3, DZ + DR + 2, LAMP)
    for x in range(DX - 2, DX + 3):
        put(x, G + 7, DZ + DR + 1, YELLOW if x % 2 else BLACK)
    portal()


def portal():
    """The way in: a 3 x 3 portal in the middle of the dome floor, over the hidden gate."""
    for x in range(DX - 1, DX + 2):
        for z in range(DZ - 1, DZ + 2):
            put(x, G, z, "ctcdungeons:dungeon_portal", {"tile": 5 + (z - DZ + 1) * 3 + x - DX + 1})
            fill(x, G + 1, z, x, G + 3, z, AIR)
    put(DX, G - 1, DZ, "ctcdungeons:dungeon_gate", None, GATE_NBT)
    for x, z in ((DX - 2, DZ - 2), (DX + 2, DZ - 2), (DX - 2, DZ + 2), (DX + 2, DZ + 2)):
        put(x, G + 1, z, GREEN)


# ------------------------------------------------------------------ buildings


def turbine_hall():
    x0, x1, z0, z1, h = 6, 27, 42, 57, 11
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            wall = x in (x0, x1) or z in (z0, z1)
            for y in range(G + 1, G + h + 1):
                if wall:
                    put(x, y, z, WINDOW if y in (G + 6, G + 7) and (x + z) % 4 else
                        YELLOW if y == G + 1 else GRAY)
            put(x, G, z, LIGHT)
            # Roof, partly fallen in
            if not (x > 18 and z < 50 and rng.random() < .8):
                put(x, G + h + 1, z, LIGHT if (x + z) % 2 else GRAY)
    fill(x0 + 7, G + 1, z1, x0 + 10, G + 4, z1, AIR)  # big door
    fill(x1, G + 1, z0 + 6, x1, G + 3, z0 + 7, AIR)  # side door to the road
    # The turbine and its generator
    for x in range(x0 + 3, x1 - 3):
        for u in range(-2, 3):
            for v in range(-2, 3):
                if abs(math.hypot(u, v) - 2) < .6:
                    put(x, G + 4 + v, 49 + u, WHITE if x % 4 else IRON)
    fill(x0 + 1, G + 1, 47, x0 + 3, G + 5, 51, "createdeco:copper_sheet_metal")
    for x in range(x0 + 3, x1 - 3, 4):
        fill(x, G + 1, 47, x, G + 1, 51, IRON)
    chest(x0 + 2, G + 1, z0 + 2, "south")
    chest(x1 - 2, G + 1, z1 - 2, "north")
    put(x0 + 4, G + 1, z0 + 1, TANK)


def offices():
    x0, x1, z0, z1, h = 46, 63, 44, 57, 7
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            wall = x in (x0, x1) or z in (z0, z1)
            for y in range(G + 1, G + h + 1):
                if wall:
                    put(x, y, z, WINDOW if y in (G + 3, G + 4) and x % 3 and z % 3 else WHITE)
                elif y == G + h:
                    put(x, y, z, LIGHT)
            put(x, G, z, "minecraft:polished_andesite")
    fill(x0, G + 1, 50, x0, G + 3, 51, AIR)
    for x in (x0 + 3, x0 + 8):
        fill(x, G + 1, z0 + 2, x + 3, G + 1, z0 + 2, IRON)
        put(x + 1, G + 2, z0 + 2, "minecraft:lever", {"face": "floor", "facing": "south"})
        put(x + 2, G + 2, z0 + 2, "minecraft:redstone_lamp")
    chest(x1 - 2, G + 1, z1 - 2, "north")
    # Antenna mast on the roof
    fill(x1 - 3, G + h + 1, z0 + 3, x1 - 3, G + h + 12, z0 + 3, "minecraft:lightning_rod")
    put(x1 - 3, G + h + 13, z0 + 3, "minecraft:end_rod", {"facing": "up"})


def pipes():
    # Steam lines from the dome to the turbine hall, on trestles
    y = G + 7
    for x in range(27, DX - DR + 1):
        for z in (46, 48):
            put(x, y, z, PIPE, {"east": True, "west": True})
        if x % 4 == 0:
            fill(x, G + 1, 47, x, y - 1, 47, IRON)
    # Coolant lines to the towers
    for z in (14, 16):
        for x in list(range(20, DX - DR + 2)) + list(range(DX + DR - 1, 53)):
            put(x, G + 2, z, PIPE, {"east": True, "west": True})
    tanks = [(56, 30), (60, 30), (56, 34)]
    for x, z in tanks:
        fill(x, G + 1, z, x + 2, G + 5, z + 2, TANK)
        fill(x, G + 6, z, x + 2, G + 6, z + 2, YELLOW)


def scatter():
    for _ in range(40):
        x, z = rng.randrange(6, SX - 6), rng.randrange(6, SZ - 6)
        if get(x, G + 1, z) in (None, AIR) and get(x, G, z) not in (None, "ctcdungeons:dungeon_portal"):
            name = rng.choice((COBBLE, "ad_astra:moon_cobblestone_slab", GRAY, "minecraft:iron_trapdoor"))
            put(x, G + 1, z, name, {"type": "bottom"} if name.endswith("slab") else None)
    # Small craters in the apron
    for cx, cz in ((50, 20), (20, 33), (60, 60)):
        for x, z, d in disc(cx, cz, 2):
            put(x, G, z, SAND)
            if d < 1.5:
                put(x, G, z, AIR)
                put(x, G - 1, z, SAND)


def check():
    assert sum(1 for name, _, _ in blocks.values() if name == "ctcdungeons:dungeon_gate") == 1
    assert not any(name == "minecraft:spawner" for name, _, _ in blocks.values())
    for x in range(DX - 1, DX + 2):
        for z in range(DZ - 1, DZ + 2):
            assert get(x, G, z) == "ctcdungeons:dungeon_portal"
            assert get(x, G + 1, z) in (None, AIR)
    # The way from the door to the portal is open
    for z in range(DZ + 2, DZ + DR + 2):
        assert get(DX, G + 1, z) in (None, AIR), z


def save():
    palette, index, out = [], {}, []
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
        out.append(entry)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_nbt(OUT, {"DataVersion": DATA_VERSION, "size": [SX, SY, SZ], "palette": palette, "blocks": out,
                    "entities": []})
    print(f"{OUT}: {len(out)} blocks, {len(palette)} states")


def generate():
    ground()
    tower(15, 13, False)
    tower(57, 12, True)
    turbine_hall()
    offices()
    pipes()
    dome()
    scatter()
    check()


if __name__ == "__main__":
    generate()
    save()
