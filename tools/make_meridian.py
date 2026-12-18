"""Generate the Meridian launch works. Run python tools/make_meridian.py."""
import math
import random
import os

import make_launch_site as site

b = site.b
set_block, fill = b.set, b.fill
iron = "create:industrial_iron_block"
brass = "create:brass_casing"
copper = "create:copper_casing"
steel = "create:andesite_casing"
beam = "create:metal_girder"
roof_plate = "minecraft:polished_tuff"
red = "minecraft:red_terracotta"
white = "minecraft:smooth_stone"
glass = "create:industrial_iron_window"
bars = "minecraft:iron_bars"
light = "minecraft:lantern"
chain = "minecraft:chain"
air = "minecraft:air"
wood = "minecraft:spruce_planks"
stone = "minecraft:deepslate_tiles"
rng = site.rng


def circle(cx, cz, radius):
    for u in range(-radius, radius + 1):
        for v in range(-radius, radius + 1):
            r = round(math.hypot(u, v))
            if r <= radius:
                yield cx + u, cz + v, r


def grounds():
    for x in range(105):
        for z in range(91):
            edge = min(x, 104-x, z, 90-z, min(x, 104-x) + min(z, 90-z) - 15)
            if edge < 0:
                continue
            fill(x, 0, z, x, 3, z, "minecraft:stone")
            fill(x, 5, z, x, 14, z, air)
            paving = site.brick()
            if edge < rng.randrange(2, 9) or math.sin(x*.32)+math.cos(z*.27) > 1.64:
                paving = rng.choice(["minecraft:moss_block", "minecraft:grass_block", "minecraft:coarse_dirt"])
            elif math.sin(.34*x-.21*z)+math.cos(.39*z) < -1.18:
                paving = "minecraft:polished_andesite"
            if abs(x-52) <= 6 and z >= 58:
                paving = steel if abs(x-52) == 6 else stone
                if abs(x-52) == 4 and z % 6 < 4:
                    paving = "minecraft:yellow_terracotta"
            set_block(x, 4, z, paving)
    for x in (14, 17):
        site.rail_path([(x, z) for z in range(13, 89)])
    for x, z in [(9, 67), (21, 72), (31, 65), (63, 70), (79, 46), (86, 15), (26, 15)]:
        site.crates(x, z, 4, 3, [0, 1, 1, 2, 3])
        site.lantern_post(x-1, 5, z)
    for z in (69, 79, 88):
        for x in (46, 58):
            site.lantern_post(x, 5, z, 3)


DECK = "ctcdungeons:weathered_deck"


def renew_apron():
    # Work from the final footprint so the tower feet and the threshold join the deck.
    for x, z, r in circle(52, 40, 21):
        if b.get(x, 11, z) != steel:
            continue
        u, v = x-52, z-40
        scorch = math.sin(.74*u+.32*v)+math.cos(.83*v-.4*u)
        surface = DECK
        if r <= 9+scorch and b.free(x, 12, z):
            surface = "minecraft:cracked_deepslate_tiles" if scorch > .3 else "minecraft:blackstone"
        # Recessed service channels have iron covers flush with the walking surface.
        if (u in (-12, 12) and -8 <= v <= 9 or v == -12 and -8 <= u <= 7) and b.free(x, 12, z):
            set_block(x, 10, z, stone)
            set_block(x, 11, z, "minecraft:iron_trapdoor", {"half": "top", "facing": "north" if v == -12 else "east"})
            continue
        if r == 8 and scorch < .1:
            surface = "minecraft:yellow_terracotta" if (x+z)%4 < 2 else stone
        if r == 17 and abs(u) >= 6 and scorch < -.4:
            surface = "minecraft:yellow_terracotta"
        if b.free(x, 12, z) and any((x-a)**2+(z-c)**2 < radius+scorch
                                    for a, c, radius in [(42, 51, 5), (59, 27, 7), (65, 47, 4), (37, 35, 3)]):
            set_block(x, 10, z, "minecraft:tuff_bricks")
            surface = "minecraft:deepslate_tile_slab" if scorch < .6 else "minecraft:cracked_deepslate_bricks"
        set_block(x, 11, z, surface)
    # Bridge diagonal railing steps on the inside, preserving openings for stairs and machinery.
    for x, z, r in circle(52, 40, 18):
        if r != 17 or not b.free(x, 12, z):
            continue
        dx, dz = (1 if x > 52 else -1), (1 if z > 40 else -1)
        if b.get(x+dx, 12, z) == b.get(x, 12, z+dz) == bars:
            set_block(x, 12, z, bars)
    # Oil-dark hardstand and uneven gravel shoulders around the pad.
    for x, z, r in circle(52, 40, 28):
        if r < 18 or abs(x-52) <= 6 and z > 55 or not b.free(x, 5, z):
            continue
        patch = math.cos(x*.52+z*.2)+math.sin(z*.63)+math.sin((x-z)*.35)
        if r < 22+patch:
            paving = "minecraft:andesite" if patch > .8 else "minecraft:tuff"
            if patch < -.8:
                paving = "minecraft:cracked_deepslate_tiles"
            set_block(x, 4, z, paving)
        elif patch > 1.4:
            set_block(x, 4, z, "minecraft:moss_block" if patch > 2 else "minecraft:gravel")


def pad():
    for x, z, r in circle(52, 40, 19):
        if r <= 7:
            set_block(x, 4, z, rng.choice([stone, "minecraft:blackstone", "minecraft:magma_block"]))
            continue
        rib = min(abs(x-52), abs(z-40), abs(abs(x-52)-abs(z-40))) <= 1
        if r == 19 and not rib:
            continue
        fill(x, 5, z, x, 10, z, iron if rib else site.brick())
        set_block(x, 9, z, copper)
        set_block(x, 11, z, steel)
        if r == 18 and (abs(x-52) > 5 or z < 40) and abs(z-40) > 3:
            set_block(x, 12, z, bars)
    fill(46, 5, 58, 58, 10, 59, iron)
    fill(46, 11, 58, 58, 11, 59, steel)
    for i in range(7):
        for x in range(46, 59):
            fill(x, 5, 66-i, x, 5+i, 66-i, stone)
            if abs(x-52) < 6:
                site.stair(x, 5+i, 66-i, "north")
            else:
                set_block(x, 6+i, 66-i, copper)
                if i % 3 == 0:
                    set_block(x, 7+i, 66-i, light)
    for x in (49, 55):
        fill(x, 12, 55, x, 17, 55, iron)
        for y in (12, 16):
            set_block(x, y, 56, "create:large_cogwheel", {"axis": "z"})
    fill(49, 17, 55, 55, 17, 55, brass)
    fill(50, 18, 55, 54, 18, 55, roof_plate)
    for x in (50, 54):
        set_block(x, 16, 55, light, {"hanging": True})


def stair_damage():
    # From top landing to toe. Digits give the number of missing courses.
    # The centre three lanes stay level and the west cheek has collapsed.
    profile = (
        "....m...mm.1.",
        "21.m.....m12.",
        "4321....m..11",
        "431m...m...m.",
        "22m.....m..1.",
        ".1.m....m.122",
        "...m.....m11.",
    )
    debris = random.Random(360)
    for row, line in enumerate(profile):
        z, y = 60+row, 11-row
        for x, token in enumerate(line, 46):
            if token == "m":
                site.stair(x, y, z, "north", name="minecraft:mossy_stone_brick_stairs")
            elif token.isdigit():
                floor = max(4, y-int(token))
                fill(x, floor+1, z, x, y+2, z, air)
                set_block(x, floor, z, debris.choice(("minecraft:cracked_deepslate_tiles",
                                                      "minecraft:cracked_stone_bricks", "minecraft:tuff")))
                if debris.random() < .55:
                    set_block(x, floor+1, z, "minecraft:stone_brick_slab", {"type": "bottom"})
    # Fallen parapet sections and fragments stop short of the freight siding.
    for x, z, h in ((45, 61, 2), (45, 62, 2), (45, 63, 1), (44, 63, 1),
                    (46, 65, 1), (47, 67, 0), (48, 68, 0), (59, 64, 1), (59, 65, 0),
                    (58, 67, 0), (56, 68, 0)):
        for dy in range(h):
            set_block(x, 5+dy, z, debris.choice(("minecraft:cracked_stone_bricks", stone)))
        set_block(x, 5+h, z, "minecraft:weathered_cut_copper" if h == 2 else "minecraft:tuff_slab")
    fill(46, 5, 63, 46, 6, 63, "minecraft:exposed_cut_copper")
    set_block(46, 7, 63, iron)
    set_block(58, 5, 65, "minecraft:weathered_cut_copper")


def portal():
    """The way into the dungeon under the site: a 3 x 3 black portal on the floor of the flame pit, right under the rocket,
    over a hidden dungeon gate that holds the settings. A ladder on the south-east wall leads down from the pad."""
    for x, z, r in circle(52, 40, 7):
        if b.get(x, 4, z) == "minecraft:magma_block":
            set_block(x, 4, z, "minecraft:blackstone")
    for x in range(51, 54):
        for z in range(39, 42):
            set_block(x, 4, z, "ctcdungeons:dungeon_portal",
                      {"tile": 5 + (z-39)*3 + x-51})
    fill(51, 5, 39, 53, 7, 41, air)
    set_block(52, 3, 40, "ctcdungeons:dungeon_gate", None, site.GATE_NBT)
    for y in range(5, 12):
        set_block(57, y, 45, "minecraft:ladder", {"facing": "north"})
    for x, z in ((50, 38), (54, 38), (50, 42), (54, 42)):
        set_block(x, 5, z, light)


def check_portal():
    for x in range(51, 54):
        for z in range(39, 42):
            assert b.get(x, 4, z) == "ctcdungeons:dungeon_portal"
            assert b.free(x, 5, z) and b.free(x, 6, z)
    assert b.get(52, 3, 40) == "ctcdungeons:dungeon_gate"
    assert sum(1 for name, _, _ in b.blocks.values() if name == "ctcdungeons:dungeon_gate") == 1
    for y in range(5, 12):
        assert b.get(57, y, 45) == "minecraft:ladder" and not b.free(57, y, 46)
    assert b.free(57, 12, 45) and b.free(57, 13, 45)


def check_stair_access():
    for x in range(51, 54):
        for i in range(7):
            y, z = 5+i, 66-i
            name, props, _ = b.blocks[x, y, z]
            assert name.endswith("_stairs") and props["facing"] == "north"
            assert b.free(x, y+1, z) and b.free(x, y+2, z)
        for z in range(56, 60):
            assert not b.free(x, 11, z) and b.free(x, 12, z) and b.free(x, 13, z)


def rocket():
    # Four braced outriggers, bell nozzles and detachable strap-on boosters.
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for i in range(5, 11):
            x, z = 52+i*dx, 40+i*dz
            fill(x-dz, 11, z-dx, x+dz, 13, z+dx, iron)
            fill(x, 14, z, x, 24-i, z, red)
            set_block(x, 25-i, z, brass)
        for y in range(14, 39):
            radius = 1 if y in (15, 16, 36, 37) else 0 if y == 38 else 2
            for x, z, r in circle(52+6*dx, 40+6*dz, radius):
                mat = iron if y < 17 else red if y >= 34 or y in (20, 21) else white
                set_block(x, y, z, copper if y in (17, 32) else mat)
    for y in range(12, 69):
        radius = 4 if y < 17 else 5 if y < 48 else 4 if y < 56 else (68-y)//3
        for x, z, r in circle(52, 40, radius):
            if r < radius-1:
                continue
            mat = iron if y < 18 or y in (39, 40, 48) else white
            if y in (18, 22, 38, 41, 49, 56):
                mat = brass
            elif y >= 57 or y in (23, 24, 45, 46):
                mat = red
            elif 50 <= y <= 53:
                mat = glass if (x+z)%4 else iron
            elif 26 <= y <= 37 and min(abs(x-52), abs(z-40)) == 2:
                mat = copper
            set_block(x, y, z, mat)
    fill(52, 69, 40, 52, 71, 40, "minecraft:lightning_rod")
    for i in range(-3, 4):
        for j in range(-3, 4):
            if abs(i)+abs(j) == 3 or i == j == 0:
                set_block(52+i, 32+j, 45, roof_plate)


def gantry():
    for y in range(5, 62):
        for x in (30, 38):
            for z in (36, 44):
                set_block(x, y, z, brass if y%8 == 3 else iron)
                set_block(x-1, y, z, beam)
        k = (y-11)%8
        if y > 11 and k:
            for d in (k, 8-k):
                for z in (36, 44):
                    fill(30+d, y-1, z, 30+d, y, z, red)
                for x in (30, 38):
                    fill(x, y-1, 36+d, x, y, 36+d, red)
        if y%8 == 3:
            fill(29, y, 35, 39, y, 45, steel)
            for z in (35, 45):
                fill(29, y+1, z, 39, y+1, z, bars)
                for x in (29, 39):
                    set_block(x, y+1, z, light)
    fill(34, 5, 39, 34, 60, 39, iron)
    fill(34, 5, 40, 34, 60, 40, "create:andesite_ladder", {"facing": "south"})
    fill(33, 5, 41, 35, 10, 46, air)
    fill(31, 5, 45, 33, 8, 45, air)
    fill(30, 5, 45, 32, 8, 45, air)
    fill(33, 5, 40, 33, 10, 40, air)
    for y in range(13, 59, 8):
        set_block(34, y, 41, light, {"hanging": False})
        set_block(34, y-1, 41, brass)
    site.chest(32, 60, 42, "south")
    # Riveted hammerhead crane with counterweight and a suspended hook.
    fill(30, 60, 36, 31, 62, 44, iron)
    fill(37, 60, 36, 38, 62, 44, iron)
    fill(30, 62, 38, 38, 62, 42, iron)
    for x in range(17, 48):
        for z in (39, 41):
            fill(x, 63, z, x, 63, z, iron)
            set_block(x, 66, z, red)
            set_block(x, 63+abs(x%6-3), z, brass)
            if x % 6 == 0:
                fill(x, 64, z, x, 65, z, steel)
    fill(17, 59, 39, 20, 63, 41, stone)
    fill(44, 62, 39, 46, 63, 41, brass)
    fill(45, 56, 40, 45, 61, 40, chain)
    fill(44, 55, 40, 45, 55, 40, iron)
    set_block(44, 56, 40, iron)
    for x in (19, 34, 46):
        set_block(x, 67, 41, light)


def hangar():
    # Barrel vault with exposed ribs, clerestory and a torn-open rear bay.
    for z in range(22, 59):
        rib = (z-22)%6 == 0
        for d in range(-11, 12):
            x = 16+d
            roof = 13+round(math.sqrt(121-d*d))
            if not rib and (d+5)**2+(z-33)**2 < rng.randrange(10, 29):
                continue
            if abs(d) == 11 or z in (22, 58):
                for y in range(5, roof):
                    if z in (22, 58) and abs(d) <= 4 and y < 14:
                        continue
                    mat = site.brick() if y < 9 else glass if y < 13 or 15 <= y <= 18 else red
                    set_block(x, y, z, iron if (rib and abs(d)==11 or d%5==0) else mat)
            if abs(d) == 11:
                base = 13
            else:
                base = 13+round(math.sqrt(121-(abs(d)+1)**2))
            fill(x, min(base, roof), z, x, roof, z, iron if rib else glass if abs(d)<2 else roof_plate)
            if rib:
                set_block(x, roof+1, z, copper)
        if rib:
            fill(5, 14, z, 27, 14, z, iron)
            for x in (8, 24):
                fill(x, 12, z, x, 13, z, chain)
                set_block(x, 11, z, light, {"hanging": True})
    for x in (4, 28):
        for z in range(22, 59, 6):
            fill(x, 5, z, x, 15, z, steel)
            set_block(x, 8, z, brass)
    for x in (9, 23):
        fill(x, 14, 23, x, 14, 57, beam, {"z": True})
    fill(9, 13, 46, 23, 13, 46, copper)
    fill(16, 9, 46, 16, 12, 46, chain)
    set_block(16, 8, 46, "create:mechanical_press")
    for z in (26, 38, 48):
        site.crates(7, z, 4, 5, [1, 1, 2, 3])
        site.crates(22, z, 3, 3, [1, 2])
    site.chest(9, 5, 54, "south")
    for z in range(27, 40):
        set_block(24, 8, z, "create:shaft", {"axis": "z"})
        if z%4 == 3:
            fill(24, 5, z, 24, 7, z, iron)
            set_block(24, 8, z, "create:large_cogwheel", {"axis": "z"})
        elif z%4 == 1:
            set_block(24, 8, z, "create:mechanical_press")
            set_block(24, 5, z, "create:basin")
    # Recess the flywheel into a framed loading door.
    for x in (11, 21):
        fill(x, 5, 59, x, 14, 59, iron)
        fill(x, 5, 60, x, 7, 60, "minecraft:tuff_bricks")
        set_block(x, 12, 60, "create:gearbox", {"axis": "z"})
    fill(11, 14, 59, 21, 14, 59, iron)
    for x in range(12, 21):
        fill(x, 13 - (x-12)//3, 58, x, 13, 58, steel)
    for z in (23, 35, 47):
        for x in (5, 27):
            fill(x, 9, z, x, 9, z+4, iron)
            fill(x, 10, z+2, x, 13, z+2, steel)
    # Large eight-tooth flywheel on the south gable.
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            r = math.hypot(dx, dy)
            if r <= 4.5 and (r >= 3.4 or dx*dy == 0) or 4.5 < r <= 5.5 and (dx*dy == 0 or abs(dx)==abs(dy)):
                set_block(16+dx, 18+dy, 59, iron if r >= 3.4 else copper)
    set_block(16, 18, 60, "create:large_cogwheel", {"axis": "z"})


def tower_cladding():
    # Flanged belts, narrow glazed slits and stanchions carrying the observation deck.
    for x, z, r in circle(86, 59, 10):
        a, c = abs(x-86), abs(z-59)
        if r == 5:
            for y in (10, 14, 19):
                set_block(x, y, z, iron)
            if min(a, c) == 1:
                fill(x, 16, z, x, 18, z, glass)
        if r == 6 and (min(a, c) == 2 or a == c):
            fill(x, 10, z, x, 19, z, steel)
            for y in (10, 14, 19):
                set_block(x, y, z, iron)
        if r == 10:
            set_block(x, 23, z, iron)
            set_block(x, 29, z, steel)
            if min(a, c) in (3, 6):
                fill(x, 24, z, x, 28, z, iron)
    for side in (-1, 1):
        for offset in (-3, 3):
            x, z = 86+side*7, 59+offset
            fill(x, 5, z, x, 8, z, "minecraft:tuff_bricks")
            set_block(x, 9, z, iron)
            site.pipe_path(site.path((x, 10, z), (x, 18, z), (x, 18, 59+offset*2//3)),
                           "down", "west" if side == 1 else "east")
            set_block(x, 12, z, "create:mechanical_pump", {"facing": "up"})
        x = 86+side*2
        fill(x, 5, 66, x, 9, 66, iron)
        fill(x, 8, 67, x, 9, 67, steel)
        set_block(x, 7, 67, light, {"hanging": True})
    fill(84, 9, 67, 88, 9, 68, "minecraft:polished_tuff_slab")
    for y in (12, 17):
        fill(85, y, 65, 87, y, 65, iron)
    for x in (85, 87):
        fill(x, 13, 65, x, 16, 65, beam)
    # Roof parapet, vent housings and antenna feed.
    for x, z, r in circle(86, 59, 7):
        if r == 7 and not (x > 88 and z > 61):
            set_block(x, 34, z, "minecraft:polished_tuff_slab")
    for x in (82, 83, 84):
        fill(x, 34, 56, x, 34, 58, steel)
        set_block(x, 35, 57, "minecraft:iron_trapdoor", {"half": "bottom"})


def control():
    for y in range(5, 34):
        radius = 7 if y < 10 else 5 if y < 20 else min(10, y-14) if y < 30 else 40-y
        for x, z, r in circle(86, 59, radius):
            if y == 9 and r >= 5:
                # Cap the full two-block setback between the stone base and shaft.
                set_block(x, y, z, steel if r == 5 else "minecraft:polished_andesite")
            elif y in (23, 30):
                set_block(x, y, z, wood if r < 8 else iron)
            elif r == radius or 20 <= y <= 22 and r == radius-1 or y >= 31 and r >= radius-1 or y == 33:
                mat = site.brick() if y < 10 else "minecraft:tuff_bricks" if y < 20 else iron if y < 24 else roof_plate
                if 24 <= y <= 28:
                    mat = iron if (x-86)*(z-59)==0 or abs(x-86)==abs(z-59) else glass
                set_block(x, y, z, mat)
    tower_cladding()
    fill(85, 5, 64, 87, 8, 67, air)
    fill(86, 5, 57, 86, 24, 57, iron)
    fill(86, 5, 58, 86, 24, 58, "create:andesite_ladder", {"facing": "south"})
    for x in (82, 90):
        fill(x, 24, 56, x, 24, 62, wood)
        for z in (56, 59, 62):
            set_block(x, 25, z, "minecraft:lever", {"face": "floor"})
        set_block(x, 25, 61, light)
        set_block(x, 5, 59, "minecraft:crafting_table")
        set_block(x, 6, 59, light)
    site.chest(86, 24, 53, "south")
    site.chest(89, 5, 56, "south", True)
    fill(86, 34, 59, 86, 42, 59, iron)
    for y in (36, 39, 42):
        fill(84, y, 59, 88, y, 59, beam, {"x": True})
    set_block(86, 43, 59, light)


TANKS = [(78, 22, 23), (93, 29, 17), (85, 37, 20)]


def refinery():
    for cx, cz, h in TANKS:
        for y in range(5, h+4):
            radius = 5 if y <= h else 6-(y-h)
            for x, z, r in circle(cx, cz, radius):
                if r != radius and not (y > h and r == radius-1) and y != h+3:
                    continue
                mat = "create:fluid_tank" if y < h else roof_plate
                if y in (5, 8, h-1, h):
                    mat = iron if y != h else brass
                set_block(x, y, z, mat)
        fill(cx, h+4, cz, cx, h+5, cz, copper)
        set_block(cx, h+6, cz, light)
        site.pipe_path(site.path((cx-6, 9, cz), (70, 9, cz)), "east", "west")
    for z in range(22, 41):
        sides = {"north": z>22, "south": z<40, "east": z in (22, 29, 37), "west": z==40}
        set_block(69, 9, z, "create:fluid_pipe", sides)
        if z%4 == 0:
            fill(69, 5, z, 69, 8, z, iron)
    site.pipe_path(site.path((68, 9, 40), (65, 9, 40), (65, 14, 40), (61, 14, 40)), "east", "west")
    set_block(65, 13, 40, "create:mechanical_pump", {"facing": "up"})
    for x in (41, 62):
        for z in (13, 18):
            fill(x-2, 5, z-1, x+2, 8, z+1, "create:fluid_tank")
            set_block(x, 9, z, copper)
        site.pipe_path(site.path((x, 10, 13), (x, 10, 24), (x, 7, 24)), "down", "south")
        set_block(x, 10, 21, "create:mechanical_pump", {"facing": "south"})


def wreckage():
    # A failed bay on the southeast corner. Leave the last truss hanging from the spine.
    for z in range(47, 59):
        for x in range(19, 29):
            cut = 9 + abs(z-54) + max(0, 25-x)*2 + rng.randrange(-1, 2)
            if cut <= 25:
                fill(x, cut, z, x, 26, z, air)
                if cut < 14 and x == 27:
                    set_block(x, cut, z, bars)
            if 23 <= x <= 27 and 50 <= z <= 57:
                for y in range(5, 5+rng.randrange(1, 4)):
                    set_block(x, y, z, rng.choice([stone, steel, "minecraft:tuff", "minecraft:bricks"]))
    for x in range(18, 27):
        y = 24-(x-18)*2
        fill(x, y, 52, x, y+2, 52, iron)
        if x in (20, 22):
            fill(x, y-4, 52, x, y-1, 52, chain)
    for z in (50, 54, 56):
        for x in range(26, 32):
            y = 5+max(0, 29-x)
            fill(x, 5, z, x, y, z, site.brick())
            set_block(x, y+1, z, iron if z == 54 else "minecraft:tuff_slab")
    # Burn scar, torn pressure jacket and fallen piping on the outboard tank.
    for x in range(91, 99):
        for y in range(6, 17):
            for z in range(30, 35):
                if b.get(x, y, z) != "create:fluid_tank":
                    continue
                d = (x-96)**2 + (y-12)**2*.6 + (z-33)**2
                if d < 6:
                    set_block(x, y, z, air)
                elif d < 15:
                    set_block(x, y, z, rng.choice([iron, "minecraft:blackstone", "minecraft:basalt"]))
    fill(96, 5, 35, 96, 5, 40, beam, {"z": True})
    site.pipe_path(site.path((94, 5, 34), (94, 5, 38), (92, 5, 38)), "north", "west")
    for x, z in ((95, 36), (98, 33), (28, 49)):
        site.rubble(x, z, 3)
    for x, y, z in list(b.blocks):
        if b.get(x, y, z) == glass and (x == 5 or z == 58 or z == 22):
            if (z-42)**2 + (y-12)**2 < 7 or (x-8)**2+(y-16)**2 < 6:
                set_block(x, y, z, bars if rng.random() < .3 else air)


def tank_damage():
    # Run after vegetation so additional damage does not reshuffle the rest of the site.
    wear = random.Random(1974)
    oxide = "minecraft:weathered_cut_copper"
    soot = "minecraft:blackstone"
    scrap = (iron, copper, oxide, soot, "minecraft:cracked_deepslate_tiles")

    # The eastern vessel has lost its dome and the hot side of its shell.
    # A ragged high lip survives to the northwest. The service pipe enters below it.
    for x, z, r in circle(93, 29, 6):
        lip = 14 - (x-93+z-29)//2 + wear.randint(-1, 1)
        lip = min(18, max(9, lip))
        if r <= 4:
            lip = min(lip, 17)
        fill(x, lip+1, z, x, 23, z, air)
        if not b.free(x, lip, z):
            set_block(x, lip, z, wear.choice(scrap))
        if r < 5:
            set_block(x, 4, z, wear.choice((stone, soot, "minecraft:basalt")))
            if wear.random() < .46:
                fill(x, 5, z, x, wear.randint(5, 7), z, wear.choice(scrap))
    # A sheared roof truss resting against the inside wall.
    for i in range(8):
        fill(89+i, 12-i, 29, 89+i, 13-i, 29, iron)
        if i in (1, 3, 4):
            fill(89+i, 12-i, 30, 89+i, 12-i, 31, roof_plate)
    fill(93, 9, 35, 93, 19, 35, air)
    fill(99, 9, 29, 99, 18, 29, air)

    # Split the south-facing shell across two hoops. Leave a torn flap and
    # a broken ladder, with a dry trail of residue leading out of the breach.
    for x, z, r in circle(85, 37, 5):
        if r != 5 or z < 38:
            continue
        for y in range(6, 19):
            d = ((x-88)/3.2)**2 + ((y-11)/5.7)**2 + wear.uniform(-.28, .28)
            if d < 1:
                set_block(x, y, z, air)
            elif d < 1.45:
                set_block(x, y, z, wear.choice((oxide, iron, copper, soot)))
    fill(85, 9, 43, 85, 15, 43, air)
    fill(85, 16, 42, 85, 18, 42, iron)
    fill(86, 16, 42, 86, 17, 43, copper)
    fill(86, 14, 43, 86, 15, 43, oxide)
    fill(89, 14, 41, 89, 16, 41, chain)
    set_block(89, 17, 41, iron)
    for x, z, r in circle(88, 42, 5):
        if r < 4 + wear.uniform(-1, 1) and b.free(x, 5, z):
            set_block(x, 4, z, wear.choice((stone, soot, "minecraft:polished_basalt")))
            if wear.random() < .22:
                set_block(x, 5, z, wear.choice(("minecraft:tuff_slab", "minecraft:deepslate_tile_slab", oxide)))

    # Clear creepers left hanging across the two ruptures.
    for x in range(79, 101):
        for z in range(23, 45):
            for y in range(5, 24):
                if b.get(x, y, z) == "minecraft:vine":
                    set_block(x, y, z, air)

    # A narrow stress fracture in the tall tank, preserving its roof and hoops.
    for y in range(10, 22):
        if y == 14:
            continue
        x = 81 if y < 16 else 82
        z = 26 if x == 81 else 25
        set_block(x, y, z, air if y in (11, 12, 16, 17, 18) else oxide)
    # Two crushed corners in the small reserve tanks. Keep the other two intact.
    for cx, cz, side in ((41, 18, -1), (62, 13, 1)):
        for i in range(1, 3):
            for dz in (-1, 0, 1):
                cut = 9-i+wear.randint(-1, 0)
                fill(cx+side*i, cut, cz+dz, cx+side*i, 8, cz+dz, air)
                set_block(cx+side*i, cut-1, cz+dz, wear.choice(scrap))
        set_block(cx+side*3, 5, cz+1, oxide)


def surface_detail():
    # Vertical runoff on the launch vehicle, oxidised seams and soot below the engines.
    for (x, y, z), (name, _, _) in list(b.blocks.items()):
        if y < 5:
            continue
        streak = math.sin(x*2.4+z*.6+y*.11) + math.cos(z*1.3-x+y*.05)
        if name == white:
            if y in (25, 33, 42, 54) or streak > 1.8:
                set_block(x, y, z, "minecraft:polished_andesite")
            elif streak < -1.2:
                set_block(x, y, z, "minecraft:calcite")
        elif name == red:
            if x < 39 or y >= 60 or streak > .85:
                set_block(x, y, z, iron if streak < .65 else "minecraft:brown_terracotta")
        elif name == brass and (y > 18 or z < 50):
            set_block(x, y, z, copper if streak > 1.15 else steel)
        elif name == copper and streak > .55:
            set_block(x, y, z, "minecraft:weathered_cut_copper" if streak > 1.45 else "minecraft:exposed_cut_copper")
        elif name == roof_plate:
            if streak > 1.1:
                set_block(x, y, z, "minecraft:tuff")
            elif streak < -1.2:
                set_block(x, y, z, "minecraft:exposed_cut_copper")
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        x, z = 52+9*dx, 40+9*dz
        site.pipe_path(site.path((x, 19, z), (x, 31, z)),
                       site.SIDES[(-dx, 0, -dz)], site.SIDES[(-dx, 0, -dz)])
        for y in (21, 28):
            set_block(x, y, z, "create:mechanical_pump", {"facing": "up"})
        # Inspection panels and vertical conduit on the upper stage.
        x, z = 52+6*dx+dz, 40+6*dz+dx
        fill(x, 38, z, x, 46, z, beam)
        for y in (38, 42, 46):
            set_block(x, y, z, iron)
    for cx, cz, h in TANKS:
        for dx, dz in ((-1, 0), (0, -1), (1, 0), (0, 1)):
            x, z = cx+6*dx, cz+6*dz
            fill(x, 5, z, x, 7, z, "minecraft:tuff_bricks")
            for y in (8, h-1):
                set_block(x, y, z, iron)
            if dz == 1:
                fill(x, 9, z, x, h-2, z, "create:andesite_ladder", {"facing": "south"})
            elif dx != -1:
                fill(x, 9, z, x, h-2, z, beam)
        for x, z, r in circle(cx, cz, 5):
            if r == 5:
                set_block(x, h//2+3, z, iron)
    # A buckled service road with subsided edges and old repair patches.
    for cx, cz in ((40, 70), (68, 61), (77, 78), (32, 23), (20, 81)):
        for x, z, r in circle(cx, cz, 5):
            if r < 5+rng.randrange(-2, 1) and b.free(x, 5, z):
                set_block(x, 4, z, rng.choice(["minecraft:gravel", "minecraft:coarse_dirt", "minecraft:tuff"]))
                if r <= 2:
                    set_block(x, 4, z, "minecraft:cobblestone_slab")
    for x in (36, 68):
        for z in range(63, 84, 5):
            fill(x, 5, z, x, 6, z, "minecraft:tuff_bricks")
            set_block(x, 7, z, "minecraft:polished_tuff_slab")
            if z not in (68, 83):
                fill(x, 5, z+1, x, 5, z+4, "minecraft:stone_brick_wall",
                     {"north": "low", "south": "low", "up": False})


def remove_fragments():
    # Remove detached shards after the roof, tank and sail damage passes.
    loose = {p for p, (name, _, _) in b.blocks.items()
             if p[1] > 4 and name not in (air, "minecraft:vine", "minecraft:cobweb")}
    queue = [p for p in loose if p[1] == 5]
    loose.difference_update(queue)
    for x, y, z in queue:
        for dx, dy, dz in site.SIDES:
            p = (x+dx, y+dy, z+dz)
            if p in loose:
                loose.remove(p)
                queue.append(p)
    for p in loose:
        set_block(*p, air)


def check_control_shell():
    # Close only the south doorway for the leak test. Treat ladders and fittings as air.
    queue = [(86, 6, 59)]
    seen = set(queue)
    for x, y, z in queue:
        assert 75 < x < 97 and 48 < z < 70 and 4 < y < 34, (x, y, z)
        for dx, dy, dz in site.SIDES:
            p = (x+dx, y+dy, z+dz)
            if p in seen or (85 <= p[0] <= 87 and p[1] <= 8 and p[2] == 66):
                continue
            name = b.get(*p) or air
            if name == air or name.endswith(("ladder", "lever", "lantern", "vine", "chain")):
                seen.add(p)
                queue.append(p)
    assert (86, 26, 59) in seen


def suspended_lamp(x, y, z, drop=2):
    fill(x, y-drop, z, x, y-1, z, chain)
    set_block(x, y-drop-1, z, light, {"hanging": True})


def wheel(x, y, z, rim):
    # A built-up gear with a hub and eight teeth, visible from the approach.
    for u in range(-3, 4):
        for v in range(-3, 4):
            r = math.hypot(u, v)
            if 1.5 <= r <= 2.5 or r <= 3 and u*v == 0 or abs(u) == abs(v) == 2:
                set_block(x+u, y+v, z, rim)
    set_block(x, y, z, iron)
    set_block(x, y, z+1, "create:large_cogwheel", {"axis": "z"})


def pennant(x, y, z):
    fill(x-4, y+5, z, x+4, y+5, z, iron)
    for u in range(-4, 5):
        fill(x+u, y-8+abs(u), z, x+u, y+4, z, red if abs(u)<4 else "minecraft:brown_terracotta")
    for u in range(-3, 4):
        for v in range(-3, 4):
            if 1.5 <= math.hypot(u, v) <= 2.5 or (u*v == 0 and max(abs(u), abs(v)) == 3) or abs(u) == abs(v) == 2:
                set_block(x+u, y+v, z, "minecraft:calcite")
    for u in (-4, 4):
        set_block(x+u, y+5, z+1, brass)


def gallery(x0, x1, y, z):
    fill(x0, y, z-1, x1, y, z+1, steel)
    for edge in (z-2, z+2):
        fill(x0, y, edge, x1, y, edge, iron)
        fill(x0, y+1, edge, x1, y+1, edge, bars)
        fill(x0, y-1, edge, x1, y-1, edge, beam, {"x": True})
        for x in range(x0, x1+1, 5):
            set_block(x, y, edge, copper)
            set_block(x, y+1, edge, iron)
    for x in range(x0+3, x1, 8):
        suspended_lamp(x, y, z+1)


def service_tower():
    # Offset from the pipe headers. The east lift serves three umbilical decks.
    for x in (66, 74):
        for z in (40, 48):
            fill(x-1, 5, z-1, x+1, 10, z+1, "minecraft:tuff_bricks")
            fill(x, 11, z, x, 59, z, iron)
            fill(x+1, 11, z, x+1, 59, z, beam)
            for y in range(11, 60, 8):
                set_block(x, y, z, copper)
    for base in range(11, 60, 8):
        fill(65, base, 39, 75, base, 49, steel)
        for edge in (39, 49):
            fill(65, base+1, edge, 75, base+1, edge, bars)
            for x in (65, 75):
                set_block(x, base+1, edge, light)
        if base == 59:
            break
        for k in range(1, 8):
            for t in (k, 8-k):
                for x in (66, 74):
                    fill(x, base+k, 40+t, x, base+k+1, 40+t, iron)
                fill(66+t, base+k, 40, 66+t, base+k+1, 40, steel)
        suspended_lamp(72, base+8, 46)
    for x in (68, 72):
        fill(x, 11, 48, x, 58, 48, iron)
        fill(x, 12, 49, x, 58, 49, "create:shaft", {"axis": "y"})
    for y in range(19, 59, 8):
        for x in (68, 72):
            set_block(x, y, 49, "create:gearbox", {"axis": "y"})
    for y, x in ((15, 68), (28, 72), (42, 68), (55, 72)):
        set_block(x, y, 49, "create:gearbox", {"axis": "z"})
        wheel(x, y, 50, brass if x == 68 else copper)
    for y in (27, 43, 51):
        gallery({27: 61, 43: 58, 51: 57}[y], 65, y, 42)
        fill(66, y+1, 42, 66, y+3, 43, air)
        fill(65, y+1, 42, 65, y+3, 43, air)
    # Return the pad supply pipe through the north-west footing.
    site.pipe_path(site.path((68, 9, 40), (65, 9, 40), (65, 14, 40), (61, 14, 40)), "east", "west")
    set_block(65, 13, 40, "create:mechanical_pump", {"facing": "up"})
    fill(71, 5, 43, 71, 60, 43, iron)
    fill(71, 5, 44, 71, 60, 44, "create:andesite_ladder", {"facing": "south"})
    for x in (66, 74):
        fill(x, 60, 40, x, 63, 40, iron)
        set_block(x, 64, 40, "minecraft:lightning_rod")
    # West service bridge and radar turntable above two reinforced vault ribs.
    fill(9, 25, 36, 23, 26, 46, iron)
    for x in (9, 23):
        for z in (36, 46):
            fill(x, 21, z, x, 25, z, steel)
    fill(9, 27, 36, 23, 27, 46, steel)
    for z in (36, 46):
        fill(9, 28, z, 23, 28, z, bars)
    site.radar_dish(16, 41, 27)
    gallery(23, 29, 27, 40)
    fill(30, 28, 39, 30, 30, 41, air)
    for y in (27, 43, 51):
        gallery(39, {27: 43, 43: 46, 51: 47}[y], y, 40)
        fill(38, y+1, 40, 38, y+3, 40, air)
    for y in (16, 34, 53):
        wheel(34, y, 46, copper if y == 34 else brass)
    for y in range(12, 59):
        if y % 8 != 3:
            set_block(34, y, 45, "create:shaft", {"axis": "y"})
    for y in (16, 34, 53):
        set_block(34, y, 45, "create:gearbox", {"axis": "z"})


def approach():
    pennant(86, 15, 66)
    fill(82, 20, 65, 90, 20, 65, iron)
    for x in (80, 92):
        for z in (55, 62):
            suspended_lamp(x, 30, z, 1)
    for x in (80, 86, 92):
        fill(x, 30, 66, x, 30, 70, iron)
        suspended_lamp(x, 30, 70)
    # Steam header on trestles, loading apron and an abandoned freight siding.
    for x in (5, 11, 21, 27):
        for z in (61, 63):
            fill(x, 5, z, x, 11, z, iron)
            set_block(x, 6, z, steel)
        fill(x, 11, 61, x, 11, 63, steel)
        suspended_lamp(x, 11, 62, 1)
    for z in (61, 63):
        site.pipe_path(site.path((5, 8, z), (5, 12, z), (27, 12, z), (27, 8, z)))
        for x in (11, 21):
            set_block(x, 12, z, "create:mechanical_pump", {"facing": "east"})
    for x in (6, 25):
        site.crates(x, 64, 3, 2, [1, 2, 2])
    cells = [(x, z) for x, _, z in site.path((49, 5, 89), (49, 5, 80), (55, 5, 80),
                                               (55, 5, 74), (43, 5, 74), (43, 5, 62))]
    for x, z in cells:
        fill(x, 5, z, x, 7, z, air)
    site.rail_path(cells)
    fill(42, 5, 61, 44, 5, 61, iron)
    site.crates(39, 65, 3, 4, [1, 1, 2])
    site.crates(59, 79, 4, 3, [0, 1, 2])
    for x, z in ((7, 59), (10, 59), (22, 59), (79, 67), (91, 68), (96, 63), (74, 50)):
        top = 28 if x > 75 else 19
        for i in range(3):
            for y in range(top, top-rng.randrange(3, 9), -1):
                if b.free(x+i, y, z):
                    set_block(x+i, y, z, "minecraft:oak_leaves", {"persistent": True})


def generate():
    site.SX, site.SY, site.SZ = 105, 72, 91
    site.OUT = os.path.join(os.path.dirname(site.OUT), "meridian.nbt")
    grounds()
    pad()
    rocket()
    gantry()
    hangar()
    control()
    refinery()
    surface_detail()
    wreckage()
    service_tower()
    approach()
    renew_apron()
    for x, z in [(9, 33), (29, 57), (75, 67), (60, 77), (36, 19)]:
        site.rubble(x, z, 3)
    site.cobwebs(6, 6, 23, 25, 13, 57, 22)
    site.vines()
    for x, y, z in list(b.blocks):
        if y == 4 and b.get(x, y, z) in ("minecraft:moss_block", "minecraft:grass_block") and b.free(x, 5, z) and rng.random() < .32:
            set_block(x, 5, z, rng.choice(["minecraft:fern", "minecraft:short_grass"]))
    # Keep the hot vehicle and gear faces clear of the creepers on the steelwork.
    for (x, y, z), (name, _, _) in list(b.blocks.items()):
        if name == "minecraft:vine" and (42 <= x <= 62 and 30 <= z <= 50 or 82 <= x <= 90 and z == 67):
            set_block(x, y, z, air)
    tank_damage()
    stair_damage()
    portal()
    site.girders()
    site.connect()
    site.decorate()
    remove_fragments()
    site.join()
    check_control_shell()
    check_stair_access()
    check_portal()


if __name__ == "__main__":
    generate()
    site.save()
