"""Generate the Meridian launch works. Run python tools/make_meridian.py."""
import math
import os

import make_launch_site as site

b = site.b
set_block, fill = b.set, b.fill
iron = "create:industrial_iron_block"
brass = "create:brass_casing"
copper = "create:copper_casing"
steel = "create:andesite_casing"
beam = "create:metal_girder"
teal = "minecraft:oxidized_cut_copper"
red = "minecraft:red_terracotta"
white = "minecraft:calcite"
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
            elif x % 9 == 0 or z % 9 == 0:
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
        top = brass if r in (10, 17) else steel
        if r in (8, 18):
            top = "minecraft:yellow_concrete" if ((x+z)//2)%2 else stone
        set_block(x, 11, z, top)
        if r == 18 and abs(x-52) > 5 and abs(z-40) > 3 and not rib:
            set_block(x, 12, z, bars)
    fill(46, 5, 58, 58, 11, 59, steel)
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
    fill(50, 18, 55, 54, 18, 55, teal)
    set_block(52, 12, 55, "ctcdungeons:dungeon_gate", None, site.GATE_NBT)
    for x in (50, 54):
        set_block(x, 16, 55, light, {"hanging": True})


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
                set_block(52+i, 32+j, 45, teal)


def gantry():
    for y in range(5, 62):
        for x in (30, 38):
            for z in (36, 44):
                set_block(x, y, z, brass if y%8 == 3 else iron)
                set_block(x-1, y, z, beam)
        k = (y-11)%8
        if y >= 11:
            for d in (k, 8-k):
                for z in (36, 44):
                    set_block(30+d, y, z, red)
                for x in (30, 38):
                    set_block(x, y, 36+d, red)
        if y%8 == 3:
            fill(29, y, 35, 39, y, 45, steel)
            for z in (35, 45):
                fill(29, y+1, z, 39, y+1, z, bars)
                for x in (29, 39):
                    set_block(x, y+1, z, light)
    for y in (27, 43, 51):
        fill(39, y, 39, 46, y, 41, iron)
        for z in (39, 41):
            fill(39, y+1, z, 46, y+1, z, bars)
            fill(39, y-1, z, 45, y-1, z, copper)
        fill(38, y+1, 40, 38, y+3, 40, air)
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
                base = 14+round(math.sqrt(121-(abs(d)+1)**2))
            fill(x, min(base, roof), z, x, roof, z, iron if rib else glass if abs(d)<2 else teal)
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
    # Large eight-tooth flywheel on the south gable.
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            r = math.hypot(dx, dy)
            if r <= 4.5 and (r >= 3.4 or dx*dy == 0) or 4.5 < r <= 5.5 and (dx*dy == 0 or abs(dx)==abs(dy)):
                set_block(16+dx, 18+dy, 59, brass if r >= 3.4 else copper)
    set_block(16, 18, 60, "create:large_cogwheel", {"axis": "z"})


def control():
    for y in range(5, 34):
        radius = 7 if y < 10 else 5 if y < 20 else min(10, y-14) if y < 30 else 40-y
        for x, z, r in circle(86, 59, radius):
            if y in (23, 30):
                set_block(x, y, z, wood if r < 8 else iron)
            elif r == radius or y >= 31 and r >= radius-1 or y == 33:
                mat = site.brick() if y < 10 else red if y < 20 else copper if y < 24 else teal
                if 24 <= y <= 28:
                    mat = iron if (x-86)*(z-59)==0 or abs(x-86)==abs(z-59) else glass
                set_block(x, y, z, mat)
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
    # Broken wind rotor on the tower's seaward face.
    fill(86, 15, 64, 86, 15, 69, "create:shaft", {"axis": "z"})
    set_block(86, 15, 70, "create:windmill_bearing", {"facing": "south"})
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for i in range(1, 10):
            for j in range(3 if i >= 3 else 1):
                set_block(86+dx*i-dy*j, 15+dy*i+dx*j, 70,
                          "create:white_sail" if j else "create:sail_frame", {"facing": "south"})
    set_block(86, 15, 71, "create:large_cogwheel", {"axis": "z"})


def refinery():
    for cx, cz, h in [(78, 22, 23), (93, 29, 17), (85, 37, 20)]:
        for y in range(5, h+4):
            radius = 5 if y <= h else 6-(y-h)
            for x, z, r in circle(cx, cz, radius):
                if r != radius and y != h+3:
                    continue
                mat = "create:fluid_tank" if y < h else teal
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
    for x, z in [(9, 33), (29, 57), (75, 67), (60, 77), (36, 19)]:
        site.rubble(x, z, 3)
    site.cobwebs(6, 6, 23, 25, 13, 57, 22)
    site.vines()
    for x, y, z in list(b.blocks):
        if y == 4 and b.get(x, y, z) in ("minecraft:moss_block", "minecraft:grass_block") and b.free(x, 5, z) and rng.random() < .32:
            set_block(x, 5, z, rng.choice(["minecraft:fern", "minecraft:short_grass"]))
    site.girders()
    site.connect()
    site.decorate()


if __name__ == "__main__":
    generate()
    site.save()
