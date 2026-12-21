#!/usr/bin/env python3
"""Rooms of the Meteor Crater dungeon (ctcdungeons:meteor_crater), under the impact on the Moon.

Run from the repository root:  python tools/rooms_crater.py

Three zones, from the start outwards:
  crater_fracture  the shattered moon rock around the impact: rubble, glowing fissures, a wrecked survey camp
  crater_geode     hollow certus quartz geodes the impact heat grew in the rock
  crater_core      the sky stone heart of the meteorite, veined with fluix; the Certus Colossus waits at its centre

Writes data/ctcdungeons/structure/room/<zone>/<name>.nbt and data/ctcdungeons/ctcdungeons/room/<zone>/<name>.json,
with the room builder of dungeon_room.py. Blocks come from Minecraft, Ad Astra and AE2 (the pack has both); the
Mysterious Cube is never used, since breaking it drops all four inscriber presses, the boss's reward.
"""
import math
from collections import deque

from dungeon_room import AIR, Room, Style

MOON = "ad_astra:moon_stone"
MOON_COBBLE = "ad_astra:moon_cobblestone"
MOON_BRICK = "ad_astra:moon_stone_bricks"
MOON_CRACKED = "ad_astra:cracked_moon_stone_bricks"
MOON_POLISHED = "ad_astra:polished_moon_stone"
MOON_SAND = "ad_astra:moon_sand"
MOON_DEEP = "ad_astra:moon_deepslate"
STEEL = "ad_astra:steel_plating"
STEEL_BLOCK = "ad_astra:steel_block"
IRON_PLATE = "ad_astra:iron_plating"
BASALT = "minecraft:smooth_basalt"
BLACKSTONE = "minecraft:blackstone"
MAGMA = "minecraft:magma_block"
CALCITE = "minecraft:calcite"
TUFF = "minecraft:tuff"
QUARTZ = "ae2:quartz_block"
QUARTZ_SMOOTH = "ae2:smooth_quartz_block"
QUARTZ_BRICK = "ae2:quartz_bricks"
QUARTZ_PILLAR = "ae2:quartz_pillar"
QUARTZ_GLASS = "ae2:quartz_glass"
VIBRANT = "ae2:quartz_vibrant_glass"
CLUSTER = "ae2:quartz_cluster"
LARGE_BUD = "ae2:large_quartz_bud"
MEDIUM_BUD = "ae2:medium_quartz_bud"
SKY = "ae2:sky_stone_block"
SKY_SMOOTH = "ae2:smooth_sky_stone_block"
SKY_BRICK = "ae2:sky_stone_brick"
SKY_SMALL = "ae2:sky_stone_small_brick"
FLUIX = "ae2:fluix_block"
OCHRE = "minecraft:ochre_froglight"
PEARL = "minecraft:pearlescent_froglight"
SEA = "minecraft:sea_lantern"
STRIPE = "minecraft:orange_terracotta"
CHAIN = "minecraft:chain"
BARS = "minecraft:iron_bars"
DIRECTIONS = {"north": (0, 0, -1), "east": (1, 0, 0), "south": (0, 0, 1), "west": (-1, 0, 0),
              "up": (0, 1, 0), "down": (0, -1, 0)}
# Mob markers per room in each zone, matching the zone's mobs_per_room in tier/meteor_crater.json
MOBS = {"crater_fracture": 8, "crater_geode": 10, "crater_core": 12}


def noise(*values):
    """A repeatable pseudo-random number in [0, 1) for integer coordinates."""
    h = 2166136261
    for v in values:
        h = ((h ^ (v & 0xffffffff)) * 16777619) & 0xffffffff
    h ^= h >> 13
    h = (h * 1274126177) & 0xffffffff
    return (h ^ (h >> 16)) / 2 ** 32


def smooth(seed, u, v, scale):
    """Value noise: bilinear between lattice points `scale` apart."""
    a, b = math.floor(u / scale), math.floor(v / scale)
    fu, fv = u / scale - a, v / scale - b
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    n00, n10 = noise(seed, a, b), noise(seed, a + 1, b)
    n01, n11 = noise(seed, a, b + 1), noise(seed, a + 1, b + 1)
    return (n00 * (1 - fu) + n10 * fu) * (1 - fv) + (n01 * (1 - fu) + n11 * fu) * fv


class Crater(Style):
    def __init__(self, zone):
        self.zone = zone
        if zone == "crater_fracture":
            self.solid = MOON
            self.rock = {MOON: 8, MOON_COBBLE: 4, MOON_DEEP: 2, BASALT: 1}
            self.light = OCHRE
        elif zone == "crater_geode":
            self.solid = QUARTZ
            self.rock = {BASALT: 6, CALCITE: 3, TUFF: 1}
            self.light = VIBRANT
        else:
            self.solid = SKY
            self.rock = {SKY: 8, SKY_SMOOTH: 2, BLACKSTONE: 1}
            self.light = VIBRANT

    def wall(self, room, x, y, z):
        if self.zone == "crater_geode":
            return room.pick({BASALT: 6, CALCITE: 2, TUFF: 1}), None
        if self.zone == "crater_core":
            k = x if z in (0, room.d - 1) else z
            if y % 6 == 3 and k % 4 == 0:
                return FLUIX, None
            return room.pick({SKY_BRICK: 5, SKY: 3, SKY_SMALL: 2}), None
        return room.pick(self.rock), None

    def floor(self, room, x, z):
        # Regolith, pale mineral shelves and impact glass form contiguous patches.
        n = smooth(room.w, x, z, 5)
        if self.zone == "crater_fracture":
            return (MOON_SAND if n < .52 else MOON if n < .82 else MOON_COBBLE), None
        if self.zone == "crater_geode":
            return (BASALT if n < .38 else CALCITE if n < .65 else QUARTZ_SMOOTH), None
        return (SKY if n < .36 else SKY_SMOOTH), None

    def ceiling(self, room, x, z):
        if self.zone == "crater_fracture":
            return room.pick({MOON: 6, MOON_DEEP: 3, MOON_COBBLE: 2}), None
        if self.zone == "crater_geode":
            return room.pick({BASALT: 5, CALCITE: 2}), None
        return room.pick({SKY: 6, SKY_SMOOTH: 2}), None


# ------------------------------------------------------------------ shapes


def disc(x, z, radius):
    for i in range(-radius, radius + 1):
        for j in range(-radius, radius + 1):
            d = round(math.hypot(i, j))
            if d <= radius:
                yield x + i, z + j, d


def cave(r, depth, rough=2, seed=1):
    """Rough rock grown in from the walls and down from the ceiling, so a box reads as a cave. The way in from each
    doorway stays open: 8 wide and 6 high for the first 9 blocks."""
    st = r.style
    cx, cz = r.w // 2, r.d // 2
    for x in range(1, r.w - 1):
        for z in range(1, r.d - 1):
            edge = min(x - 1, z - 1, r.w - 2 - x, r.d - 2 - z)
            # Position along the nearest wall, so the rock varies along it
            along = z if min(x - 1, r.w - 2 - x) <= min(z - 1, r.d - 2 - z) else x
            near_door = (cx - 4 <= x <= cx + 3 or cz - 4 <= z <= cz + 3) and edge < 9
            for y in range(1, r.h - 1):
                if near_door and y <= 6:
                    continue
                n = smooth(seed, along, y, 3.0)
                reach = depth + rough * (n - 0.5) * 2
                # Thicker at the ceiling: the walls lean in
                if y >= r.h - 4:
                    reach += (y - r.h + 5) * 1.4
                if edge < reach:
                    band = (y + int(3 * smooth(seed, x, z, 8))) % 8
                    if st.zone == "crater_fracture":
                        material = MOON_DEEP if band < 2 else MOON_COBBLE if band == 2 else MOON
                    elif st.zone == "crater_geode":
                        material = (VIBRANT if n > .63 else QUARTZ) if band == 2 else CALCITE if band < 5 else BASALT
                    else:
                        material = FLUIX if band == 1 else SKY_SMOOTH if band < 4 else SKY
                    r.put(x, y, z, material)
            # Suspended segmented rings, interrupted at the four approach axes.
            dx, dz = x - cx, z - cz
            distance = math.hypot(dx, dz)
            radius = min(cx, cz) - 6
            if r.kind == "boss":
                radius = 13
            if st.zone != "crater_fracture" and abs(distance - radius) < 1.35 and min(abs(dx), abs(dz)) > 1:
                core = st.zone == "crater_core"
                y = r.h - (10 if r.kind == "boss" else 6) + (distance > radius)
                casing = SKY_BRICK if core else CALCITE
                if abs(abs(dx) - abs(dz)) <= 1:
                    r.fill(x, y, z, x, r.h - 2, z, casing)
                rim = (FLUIX if core else QUARTZ_GLASS) if distance < radius else casing
                r.put(x, y, z, SEA if min(abs(dx), abs(dz)) == 2 else rim)
            # Stalactites
            drop = smooth(seed + 7, x, z, 3.0)
            if drop > 0.72:
                length = int((drop - 0.72) * 18) + 1
                for y in range(r.h - 2, max(r.h - 2 - length, 3), -1):
                    r.put(x, y, z, r.pick(st.rock))


def boulder(r, x, z, rad, height, materials, y0=1):
    for i in range(x - rad, x + rad + 1):
        for k in range(z - rad, z + rad + 1):
            for y in range(y0, y0 + height):
                u, v, w = (i - x) / (rad + 0.5), (k - z) / (rad + 0.5), (y - y0) / (height + 0.3)
                if u * u + v * v + w * w <= 1 + (noise(i, y, k, 5) - 0.5) * 0.35:
                    r.put(i, y, k, r.pick(materials))


def crystal(r, x, z, height, width=1, y0=1, body=QUARTZ, tip=CLUSTER, glow=None):
    """An upright crystal: a width x width shaft that narrows to a single column, a cluster on top."""
    top = y0 + height - 1
    for y in range(y0, top + 1):
        w = width if y < y0 + height * 0.6 else 1
        for i in range(w):
            for k in range(w):
                r.put(x + i, y, z + k, glow if glow and y == y0 + height // 3 else body)
    if r.free(x, top + 1, z) and r.interior(x, top + 1, z):
        r.put(x, top + 1, z, tip, {"facing": "up", "waterlogged": False})


def hanging(r, x, z, length, body=QUARTZ, tip=CLUSTER):
    """A crystal hanging from the ceiling."""
    low = r.h - 1 - length
    for y in range(r.h - 2, low, -1):
        r.put(x, y, z, body)
    if r.free(x, low, z):
        r.put(x, low, z, tip, {"facing": "down", "waterlogged": False})


def buds(r, count, area=None):
    """Quartz buds and clusters on free floor."""
    x0, z0, x1, z1 = area or (2, 2, r.w - 3, r.d - 3)
    placed = tries = 0
    while placed < count and tries < count * 40:
        tries += 1
        x, z = r.rng.randint(x0, x1), r.rng.randint(z0, z1)
        if r.free(x, 1, z) and r.get(x, 0, z) != AIR and not r.door_zone(x, 1, z) and not r.near_marker(x, 1, z, 1):
            r.put(x, 1, z, r.pick({LARGE_BUD: 3, MEDIUM_BUD: 3, CLUSTER: 1}), {"facing": "up", "waterlogged": False})
            placed += 1


def fissure(r, points, glow=MAGMA, edge=BLACKSTONE):
    """A glowing crack in the floor along a polyline of (x, z) points."""
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        steps = max(abs(bx - ax), abs(bz - az), 1)
        for s in range(steps + 1):
            x = round(ax + (bx - ax) * s / steps)
            z = round(az + (bz - az) * s / steps)
            r.set(x, 0, z, glow)
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if r.get(x + dx, 0, z + dz) != glow and 0 < x + dx < r.w - 1 and 0 < z + dz < r.d - 1:
                    r.set(x + dx, 0, z + dz, edge)


def shard(r, x, z, height, lean, material=SKY):
    """A leaning shard of meteorite rock thrown into the floor."""
    dx, dz = lean
    for y in range(1, height + 1):
        ox, oz = round(dx * (y - 1) / 3), round(dz * (y - 1) / 3)
        w = 2 if y <= height // 2 else 1
        for i in range(w):
            for k in range(w):
                r.put(x + ox + i, y, z + oz + k, material)


def lamp_post(r, x, z, height=3):
    r.fill(x, 1, z, x, height, z, STEEL_BLOCK)
    r.put(x, height + 1, z, SEA)


def habitat(r, x0, z0, w, d):
    """Open-ended pressure hull with a torn roof and recessed observation strip."""
    for i in range(w):
        x = x0 + i
        edge = min(i, w - 1 - i)
        for j in range(d):
            z = z0 + j
            frame = j in (0, d - 1)
            r.set(x, 0, z, STEEL if edge <= 1 else IRON_PLATE)
            if edge == 0:
                for y in range(1, 4):
                    panel = QUARTZ_GLASS if y == 2 else IRON_PLATE
                    r.put(x, y, z, (STRIPE if y == 1 else STEEL_BLOCK) if frame else panel)
            if j == 0:
                r.fill(x, 1, z, x, 3, z, STEEL if edge < 2 else IRON_PLATE)
            if edge and not (i > w // 2 and 1 <= j <= 2):
                roof = SEA if edge == 2 and frame else STEEL if frame else IRON_PLATE
                r.put(x, 4 if edge == 1 else 5, z, roof)
                if edge == 1:
                    r.put(x, 3, z, STEEL)
                    r.put(x, 5, z, STEEL)


def crates(r, x0, z0, w, d, tall):
    for x in range(x0, x0 + w):
        for z in range(z0, z0 + d):
            for y in range(1, 1 + r.rng.randint(1, tall)):
                r.put(x, y, z, r.pick({"minecraft:barrel": 2, STEEL_BLOCK: 1, IRON_PLATE: 2}))



def ring(r, x, z, rad, y, material):
    for i, k, d in disc(x, z, rad):
        if d == rad:
            r.put(i, y, k, material)


def geode_shell(r, x, z, rad, height):
    """A half geode bulging from the floor: basalt over calcite over quartz, hollow, broken open on one side."""
    for i in range(x - rad, x + rad + 1):
        for k in range(z - rad, z + rad + 1):
            for y in range(1, height + 1):
                u, v, w = (i - x) / rad, (k - z) / rad, (y - 1) / height
                d = math.sqrt(u * u + v * v + w * w)
                if d > 1:
                    continue
                if i > x + rad // 3 and abs(k - z) < rad * 0.6 and y < height * 0.7:
                    continue  # broken open
                if d > 0.86:
                    r.put(i, y, k, BASALT)
                elif d > 0.74:
                    r.put(i, y, k, CALCITE)
                elif d > 0.62:
                    r.put(i, y, k, QUARTZ)
    r.put(x, 1, z, CLUSTER, {"facing": "up", "waterlogged": False})


# ------------------------------------------------------------------ zones


def fracture():
    z = "crater_fracture"
    # Start: the survey team's camp where the impact shaft broke through
    r = Room("impact_scar", Crater(z), 36, 18, 36, "start")
    cave(r, 2, seed=11)
    fissure(r, [(6, 8), (12, 14), (14, 22), (22, 27), (30, 29)], glow=SEA)
    habitat(r, 6, 22, 7, 6)
    habitat(r, 23, 6, 6, 7)
    crates(r, 24, 24, 3, 2, 2)
    for x, zz in ((10, 10), (26, 26), (10, 26), (26, 10)):
        lamp_post(r, x, zz)
    shard(r, 18, 9, 6, (1, 1))
    for x in range(14, 22):
        r.set(x, 0, 18, STEEL)
    r.spawn(18, 24)
    r.exit(14, 22)
    r.chest(22, 1, 22, "north")
    yield r

    r = Room("fault_line", Crater(z), 40, 18, 34, "combat")
    cave(r, 3, seed=12)
    fissure(r, [(3, 9), (12, 12), (20, 10), (28, 15), (37, 13)])
    fissure(r, [(5, 25), (15, 23), (26, 27), (36, 24)])
    for x, zz, rad in ((9, 17, 2), (30, 20, 3), (20, 26, 2), (24, 7, 2)):
        boulder(r, x, zz, rad, rad + 1, r.style.rock)
    shard(r, 16, 15, 7, (1, 0))
    shard(r, 26, 21, 5, (0, -1))
    for x, zz in ((6, 6), (34, 28)):
        r.put(x, 3, zz, OCHRE)
    yield r

    r = Room("survey_ruin", Crater(z), 38, 18, 38, "combat")
    cave(r, 2, seed=13)
    habitat(r, 6, 6, 8, 6)
    habitat(r, 24, 26, 8, 6)
    crates(r, 26, 7, 3, 3, 3)
    crates(r, 7, 28, 2, 3, 2)
    for x in range(12, 27):
        r.put(x, 1, 19, IRON_PLATE if x % 4 else STEEL_BLOCK)
    for x in (12, 26):
        lamp_post(r, x, 12)
        lamp_post(r, x, 26)
    shard(r, 19, 13, 5, (0, 1))
    boulder(r, 31, 18, 2, 3, r.style.rock)
    yield r

    r = Room("rubble_vault", Crater(z), 34, 22, 40, "combat")
    cave(r, 3, rough=4, seed=14)
    for x, zz, rad in ((8, 9, 3), (25, 12, 3), (10, 28, 2), (24, 30, 3), (17, 20, 2)):
        boulder(r, x, zz, rad, rad + 2, r.style.rock)
    fissure(r, [(4, 20), (12, 19), (17, 16), (29, 20)], glow=SEA)
    for x, zz in ((17, 6), (17, 33)):
        for y in range(12, 20):
            r.put(x, y, zz, CHAIN)
        r.put(x, 11, zz, "minecraft:lantern", {"hanging": True})
    yield r

    r = Room("ejecta_field", Crater(z), 40, 17, 40, "combat")
    cave(r, 2, seed=15)
    for i, (x, zz) in enumerate(((8, 9), (30, 8), (13, 29), (29, 30), (20, 15), (9, 20), (31, 20))):
        shard(r, x, zz, 4 + i % 3, ((1, 0), (0, 1), (-1, 0), (0, -1))[i % 4])
    fissure(r, [(20, 4), (20, 12), (17, 20), (22, 28), (20, 36)])
    for x, zz in ((14, 14), (26, 26), (14, 26), (26, 14)):
        r.put(x, 0, zz, OCHRE)
    yield r

    r = Room("regolith_drift", Crater(z), 34, 18, 34, "ore")
    cave(r, 2, seed=16)
    for x, zz in ((9, 9), (24, 9), (9, 24), (24, 24)):
        for i, k, d in disc(x, zz, 4):
            height = max(0, 4 - d + r.rng.randrange(-1, 2))
            if height:
                r.fill(i, 1, k, i, height, k, r.pick(r.style.rock))
                if d in (2, 3) and r.rng.random() < 0.55:
                    r.ore(i, height, k)
        lamp_post(r, x, zz + 5 if zz < 17 else zz - 5, 2)
    yield r

    r = Room("wreck_cache", Crater(z), 30, 17, 28, "treasure")
    cave(r, 2, seed=17)
    habitat(r, 5, 4, 8, 5)
    habitat(r, 17, 4, 8, 5)
    for x in (8, 21):
        r.chest(x, 1, 6, "south", True)
    crates(r, 5, 20, 4, 3, 2)
    crates(r, 21, 20, 4, 3, 2)
    for x in (11, 18):
        lamp_post(r, x, 15, 2)
    yield r


def geode():
    z = "crater_geode"
    r = Room("crystal_nave", Crater(z), 40, 22, 36, "combat")
    cave(r, 2, seed=21)
    for x, zz, h, w in ((8, 8, 9, 2), (30, 8, 7, 2), (8, 27, 6, 1), (31, 26, 10, 2), (19, 17, 5, 1)):
        crystal(r, x, zz, h, w, glow=VIBRANT)
    for x, zz in ((14, 12), (26, 23), (13, 25), (27, 11), (20, 8), (20, 28)):
        hanging(r, x, zz, r.rng.randint(3, 6))
    buds(r, 14)
    yield r

    r = Room("prism_hall", Crater(z), 44, 20, 32, "combat")
    cave(r, 2, seed=22)
    for x in range(7, 38, 6):
        for zz in (8, 23):
            crystal(r, x, zz, r.rng.randint(5, 9), 1, glow=VIBRANT)
    for x in range(10, 36, 5):
        hanging(r, x, 16, r.rng.randint(4, 7))
    for x in range(6, 39):
        r.set(x, 0, 16, QUARTZ_BRICK)
    buds(r, 12)
    yield r

    r = Room("hollow_geodes", Crater(z), 42, 22, 42, "combat")
    cave(r, 2, seed=23)
    for x, zz, rad in ((11, 11, 6), (31, 12, 5), (12, 31, 5), (30, 30, 6)):
        geode_shell(r, x, zz, rad, rad + 2)
    crystal(r, 21, 21, 6, 1, glow=VIBRANT)
    buds(r, 10)
    yield r

    r = Room("refraction_pool", Crater(z), 38, 20, 38, "combat")
    cave(r, 2, seed=24)
    for x, zz, d in disc(19, 19, 7):
        if d <= 5:
            r.set(x, 0, zz, "minecraft:blue_ice" if d <= 4 else QUARTZ_SMOOTH)
        if d == 7 and (x + zz) % 3 == 0:
            r.put(x, 1, zz, QUARTZ_GLASS)
    for x, zz in ((9, 9), (29, 9), (9, 29), (29, 29)):
        crystal(r, x, zz, 8, 2, glow=VIBRANT)
    hanging(r, 19, 19, 6, QUARTZ, CLUSTER)
    buds(r, 12)
    yield r

    r = Room("budding_vault", Crater(z), 34, 20, 34, "ore")
    cave(r, 2, seed=25)
    for x, zz in ((9, 9), (24, 9), (9, 24), (24, 24)):
        for i, k, d in disc(x, zz, 4):
            height = max(0, 4 - d + r.rng.randrange(-1, 2))
            if height:
                r.fill(i, 1, k, i, height, k, r.pick({CALCITE: 2, BASALT: 2, QUARTZ: 1}))
                if d in (1, 2, 3) and r.rng.random() < 0.6:
                    r.ore(i, height, k)
        hanging(r, x, zz, 4)
    crystal(r, 16, 16, 5, 2, glow=VIBRANT)
    yield r

    r = Room("resonance_cache", Crater(z), 30, 18, 28, "treasure")
    cave(r, 2, seed=26)
    for x in (8, 21):
        r.fill(x - 2, 1, 4, x + 2, 1, 7, QUARTZ_BRICK)
        r.put(x - 2, 2, 4, QUARTZ_PILLAR, {"axis": "y"})
        r.put(x + 2, 2, 4, QUARTZ_PILLAR, {"axis": "y"})
        r.put(x - 2, 3, 4, VIBRANT)
        r.put(x + 2, 3, 4, VIBRANT)
        r.chest(x, 2, 6, "south", True)
    for x, zz in ((7, 20), (22, 20)):
        crystal(r, x, zz, 6, 1, glow=VIBRANT)
    buds(r, 8)
    yield r


def core():
    z = "crater_core"
    r = Room("fluix_conduit", Crater(z), 40, 20, 36, "combat")
    cave(r, 2, seed=31)
    for x in range(6, 35, 7):
        for y in range(1, 6):
            r.put(x, y, 9, SKY_BRICK)
            r.put(x, y, 26, SKY_BRICK)
        r.put(x, 6, 9, FLUIX)
        r.put(x, 6, 26, FLUIX)
        r.put(x, 3, 9, VIBRANT)
        r.put(x, 3, 26, VIBRANT)
    for x in range(4, 37):
        r.set(x, 0, 17, FLUIX)
        r.set(x, 0, 18, FLUIX)
    hanging(r, 13, 17, 5, SKY_SMOOTH, CLUSTER)
    hanging(r, 27, 18, 5, SKY_SMOOTH, CLUSTER)
    yield r

    r = Room("skyfall_vault", Crater(z), 38, 24, 38, "combat")
    cave(r, 3, rough=4, seed=32)
    for x, zz, rad in ((10, 10, 3), (28, 10, 2), (10, 28, 2), (28, 28, 3)):
        boulder(r, x, zz, rad, rad + 3, {SKY: 4, SKY_SMOOTH: 1, BLACKSTONE: 1})
    fissure(r, [(5, 19), (14, 19), (19, 14), (24, 19), (33, 19)], glow=MAGMA, edge=SKY_SMOOTH)
    for x, zz in ((19, 6), (19, 32)):
        crystal(r, x, zz, 6, 1, body=SKY_SMOOTH, glow=VIBRANT)
    yield r

    r = Room("monolith_ring", Crater(z), 40, 22, 40, "combat")
    cave(r, 2, seed=33)
    for a in range(8):
        angle = a * math.pi / 4
        x, zz = round(20 + 11 * math.cos(angle)), round(20 + 11 * math.sin(angle))
        r.fill(x, 1, zz, x, 6 + a % 3, zz, SKY_BRICK)
        r.put(x, 3, zz, FLUIX)
        r.put(x, 7 + a % 3, zz, VIBRANT)
    for x, zz, d in disc(20, 20, 4):
        r.set(x, 0, zz, SKY_SMALL if d < 4 else FLUIX)
    yield r

    r = Room("molten_heart", Crater(z), 36, 20, 36, "combat")
    cave(r, 2, seed=34)
    for x, zz, d in disc(18, 18, 6):
        r.set(x, 0, zz, MAGMA if d <= 3 else BLACKSTONE)
    for x, zz in ((8, 8), (28, 8), (8, 28), (28, 28)):
        boulder(r, x, zz, 2, 4, {SKY: 3, BLACKSTONE: 1})
        r.put(x, 5, zz, VIBRANT)
    for x, zz in ((18, 7), (18, 29), (7, 18), (29, 18)):
        shard(r, x, zz, 5, (0, 0), SKY_SMOOTH)
    yield r

    r = Room("sky_quarry", Crater(z), 34, 20, 34, "ore")
    cave(r, 2, seed=35)
    for x, zz in ((9, 9), (24, 9), (9, 24), (24, 24)):
        for i, k, d in disc(x, zz, 4):
            height = max(0, 5 - d + r.rng.randrange(-1, 2))
            if height:
                r.fill(i, 1, k, i, height, k, r.pick({SKY: 3, BLACKSTONE: 1}))
                if d in (1, 2, 3) and r.rng.random() < 0.6:
                    r.ore(i, height, k)
        r.put(x, 9, zz, VIBRANT)
    yield r

    r = Room("impact_reliquary", Crater(z), 30, 18, 28, "treasure")
    cave(r, 2, seed=36)
    for x in (8, 21):
        r.fill(x - 2, 1, 4, x + 2, 1, 7, SKY_SMALL)
        for dx in (-2, 2):
            r.fill(x + dx, 2, 4, x + dx, 4, 4, SKY_BRICK)
            r.put(x + dx, 5, 4, VIBRANT)
        r.chest(x, 2, 6, "south", True)
    shard(r, 14, 18, 6, (0, 0), SKY)
    yield r

    # The boss: a round crystal chamber with an open floor, so the Colossus can raise its pylons around it
    r = Room("colossus_chamber", Crater(z), 46, 30, 46, "boss")
    cave(r, 2, rough=2, seed=37)
    for x, zz, d in disc(23, 23, 20):
        if d <= 4:
            r.set(x, 0, zz, FLUIX if d == 4 else SKY_SMALL)
        elif abs(d - 10) < .55 or abs(d - 16) < .55:
            r.set(x, 0, zz, FLUIX)
        elif d <= 17:
            r.set(x, 0, zz, SKY_SMOOTH if d < 10 else SKY)
    # Ring of tall crystals and monoliths near the walls
    for a in range(12):
        angle = a * math.pi / 6 + math.pi / 12
        x, zz = round(23 + 18.5 * math.cos(angle)), round(23 + 18.5 * math.sin(angle))
        if a % 2:
            crystal(r, x, zz, 11 + a % 3, 2, glow=VIBRANT)
        else:
            r.fill(x, 1, zz, x, 8, zz, SKY_BRICK)
            r.put(x, 9, zz, VIBRANT)
    # The meteorite's heart hangs above the arena
    for x in range(17, 30):
        for zz in range(17, 30):
            for y in range(20, 29):
                u, v, w = (x - 23) / 6.2, (zz - 23) / 6.2, (y - 25) / 4.4
                d = u * u + v * v + w * w
                if d <= 1:
                    r.set(x, y, zz, SEA if x == 23 and y < 24 else FLUIX if abs(x - 23 + (y - 25) // 3) <= 1 else SKY)
    for x, zz in ((23, 17), (23, 29), (17, 23), (29, 23)):
        hanging(r, x, zz, 9, QUARTZ, CLUSTER)
    for x, zz in ((23, 21), (25, 23), (21, 23), (23, 25)):
        r.put(x, 19, zz, CLUSTER, {"facing": "down", "waterlogged": False})
    r.boss(23, 23)
    r.exit(23, 38)
    r.chest(19, 1, 39, "north", True)
    r.chest(27, 1, 39, "north", True)
    yield r


# ------------------------------------------------------------------ markers and checks


def finish(r):
    """Places mob markers and a chest on the floor every doorway reaches, then checks the room."""
    cx, cz = r.w // 2, r.d // 2

    def walkable(x, z):
        return r.get(x, 0, z) not in (AIR, "minecraft:water") and r.free(x, 1, z) and r.free(x, 2, z)

    queue = deque([(cx, 1)])
    seen = set()
    while queue:
        x, z = queue.popleft()
        if (x, z) in seen or not walkable(x, z):
            continue
        seen.add((x, z))
        queue.extend([(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)])
    missing = {(cx, r.d - 2), (1, cz), (r.w - 2, cz)} - seen
    assert not missing, (r.name, "doorways cut off", missing)
    if r.kind != "start":
        spots = [(x, z) for x, z in sorted(seen) if r.standable(x, 1, z, 3)
                 and not r.near_marker(x, 1, z, 2) and min(x, z, r.w - 1 - x, r.d - 1 - z) >= 4]
        if r.kind == "boss":
            # Keep the middle open for the boss and its pylons
            spots = [(x, z) for x, z in spots if math.hypot(x - 23, z - 23) >= 12]
        r.rng.shuffle(spots)
        chosen = []
        for _ in range(MOBS[r.style.zone]):
            spot = max(spots, key=lambda p: min(((p[0] - a) ** 2 + (p[1] - b) ** 2 for a, b in chosen), default=0))
            chosen.append(spot)
            spots.remove(spot)
            r.mob(*spot)
        if r.kind in ("combat", "ore", "treasure"):
            def cover(pos):
                x, z = pos
                return sum(r.get(x + dx, 1, z + dz) != AIR for dx, dz in ((1, 0), (-1, 0), (0, -1)))

            x, z = max(((x, z) for x, z in spots if (x, z + 1) in seen and not r.near_marker(x, 1, z, 2)
                        and min(abs(x - cx), abs(z - cz)) >= 3), key=cover)
            r.chest(x, 1, z)
    for (x, y, z), tag in r.markers.items():
        if not tag.startswith("ore"):
            reach = {(x, z)} | {(x + i, z + k) for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1))}
            assert reach & seen or y > 1, (r.name, tag, x, y, z)
    if r.kind == "boss":
        # The Colossus raises its pylons 9 blocks out: that ring must be open floor
        for a in range(16):
            angle = a * math.pi / 8
            x, z = round(23 + 9 * math.cos(angle)), round(23 + 9 * math.sin(angle))
            assert r.free(x, 1, z) and r.free(x, 2, z) and r.free(x, 3, z), (r.name, "pylon ring blocked", x, z)
    r.validate()
    return r


def rooms():
    for group in (fracture, geode, core):
        for room in group():
            yield finish(room)


if __name__ == "__main__":
    for room in rooms():
        room.save(room.style.zone)
