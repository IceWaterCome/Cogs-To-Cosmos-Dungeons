#!/usr/bin/env python3
"""Generates the Lost Launch Site structure template (data/ctcdungeons/structure/launch_site/main.nbt).

Run from the repository root:  python tools/make_launch_site.py

An abandoned Create-era rocket launch site: a rocket between two gantry towers on a raised pad, a radar building
with a dish on the left, a control tower with a glass room on the right, walkways between them, pipes, crates and
a rail loop around it all, overgrown with moss and vines. A dungeon gate in front of the rocket opens the Earth
orbit arena. It is drawn with Create blocks, then decorate() swaps every functional or valuable part for decoration:
Create Deco sheet metal, supports, windows and ladders for the structure, and the mod's own rusty look-alikes
(ctcdungeons:rusty_*) for the machines and rails, which drop nothing. Without Create Deco its blocks load as air.

The template is 81 x 48 x 57 (x, y, z). y = 4 is ground level: the structure is placed 4 blocks down
(start_height -4), so the foundation sits in the ground. The front faces south (+z).
"""
import math
import os
import random

from make_placeholder_assets import DATA_VERSION, ROOT, write_nbt

OUT = os.path.join(ROOT, "data", "ctcdungeons", "structure", "launch_site", "main.nbt")
SX, SY, SZ = 81, 48, 57
GROUND = 4
SHIFT = 6
GATE_NBT = {"id": "ctcdungeons:dungeon_gate", "dungeon": "ctcdungeons:arena_orbit", "uses": "unlimited",
            "cooldown": 0}
LOOT = "ctcdungeons:chests/launch_site"

rng = random.Random(20261217)


class Builder:
    def __init__(self):
        self.blocks = {}
        self.entities = []
        self.dz = 0  # added to z: the buildings sit SHIFT blocks forward of their nominal coordinates

    def set(self, x, y, z, name, props=None, nbt=None):
        z += self.dz
        if 0 <= x < SX and 0 <= y < SY and 0 <= z < SZ:
            self.blocks[(x, y, z)] = (name, {k: str(v).lower() for k, v in (props or {}).items()}, nbt)

    def get(self, x, y, z):
        entry = self.blocks.get((x, y, z + self.dz))
        return entry[0] if entry else None

    def free(self, x, y, z):
        return self.get(x, y, z) in (None, "minecraft:air")

    def fill(self, x0, y0, z0, x1, y1, z1, name, props=None):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.set(x, y, z, name, props)


b = Builder()


def pick(weights):
    total = sum(weights.values())
    roll = rng.uniform(0, total)
    for name, weight in weights.items():
        roll -= weight
        if roll <= 0:
            return name
    return next(iter(weights))


def brick():
    return pick({"minecraft:stone_bricks": 6, "minecraft:mossy_stone_bricks": 3, "minecraft:cracked_stone_bricks": 2,
                 "minecraft:andesite": 1})


def chest(x, y, z, facing, barrel=False):
    if barrel:
        b.set(x, y, z, "minecraft:barrel", {"facing": "up"}, {"id": "minecraft:barrel", "LootTable": LOOT})
    else:
        b.set(x, y, z, "minecraft:chest", {"facing": facing}, {"id": "minecraft:chest", "LootTable": LOOT})


def lantern_post(x, y, z, height=2):
    for dy in range(height):
        b.set(x, y + dy, z, "minecraft:spruce_fence")
    b.set(x, y + height, z, "minecraft:lantern")


# ---------------------------------------------------------------- ground


def ground():
    for x in range(SX):
        for z in range(SZ):
            edge = min(x, SX - 1 - x, z, SZ - 1 - z)
            if edge < 2 and rng.random() > 0.35 + edge * 0.3:
                continue
            for y in range(0, GROUND):
                b.set(x, y, z, "minecraft:stone" if y < GROUND - 1 else "minecraft:dirt")
            if edge < 4 and rng.random() < 0.55:
                top = "minecraft:grass_block"
            else:
                top = pick({"minecraft:stone_bricks": 30, "minecraft:andesite": 14, "minecraft:polished_andesite": 10,
                            "minecraft:cobblestone": 8, "minecraft:mossy_cobblestone": 9,
                            "minecraft:mossy_stone_bricks": 10, "minecraft:cracked_stone_bricks": 6,
                            "minecraft:gravel": 3, "minecraft:grass_block": 7, "minecraft:coarse_dirt": 3,
                            "minecraft:moss_block": 3})
            b.set(x, GROUND, z, top)
            # Clear the terrain above (the rest is done by the structure's terrain adaptation)
            for y in range(GROUND + 1, GROUND + 12):
                b.set(x, y, z, "minecraft:air")
            if top in ("minecraft:grass_block", "minecraft:moss_block") and rng.random() < 0.45:
                plant = pick({"minecraft:short_grass": 10, "minecraft:fern": 3, "minecraft:dandelion": 1,
                              "minecraft:poppy": 0.5, "minecraft:moss_carpet": 2})
                b.set(x, GROUND + 1, z, plant)


def rails():
    x0, x1, z0, z1 = 2, SX - 3, 2, SZ - 3
    gaps = set()
    for _ in range(4):
        start = rng.randrange(0, 2 * (x1 - x0 + z1 - z0))
        gaps.update(range(start, start + rng.randint(2, 4)))
    index = 0
    loop = [(x, z0) for x in range(x0, x1)] + [(x1, z) for z in range(z0, z1)] \
        + [(x, z1) for x in range(x1, x0, -1)] + [(x0, z) for z in range(z1, z0, -1)]
    for x, z in loop:
        b.set(x, GROUND, z, "minecraft:gravel")
        for y in range(1, GROUND):
            b.set(x, y, z, "minecraft:stone")
        index += 1
        if index in gaps:
            continue
        if (x, z) == (x0, z0):
            shape = "south_east"
        elif (x, z) == (x1, z0):
            shape = "south_west"
        elif (x, z) == (x1, z1):
            shape = "north_west"
        elif (x, z) == (x0, z1):
            shape = "north_east"
        elif z in (z0, z1):
            shape = "east_west"
        else:
            shape = "north_south"
        b.set(x, GROUND + 1, z, "minecraft:rail", {"shape": shape})


# ---------------------------------------------------------------- launch pad and rocket

PAD = (26, 14, 54, 34)  # x0, z0, x1, z1
PAD_TOP = GROUND + 3  # 7
RX, RZ = 40, 24
ROCKET_BASE = PAD_TOP + 3  # 10


def pad():
    x0, z0, x1, z1 = PAD
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            rim = x in (x0, x1) or z in (z0, z1)
            for y in range(GROUND + 1, PAD_TOP + 1):
                b.set(x, y, z, "create:andesite_casing" if rim and y == PAD_TOP else brick())
            if not rim:
                b.set(x, PAD_TOP, z, pick({"minecraft:polished_andesite": 5, "minecraft:stone_bricks": 3,
                                           "minecraft:mossy_stone_bricks": 1, "minecraft:andesite": 1}))
    # Flame trench under the rocket
    for x in range(RX - 3, RX + 4):
        for z in range(RZ - 3, RZ + 4):
            if (x - RX) ** 2 + (z - RZ) ** 2 <= 11:
                b.set(x, PAD_TOP, z, "minecraft:polished_blackstone")
                b.set(x, PAD_TOP - 1, z, "minecraft:blackstone")
    # Rocket mount: four iron legs
    for dx, dz in ((-4, -4), (4, -4), (-4, 4), (4, 4)):
        b.fill(RX + dx, PAD_TOP + 1, RZ + dz, RX + dx, ROCKET_BASE + 2, RZ + dz, "create:industrial_iron_block")
        b.set(RX + dx, ROCKET_BASE + 3, RZ + dz, "create:brass_casing")
    # Front stairs
    for i, z in enumerate(range(z1 + 1, z1 + 4)):
        top = PAD_TOP - i
        for x in range(RX - 3, RX + 4):
            b.fill(x, GROUND + 1, z, x, top - 1, z, brick())
            b.set(x, top, z, "minecraft:stone_brick_stairs", {"facing": "north", "half": "bottom"})
    # The gate, in a brass frame in front of the rocket
    gz = z1 - 3
    b.set(RX, PAD_TOP + 1, gz, "ctcdungeons:dungeon_gate", None, GATE_NBT)
    for dx in (-1, 1):
        b.fill(RX + dx, PAD_TOP + 1, gz, RX + dx, PAD_TOP + 3, gz, "create:brass_casing")
        b.set(RX + dx, PAD_TOP + 4, gz, "minecraft:lantern")
    b.set(RX, PAD_TOP + 3, gz, "create:brass_casing")
    b.set(RX, PAD_TOP + 2, gz, "minecraft:air")
    b.set(RX, PAD_TOP + 4, gz, "create:cogwheel", {"axis": "z"})
    for dx in (-5, 5):
        lantern_post(RX + dx, PAD_TOP + 1, gz + 1, 3)



def rocket():
    def circle(radius):
        r = math.ceil(radius)
        return [(dx, dz) for dx in range(-r, r + 1) for dz in range(-r, r + 1) if dx * dx + dz * dz <= radius ** 2]

    body = 26
    for row in range(body):
        y = ROCKET_BASE + row
        band = row in (3, 4, 9, 10, 15, 16, 21, 22)
        accent = row in (6, 12, 18, 24)
        for dx, dz in circle(3.4):
            name = "minecraft:orange_concrete" if band else (
                "minecraft:light_gray_concrete" if accent else "minecraft:white_concrete")
            b.set(RX + dx, y, RZ + dz, name)
    # Portholes and a hatch facing the front
    b.set(RX, ROCKET_BASE + 19, RZ + 3, "minecraft:light_blue_stained_glass")
    b.set(RX, ROCKET_BASE + 13, RZ + 3, "minecraft:light_blue_stained_glass")
    b.fill(RX, ROCKET_BASE + 1, RZ + 3, RX, ROCKET_BASE + 2, RZ + 3, "minecraft:iron_block")
    # Nose cone
    for i, radius in enumerate((3.2, 3.0, 2.6, 2.2, 1.8, 1.4, 1.0, 0.5)):
        y = ROCKET_BASE + body + i
        for dx, dz in circle(radius):
            b.set(RX + dx, y, RZ + dz, "minecraft:orange_concrete" if i >= 5 or i == 2 else "minecraft:white_concrete")
    b.set(RX, ROCKET_BASE + body + 8, RZ, "minecraft:lightning_rod")
    # Fins
    for ux, uz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for h in range(7):
            reach = 5.6 - h * 0.35
            for d in range(4, int(reach) + 1):
                b.set(RX + ux * d, ROCKET_BASE + h, RZ + uz * d, "minecraft:orange_concrete" if h < 2 or d >= 5
                      else "minecraft:white_concrete")
    # Engines below
    for dx, dz in ((0, 0), (-2, 0), (2, 0), (0, -2), (0, 2)):
        b.set(RX + dx, ROCKET_BASE - 1, RZ + dz, "minecraft:polished_blackstone")
        b.set(RX + dx, ROCKET_BASE - 2, RZ + dz, "minecraft:polished_blackstone_wall")


# ---------------------------------------------------------------- gantry towers

FLOORS = (8, 16, 24, 32, 40)
TOWER_TOP = 42


def tower(x0, z0, gears):
    w = 7
    x1, z1 = x0 + w - 1, z0 + w - 1
    for y in range(FLOORS[0], TOWER_TOP + 1):
        for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            b.set(x, y, z, "create:brass_casing" if (y - FLOORS[0]) % 8 == 4 else "create:industrial_iron_block")
    for level in FLOORS:
        # Ring beam, floor with a ladder hole, balcony and railing
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                ring = x in (x0, x1) or z in (z0, z1)
                b.set(x, level, z, "create:andesite_casing" if ring else "minecraft:spruce_planks")
        for x in range(x0 - 1, x1 + 2):
            for z in range(z0 - 1, z1 + 2):
                if x in (x0 - 1, x1 + 1) or z in (z0 - 1, z1 + 1):
                    b.set(x, level, z, "minecraft:spruce_slab", {"type": "top"})
                    if level < TOWER_TOP:
                        b.set(x, level + 1, z, "minecraft:spruce_fence")
        for x, z in ((x0 - 1, z0 - 1), (x1 + 1, z0 - 1), (x0 - 1, z1 + 1), (x1 + 1, z1 + 1)):
            if level < TOWER_TOP:
                b.set(x, level + 2, z, "minecraft:lantern")
        b.set(x0 + 1, level, z0 + 1, "minecraft:air")
        if level == FLOORS[-1]:
            continue
        # X bracing on all four faces
        for v in range(1, 8):
            y = level + v
            for u in (round(1 + (v - 1) * 4 / 6), round(5 - (v - 1) * 4 / 6)):
                for x, z in ((x0 + u, z0), (x0 + u, z1), (x0, z0 + u), (x1, z0 + u)):
                    b.set(x, y, z, "minecraft:polished_deepslate")
            # Ladder against a girder on the west face
            b.set(x0, y, z0 + 1, "create:metal_girder")
            b.set(x0 + 1, y, z0 + 1, "create:andesite_ladder", {"facing": "east"})
        b.set(x0 + 1, level, z0 + 1, "create:andesite_ladder", {"facing": "east"})
    for level, side in gears:
        cx, cz = x0 + 3, z0 + 3
        if side == "south":
            b.set(cx, level + 4, z1 + 1, "create:large_cogwheel", {"axis": "z"})
        elif side == "north":
            b.set(cx, level + 4, z0 - 1, "create:large_cogwheel", {"axis": "z"})
        elif side == "east":
            b.set(x1 + 1, level + 4, cz, "create:large_cogwheel", {"axis": "x"})
        else:
            b.set(x0 - 1, level + 4, cz, "create:large_cogwheel", {"axis": "x"})
    # Roof posts and a beacon light
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        b.set(x, TOWER_TOP + 1, z, "minecraft:spruce_fence")
        b.set(x, TOWER_TOP + 2, z, "minecraft:lantern")
    b.set(x0 + 3, TOWER_TOP + 2, z0 + 3, "minecraft:redstone_lamp", {"lit": True})
    b.set(x0 + 3, TOWER_TOP + 1, z0 + 3, "minecraft:redstone_block")


def walkway(x0, z0, x1, z1, y, along):
    """A railed walkway; along is "x" or "z"."""
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for z in range(min(z0, z1), max(z0, z1) + 1):
            if not b.free(x, y, z) and b.get(x, y, z) != "minecraft:spruce_slab":
                continue
            edge = (z in (min(z0, z1), max(z0, z1))) if along == "x" else (x in (min(x0, x1), max(x0, x1)))
            b.set(x, y, z, "create:andesite_casing" if edge else "minecraft:spruce_planks")
            if edge and b.free(x, y + 1, z):
                b.set(x, y + 1, z, "minecraft:spruce_fence")
            if edge and b.free(x, y - 1, z):
                b.set(x, y - 1, z, "create:metal_girder", {along: True})
                if (x + z) % 5 == 0 and b.free(x, y - 2, z):
                    b.set(x, y - 2, z, "minecraft:lantern", {"hanging": True})


# ---------------------------------------------------------------- side buildings

GEAR = [row.replace("#", "W").replace(".", "R") for row in (
    "....###....",
    ".##.###.##.",
    ".#########.",
    "..###.###..",
    "####...####",
    "###.....###",
    "####...####",
    "..###.###..",
    ".#########.",
    ".##.###.##.",
    "....###....",
)]


def banner(x0, y_top, z, facing_axis, out):
    """An 11 x 12 red banner with a white gear on a wall; facing_axis "z" means the wall runs along x."""
    rows = GEAR + ["R.R.R.R.R.R"]
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            if cell == ".":
                continue
            name = "minecraft:red_wool" if cell == "R" else "minecraft:white_wool"
            if facing_axis == "z":
                b.set(x0 + j, y_top - i, z, name)
            else:
                b.set(z, y_top - i, x0 + j, name)
    # Hanging rod
    for j in range(-1, 12):
        if facing_axis == "z":
            b.set(x0 + j, y_top + 1, z, "minecraft:dark_oak_fence")
        else:
            b.set(z, y_top + 1, x0 + j, "minecraft:dark_oak_fence")


RADAR = (4, 12, 23, 33)  # x0, z0, x1, z1
RADAR_ROOF = 16


def radar_building():
    x0, z0, x1, z1 = RADAR
    b.fill(x0 + 1, GROUND + 1, z0 + 1, x1 - 1, RADAR_ROOF - 1, z1 - 1, "minecraft:air")
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            wall = x in (x0, x1) or z in (z0, z1)
            b.set(x, GROUND, z, "minecraft:polished_andesite")
            if wall:
                for y in range(GROUND + 1, RADAR_ROOF + 1):
                    pilaster = (x - x0) % 5 == 0 and (z - z0) % 5 == 0 or (x in (x0, x1) and z in (z0, z1))
                    if pilaster:
                        name = "create:andesite_casing"
                    elif y in (GROUND + 7, RADAR_ROOF):
                        name = "minecraft:stripped_spruce_log" if y != RADAR_ROOF else "create:andesite_casing"
                    elif y in (GROUND + 4, GROUND + 5, GROUND + 9, GROUND + 10) and (x + z) % 5 in (2, 3):
                        name = "create:industrial_iron_window"
                    else:
                        name = brick()
                    b.set(x, y, z, name)
            b.set(x, RADAR_ROOF, z, "create:andesite_casing" if wall else brick())
    # Parapet with gaps
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if (x in (x0, x1) or z in (z0, z1)) and rng.random() < 0.85:
                b.set(x, RADAR_ROOF + 1, z, "minecraft:spruce_fence")
            elif rng.random() < 0.18:
                b.set(x, RADAR_ROOF + 1, z, "minecraft:moss_carpet")
    # Doors: south, and east toward the pad
    b.fill(5, GROUND + 1, z1, 6, GROUND + 3, z1, "minecraft:air")
    b.fill(x1, GROUND + 1, 22, x1, GROUND + 3, 23, "minecraft:air")
    banner(9, RADAR_ROOF, z1 + 1, "z", 1)
    banner(9, RADAR_ROOF, z0 - 1, "z", -1)
    # Wall gears
    b.set(x0 - 1, GROUND + 9, 22, "create:large_cogwheel", {"axis": "x"})
    b.set(x0, GROUND + 9, 22, "create:andesite_encased_shaft", {"axis": "x"})
    b.set(x0 - 1, GROUND + 10, 23, "create:cogwheel", {"axis": "x"})
    b.set(x0, GROUND + 10, 23, "create:andesite_encased_shaft", {"axis": "x"})
    # Inside: a control room
    for x in range(x0 + 2, x1 - 1, 3):
        b.set(x, GROUND + 1, z0 + 1, "create:andesite_casing")
        b.set(x, GROUND + 2, z0 + 1, "create:brass_casing" if x % 2 else "minecraft:redstone_lamp", {"lit": True}
              if x % 2 == 0 else None)
    chest(x0 + 1, GROUND + 1, z1 - 1, "east")
    chest(x1 - 1, GROUND + 1, z0 + 1, "south", barrel=True)
    for x in range(x0 + 3, x1 - 2, 4):
        b.set(x, RADAR_ROOF - 1, (z0 + z1) // 2, "minecraft:lantern", {"hanging": True})
    radar_dish()


def radar_dish():
    cx, cz = 13, 22
    b.fill(cx - 1, RADAR_ROOF + 1, cz - 1, cx + 1, RADAR_ROOF + 1, cz + 1, "create:andesite_casing")
    b.fill(cx, RADAR_ROOF + 2, cz, cx, RADAR_ROOF + 4, cz, "create:industrial_iron_block")
    b.set(cx + 1, RADAR_ROOF + 2, cz, "create:large_cogwheel", {"axis": "y"})
    b.set(cx + 2, RADAR_ROOF + 2, cz + 1, "create:cogwheel", {"axis": "y"})
    b.set(cx + 2, RADAR_ROOF + 1, cz + 1, "create:shaft", {"axis": "y"})
    b.set(cx + 2, RADAR_ROOF, cz + 1, "create:gearbox", {"axis": "y"})
    vertex = (cx + 0.5, RADAR_ROOF + 5.5, cz + 0.5)
    axis = (-0.5, 0.72, 0.48)
    n = math.sqrt(sum(a * a for a in axis))
    axis = tuple(a / n for a in axis)
    up = (0.0, 1.0, 0.0)
    e1 = (up[1] * axis[2] - up[2] * axis[1], up[2] * axis[0] - up[0] * axis[2], up[0] * axis[1] - up[1] * axis[0])
    n = math.sqrt(sum(a * a for a in e1))
    e1 = tuple(a / n for a in e1)
    e2 = (axis[1] * e1[2] - axis[2] * e1[1], axis[2] * e1[0] - axis[0] * e1[2], axis[0] * e1[1] - axis[1] * e1[0])
    radius, focal = 8.5, 5.0
    for x in range(int(vertex[0] - 11), int(vertex[0] + 12)):
        for y in range(int(vertex[1] - 4), int(vertex[1] + 14)):
            for z in range(int(vertex[2] - 11), int(vertex[2] + 12)):
                d = (x + 0.5 - vertex[0], y + 0.5 - vertex[1], z + 0.5 - vertex[2])
                u = sum(a * c for a, c in zip(d, e1))
                v = sum(a * c for a, c in zip(d, e2))
                w = sum(a * c for a, c in zip(d, axis))
                r = math.hypot(u, v)
                if r > radius or abs(w - r * r / (4 * focal)) > 0.62:
                    continue
                angle = math.degrees(math.atan2(v, u)) % 45
                if r > radius - 1.1:
                    name = "create:copper_casing"
                elif angle < 6 or angle > 39:
                    name = "create:andesite_casing"
                else:
                    name = pick({"minecraft:smooth_stone": 4, "minecraft:light_gray_concrete": 2,
                                 "minecraft:stone": 1})
                b.set(x, y, z, name)
    # Feed horn at the focus
    for t in range(1, 5):
        p = tuple(vertex[i] + axis[i] * t for i in range(3))
        b.set(int(math.floor(p[0])), int(math.floor(p[1])), int(math.floor(p[2])),
              "create:brass_casing" if t == 4 else "minecraft:chain")


PLINTH = (58, 14, 73, 29)     # x0, z0, x1, z1: the stone base, 3 high, a terrace on top
BODY = (61, 17, 70, 26)       # the narrow shaft
ROOM = (59, 15, 71, 28)       # the wide glass room on top
TERRACE = GROUND + 3          # 7: top of the plinth
TOP_FLOOR = 24
ROOF = 30


def stair(x, y, z, facing, half="bottom", name="minecraft:stone_brick_stairs"):
    b.set(x, y, z, name, {"facing": facing, "half": half})


def control_tower():
    """Top heavy: a stone plinth, a narrow shaft, a wide overhanging glass room; a switchback stair on the east."""
    px0, pz0, px1, pz1 = PLINTH
    for x in range(px0, px1 + 1):
        for z in range(pz0, pz1 + 1):
            for y in range(GROUND, TERRACE + 1):
                b.set(x, y, z, brick() if y < TERRACE else pick({"minecraft:stone_bricks": 4,
                      "minecraft:mossy_stone_bricks": 2, "minecraft:polished_andesite": 2, "minecraft:cobblestone": 1}))
            edge = x in (px0, px1) or z in (pz0, pz1)
            if edge and rng.random() < 0.8:
                b.set(x, TERRACE + 1, z, "minecraft:spruce_fence")
    # Steps up to the terrace on the south
    for i, z in enumerate(range(pz1 + 1, pz1 + 4)):
        for x in range(64, 68):
            b.fill(x, GROUND + 1, z, x, TERRACE - 1 - i, z, brick())
            stair(x, TERRACE - i, z, "north")
            b.set(x, TERRACE + 1, pz1, "minecraft:air")
    bx0, bz0, bx1, bz1 = BODY
    b.fill(bx0 + 1, TERRACE + 1, bz0 + 1, bx1 - 1, TOP_FLOOR - 1, bz1 - 1, "minecraft:air")
    for y in range(TERRACE + 1, TOP_FLOOR):
        for x in range(bx0, bx1 + 1):
            for z in range(bz0, bz1 + 1):
                wall = x in (bx0, bx1) or z in (bz0, bz1)
                corner = x in (bx0, bx1) and z in (bz0, bz1)
                if not wall:
                    if y == GROUND + 11:
                        b.set(x, y, z, "minecraft:spruce_planks")
                    continue
                if corner:
                    name = "create:andesite_casing"
                elif y == GROUND + 11:
                    name = "minecraft:stripped_spruce_log"
                elif (y - TERRACE) % 7 in (3, 4) and (x + z) % 3 == 0:
                    name = "create:industrial_iron_window"
                else:
                    name = brick()
                b.set(x, y, z, name)
    # Ladder inside, doors: terrace south and west, the landing on the east
    for y in range(TERRACE + 1, TOP_FLOOR + 1):
        b.set(bx0 + 1, y, bz0 + 1, "create:andesite_ladder", {"facing": "east"})
    b.fill(65, TERRACE + 1, bz1, 66, TERRACE + 3, bz1, "minecraft:air")
    b.fill(bx0, TERRACE + 1, 21, bx0, TERRACE + 3, 22, "minecraft:air")
    b.fill(bx1, GROUND + 12, 18, bx1, GROUND + 13, 19, "minecraft:air")
    banner(60, TOP_FLOOR - 2, bz1 + 1, "z", 1)
    banner(60, TOP_FLOOR - 2, bz0 - 1, "z", -1)
    chest(bx1 - 1, TERRACE + 1, bz1 - 1, "west")
    # Corbels under the overhang
    for x in range(bx0, bx1 + 1):
        stair(x, TOP_FLOOR - 1, bz0 - 1, "south", "top")
        stair(x, TOP_FLOOR - 1, bz1 + 1, "north", "top")
    for z in range(bz0, bz1 + 1):
        stair(bx0 - 1, TOP_FLOOR - 1, z, "east", "top")
        stair(bx1 + 1, TOP_FLOOR - 1, z, "west", "top")
    for x, z in ((bx0 - 1, bz0 - 1), (bx1 + 1, bz0 - 1), (bx0 - 1, bz1 + 1), (bx1 + 1, bz1 + 1)):
        b.fill(x, TOP_FLOOR - 4, z, x, TOP_FLOOR - 1, z, "create:metal_girder")
    # Top floor and balcony
    for x in range(px0, px1 + 1):
        for z in range(pz0, pz1 + 1):
            ring = x in (px0, px1) or z in (pz0, pz1)
            b.set(x, TOP_FLOOR, z, "create:andesite_casing" if ring else "minecraft:spruce_planks")
            if ring:
                b.set(x, TOP_FLOOR + 1, z, "minecraft:spruce_fence")
    for x, z in ((px0, pz0), (px1, pz0), (px0, pz1), (px1, pz1)):
        b.set(x, TOP_FLOOR + 2, z, "minecraft:spruce_fence")
        b.set(x, TOP_FLOOR + 3, z, "minecraft:lantern")
    # Glass room
    rx0, rz0, rx1, rz1 = ROOM
    for y in range(TOP_FLOOR + 1, ROOF):
        for x in range(rx0, rx1 + 1):
            for z in range(rz0, rz1 + 1):
                if x in (rx0, rx1) or z in (rz0, rz1):
                    post = (x in (rx0, rx1) and z in (rz0, rz1)) or ((x - rx0) % 4 == 0 and z in (rz0, rz1)) \
                        or ((z - rz0) % 4 == 0 and x in (rx0, rx1))
                    if y == ROOF - 1 or post:
                        name = "create:andesite_casing"
                    else:
                        name = "minecraft:glass_pane" if rng.random() > 0.12 else "minecraft:air"
                    b.set(x, y, z, name)
                else:
                    b.set(x, y, z, "minecraft:air")
    b.fill(rx0, TOP_FLOOR + 1, 23, rx0, TOP_FLOOR + 2, 24, "minecraft:air")
    b.fill(rx1, TOP_FLOOR + 1, 21, rx1, TOP_FLOOR + 2, 22, "minecraft:air")
    b.set(rx1, TOP_FLOOR + 1, 27, "minecraft:air")
    b.set(rx1, TOP_FLOOR + 2, 27, "minecraft:air")
    for x in range(rx0 + 2, rx1 - 1):
        b.set(x, TOP_FLOOR + 1, rz0 + 1, "create:andesite_casing")
        b.set(x, TOP_FLOOR + 2, rz0 + 1, "minecraft:redstone_lamp" if x % 2 else "create:brass_casing",
              {"lit": True} if x % 2 else None)
    chest(rx1 - 2, TOP_FLOOR + 1, rz1 - 2, "north")
    # Roof with eaves, lanterns and an antenna
    for x in range(px0 - 1, px1 + 2):
        for z in range(pz0 - 1, pz1 + 2):
            eave = x in (px0 - 1, px1 + 1) or z in (pz0 - 1, pz1 + 1)
            b.set(x, ROOF, z, "minecraft:stone_brick_slab" if eave else
                  ("create:andesite_casing" if x in (px0, px1) or z in (pz0, pz1) else "minecraft:dark_oak_planks"),
                  {"type": "top"} if eave else None)
            if not eave and (x in (px0, px1) or z in (pz0, pz1)) and rng.random() < 0.85:
                b.set(x, ROOF + 1, z, "minecraft:spruce_fence")
    for x, z in ((px0, pz0), (px1, pz0), (px0, pz1), (px1, pz1)):
        b.set(x, ROOF + 1, z, "minecraft:spruce_fence")
        b.set(x, ROOF + 2, z, "minecraft:lantern")
    for x in range(rx0 + 2, rx1 - 1, 3):
        for z in range(rz0 + 2, rz1 - 1, 3):
            b.set(x, ROOF - 1, z, "minecraft:lantern", {"hanging": True})
    b.fill(px1 - 3, ROOF + 1, pz0 + 3, px1 - 3, ROOF + 9, pz0 + 3, "create:metal_girder")
    b.set(px1 - 3, ROOF + 10, pz0 + 3, "minecraft:lightning_rod")
    b.set(px1 - 4, ROOF + 6, pz0 + 3, "create:cogwheel", {"axis": "z"})
    b.set(px1 - 4, ROOF + 5, pz0 + 3, "create:shaft", {"axis": "y"})
    b.set(px1 - 4, ROOF + 4, pz0 + 3, "create:shaft", {"axis": "y"})
    b.set(px1 - 4, ROOF + 1, pz0 + 3, "create:gearbox", {"axis": "y"})
    b.fill(px1 - 4, ROOF + 2, pz0 + 3, px1 - 4, ROOF + 3, pz0 + 3, "create:shaft", {"axis": "y"})
    tower_stairs()


def tower_stairs():
    """A switchback stair up the east side: terrace -> landing (door) -> top balcony."""
    x1, x2 = BODY[2] + 1, BODY[2] + 2  # 71: first flight, 72: second flight
    for i in range(7):  # north, from the terrace
        z, y = 26 - i, TERRACE + 1 + i
        b.fill(x1, TERRACE + 1, z, x1, y - 1, z, brick())
        stair(x1, y, z, "north")
    landing = TERRACE + 8  # 15
    for z in range(17, 20):
        for x in (x1, x2):
            b.fill(x, TERRACE + 1, z, x, landing, z, brick())
        b.set(x2 + 1, landing + 1, z, "minecraft:spruce_fence")
    b.set(x1, landing + 1, 16, "minecraft:spruce_fence")
    b.set(x2, landing + 1, 16, "minecraft:spruce_fence")
    b.set(x2 + 1, landing + 2, 17, "minecraft:lantern")
    for i in range(8):  # south, up to the balcony
        z, y = 20 + i, landing + 1 + i
        b.fill(x2, TERRACE + 1, z, x2, y - 1, z, brick())
        stair(x2, y, z, "south")
        b.set(x2 + 1, y + 1, z, "minecraft:spruce_fence")
        for clear in range(y + 1, y + 4):
            if clear >= TOP_FLOOR - 1:
                b.set(x2, clear, z, "minecraft:air")


def tanks(x0, y0, z0, w, h):
    """A Create fluid tank; the tanks join into one when they load (their stored position is elsewhere)."""
    for x in range(x0, x0 + w):
        for y in range(y0, y0 + h):
            for z in range(z0, z0 + w):
                b.set(x, y, z, "create:fluid_tank", {"top": y == y0 + h - 1, "bottom": y == y0, "shape": "window"},
                      {"id": "create:fluid_tank", "LastKnownPos": (0, -9999, 0)})


SIDES = {(1, 0, 0): "east", (-1, 0, 0): "west", (0, 1, 0): "up", (0, -1, 0): "down", (0, 0, 1): "south",
         (0, 0, -1): "north"}


def pipe_path(cells, start=None, end=None, skip=()):
    """Create fluid pipes along a path of (x, y, z); start/end name an extra side to open (into a tank)."""
    for i, (x, y, z) in enumerate(cells):
        props = {side: False for side in SIDES.values()}
        for j in (i - 1, i + 1):
            if 0 <= j < len(cells):
                nx, ny, nz = cells[j]
                props[SIDES[(nx - x, ny - y, nz - z)]] = True
        if i == 0 and start:
            props[start] = True
        if i == len(cells) - 1 and end:
            props[end] = True
        if i not in skip:
            b.set(x, y, z, "create:fluid_pipe", props)


def line(a, b_):
    """Cells from a to b (inclusive) along one axis."""
    (x0, y0, z0), (x1, y1, z1) = a, b_
    n = max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    return [(x0 + (x1 - x0) * k // n, y0 + (y1 - y0) * k // n, z0 + (z1 - z0) * k // n) for k in range(n + 1)]


def path(*points):
    cells = [points[0]]
    for a, c in zip(points, points[1:]):
        cells += line(a, c)[1:]
    return cells


def tank_yard():
    """Front left (actual coordinates): a boiler and a tank, a steam engine driving a pump, a pipe to the pad."""
    tanks(4, GROUND + 1, 42, 3, 5)      # boiler, x 4-6, z 42-44, y 5-9
    tanks(9, GROUND + 1, 41, 2, 6)      # tank, x 9-10, z 41-42, y 5-10
    # Steam engine on the boiler's south face, its shaft and a large cog meshing with the pump
    b.set(5, GROUND + 3, 45, "create:steam_engine", {"face": "wall", "facing": "south"})
    b.fill(5, GROUND + 3, 46, 7, GROUND + 3, 46, "create:shaft", {"axis": "x"})
    b.set(8, GROUND + 3, 46, "create:large_cogwheel", {"axis": "x"})
    b.set(8, GROUND + 4, 47, "create:mechanical_pump", {"facing": "east"})
    for x in (6, 7):
        b.set(x, GROUND + 1, 46, "create:andesite_casing")
        b.set(x, GROUND + 2, 46, "create:metal_girder")
    # Boiler -> pump
    pipe_path(path((5, GROUND + 4, 45), (5, GROUND + 4, 47), (7, GROUND + 4, 47)), start="north", end="east")
    # Boiler top -> tank
    pipe_path(path((5, GROUND + 6, 43), (5, GROUND + 7, 43), (8, GROUND + 7, 43), (8, GROUND + 7, 42)),
              start="down", end="east")
    # Pump -> overhead line -> the pad
    route = path((9, GROUND + 4, 47), (12, GROUND + 4, 47), (12, GROUND + 7, 47), (25, GROUND + 7, 47),
                 (25, GROUND + 7, 38), (25, GROUND + 3, 38))
    pipe_path(route, start="west", end="east")
    for x, z in ((16, 47), (20, 47), (25, 43)):
        b.fill(x, GROUND + 1, z, x, GROUND + 6, z, "create:metal_girder")
    b.set(25, GROUND + 7, 44, "create:fluid_valve", {"facing": "south", "axis_along_first": False})
    lantern_post(11, GROUND + 1, 45, 2)


def tower_tank():
    """Behind the control tower (actual coordinates): a tank piped up into the tower."""
    tanks(66, GROUND + 1, 9, 3, 6)
    pipe_path(path((67, GROUND + 7, 10), (67, GROUND + 11, 10), (67, GROUND + 11, 22)), start="down", end="south")
    for z in (14, 18):
        b.fill(67, GROUND + 1, z, 67, GROUND + 10, z, "create:metal_girder")


def back_yard():
    """Behind the buildings (actual coordinates): a spare rocket stage, a pump house with a manifold from the fuel
    tanks, and a windmill pumping water into the control tower's tank."""
    # Spare rocket stage lying on cradles
    cy, cz = GROUND + 4, 8
    for x in range(6, 18):
        band = x in (9, 10, 15)
        for dy in range(-3, 4):
            for dz in range(-3, 4):
                if dy * dy + dz * dz <= 5.8:
                    b.set(x, cy + dy, cz + dz, "minecraft:orange_concrete" if band else "minecraft:white_concrete")
    for dy in range(-2, 3):
        for dz in range(-2, 3):
            if dy * dy + dz * dz <= 4.5:
                b.set(5, cy + dy, cz + dz, "minecraft:polished_blackstone" if dy * dy + dz * dz > 1.5 else "minecraft:air")
                b.set(4, cy + dy, cz + dz, "minecraft:polished_blackstone_wall" if dy * dy + dz * dz <= 1.5 else
                      "minecraft:air")
    for x in (8, 15):
        for dz in (-2, -1, 0, 1, 2):
            b.set(x, GROUND + 1, cz + dz, "create:andesite_casing")
        b.set(x, GROUND + 2, cz - 2, "create:andesite_casing")
        b.set(x, GROUND + 2, cz + 2, "create:andesite_casing")
    crates(19, 12, 2, 2, (1, 2))
    # Pump house
    hx0, hz0, hx1, hz1 = 20, 3, 27, 9
    for x in range(hx0, hx1 + 1):
        for z in range(hz0, hz1 + 1):
            wall = x in (hx0, hx1) or z in (hz0, hz1)
            corner = x in (hx0, hx1) and z in (hz0, hz1)
            for y in range(GROUND + 1, GROUND + 6):
                if corner:
                    name = "create:andesite_casing"
                elif wall:
                    name = "create:industrial_iron_window" if y in (GROUND + 3,) and (x + z) % 3 == 0 else brick()
                else:
                    name = "minecraft:air"
                b.set(x, y, z, name)
            b.set(x, GROUND + 6, z, "minecraft:stone_brick_slab" if rng.random() > 0.1 else "minecraft:air",
                  {"type": "bottom"})
    b.fill(23, GROUND + 1, hz1, 24, GROUND + 3, hz1, "minecraft:air")
    b.fill(hx0 + 1, GROUND + 1, hz0 + 1, hx0 + 1, GROUND + 10, hz0 + 1, "minecraft:bricks")
    b.set(hx0 + 1, GROUND + 11, hz0 + 1, "minecraft:brick_wall")
    b.set(25, GROUND + 1, 5, "create:mechanical_pump", {"facing": "east"})
    b.set(25, GROUND + 2, 5, "create:cogwheel", {"axis": "x"})
    b.set(23, GROUND + 2, 5, "create:shaft", {"axis": "x"})
    b.set(24, GROUND + 2, 5, "create:shaft", {"axis": "x"})
    b.set(22, GROUND + 2, 5, "create:hand_crank", {"facing": "west"})
    chest(26, GROUND + 1, 8, "west", barrel=True)
    b.set(23, GROUND + 4, 6, "minecraft:lantern", {"hanging": True})
    # Manifold: each fuel tank pipes into a header that runs into the pump house
    header = path((48, GROUND + 2, 8), (28, GROUND + 2, 8))
    pipe_path(header, end="west")
    for cx in (32, 40, 48):
        name, props, nbt = b.blocks[(cx, GROUND + 2, 8)]
        props = dict(props)
        props["south"] = "true"
        b.blocks[(cx, GROUND + 2, 8)] = (name, props, nbt)
        b.set(cx, GROUND + 2, 9, "create:fluid_pipe", {"north": True, "south": True})
    for x in range(30, 50, 4):
        b.set(x, GROUND + 1, 8, "create:andesite_casing")
    # Windmill on a lattice tower, its shaft down into a pump by the tower tank
    wx, wy = 58, GROUND + 10
    for x in (57, 59):
        for z in (6, 8):
            b.fill(x, GROUND + 1, z, x, wy, z, "create:metal_girder")
    for x in (57, 58, 59):
        for z in (6, 7, 8):
            if (x, z) != (58, 8) and (x, z) != (58, 6):
                b.set(x, wy, z, "create:andesite_casing")
    b.set(wx, wy, 5, "create:windmill_bearing", {"facing": "north"})
    b.set(wx, wy, 6, "create:shaft", {"axis": "z"})
    b.set(wx, wy, 8, "create:gearbox", {"axis": "x"})
    b.set(wx, wy, 7, "create:shaft", {"axis": "z"})
    b.fill(wx, GROUND + 2, 8, wx, wy - 1, 8, "create:shaft", {"axis": "y"})
    b.set(wx, GROUND + 1, 8, "create:gearbox", {"axis": "x"})
    b.fill(wx + 1, GROUND + 1, 8, 63, GROUND + 1, 8, "create:shaft", {"axis": "x"})
    b.set(64, GROUND + 1, 8, "create:large_cogwheel", {"axis": "x"})
    b.set(64, GROUND + 2, 9, "create:mechanical_pump", {"facing": "east"})
    pipe_path(path((62, GROUND, 9), (62, GROUND + 2, 9), (63, GROUND + 2, 9)), start="down", end="east")
    pipe_path([(65, GROUND + 2, 9)], start="west", end="east")
    # Sails: a hub and four arms in front of the bearing
    b.set(wx, wy, 4, "create:andesite_casing")
    for k in range(1, 8):
        for (fx, fy), (sx, sy) in (((k, 0), (0, 1)), ((-k, 0), (0, -1)), ((0, k), (-1, 0)), ((0, -k), (1, 0))):
            b.set(wx + fx, wy + fy, 4, "create:sail_frame", {"facing": "north"})
            if k > 1:
                for w in (1, 2):
                    b.set(wx + fx + sx * w, wy + fy + sy * w, 4, "create:white_sail", {"facing": "north"})


BANNER_NBT = {"id": "minecraft:banner", "patterns": [{"color": "white", "pattern": "minecraft:flower"},
                                                    {"color": "red", "pattern": "minecraft:circle"}]}


def put(x, y, z, name, props=None, nbt=None):
    """Sets a block only where nothing is yet."""
    if b.free(x, y, z):
        b.set(x, y, z, name, props, nbt)


def cobwebs(x0, y0, z0, x1, y1, z1, count):
    for _ in range(count):
        x, y, z = rng.randint(x0, x1), rng.randint(y0, y1), rng.randint(z0, z1)
        put(x, y, z, "minecraft:cobweb")


def bed(x, y, z, facing, color="red"):
    dx, dz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[facing]
    b.set(x, y, z, f"minecraft:{color}_bed", {"facing": facing, "part": "foot"})
    b.set(x + dx, y, z + dz, f"minecraft:{color}_bed", {"facing": facing, "part": "head"})


def interiors():
    """Furniture and machines inside the radar building, the control tower and the gantry towers (nominal)."""
    # Radar building: a mezzanine on the east side
    for x in range(16, 23):
        for z in range(14, 33):
            b.set(x, GROUND + 7, z, "minecraft:spruce_planks")
    for z in range(14, 33):
        put(16, GROUND + 8, z, "minecraft:spruce_fence")
    for z in range(15, 32, 4):
        b.fill(16, GROUND + 1, z, 16, GROUND + 6, z, "create:metal_girder")
    b.set(22, GROUND + 7, 30, "minecraft:air")
    for y in range(GROUND + 1, GROUND + 9):
        b.set(22, y, 30, "create:andesite_ladder", {"facing": "west"})
    for z in range(14, 21):
        for y in (GROUND + 8, GROUND + 9):
            if rng.random() < 0.8:
                put(22, y, z, "minecraft:barrel", {"facing": "up"})
    put(19, GROUND + 8, 26, "create:andesite_casing")
    put(20, GROUND + 8, 26, "create:andesite_casing")
    put(19, GROUND + 9, 26, "minecraft:redstone_lamp", {"lit": True})
    put(20, GROUND + 9, 26, "minecraft:lectern", {"facing": "west"})
    put(18, GROUND + 8, 26, "minecraft:spruce_stairs", {"facing": "west"})
    chest(20, GROUND + 8, 31, "north")
    put(19, GROUND + 8, 22, "minecraft:cartography_table")
    # Ground floor: map table, bookshelves, a line shaft from the wall gears down into a press
    put(10, GROUND + 1, 26, "minecraft:cartography_table")
    put(11, GROUND + 1, 26, "minecraft:cartography_table")
    put(12, GROUND + 1, 26, "minecraft:lectern", {"facing": "south"})
    for x in (10, 11):
        put(x, GROUND + 1, 27, "minecraft:spruce_stairs", {"facing": "south"})
        put(x, GROUND + 1, 25, "minecraft:spruce_stairs", {"facing": "north"})
    for x in range(8, 13):
        for y in range(GROUND + 1, GROUND + 4):
            put(x, y, 32, "minecraft:bookshelf" if rng.random() > 0.15 else "minecraft:air")
    for x in range(8, 14):
        for z in range(28, 31):
            if rng.random() < 0.7:
                put(x, GROUND + 1, z, "minecraft:gray_carpet" if (x + z) % 4 else "minecraft:red_carpet")
    b.fill(5, GROUND + 9, 22, 9, GROUND + 9, 22, "create:shaft", {"axis": "x"})
    b.set(10, GROUND + 9, 22, "create:gearbox", {"axis": "z"})
    b.fill(10, GROUND + 4, 22, 10, GROUND + 8, 22, "create:shaft", {"axis": "y"})
    b.set(10, GROUND + 3, 22, "create:gearbox", {"axis": "z"})
    b.set(11, GROUND + 3, 22, "create:mechanical_press", {"facing": "north"})
    b.set(11, GROUND + 1, 22, "create:basin")
    b.fill(5, GROUND + 10, 23, 8, GROUND + 10, 23, "create:shaft", {"axis": "x"})
    b.set(9, GROUND + 10, 23, "create:clutch", {"axis": "x"})
    b.set(8, GROUND + 1, 21, "minecraft:barrel", {"facing": "up"}, {"id": "minecraft:barrel", "LootTable": LOOT})
    for x in (7, 13):
        b.set(x, GROUND + 5, 13, "minecraft:red_wall_banner", {"facing": "south"}, BANNER_NBT)
    cobwebs(5, GROUND + 8, 13, 22, RADAR_ROOF - 1, 32, 30)
    cobwebs(5, GROUND + 1, 13, 15, GROUND + 3, 32, 8)
    # Control tower, ground floor: a workshop
    put(64, TERRACE + 1, 18, "minecraft:crafting_table")
    put(65, TERRACE + 1, 18, "minecraft:furnace", {"facing": "south"})
    put(66, TERRACE + 1, 18, "minecraft:blast_furnace", {"facing": "south"})
    put(68, TERRACE + 1, 18, "minecraft:chipped_anvil", {"facing": "east"})
    put(69, TERRACE + 1, 19, "minecraft:barrel", {"facing": "up"})
    put(69, TERRACE + 1, 20, "minecraft:barrel", {"facing": "up"})
    put(69, TERRACE + 2, 19, "minecraft:barrel", {"facing": "up"})
    put(62, TERRACE + 1, 24, "create:andesite_casing")
    put(62, TERRACE + 2, 24, "minecraft:lantern")
    put(65, GROUND + 10, 22, "minecraft:lantern", {"hanging": True})
    cobwebs(62, GROUND + 8, 18, 69, GROUND + 10, 25, 6)
    # Second floor: bunks
    bed(63, GROUND + 12, 21, "north")
    bed(68, GROUND + 12, 21, "north", "blue")
    for x in range(64, 67):
        for y in (GROUND + 12, GROUND + 13):
            put(x, y, 25, "minecraft:bookshelf")
    chest(69, GROUND + 12, 24, "west")
    for x in range(64, 68):
        for z in range(21, 24):
            put(x, GROUND + 12, z, "minecraft:brown_carpet")
    put(65, TOP_FLOOR - 2, 22, "minecraft:lantern", {"hanging": True})
    cobwebs(62, TOP_FLOOR - 3, 18, 69, TOP_FLOOR - 2, 25, 6)
    # Glass room: chairs at the consoles, a map table, a rug
    for x in range(62, 70, 2):
        put(x, TOP_FLOOR + 1, 17, "minecraft:spruce_stairs", {"facing": "south"})
    put(64, TOP_FLOOR + 1, 22, "minecraft:cartography_table")
    put(65, TOP_FLOOR + 1, 22, "minecraft:cartography_table")
    put(66, TOP_FLOOR + 1, 22, "minecraft:lectern", {"facing": "south"})
    for x in range(62, 69):
        for z in range(20, 26):
            put(x, TOP_FLOOR + 1, z, "minecraft:gray_carpet" if 1 < (x - 62) < 6 and 0 < (z - 20) < 5
                else "minecraft:red_carpet")
    put(60, TOP_FLOOR + 1, 27, "minecraft:potted_fern")
    put(70, TOP_FLOOR + 1, 16, "minecraft:potted_dead_bush")
    # Gantry towers: barrels and hanging chains on some floors
    for x0 in (28, 46):
        for level in (16, 32):
            put(x0 + 5, level + 1, 26, "minecraft:barrel", {"facing": "up"})
            put(x0 + 4, level + 1, 26, "minecraft:barrel", {"facing": "up"})
            put(x0 + 5, level + 2, 26, "create:andesite_casing")
            put(x0 + 3, level + 7, 22, "minecraft:chain")
            put(x0 + 3, level + 6, 22, "minecraft:chain")
            put(x0 + 3, level + 5, 22, "minecraft:lantern", {"hanging": True})


def outbuilding_interiors():
    """The pump house and the tool shed (actual coordinates)."""
    put(21, GROUND + 1, 8, "minecraft:barrel", {"facing": "up"})
    put(21, GROUND + 2, 8, "minecraft:barrel", {"facing": "up"})
    put(26, GROUND + 1, 4, "create:andesite_casing")
    cobwebs(21, GROUND + 3, 4, 26, GROUND + 5, 8, 5)
    put(73, GROUND + 1, 50, "minecraft:chipped_anvil", {"facing": "east"})
    put(75, GROUND + 1, 47, "minecraft:crafting_table")
    chest(75, GROUND + 1, 48, "west")
    put(70, GROUND + 1, 47, "minecraft:barrel", {"facing": "up"})
    cobwebs(70, GROUND + 3, 47, 75, GROUND + 4, 50, 4)


def rubble(cx, cz, radius):
    for x in range(cx - radius, cx + radius + 1):
        for z in range(cz - radius, cz + radius + 1):
            d = math.hypot(x - cx, z - cz)
            height = int(round((radius - d) * 0.7 + rng.random() * 0.8))
            for y in range(GROUND + 1, GROUND + 1 + height):
                if b.free(x, y, z):
                    b.set(x, y, z, pick({"minecraft:cobblestone": 3, "minecraft:stone_bricks": 2, "minecraft:gravel": 2,
                                         "minecraft:mossy_cobblestone": 2, "minecraft:cracked_stone_bricks": 2}))
            if height >= 0 and rng.random() < 0.3 and b.free(x, GROUND + 1 + height, z):
                b.set(x, GROUND + 1 + height, z, "minecraft:stone_brick_slab", {"type": "bottom"})


def damage_radar():
    """Weathers the radar building: a fallen corner, holes, broken windows; adds sills, an awning, roof clutter."""
    x0, z0, x1, z1 = RADAR
    # The north-west corner has come down
    for x in range(x0, x0 + 9):
        for z in range(z0, z0 + 9):
            reach = max(x - x0, z - z0)
            if x in (x0, x1) or z in (z0, z1):
                cut = GROUND + 6 + reach * 1.4 + rng.random() * 1.5
                for y in range(int(cut), RADAR_ROOF + 2):
                    b.set(x, y, z, "minecraft:air")
            elif (x - x0) + (z - z0) < 9 + rng.random() * 2:
                b.set(x, RADAR_ROOF, z, "minecraft:air")
                b.set(x, RADAR_ROOF + 1, z, "minecraft:air")
    rubble(x0 + 1, z0 - 2, 3)
    rubble(x0 + 3, z0 + 3, 3)
    # Holes
    for x, y, z in ((x1, GROUND + 9, 28), (x1, GROUND + 4, 15), (x0, GROUND + 5, 26), (21, GROUND + 9, z1)):
        for dy in (0, 1):
            for d in (0, 1):
                hx, hz = (x, z + d) if x in (x0, x1) else (x + d, z)
                b.set(hx, y + dy, hz, "minecraft:air")
        out = (1, 0) if x == x1 else (-1, 0) if x == x0 else (0, 1)
        b.set(x + out[0] * 2, GROUND + 1, z + out[1] * 2, "minecraft:cobblestone")
    # Windows: some broken; sills under the lower panes
    for (x, y, z), (name, _, _) in list(b.blocks.items()):
        nz = z - b.dz
        if name != "create:industrial_iron_window" or not (x0 <= x <= x1 and z0 <= nz <= z1):
            continue
        roll = rng.random()
        if roll < 0.2:
            b.set(x, y, nz, "minecraft:air")
        elif roll < 0.3:
            b.set(x, y, nz, "minecraft:iron_bars")
        if y in (GROUND + 4, GROUND + 9):
            out = (-1, 0) if x == x0 else (1, 0) if x == x1 else (0, -1) if nz == z0 else (0, 1)
            if b.free(x + out[0], y - 1, nz + out[1]):
                b.set(x + out[0], y - 1, nz + out[1], "minecraft:stone_brick_slab", {"type": "top"})
    # Awning over the south door
    for x in range(4, 8):
        for z in (z1 + 1, z1 + 2):
            b.set(x, GROUND + 4, z, "minecraft:spruce_slab", {"type": "top"})
    for x in (4, 7):
        b.fill(x, GROUND + 1, z1 + 2, x, GROUND + 3, z1 + 2, "minecraft:spruce_fence")
    b.set(5, GROUND + 3, z1 + 1, "minecraft:lantern", {"hanging": True})
    # Roof clutter: machine boxes, a vent, a hatch
    b.fill(19, RADAR_ROOF + 1, 14, 20, RADAR_ROOF + 1, 15, "create:andesite_casing")
    b.set(19, RADAR_ROOF + 2, 14, "create:copper_casing")
    b.set(20, RADAR_ROOF + 1, 30, "create:copper_casing")
    b.set(20, RADAR_ROOF + 2, 30, "minecraft:lightning_rod")
    b.set(16, RADAR_ROOF, 30, "minecraft:spruce_trapdoor", {"half": "top", "facing": "north"})
    # A pipe down the east wall into the ground
    pipe_path(path((x1 + 1, RADAR_ROOF - 1, 31), (x1 + 1, GROUND + 1, 31)), start="west", end="down")


# ---------------------------------------------------------------- props


def props():
    spots = [(6, 39), (9, 40), (8, 38), (30, 40), (31, 41), (49, 40), (52, 39), (68, 37), (70, 38), (72, 33), (28, 48), (29, 48), (28, 49), (52, 49), (53, 48), (12, 49),
             (66, 49), (67, 49),
             (74, 20), (75, 24), (57, 8), (61, 8), (20, 7), (24, 8), (33, 8), (46, 9)]
    for x, z in spots:
        height = rng.choice((1, 1, 2))
        for dy in range(height):
            if b.free(x, GROUND + 1 + dy, z):
                b.set(x, GROUND + 1 + dy, z, pick({"create:andesite_casing": 4, "minecraft:barrel": 2,
                                                "minecraft:spruce_planks": 1, "create:copper_casing": 1}))
    chest(7, GROUND + 1, 40, "south")
    chest(69, GROUND + 1, 38, "south")
    chest(58, GROUND + 1, 8, "north", barrel=True)
    # Lantern posts along the front
    for x in range(8, 76, 10):
        if not 33 <= x <= 47 and b.free(x, GROUND + 1, 46 - b.dz):
            lantern_post(x, GROUND + 1, 46 - b.dz, 2)


def rail_path(cells):
    """Lays rails along a 4-connected path of (x, z) cells, on a gravel bed, with shapes from the neighbours."""
    names = {(0, -1): "north", (0, 1): "south", (1, 0): "east", (-1, 0): "west"}
    for i, (x, z) in enumerate(cells):
        sides = set()
        for j in (i - 1, i + 1):
            if 0 <= j < len(cells):
                sides.add(names[(cells[j][0] - x, cells[j][1] - z)])
        if len(sides) == 1:
            side = sides.pop()
            sides = {"north", "south"} if side in ("north", "south") else {"east", "west"}
        if sides == {"north", "south"}:
            shape = "north_south"
        elif sides == {"east", "west"}:
            shape = "east_west"
        else:
            shape = ("north" if "north" in sides else "south") + "_" + ("east" if "east" in sides else "west")
        b.set(x, GROUND, z, "minecraft:gravel")
        b.set(x, GROUND + 1, z, "minecraft:rail", {"shape": shape})


def minecart(x, z, kind="minecraft:chest_minecart"):
    nbt = {"id": kind, "Motion": [0.0, 0.0, 0.0], "Rotation": [0.0, 0.0]}
    if kind == "minecraft:chest_minecart":
        nbt["LootTable"] = LOOT
    b.entities.append({"pos": [x + 0.5, GROUND + 1.0625, z + b.dz + 0.5], "blockPos": [x, GROUND + 1, z + b.dz],
                       "nbt": nbt})


def crates(x0, z0, w, d, tall):
    """A stack of crates: casings and barrels, some two or three high."""
    for x in range(x0, x0 + w):
        for z in range(z0, z0 + d):
            height = rng.choice(tall)
            for dy in range(height):
                if b.free(x, GROUND + 1 + dy, z):
                    b.set(x, GROUND + 1 + dy, z, pick({"create:andesite_casing": 6, "minecraft:barrel": 2,
                                                        "create:brass_casing": 1, "minecraft:spruce_planks": 1}))


def front_yard():
    """The plaza in front of the buildings: rail spurs, carts, crates, fallen gears and pipes, a shed."""
    # Two spurs curving in from the loop toward the pad stairs
    left = [(14, z) for z in range(53, 49, -1)]
    x, z = 14, 50
    while z > 46:
        x += 1
        left.append((x, z))
        z -= 1
        left.append((x, z))
    left += [(x, 46) for x in range(x + 1, 33)] + [(32, 45), (32, 44)]
    rail_path(left)
    right = [(66, z) for z in range(53, 49, -1)] + [(66 - (x - 14), z) for x, z in left[4:-2]] + [(48, 45), (48, 44)]
    rail_path(right)
    minecart(24, 46)
    minecart(56, 46)
    minecart(2, 30, "minecraft:minecart")
    # Crates
    crates(3, 50, 3, 2, (1, 2, 2, 3))
    crates(21, 49, 2, 2, (1, 2))
    crates(36, 49, 2, 1, (1, 1, 2))
    crates(52, 49, 3, 2, (1, 2, 3))
    crates(73, 40, 3, 3, (1, 2, 3))
    crates(58, 49, 2, 2, (1, 2))
    chest(23, GROUND + 1, 49, "south")
    chest(51, GROUND + 1, 50, "west")
    # A tool shed in the front-right corner
    sx0, sz0, sx1, sz1 = 69, 46, 76, 51
    for x in range(sx0, sx1 + 1):
        for z in range(sz0, sz1 + 1):
            wall = x in (sx0, sx1) or z in (sz0, sz1)
            corner = x in (sx0, sx1) and z in (sz0, sz1)
            for y in range(GROUND + 1, GROUND + 5):
                if corner:
                    b.set(x, y, z, "minecraft:spruce_log")
                elif wall and not (z == sz0 and sx0 + 2 <= x <= sx0 + 4 and y <= GROUND + 3):
                    b.set(x, y, z, brick() if y < GROUND + 3 else "minecraft:spruce_planks")
                elif not wall:
                    b.set(x, y, z, "minecraft:air")
            b.set(x, GROUND + 5, z, "minecraft:spruce_slab" if rng.random() > 0.15 else "minecraft:air",
                  {"type": "bottom"})
            b.set(x, GROUND, z, "minecraft:spruce_planks" if not wall else brick())
    b.set(sx1 - 1, GROUND + 1, sz1 - 1, "minecraft:barrel", {"facing": "up"},
          {"id": "minecraft:barrel", "LootTable": LOOT})
    b.set(sx1 - 2, GROUND + 1, sz1 - 1, "minecraft:smithing_table")
    b.set(sx0 + 1, GROUND + 1, sz1 - 1, "minecraft:grindstone", {"face": "floor", "facing": "north"})
    b.set(sx0 + 3, GROUND + 4, sz0 + 2, "minecraft:lantern", {"hanging": True})
    lantern_post(sx0 - 1, GROUND + 1, sz0 - 1, 2)


def fuel_tanks():
    """Three fuel tanks behind the pad, piped to it."""
    for i, cx in enumerate((32, 40, 48)):
        cz, height = 7, 9 + i % 2 * 2
        for y in range(GROUND + 1, GROUND + 1 + height):
            for dx in range(-3, 4):
                for dz in range(-3, 4):
                    d = dx * dx + dz * dz
                    if d > 8.5:
                        continue
                    band = (y - GROUND) % 4 == 1
                    b.set(cx + dx, y, cz + dz, "create:copper_casing" if band and d > 3 else
                          ("minecraft:white_concrete" if i != 1 else "minecraft:light_gray_concrete"))
        top = GROUND + 1 + height
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if dx * dx + dz * dz <= 4.5:
                    b.set(cx + dx, top, cz + dz, "minecraft:smooth_stone_slab")
        b.set(cx, top, cz, "create:fluid_pipe", {"up": True, "down": True})
        b.fill(cx, GROUND + 2, cz + 4, cx, GROUND + 2, PAD[1] - 1, "create:fluid_pipe", {"north": True, "south": True})
        b.set(cx - 3, GROUND + 1 + height // 2, cz, "create:large_cogwheel", {"axis": "x"})


# ---------------------------------------------------------------- weathering

SOLID_HINTS = ("stone", "brick", "andesite", "casing", "concrete", "planks", "iron_block", "deepslate", "log",
               "wool", "copper", "blackstone", "dirt", "moss_block", "gravel", "cobble", "grass_block")


def solid(name):
    if not name or name == "minecraft:air":
        return False
    if any(part in name for part in ("fence", "pane", "bars", "slab", "stairs", "wall", "lantern", "ladder",
                                     "rail", "carpet", "cogwheel", "chain", "rod", "girder", "pipe", "window",
                                     "short_grass", "fern", "dandelion", "poppy", "vine")):
        return name.endswith("industrial_iron_window") or name.endswith("_window")
    return any(hint in name for hint in SOLID_HINTS) or "chest" in name or "barrel" in name or "lamp" in name \
        or "gate" in name


def vines():
    faces = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}
    for (x, y, z), (name, _, _) in list(b.blocks.items()):
        if y < GROUND + 4 or "stone_brick" not in name and "casing" not in name and "industrial" not in name:
            continue
        if rng.random() > 0.07:
            continue
        for face, (dx, dy, dz) in faces.items():
            ax, az = x + dx, z + dz
            if not b.free(ax, y, az):
                continue
            attach = {"north": "south", "south": "north", "west": "east", "east": "west"}[face]
            for k in range(rng.randint(2, 7)):
                if not b.free(ax, y - k, az) or y - k <= GROUND:
                    break
                b.set(ax, y - k, az, "minecraft:vine", {attach: True})
            break


def connect():
    """Sets the connection properties of fences, panes and bars from their neighbours."""
    sides = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
    for (x, y, z), (name, props, nbt) in list(b.blocks.items()):
        fence = name.endswith("_fence")
        pane = name.endswith("_pane") or name.endswith("_bars")
        if not (fence or pane):
            continue
        new = dict(props)
        for side, (dx, dz) in sides.items():
            other = b.get(x + dx, y, z + dz)
            if fence:
                ok = bool(other) and (other.endswith("_fence") or solid(other))
            else:
                ok = bool(other) and (other.endswith("_pane") or other.endswith("_bars") or solid(other))
            new[side] = "true" if ok else "false"
        b.blocks[(x, y, z)] = (name, new, nbt)


def girders():
    """Vertical girders get their end caps."""
    for (x, y, z), (name, props, nbt) in list(b.blocks.items()):
        if name == "create:metal_girder" and "x" not in props and "z" not in props:
            new = dict(props)
            new["top"] = "true" if b.get(x, y + 1, z) != "create:metal_girder" else "false"
            new["bottom"] = "true" if b.get(x, y - 1, z) != "create:metal_girder" else "false"
            b.blocks[(x, y, z)] = (name, new, nbt)


# Structure blocks that become Create Deco blocks (properties dropped unless noted in decorate())
DECO_STRUCTURE = {
    "create:andesite_casing": "createdeco:andesite_sheet_metal",
    "create:copper_casing": "createdeco:copper_sheet_metal",
    "create:brass_casing": "createdeco:brass_sheet_metal",
    "create:industrial_iron_block": "createdeco:industrial_iron_sheet_metal",
    "minecraft:iron_block": "createdeco:iron_sheet_metal",
    "create:industrial_iron_window": "createdeco:industrial_iron_window",
}
# Machine parts that become rusty look-alikes, keeping the named properties
RUSTY = {
    "create:shaft": ("ctcdungeons:rusty_shaft", ("axis",)),
    "create:cogwheel": ("ctcdungeons:rusty_cogwheel", ("axis",)),
    "create:large_cogwheel": ("ctcdungeons:rusty_large_cogwheel", ("axis",)),
    "create:gearbox": ("ctcdungeons:rusty_gearbox", ("axis",)),
    "create:andesite_encased_shaft": ("ctcdungeons:rusty_gearbox", ("axis",)),
    "create:clutch": ("ctcdungeons:rusty_gearbox", ("axis",)),
    "create:mechanical_pump": ("ctcdungeons:rusty_pump", ("facing",)),
    "create:fluid_pipe": ("ctcdungeons:rusty_pipe", ("north", "south", "west", "east", "up", "down")),
    "create:fluid_tank": ("ctcdungeons:rusty_tank", ()),
    "create:mechanical_press": ("ctcdungeons:rusty_press", ()),
    "create:basin": ("ctcdungeons:rusty_basin", ()),
    "create:windmill_bearing": ("ctcdungeons:rusty_bearing", ("facing",)),
    "create:sail_frame": ("ctcdungeons:rusty_sail_frame", ("facing",)),
    "create:white_sail": ("ctcdungeons:torn_sail", ("facing",)),
    "create:hand_crank": ("ctcdungeons:rusty_hand_crank", ("facing",)),
    "minecraft:rail": ("ctcdungeons:rusty_rail", ("shape",)),
}
OPPOSITE = {"north": "south", "south": "north", "west": "east", "east": "west", "up": "down", "down": "up"}


def decorate():
    """Swaps the functional and valuable blocks for decoration, so the site cannot be mined for machines."""
    for pos, (name, props, nbt) in list(b.blocks.items()):
        new = None
        if name in DECO_STRUCTURE:
            new = (DECO_STRUCTURE[name], {"axis": "y"} if name.endswith(("casing", "_block")) else {})
        elif name == "create:metal_girder":
            facing = "east" if props.get("x") == "true" else "south" if props.get("z") == "true" else "up"
            new = ("createdeco:industrial_iron_support", {"facing": facing})
        elif name == "create:andesite_ladder":
            new = ("createdeco:industrial_iron_ladder", {"facing": props.get("facing", "north")})
        elif name == "create:steam_engine":
            face = props.get("face", "floor")
            new = ("ctcdungeons:rusty_steam_engine",
                   {"facing": {"floor": "up", "ceiling": "down"}.get(face, props.get("facing", "north"))})
        elif name == "create:fluid_valve":
            facing = props.get("facing", "north")
            new = ("ctcdungeons:rusty_pipe", {facing: "true", OPPOSITE[facing]: "true"})
        elif name in RUSTY:
            target, keep = RUSTY[name]
            new = (target, {k: v for k, v in props.items() if k in keep})
        if new:
            b.blocks[pos] = (new[0], new[1], None)
    wear_windmill()
    join()


def wear_windmill():
    """Storms took some of the sails: a few are gone, and the tip of one arm broke off."""
    sails = [pos for pos, (name, _, _) in b.blocks.items() if name == "ctcdungeons:torn_sail"]
    for pos in sails:
        if rng.random() < 0.18:
            b.blocks[pos] = ("minecraft:air", {}, None)
    frames = [pos for pos, (name, _, _) in b.blocks.items() if name == "ctcdungeons:rusty_sail_frame"]
    tip = max(frames, key=lambda p: p[1])  # top of the upper arm
    for pos, (name, _, _) in list(b.blocks.items()):
        if name in ("ctcdungeons:torn_sail", "ctcdungeons:rusty_sail_frame") and pos[1] >= tip[1] - 1 \
                and abs(pos[0] - tip[0]) <= 2 and pos[2] == tip[2]:
            b.blocks[pos] = ("minecraft:air", {}, None)


def join():
    """Sets the connection flags of tanks and sails, which pick their connected textures."""
    def kind(name):
        return {"ctcdungeons:rusty_tank": "tank", "ctcdungeons:torn_sail": "sail",
                "ctcdungeons:rusty_sail_frame": "frame"}.get(name)

    steps = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, 1, 0),
             "down": (0, -1, 0)}
    for (x, y, z), (name, props, nbt) in list(b.blocks.items()):
        own = kind(name)
        if not own:
            continue
        new = dict(props)
        for side, (dx, dy, dz) in steps.items():
            other = b.blocks.get((x + dx, y + dy, z + dz))
            other = kind(other[0]) if other else None
            if own == "tank":
                ok = other == "tank"
            elif own == "sail":
                ok = other in ("sail", "frame")
            else:
                ok = other == "frame"
            new[side] = "true" if ok else "false"
        b.blocks[(x, y, z)] = (name, new, nbt)


def save():
    palette, index, blocks = [], {}, []
    for (x, y, z), (name, props, nbt) in sorted(b.blocks.items(), key=lambda item: (item[0][1], item[0][2], item[0][0])):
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
        blocks.append(entry)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_nbt(OUT, {"DataVersion": DATA_VERSION, "size": [SX, SY, SZ], "palette": palette, "blocks": blocks,
                    "entities": b.entities})
    print(f"{OUT}: {len(blocks)} blocks, {len(palette)} states")


if __name__ == "__main__":
    ground()
    rails()
    front_yard()
    props()
    b.dz = SHIFT
    fuel_tanks()
    pad()
    rocket()
    tower(28, 21, [(8, "south"), (24, "west"), (16, "north")])
    tower(46, 21, [(16, "south"), (8, "east"), (24, "north")])
    walkway(35, 24, 36, 24, 24, "x")
    walkway(44, 24, 45, 24, 24, "x")
    walkway(35, 28, 45, 29, 16, "x")
    walkway(35, 28, 45, 29, 32, "x")
    walkway(24, 23, 27, 24, 16, "x")
    walkway(53, 23, 59, 24, 24, "x")
    radar_building()
    damage_radar()
    control_tower()
    interiors()
    b.dz = 0
    tank_yard()
    tower_tank()
    back_yard()
    outbuilding_interiors()
    b.dz = SHIFT
    b.dz = 0
    vines()
    girders()
    connect()
    decorate()
    save()
