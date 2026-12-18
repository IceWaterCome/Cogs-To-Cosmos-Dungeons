"""Middle zone: the brass foundry. Dark tiles and brass, iron floor plates, presses, tanks, pipes and slag."""
from dungeon_room import AIR, Room, Style

ZONE = "foundry"
BRASS = "createdeco:brass_sheet_metal"
IRON = "createdeco:industrial_iron_sheet_metal"
CATWALK = "createdeco:industrial_iron_catwalk"
CATWALK_STAIRS = "createdeco:industrial_iron_catwalk_stairs"
RAILING = "createdeco:industrial_iron_catwalk_railing"
SUPPORT = "createdeco:industrial_iron_support"
BARS = "createdeco:industrial_iron_bars"
TILES = "minecraft:deepslate_tiles"
LIGHT = "minecraft:ochre_froglight"


class FoundryStyle(Style):
    solid = "minecraft:polished_blackstone_bricks"

    def wall(self, room, x, y, z):
        along = x if z in (0, room.d - 1) else z
        if along % 6 == 3 and 0 < along < (room.w if z in (0, room.d - 1) else room.d) - 1:
            return BRASS, {"axis": "y"}
        if y == 1:
            return "minecraft:polished_blackstone_bricks", None
        if y == room.h - 2:
            return "minecraft:polished_blackstone", None
        return room.pick({TILES: 6, "minecraft:cracked_deepslate_tiles": 1, "minecraft:deepslate_bricks": 1}), None

    def floor(self, room, x, z):
        if x % 6 == 3 or z % 6 == 3:
            return "minecraft:polished_blackstone", None
        return IRON, {"axis": "y"}

    def ceiling(self, room, x, z):
        if x % 6 == 3 and z % 6 == 3:
            return LIGHT, None
        if x % 6 == 3 or z % 6 == 3:
            return IRON, {"axis": "x" if z % 6 == 3 else "z"}
        return TILES, None


STYLE = FoundryStyle()


def press(room, x, z, base=2):
    """A rusty press over a basin on a brass plinth."""
    for y in range(1, base + 1):
        room.put(x, y, z, BRASS, {"axis": "y"})
    room.put(x, base + 1, z, "ctcdungeons:rusty_basin")
    room.put(x, base + 3, z, "ctcdungeons:rusty_press")
    for y in range(base + 4, room.h - 1):
        room.put(x, y, z, "ctcdungeons:rusty_shaft", {"axis": "y"})


def crucible(room, cx, cz):
    """A slag pit: magma in the floor, behind a low rim. Stepping in hurts."""
    for x in range(cx - 2, cx + 3):
        for z in range(cz - 2, cz + 3):
            edge = abs(x - cx) == 2 or abs(z - cz) == 2
            if edge:
                room.put(x, 1, z, "minecraft:polished_blackstone_brick_wall")
            else:
                room.set(x, 0, z, "minecraft:magma_block")


def gantry(room, z, y):
    """A crane rail of iron supports across the hall, with a hook on a chain."""
    for x in range(1, room.w - 1):
        room.put(x, y, z, SUPPORT, {"facing": "east"})
    hook = room.w // 2 + 3
    for yy in range(y - 1, y - 4, -1):
        room.put(hook, yy, z, "minecraft:chain", {"axis": "y"})
    room.put(hook, y - 4, z, "minecraft:lantern", {"hanging": "true"})


def press_hall():
    """Two rows of presses down a long hall, a crane rail over them."""
    room = Room("press_hall", STYLE, 40, 12, 40, "combat")
    for x in (8, 14, 25, 31):
        for z in (9, 15, 24, 30):
            press(room, x, z)
            room.put(x + 1, 1, z, "ctcdungeons:rusty_gearbox", {"axis": "x"})
    crucible(room, 20, 6)
    crucible(room, 20, 33)
    gantry(room, 12, 9)
    gantry(room, 27, 9)
    room.pipe([(1, 8, 3), (38, 8, 3)])
    room.pipe([(1, 8, 36), (38, 8, 36)])
    for x, z in ((3, 3), (36, 36), (3, 36), (36, 3)):
        room.tank(x - 1, z - 1, 2, 3)
    for x, z in ((11, 12), (28, 12), (11, 27), (28, 27), (5, 12), (34, 27), (20, 12), (20, 27), (16, 20), (23, 20),
                 (6, 30), (33, 9), (11, 35), (28, 4)):
        room.mob(x, z)
    room.chest(37, 1, 20, "west")
    return room


def pipe_gallery():
    """Pipes and tanks crowd a pumping hall; paths wind between the tank clusters."""
    room = Room("pipe_gallery", STYLE, 32, 10, 32, "combat")
    for x, z in ((5, 5), (23, 5), (5, 23), (23, 23)):
        room.tank(x, z, 3, 5)
        room.put(x + 1, 6, z + 1, "ctcdungeons:rusty_pump", {"facing": "up"})
        room.pipe([(x + 1, 7, z + 1), (x + 1, 7, 16), (15, 7, 16)])
    room.tank(14, 14, 3, 3)
    for z in (2, 29):
        room.pipe([(1, 3, z), (30, 3, z)])
        room.pipe([(1, 6, z), (30, 6, z)])
    for x in (2, 29):
        room.pipe([(x, 4, 1), (x, 4, 30)])
    for x, z in ((10, 10), (21, 21), (10, 21), (21, 10)):
        room.put(x, 1, z, "ctcdungeons:rusty_steam_engine", {"facing": "up"})
        room.put(x, 2, z, "ctcdungeons:rusty_large_cogwheel", {"axis": "y"})
    for x, z in ((9, 4), (21, 4), (4, 10), (27, 10), (4, 21), (27, 21), (10, 27), (21, 27), (12, 16), (19, 16),
                 (16, 10), (16, 22), (9, 9)):
        room.mob(x, z)
    room.chest(13, 1, 18, "east")
    return room


def crane_bridge():
    """A casting hall crossed by a catwalk bridge; slag pits below, mobs on both levels."""
    room = Room("crane_bridge", STYLE, 40, 14, 36, "combat")
    level = 7
    # Bridge across the middle (along x), from wall to wall, four wide
    for x in range(1, 39):
        for z in range(16, 20):
            room.put(x, level, z, CATWALK)
        if not 6 <= x <= 12:
            room.put(x, level + 1, 16, RAILING, {"north": "true"})
        if not 27 <= x <= 33:
            room.put(x, level + 1, 19, RAILING, {"south": "true"})
    for x in range(4, 39, 7):
        for z in (16, 19):
            room.pillar(x, z, IRON, {"axis": "y"}, 1, level - 1)
    # Catwalk stairs up from the floor on the north and south sides, by the walls
    for i in range(level - 1):
        room.put(6 + i, 1 + i, 15, CATWALK_STAIRS, {"facing": "east"})
        room.put(33 - i, 1 + i, 20, CATWALK_STAIRS, {"facing": "west"})
    crucible(room, 10, 7)
    crucible(room, 29, 28)
    crucible(room, 29, 7)
    # Moulds along the walls
    for x in range(4, 37, 4):
        for z in (2, 33):
            room.put(x, 1, z, "minecraft:cauldron")
            room.put(x + 1, 1, z, "minecraft:polished_blackstone_slab")
    gantry(room, 10, 12)
    gantry(room, 26, 12)
    for x, z in ((5, 26), (16, 6), (22, 29), (34, 14), (14, 27), (24, 9), (3, 9), (36, 31), (20, 23)):
        room.mob(x, z)
    for x, z in ((8, 17), (16, 18), (24, 17), (31, 18)):
        room.mob(x, z, level + 1)
    room.chest(37, level + 1, 18, "west")
    return room


def boiler_room():
    """Two great boilers with their engines and gears, coal heaped against the walls."""
    room = Room("boiler_room", STYLE, 32, 12, 32, "combat")
    for x0 in (6, 21):
        room.tank(x0, 9, 4, 6)
        room.tank(x0, 19, 4, 6)
        for z in range(13, 19):
            room.put(x0 + 1, 3, z, "ctcdungeons:rusty_pipe",
                     {"north": "true", "south": "true", "east": "false", "west": "false", "up": "false",
                      "down": "false"})
        room.put(x0 + 2, 1, 15, "minecraft:furnace", {"facing": "east" if x0 > 10 else "west"})
        room.put(x0 + 2, 1, 16, "minecraft:blast_furnace", {"facing": "east" if x0 > 10 else "west"})
        for z in (11, 21):
            room.put(x0 + 1, 7, z, "ctcdungeons:rusty_steam_engine", {"facing": "up"})
            room.put(x0 + 2, 7, z, "ctcdungeons:rusty_large_cogwheel", {"axis": "y"})
    for x in range(10, 21):
        room.put(x, 9, 16, "ctcdungeons:rusty_shaft", {"axis": "x"})
    room.put(15, 9, 16, "ctcdungeons:rusty_gearbox", {"axis": "x"})
    for y in range(1, 9):
        room.put(15, y, 16, "ctcdungeons:rusty_shaft", {"axis": "y"})
    for x, z in ((2, 2), (29, 2), (2, 29), (29, 29)):
        for dx in range(-1, 2):
            for dz in range(-1, 2):
                for y in range(1, 3 - abs(dx) - abs(dz) + 1):
                    room.put(x + dx, y, z + dz, room.pick({"minecraft:blackstone": 3, "minecraft:basalt": 1}))
    room.pipe([(1, 9, 5), (30, 9, 5)])
    room.pipe([(1, 9, 26), (30, 9, 26)])
    for x, z in ((4, 8), (27, 8), (4, 23), (27, 23), (15, 5), (15, 26), (12, 12), (19, 20), (12, 20), (19, 12),
                 (8, 16), (24, 16)):
        room.mob(x, z)
    room.chest(15, 1, 2, "south")
    return room


def ore_sorting():
    """Ore came down chutes into brass bins; some of it is still there."""
    room = Room("ore_sorting", STYLE, 32, 10, 32, "ore")
    bins = ((4, 4), (11, 4), (19, 4), (24, 4), (4, 23), (11, 23), (19, 23), (24, 23))
    for x0, z0 in bins:
        for x in range(x0, x0 + 4):
            for z in range(z0, z0 + 5):
                edge = x in (x0, x0 + 3) or z in (z0, z0 + 4)
                if edge:
                    room.put(x, 1, z, BRASS, {"axis": "y"})
                    room.put(x, 2, z, "createdeco:brass_bars" if z == z0 + 4 or z == z0 else BRASS,
                             {"axis": "y"} if not (z == z0 + 4 or z == z0) else None)
                else:
                    room.ore(x, 1, z)
                    if room.rng.random() < 0.15:
                        room.ore(x, 2, z)
        room.pipe([(x0 + 1, room.h - 2, z0 + 2), (x0 + 1, 4, z0 + 2)])
    for x in range(1, 31):
        room.put(x, 6, 16, SUPPORT, {"facing": "east"})
    for x, z in ((8, 13), (23, 18), (15, 12), (16, 20), (3, 16), (28, 16)):
        room.mob(x, z)
    room.chest(15, 1, 10, "south")
    return room


def slag_heap():
    """Heaps of slag and spoil, with ore the furnaces never got."""
    room = Room("slag_heap", STYLE, 28, 12, 28, "ore")
    for cx, cz, r, h in ((7, 7, 5, 6), (20, 8, 4, 5), (8, 20, 4, 6), (20, 20, 5, 7)):
        surface = []
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                d = ((x - cx) ** 2 + (z - cz) ** 2) ** 0.5
                top = round(h - d * h / (r + 1)) + room.rng.randint(0, 1)
                for y in range(1, top + 1):
                    if room.put(x, y, z, room.pick({"minecraft:blackstone": 4, "minecraft:basalt": 2,
                                                    "minecraft:magma_block": 1, "minecraft:gravel": 2,
                                                    "minecraft:tuff": 1}, )):
                        surface.append((x, y, z))
        room.rng.shuffle(surface)
        count = 0
        for x, y, z in surface:
            if count >= 9:
                break
            if any(room.free(x + dx, y + dy, z + dz) for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1),
                                                                         (0, 1, 0))):
                room.ore(x, y, z)
                count += 1
    room.pipe([(1, 8, 14), (26, 8, 14)])
    for x in (4, 23):
        room.put(x, 7, 14, "ctcdungeons:rusty_pump", {"facing": "down"})
    for x, z in ((14, 3), (14, 24), (3, 14), (24, 14), (14, 14), (11, 11)):
        room.mob(x, z)
    room.chest(13, 1, 13, "south")
    return room


def strongroom():
    """The foundry's strongroom: a brass-plated chamber behind bars, the payroll inside."""
    room = Room("strongroom", STYLE, 24, 9, 24, "treasure")
    x0, z0, x1, z1 = 6, 6, 17, 13
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in range(1, 6):
                edge = x in (x0, x1) or z in (z0, z1)
                if edge:
                    gate = z == z1 and 10 <= x <= 13 and y <= 3
                    bars = z == z1 and 9 <= x <= 14 and y <= 4 and not gate
                    room.put(x, y, z, AIR if gate else BARS if bars else BRASS, None if gate or bars else {"axis": "y"})
            room.put(x, 6, z, IRON, {"axis": "y"})
    room.put(8, 1, 7, "createdeco:gold_coinstack")
    room.put(15, 1, 7, "createdeco:brass_coinstack")
    room.put(9, 1, 7, "minecraft:barrel", {"facing": "up"})
    room.chest(11, 1, 7, "south", treasure=True)
    room.chest(12, 1, 7, "south", treasure=True)
    room.lantern(11, 5, 10)
    room.chest(2, 1, 20, "east")
    room.chest(21, 1, 3, "west")
    for x, z in ((3, 3), (20, 20), (5, 17), (18, 17), (12, 19)):
        room.mob(x, z)
    room.mob(8, 11)
    return room


def pattern_store():
    """Racks of casting patterns and the foreman's cabinet."""
    room = Room("pattern_store", STYLE, 24, 9, 28, "treasure")
    for x in (4, 8, 15, 19):
        for z in range(4, 24):
            if 11 <= z <= 16:
                continue
            for y in (1, 3, 5):
                room.put(x, y, z, "minecraft:dark_oak_slab", {"type": "top" if y > 1 else "bottom"})
            room.put(x, 2, z, room.pick({"minecraft:barrel": 2, AIR: 3}))
    room.chest(11, 1, 25, "north", treasure=True)
    room.chest(12, 1, 25, "north", treasure=True)
    room.put(10, 1, 25, "createdeco:copper_coinstack")
    room.put(13, 1, 25, "minecraft:lectern", {"facing": "north"})
    room.chest(2, 1, 2, "south")
    for x, z in ((6, 6), (17, 21), (11, 13), (6, 20), (17, 6)):
        room.mob(x, z)
    return room


def rooms():
    return [press_hall(), pipe_gallery(), crane_bridge(), boiler_room(), ore_sorting(), slag_heap(), strongroom(),
            pattern_store()]
