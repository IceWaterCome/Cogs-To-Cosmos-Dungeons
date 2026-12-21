"""Generates the Selene Nuclear Plant, the Moon surface site over ctcdungeons:nuclear_plant.

Run from the mod root:  python tools/make_nuclear_plant.py

The reactor vault, pressure modules and radiator banks share a ground datum of y=4.
"""
import math
import os
import random

from make_placeholder_assets import DATA_VERSION, ROOT, write_nbt

OUT = os.path.join(ROOT, "data", "ctcdungeons", "structure", "nuclear_plant", "selene.nbt")
SX, SY, SZ = 92, 46, 86
# Local plans keep the portal at (36,27); translate to positive NBT coordinates on export.
PAD = 10
G = 4  # ground layer
GATE_NBT = {"id": "ctcdungeons:dungeon_gate", "dungeon": "ctcdungeons:nuclear_plant", "uses": "unlimited",
            "cooldown": 30}
LOOT = "ctcdungeons:chests/nuclear_plant"

AIR = "minecraft:air"
SAND = "ad_astra:moon_sand"
STONE = "ad_astra:moon_stone"
COBBLE = "ad_astra:moon_cobblestone"
BRICKS = "ad_astra:moon_stone_bricks"
WHITE = "minecraft:deepslate_tiles"
LIGHT = "minecraft:polished_deepslate"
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
    if -PAD <= x < SX-PAD and 0 <= y < SY and -PAD <= z < SZ-PAD:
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
    for i in range(SX):
        x = i-PAD
        for j in range(SZ):
            z = j-PAD
            edge = min(i, SX - 1 - i, j, SZ - 1 - j)
            corner = min(i, SX - 1 - i) + min(j, SZ - 1 - j)
            if corner < 10:
                continue  # rounded corners: the terrain takes over
            fill(x, 0, z, x, G - 1, z, STONE)
            top = SAND
            if edge > 3 and math.sin(x * .3) + math.cos(z * .25) < -1.3:
                top = COBBLE
            put(x, G, z, top)
            fill(x, G + 1, z, x, G + 30, z, AIR)

    for z in range(27, 74):
        for x in range(30, 43):
            a = abs(x-36)
            if a <= 4 or z < 51:
                put(x, G, z, IRON if a == 4 else ICE if a == 3 and z%5 == 0 else
                    ACCENT if a == 3 else LIGHT if a < 3 else GRAY)
    for z in (53, 59):
        for i in range(-2, 3):
            put(36+i, G, z+abs(i), WHITE)
    for x in (29, 43):
        for z in (51, 58, 63):
            fill(x, 5, z, x, 6, z, IRON)
            put(x, 7, z, ICE)


DX, DZ, DR = 36, 27, 14
ICE = "minecraft:ochre_froglight"
ACCENT = "minecraft:red_terracotta"
PANE = "minecraft:gray_stained_glass"
FIN = "minecraft:deepslate_bricks"
CRACK = "minecraft:cracked_deepslate_tiles"
MAGMA = "minecraft:magma_block"
LAVA = "minecraft:lava"


def vault():
    # Eight faceted armour plates step back to a raised, glazed service crown.
    for x, z, d in disc(DX, DZ, 17):
        a, b = sorted((abs(x-DX), abs(z-DZ)))
        r = max(b, math.ceil((a+b)*.7))
        if r <= 15:
            put(x, G, z, ICE if r == 5 and a <= 1 else ACCENT if r == 5 else
                IRON if r in (4, 10, 14, 15) else LIGHT)
        for h, radius in enumerate([15,15,14,14,14,14,14,14,14,14,13,12,11,10,9,8,7,7,7,7,7], 1):
            rib = a in (3, 4) or a == b
            if r == radius or (rib and r == radius+1):
                material = IRON if rib or h in (1, 6, 17, 21) else (
                    ACCENT if h in (3, 16) else ICE if h in (7, 19) and a == 2 else
                    PANE if h in (7, 8, 18, 19) else LIGHT if h <= 5 else WHITE)
                put(x, G+h, z, material)
        if r < 7:
            put(x, 25, z, ICE if r == 5 else PANE if r < 5 else IRON)
        if r == 5:
            put(x, 16, z, ICE if a < 2 else IRON)
            if a == b:
                fill(x, 17, z, x, 24, z, IRON)
        if r <= 2:
            put(x, 16, z, GREEN if r < 2 else IRON)
        if r in (3, 4) and a == 0:
            put(x, 16, z, IRON)
    # Recessed airlock, repeated compression frames and a backlit trefoil.
    for z in range(40, 51):
        for u in range(-5, 6):
            for h in range(1, 9):
                edge = max(abs(u), h-3, abs(u)+h-6)
                frame = z in (42, 46, 50)
                put(36+u, G+h, z, AIR if edge < 4 else ICE if edge == 4 and frame else
                    IRON if frame else WHITE if edge <= 5 else AIR)
    for j, row in enumerate(("##...##","###.###",".##.##.","...#...","..#.#..","..###..",".#####.")):
        for i, c in enumerate(row):
            put(33+i, 18-j, 43, YELLOW if c == "#" else BLACK)
    fill(33, 12, 42, 39, 18, 42, IRON)
    fill(33, 12, 40, 39, 13, 41, IRON)
    portal()


def module(cx, side):
    # Barrel hulls connect to the vault through transparent transfer tubes.
    for z in range(20, 48):
        for u in range(-6, 7):
            for h in range(10):
                v = abs(h-4)
                edge = max(abs(u)-1, v, abs(u)+v-3)
                rib = z in (20, 26, 33, 40, 47)
                if edge <= 4 or rib and edge == 5:
                    solid = edge >= 4 or z in (20, 47)
                    mat = IRON if rib else WHITE
                    if h in (3, 4) and not rib:
                        mat = PANE
                    if h == 2:
                        mat = ACCENT
                    if z == 47 and abs(u) <= 2 and h in (3, 4):
                        mat = PANE
                    put(cx+u, G+h, z, GRAY if not h else mat if solid else AIR)
        if z%5 == 1:
            fill(cx-1, 11, z, cx+1, 11, z, ICE)
    for x in range(min(cx,36+side*11), max(cx,36+side*11)+1):
        for z in range(24,31):
            for h in range(6):
                shell = h in (0,5) or abs(z-27)==3
                put(x, G+h, z, IRON if not h else (WHITE if x%4==0 else PANE) if shell else AIR)
    for z in range(34,46,3):
        x = cx+side*3
        fill(x,5,z,x,8,z+1,IRON)
        fill(x,7,z,x,7,z+1,ICE if side<0 else LAMP)
    chest(cx,5,44,"north")
    if side < 0:
        chest(cx,5,22,"south")
    # Heat exchanger fins, with exposed headers leading into the rock.
    for x in range(cx-6,cx+7,3):
        fill(x,5,5,x,7,20,IRON)
        for z in range(5,20):
            top = 18 - abs(cx-x)//3 - max(0, 8-z, z-16)
            for y in range(8,top+1):
                put(x,y,z, WHITE if y==top else IRON if z in (5,12,19) else
                    ACCENT if y==8 else FIN if y%2 else BLACK)
            if z in (5,19):
                put(x,top+1,z,LAMP)
    fill(cx-6,6,10,cx+6,6,11,IRON)


def antenna():
    fill(61,13,35,61,30,35,IRON)
    for y in (16,22,28):
        fill(59,y,35,63,y,35,WHITE)
        put(61,y,35,ACCENT)
    put(61,31,35,LAMP)
    for x,y,d in disc(11,20,5):
        put(x,y,37+round(d*d/10), WHITE if d<4.5 else IRON)
    fill(11,13,37,11,20,37,IRON)
    fill(11,20,38,11,20,41,IRON)
    put(11,20,42,ICE)


def portal():
    """The way in: a 3 x 3 portal in the middle of the dome floor, over the hidden gate."""
    for x in range(DX - 1, DX + 2):
        for z in range(DZ - 1, DZ + 2):
            put(x, G, z, "ctcdungeons:dungeon_portal", {"tile": 5 + (z - DZ + 1) * 3 + x - DX + 1})
            fill(x, G + 1, z, x, G + 3, z, AIR)
    put(DX, G - 1, DZ, "ctcdungeons:dungeon_gate", None, GATE_NBT)
    for x, z in ((DX - 2, DZ - 2), (DX + 2, DZ - 2), (DX - 2, DZ + 2), (DX + 2, DZ + 2)):
        put(x, G + 1, z, GREEN)


def containment():
    # Outer blast shield, open at the airlock and at both transfer tubes.
    for x,z,d in disc(DX,DZ,21):
        u,v = abs(x-DX), z-DZ
        if d < 16 or (v > 0 and u < 8) or abs(v) < 4:
            continue
        buttress = u in (10,11) or abs(v) in (9,10)
        if d > (21 if buttress else 19):
            continue
        top = 18 if buttress else 14
        if x > DX and v > 0:
            top -= rng.randrange(3,9)
        for y in range(5,top+1):
            put(x,y,z,IRON if buttress or y==top else ACCENT if y==10 else WHITE)
    # Rear heat exchangers with a sheared service stack.
    for cx, height in ((25,37),(47,26)):
        for x,z,d in disc(cx,2,7):
            top = height if cx==25 else height+(x-cx)//2-rng.randrange(4)
            for y in range(5,top+1):
                radius = 7 if y<10 or y in (17,18,top) else 6
                if radius-1.6 < d <= radius+.5:
                    put(x,y,z,IRON if y%7==3 or abs(x-cx)<2 else
                        ACCENT if y in (14,15,30,31) else WHITE)
            if d<5:
                put(x,5,z,MAGMA)
        fill(cx-2,8,8,cx+2,11,14,IRON)
    # Ruined service yard framing the approach.
    for side in (-1,1):
        for i in range(5):
            x = 36+side*(15+i*4)
            fill(x,4,54,x+2,4,65,FIN)
            h = rng.randint(6,14)
            fill(x,5,55,x,h,55,IRON)
            fill(x,5,64,x,6,64,CRACK)
            if i<2:
                fill(x,7,55,x+4*side,7,55,IRON)
            for z in range(57,63):
                if rng.random()<.65:
                    fill(x,5,z,x+1,rng.randint(5,7),z,rng.choice((CRACK,IRON,FIN)))
        for z in range(9,52,7):
            x = 36+side*38
            fill(x,5,z,x+1,rng.randint(6,11),z+1,CRACK)
            fill(x,5,z,x,5,z+6,IRON)


def meltdown():
    # A blast tore through the east hull, radiator headers and vault crown.
    for cx,cy,cz,radius in ((64,11,40,7),(59,17,15,7),(43,21,33,7)):
        for x,z,d in disc(cx,cz,radius+2):
            for y in range(max(5,cy-radius-1),cy+radius+2):
                if get(x,y,z) in (AIR,None,"minecraft:chest"):
                    continue
                delta = math.hypot(d,y-cy)-radius+rng.uniform(-.8,.8)
                if delta < 0:
                    put(x,y,z,AIR)
                elif delta < 1.5:
                    put(x,y,z,rng.choice((CRACK,BLACKSTONE,MAGMA,FIN)))
    fill(61,5,35,61,14,35,IRON)
    for pos,(name,_,_) in list(blocks.items()):
        if name in (WHITE,LIGHT,FIN) and rng.random()<.23:
            put(*pos,rng.choice((CRACK,BLACKSTONE,FIN)))
    # Recessed source blocks with a full stone bed and a solid rim.
    pools = set()
    for x,z,length,dx in ((62,39,31,-.48),(1,31,32,.32),(72,1,27,-.17),(26,40,14,-.3)):
        for i in range(length):
            cx = round(x+dx*i+2*math.sin(i*.5))
            for a,b,d in disc(cx,z+i,rng.choice((1,1,2))):
                if b<=48 and 5<=a<=17:
                    continue
                if abs(a-36)>8 and math.hypot(a-61,b-44)>4 and get(a,5,b)==AIR and get(a,4,b) is not None:
                    pools.add((a,b))
    for x,z in sorted(pools):
        for a,b,d in disc(x,z,2):
            if (a,b) not in pools and get(a,5,b)==AIR:
                put(a,4,b,rng.choice((MAGMA,BLACKSTONE,CRACK,FIN)))
                if rng.random()<.12:
                    put(a,5,b,CRACK)
        put(x,4,z,AIR)
        put(x,3,z,LAVA,{"level":0})
    for x,z in pools:
        assert get(x,2,z)==STONE
        assert all(get(x+i,3,z+j) in (STONE,LAVA) for i,j in ((1,0),(-1,0),(0,1),(0,-1)))


def check():
    assert sum(1 for name, _, _ in blocks.values() if name == "ctcdungeons:dungeon_gate") == 1
    assert not any(name == "minecraft:spawner" for name, _, _ in blocks.values())
    for x in range(DX - 1, DX + 2):
        for z in range(DZ - 1, DZ + 2):
            assert get(x, G, z) == "ctcdungeons:dungeon_portal"
            assert get(x, G + 1, z) in (None, AIR)
    # Require a level, two-block-high route without stepping on magma.
    seen, queue = set(), [(DX, 60)]
    steps = ((1,0),(-1,0),(0,1),(0,-1))
    while queue:
        x,z = queue.pop()
        if (x,z) in seen or get(x,G,z) in (None,AIR,MAGMA):
            continue
        if any(get(x,y,z)!=AIR for y in (G+1,G+2)):
            continue
        seen.add((x,z))
        queue.extend((x+i,z+j) for i,j in steps)
    assert (DX,DZ) in seen
    for (x,y,z),(name,_,_) in blocks.items():
        if name == "minecraft:chest":
            assert get(x,y+1,z)==AIR and any((x+i,z+j) in seen for i,j in steps)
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
        entry = {"pos": [x+PAD, y, z+PAD], "state": index[key]}
        if nbt:
            entry["nbt"] = nbt
        out.append(entry)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_nbt(OUT, {"DataVersion": DATA_VERSION, "size": [SX, SY, SZ], "palette": palette, "blocks": out,
                    "entities": []})
    print(f"{OUT}: {len(out)} blocks, {len(palette)} states")


def generate():
    ground()
    vault()
    module(11, -1)
    module(61, 1)
    antenna()
    containment()
    meltdown()
    assert sum(name == "minecraft:chest" for name, _, _ in blocks.values()) == 3
    assert all(get(x, y, z) == AIR for x in range(34,39) for y in range(5,8) for z in range(30,74))
    check()


if __name__ == "__main__":
    generate()
    save()
