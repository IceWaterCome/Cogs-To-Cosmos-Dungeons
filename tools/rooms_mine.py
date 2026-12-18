"""Shallow zone: the old mine under the launch site. Rough rock, timber frames, rails, lanterns."""
from dungeon_room import AIR, Room, Style

ZONE = "mine"
LOG = "minecraft:spruce_log"
PLANKS = "minecraft:spruce_planks"
FENCE = "minecraft:spruce_fence"
SLAB = "minecraft:spruce_slab"
STAIRS = "minecraft:spruce_stairs"


class MineStyle(Style):
    solid = "minecraft:cobbled_deepslate"

    def wall(self, room, x, y, z):
        return room.pick({"minecraft:cobbled_deepslate": 5, "minecraft:deepslate": 3, "minecraft:tuff": 3,
                          "minecraft:cobblestone": 2, "minecraft:andesite": 1, "minecraft:mossy_cobblestone": 1}), None

    def floor(self, room, x, z):
        return room.pick({"minecraft:coarse_dirt": 4, "minecraft:gravel": 2, "minecraft:cobblestone": 2,
                          "minecraft:packed_mud": 2, "minecraft:rooted_dirt": 1,
                          "minecraft:cobbled_deepslate": 2}), None

    def ceiling(self, room, x, z):
        return room.pick({"minecraft:deepslate": 4, "minecraft:cobbled_deepslate": 3, "minecraft:tuff": 2,
                          "minecraft:dripstone_block": 1}), None


STYLE = MineStyle()


def rock(room, x, y, z):
    room.put(x, y, z, STYLE.wall(room, x, y, z)[0])


def frame(room, x0, z0, x1, z1, top=None, lamps=True):
    """A timber frame across a gallery: two posts and a beam under the ceiling, lanterns under the beam."""
    top = room.h - 2 if top is None else top
    along_x = z0 == z1
    for x, z in ((x0, z0), (x1, z1)):
        room.pillar(x, z, LOG, {"axis": "y"}, 1, top)
    if along_x:
        for x in range(x0, x1 + 1):
            room.put(x, top, z0, LOG, {"axis": "x"})
    else:
        for z in range(z0, z1 + 1):
            room.put(x0, top, z, LOG, {"axis": "z"})
    if lamps:
        mid = ((x0 + x1) // 2, (z0 + z1) // 2)
        room.lantern(mid[0], top - 1, mid[1])


def rails(room, cells, shape):
    for x, z in cells:
        if room.free(x, 1, z) and not room.door_zone(x, 1, z, depth=1):
            room.put(x, 1, z, "minecraft:rail", {"shape": shape})


def boulder(room, cx, cz, radius, height, ores=0):
    """A lump of rock; ores replace some of its surface blocks."""
    surface = []
    for x in range(cx - radius, cx + radius + 1):
        for z in range(cz - radius, cz + radius + 1):
            r = ((x - cx) ** 2 + (z - cz) ** 2) ** 0.5
            if r > radius + 0.3:
                continue
            top = max(1, round(height * (1 - (r / (radius + 1)) ** 2)) + room.rng.randint(0, 1))
            for y in range(1, top + 1):
                rock(room, x, y, z)
                if room.get(x, y, z) != AIR:
                    surface.append((x, y, z))
    room.rng.shuffle(surface)
    placed = 0
    for x, y, z in surface:
        if placed >= ores:
            break
        exposed = any(room.free(x + dx, y + dy, z + dz) for dx, dy, dz in
                      ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0)))
        if exposed and room.interior(x, y, z) and not room.door_zone(x, y, z):
            room.ore(x, y, z)
            placed += 1
    return placed


def cobwebs(room, count):
    for _ in range(count * 10):
        if count <= 0:
            break
        x, z = room.rng.randint(1, room.w - 2), room.rng.randint(1, room.d - 2)
        y = room.h - 2
        if room.free(x, y, z) and not room.door_zone(x, y, z):
            room.put(x, y, z, "minecraft:cobweb")
            count -= 1


def start():
    room = Room("start", STYLE, 20, 8, 20, "start")
    for x0, z0, x1, z1 in ((3, 5, 16, 5), (3, 14, 16, 14)):
        frame(room, x0, z0, x1, z1)
    room.crates(2, 2, 3, 2, 2)
    room.crates(15, 15, 3, 3, 2)
    room.put(16, 1, 3, "minecraft:crafting_table")
    room.put(17, 1, 3, "minecraft:barrel", {"facing": "up"})
    room.put(3, 1, 16, "minecraft:campfire", {"lit": "false"})
    room.put(4, 1, 17, SLAB)
    room.put(2, 1, 17, SLAB)
    rails(room, [(x, 10) for x in range(12, 18)], "east_west")
    room.put(18, 1, 10, "minecraft:cobblestone_wall")
    room.chest(17, 1, 2, "south")
    room.spawn(10, 9)
    room.exit(3, 3)
    return room


def crossing():
    """Two galleries cross under a timbered junction; rock pockets in the corners."""
    room = Room("crossing", STYLE, 32, 9, 32, "combat")
    for cx, cz in ((6, 6), (25, 6), (6, 25), (25, 25)):
        boulder(room, cx, cz, 5, 6)
    for i in (9, 22):
        frame(room, i, 10, i, 21)
        frame(room, 10, i, 21, i)
    rails(room, [(x, 16) for x in range(1, 31)], "east_west")
    rails(room, [(16, z) for z in range(1, 31) if z != 16], "north_south")
    room.put(16, 1, 16, "minecraft:rail", {"shape": "east_west"})
    room.crates(11, 11, 2, 2, 2)
    room.crates(19, 19, 2, 2, 2)
    room.put(20, 1, 12, "ctcdungeons:rusty_hand_crank", {"facing": "up"})
    cobwebs(room, 8)
    for x, z in ((12, 14), (19, 14), (12, 18), (19, 18), (14, 12), (18, 21), (14, 21), (17, 8), (12, 24), (13, 5),
                 (26, 16), (5, 15)):
        room.mob(x, z)
    room.chest(12, 1, 20, "east")
    return room


def collapsed_shaft():
    """A tall shaft whose roof came down: a rubble heap in the middle, a timber gallery around the walls above."""
    room = Room("collapsed_shaft", STYLE, 38, 14, 38, "combat")
    c = 19
    for x in range(8, 30):
        for z in range(8, 30):
            r = ((x - c + 0.5) ** 2 + (z - c + 0.5) ** 2) ** 0.5
            top = round(7 - r * 0.62 + room.rng.uniform(-0.6, 0.6))
            for y in range(1, top + 1):
                room.put(x, y, z, room.pick({"minecraft:gravel": 3, "minecraft:cobblestone": 3, "minecraft:tuff": 2,
                                             "minecraft:cobbled_deepslate": 2, "minecraft:dirt": 1}))
    # Broken beams sticking out of the heap
    for x, y, z, axis in ((16, 6, 18, "x"), (17, 6, 18, "x"), (21, 5, 22, "z"), (21, 5, 23, "z"), (13, 3, 24, "x")):
        room.put(x, y, z, LOG, {"axis": axis})
    # Gallery at y = 7 along all four walls, three wide, on posts
    level = 7
    for x in range(1, 37):
        for z in range(1, 37):
            if (x <= 3 or x >= 34 or z <= 3 or z >= 34) and room.get(x, level, z) == AIR:
                room.put(x, level, z, PLANKS)
    for x in range(4, 34):
        for z in (4, 33):
            if x % 3 == 0:
                room.put(x, level + 1, z, FENCE)
    for z in range(4, 34):
        for x in (4, 33):
            if z % 3 == 0:
                room.put(x, level + 1, z, FENCE)
    for x, z in ((4, 4), (4, 33), (33, 4), (33, 33), (4, 12), (33, 25), (12, 4), (25, 33)):
        room.pillar(x, z, LOG, {"axis": "y"}, 1, level - 1)
    # Stairs up to the gallery in two corners, along the walls, through holes in its floor
    for i in range(level):
        room.put(5 + i, 1 + i, 2, STAIRS, {"facing": "east"})
        room.put(32 - i, 1 + i, 35, STAIRS, {"facing": "west"})
        for y in range(1, 1 + i):
            room.put(5 + i, y, 2, PLANKS)
            room.put(32 - i, y, 35, PLANKS)
    for i in range(level - 1):
        room.set(5 + i, level, 2, AIR)
        room.set(32 - i, level, 35, AIR)
    for x, z in ((8, 2), (30, 35), (2, 30), (35, 8)):
        room.chain_lamp(x, z, 2)
    for x, z in ((9, 9), (28, 28)):
        room.chain_lamp(x, z, 3)
    cobwebs(room, 12)
    for x, z in ((7, 10), (30, 10), (7, 27), (30, 28), (12, 31), (25, 6), (10, 18), (28, 20)):
        room.mob(x, z)
    for x, z in ((2, 6), (35, 31), (6, 35), (31, 2)):
        room.mob(x, z, level + 1)
    room.mob(19, 19, room_top(room, 19, 19) + 1)
    room.chest(2, level + 1, 2, "south")
    return room


def room_top(room, x, z):
    y = 1
    while room.get(x, y, z) != AIR:
        y += 1
    return y - 1


def waterwheel():
    """An underground stream drives a broken timber wheel; a footbridge crosses it."""
    room = Room("waterwheel", STYLE, 34, 12, 30, "combat")
    channel = (8, 9)
    for x in range(1, 33):
        for z in channel:
            room.set(x, 0, z, "minecraft:water")
    # Banks of rock along the stream ends
    for x in list(range(1, 4)) + list(range(30, 33)):
        for z in range(6, 11):
            for y in range(1, 4):
                if room.rng.random() < 0.7:
                    rock(room, x, y, z)
    # The wheel: a ring of stripped logs and planks around a rusty axle across the stream
    cx, cy = 22, 5
    for x in range(cx - 4, cx + 5):
        for y in range(1, 10):
            r = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if 3.5 <= r <= 4.4:
                room.put(x, y, 8, "minecraft:stripped_spruce_log", {"axis": "z"})
                room.put(x, y, 9, PLANKS)
            elif r < 3.5 and (x == cx or y == cy):
                room.put(x, y, 8, "minecraft:stripped_spruce_wood", {"axis": "z"})
    for z in range(5, 13):
        room.put(cx, cy, z, "ctcdungeons:rusty_shaft", {"axis": "z"})
    for z in (5, 12):
        room.pillar(cx, z, LOG, {"axis": "y"}, 1, cy - 1)
    room.put(cx, cy, 13, "ctcdungeons:rusty_gearbox", {"axis": "z"})
    room.put(cx, cy, 14, "ctcdungeons:rusty_large_cogwheel", {"axis": "z"})
    # Footbridge
    for x in range(8, 12):
        for z in range(7, 11):
            room.put(x, 1, z, SLAB, {"type": "bottom"})
    for z in range(7, 11):
        room.put(7, 1, z, FENCE)
        room.put(12, 1, z, FENCE)
    for x0 in (4, 28):
        frame(room, x0, 3, x0, 26)
    room.crates(26, 21, 3, 3, 3)
    room.crates(3, 2, 3, 2, 2)
    cobwebs(room, 6)
    for x, z in ((5, 5), (14, 6), (28, 6), (6, 18), (15, 19), (27, 18), (19, 24), (9, 25), (30, 24), (14, 3), (24, 3),
                 (10, 21)):
        room.mob(x, z)
    room.chest(31, 1, 2, "south")
    return room


def cart_depot():
    """Where the ore carts were loaded: parallel tracks, a loading platform and a winch."""
    room = Room("cart_depot", STYLE, 28, 9, 36, "combat")
    for x in (6, 10, 21):
        rails(room, [(x, z) for z in range(2, 34)], "north_south")
        room.put(x, 1, 1, "minecraft:cobblestone_wall")
    # Loading platform along the east side
    for x in range(14, 19):
        for z in range(4, 14):
            room.put(x, 1, z, PLANKS)
            if x == 14 and z % 2 == 0:
                room.put(x, 2, z, SLAB)
    for z in range(4, 14, 3):
        room.put(18, 2, z, FENCE)
    room.put(16, 2, 6, "ctcdungeons:rusty_hand_crank", {"facing": "up"})
    room.put(16, 2, 10, "ctcdungeons:rusty_gearbox", {"axis": "y"})
    for y in range(3, 7):
        room.put(16, y, 10, "minecraft:chain", {"axis": "y"})
    room.crates(23, 24, 3, 6, 3)
    room.crates(2, 28, 2, 5, 2)
    for z in (8, 18, 28):
        frame(room, 2, z, 25, z)
    cobwebs(room, 6)
    for x, z in ((8, 6), (8, 15), (8, 24), (12, 31), (4, 10), (4, 20), (19, 18), (24, 9), (24, 18), (16, 26),
                 (19, 32), (13, 20)):
        room.mob(x, z)
    room.chest(17, 2, 12, "west")
    return room


def ore_vein():
    """A rich seam: rock walls and pillars full of exposed ore."""
    room = Room("ore_vein", STYLE, 32, 10, 32, "ore")
    for cx, cz, r, h in ((7, 7, 4, 8), (24, 8, 5, 8), (8, 24, 5, 7), (24, 24, 4, 8), (16, 16, 3, 7)):
        boulder(room, cx, cz, r, h, ores=10)
    for x, z in ((12, 4), (27, 15), (4, 17), (19, 28)):
        boulder(room, x, z, 2, 4, ores=4)
    room.put(14, 1, 9, "minecraft:spruce_slab")
    room.scatter("minecraft:cobblestone_wall", 4)
    for x0 in (11, 20):
        frame(room, x0, 1, x0, 30, lamps=False)
    for x, z in ((11, 8), (20, 23), (11, 23), (20, 8)):
        room.chain_lamp(x, z, 2)
    for x, z in ((14, 11), (18, 21), (5, 15), (27, 18), (15, 27), (16, 5)):
        room.mob(x, z)
    room.chest(13, 1, 13, "south")
    return room


def ore_mound():
    """A hill of ore-bearing rock left standing in a quarried hall, cut into terraces."""
    room = Room("ore_mound", STYLE, 36, 13, 36, "ore")
    c = 18
    for x in range(6, 30):
        for z in range(6, 30):
            r = max(abs(x - c + 0.5), abs(z - c + 0.5))
            top = 0 if r > 11 else 2 if r > 8 else 4 if r > 5 else 6 if r > 2 else 8
            for y in range(1, top + 1):
                rock(room, x, y, z)
    surface = []
    for (x, y, z), (name, _, _) in list(room.blocks.items()):
        if name != AIR and 1 <= y <= 8 and 6 <= x <= 29 and 6 <= z <= 29 and \
                any(room.free(x + dx, y, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            surface.append((x, y, z))
    room.rng.shuffle(surface)
    for x, y, z in surface[:34]:
        room.ore(x, y, z)
    # Ramps up the terraces on the south side
    for i, y in enumerate((1, 2, 3, 4, 5, 6, 7)):
        z = 30 - i
        room.put(17, y, z, STAIRS, {"facing": "north"})
        room.put(18, y, z, STAIRS, {"facing": "north"})
    for x, z in ((4, 4), (31, 4), (4, 31), (31, 31)):
        room.pillar(x, z, LOG, {"axis": "y"})
        room.lantern(x + (1 if x < 18 else -1), room.h - 3, z, hanging=True)
    rails(room, [(x, 3) for x in range(5, 31)], "east_west")
    cobwebs(room, 6)
    for x, z in ((3, 10), (32, 26), (10, 32), (26, 3), (18, room.d - 5), (9, 18)):
        room.mob(x, z)
    room.mob(18, 18, 9)
    room.chest(32, 1, 32, "north")
    return room


def foreman_office():
    """The foreman's office: a timber hut inside the hall, the pay chest in its back room."""
    room = Room("foreman_office", STYLE, 22, 8, 22, "treasure")
    x0, z0, x1, z1 = 5, 5, 16, 14
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            edge = x in (x0, x1) or z in (z0, z1)
            for y in range(1, 5):
                if edge:
                    room.put(x, y, z, LOG if (x in (x0, x1) and z in (z0, z1)) else PLANKS,
                             {"axis": "y"} if (x in (x0, x1) and z in (z0, z1)) else None)
            room.put(x, 5, z, SLAB, {"type": "bottom"})
    for y in (1, 2):
        room.set(10, y, z1, AIR)
        room.set(11, y, z1, AIR)
    for x in range(x0 + 1, x1):
        if x % 3 == 0:
            room.put(x, 2, z0, "minecraft:glass_pane")
    # Inner wall to the back room, with a gap
    for x in range(x0 + 1, x1):
        for y in range(1, 5):
            if x not in (13,) or y > 2:
                room.put(x, y, 9, PLANKS)
    room.put(7, 1, 12, "minecraft:cartography_table")
    room.put(8, 1, 12, "minecraft:spruce_stairs", {"facing": "west"})
    room.put(10, 1, 13, "minecraft:bookshelf")
    room.put(9, 1, 13, "minecraft:bookshelf")
    room.put(14, 1, 13, "minecraft:barrel", {"facing": "up"})
    room.lantern(10, 4, 11)
    room.lantern(10, 4, 7)
    room.chest(7, 1, 6, "south", treasure=True)
    room.chest(14, 1, 6, "south", treasure=True)
    room.chest(15, 1, 12, "west")
    room.crates(2, 17, 3, 3, 2)
    room.crates(17, 2, 3, 2, 2)
    cobwebs(room, 4)
    for x, z in ((3, 3), (18, 18), (3, 11), (18, 9), (10, 18)):
        room.mob(x, z)
    room.mob(11, 7)
    return room


def powder_store():
    """A blast-proof store at the end of a gallery: stone walls, barrels, and what the miners left."""
    room = Room("powder_store", STYLE, 20, 8, 24, "treasure")
    for x in range(4, 16):
        for y in range(1, 4):
            if not 9 <= x <= 10 or y == 3:
                room.put(x, y, 16, "minecraft:stone_bricks")
    for z in range(17, 23):
        for x in (4, 15):
            for y in range(1, 4):
                room.put(x, y, z, "minecraft:stone_bricks")
    for x in range(4, 16):
        room.put(x, 4, 16, "minecraft:stone_brick_slab")
    for x in range(5, 15):
        for z in range(18, 23):
            if x in (5, 14) or z == 22:
                room.put(x, 1, z, "minecraft:barrel", {"facing": "up"})
                if room.rng.random() < 0.5:
                    room.put(x, 2, z, "minecraft:barrel", {"facing": "up"})
    room.chest(8, 1, 21, "north", treasure=True)
    room.chest(11, 1, 21, "north", treasure=True)
    room.lantern(9, 6, 19)
    frame(room, 2, 6, 17, 6)
    room.crates(14, 2, 3, 3, 2)
    rails(room, [(x, 10) for x in range(2, 18)], "east_west")
    for x, z in ((4, 4), (15, 12), (3, 13), (16, 3), (9, 7)):
        room.mob(x, z)
    room.chest(2, 1, 2, "east")
    return room


def rooms():
    return [start(), crossing(), collapsed_shaft(), waterwheel(), cart_depot(), ore_vein(), ore_mound(),
            foreman_office(), powder_store()]
