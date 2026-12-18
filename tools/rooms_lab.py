"""Deep zone: the launch research institute, in the white and red of the Meridian works above. Clean panels, glass
cells, fuel tanks, control desks, and at the bottom the launch silo with the wreck of a test rocket (the boss room)."""
import math

from dungeon_room import AIR, Room, Style

ZONE = "lab"
QUARTZ = "minecraft:smooth_quartz"
WHITE = "minecraft:white_concrete"
RED = "minecraft:red_terracotta"
GREY = "minecraft:light_gray_concrete"
IRON = "createdeco:industrial_iron_sheet_metal"
WINDOW = "createdeco:industrial_iron_window_pane"
CATWALK = "createdeco:industrial_iron_catwalk"
CATWALK_STAIRS = "createdeco:industrial_iron_catwalk_stairs"
RAILING = "createdeco:industrial_iron_catwalk_railing"
LIGHT = "minecraft:sea_lantern"
DESK = "minecraft:polished_andesite_slab"


class LabStyle(Style):
    solid = QUARTZ

    def wall(self, room, x, y, z):
        along = x if z in (0, room.d - 1) else z
        length = room.w if z in (0, room.d - 1) else room.d
        if along % 8 == 4 and 0 < along < length - 1:
            return IRON, {"axis": "y"}
        if y == 1:
            return GREY, None
        if y == 3:
            return RED, None
        if y == room.h - 2:
            return "minecraft:smooth_stone", None
        return (WHITE if (along // 4) % 2 else QUARTZ), None

    def floor(self, room, x, z):
        if x % 5 == 0 or z % 5 == 0:
            return GREY, None
        return "minecraft:polished_andesite", None

    def ceiling(self, room, x, z):
        if x % 6 == 3 and z % 6 == 3:
            return LIGHT, None
        return "minecraft:smooth_stone", None


STYLE = LabStyle()


def decal(room, x, y, z, facing, kind="warning"):
    room.put(x, y, z, "createdeco:decal_" + kind, {"face": "wall", "facing": facing})


def fuel_tank(room, x0, z0, height=5):
    room.tank(x0, z0, 2, height)
    for x in range(x0 - 1, x0 + 3):
        for z in range(z0 - 1, z0 + 3):
            if x in (x0 - 1, x0 + 2) or z in (z0 - 1, z0 + 2):
                room.put(x, 1, z, "minecraft:red_terracotta")


def fuel_depot():
    """Rows of fuel tanks on red pads, filler pipes over them, hazard signs on the walls."""
    room = Room("fuel_depot", STYLE, 40, 12, 40, "combat")
    for x in (6, 12, 26, 32):
        for z in (6, 12, 26, 32):
            fuel_tank(room, x, z)
            room.pipe([(x, 6, z), (x, 8, z), (20 if x < 20 else 21, 8, z)])
    room.pipe([(20, 8, 6), (20, 8, 32)])
    room.pipe([(21, 8, 6), (21, 8, 32)])
    for z in (6, 12, 26, 32):
        room.put(20, 9, z, "ctcdungeons:rusty_pump", {"facing": "up"})
    for x, facing in ((1, "east"), (38, "west")):
        for z in (8, 30):
            decal(room, x, 4, z, facing, "fire_diamond")
    for z, facing in ((1, "south"), (38, "north")):
        for x in (8, 30):
            decal(room, x, 4, z, facing, "warning")
    for x, z in ((9, 9), (29, 9), (9, 29), (29, 29), (16, 16), (23, 23), (16, 23), (23, 16), (9, 20), (29, 19),
                 (19, 9), (20, 30), (4, 4), (35, 35)):
        room.mob(x, z)
    room.chest(37, 1, 2, "west")
    return room


def test_cells():
    """A corridor between glass-walled test cells; some cells stand open."""
    room = Room("test_cells", STYLE, 36, 10, 36, "combat")
    for x0 in (2, 25):
        for z0 in (2, 10, 22, 29):
            x1, z1 = x0 + 8, z0 + 4 if z0 in (2, 29) else z0 + 3
            for x in range(x0, x1 + 1):
                for z in range(z0, z1 + 1):
                    inner_edge = (x == x1 and x0 < 10) or (x == x0 and x0 > 10)
                    side_edge = z in (z0, z1)
                    for y in range(1, 5):
                        if inner_edge:
                            door = z == (z0 + z1) // 2 and y <= 2
                            room.put(x, y, z, AIR if door else WINDOW)
                        elif side_edge:
                            room.put(x, y, z, QUARTZ if y != 3 else RED)
                    room.put(x, 5, z, "minecraft:smooth_stone_slab", {"type": "bottom"})
            cx = (x0 + x1) // 2
            room.put(cx, 1, (z0 + z1) // 2, room.pick({"minecraft:cauldron": 1, "minecraft:brewing_stand": 1,
                                                       "minecraft:lectern": 1}))
    for x, z in ((14, 4), (21, 4), (14, 12), (21, 12), (14, 24), (21, 24), (14, 31), (21, 31), (17, 8), (18, 27),
                 (6, 5), (29, 31), (6, 24)):
        room.mob(x, z)
    room.chest(16, 1, 34, "north")
    return room


def control_hall():
    """Tiers of control desks facing a wall of dark screens, an observation gallery behind."""
    room = Room("control_hall", STYLE, 40, 12, 34, "combat")
    # The screen wall on the north side
    for x in range(6, 34):
        for y in range(3, 9):
            if x in (6, 33) or y in (3, 8):
                room.put(x, y, 1, IRON, {"axis": "y"})
            else:
                room.put(x, y, 1, "minecraft:tinted_glass" if (x + y) % 7 else "minecraft:light_blue_stained_glass")
    # Three tiers of desks
    for i, z in enumerate((9, 14, 19)):
        for x in range(5, 35):
            if 17 <= x <= 22:
                continue
            if i:
                room.put(x, i, z + 1, "minecraft:polished_andesite")
            room.put(x, 1 + i, z, DESK, {"type": "top"})
            if x % 3 == 0:
                room.put(x, 2 + i, z, "minecraft:daylight_detector")
    # Gallery at the back
    level = 5
    for x in range(1, 39):
        for z in range(26, 33):
            room.put(x, level, z, CATWALK)
        if not 32 <= x <= 37:
            room.put(x, level + 1, 26, RAILING, {"north": "true"})
    for x in range(4, 37, 8):
        room.pillar(x, 26, IRON, {"axis": "y"}, 1, level - 1)
    for i in range(level - 1):
        room.put(37 - i, 1 + i, 25, CATWALK_STAIRS, {"facing": "west"})
    for x, z in ((8, 6), (31, 6), (12, 12), (27, 12), (8, 17), (31, 17), (19, 12), (20, 22), (4, 22), (35, 22)):
        room.mob(x, z)
    for x, z in ((10, 29), (20, 30), (28, 29)):
        room.mob(x, z, level + 1)
    room.chest(2, level + 1, 31, "east")
    return room


def ring_corridor():
    """A ring corridor around the sealed test chamber; through its windows the core still glows."""
    room = Room("ring_corridor", STYLE, 40, 10, 40, "combat")
    c = 19.5
    for x in range(1, 39):
        for z in range(1, 39):
            r = math.hypot(x - c, z - c)
            for y in range(1, 8):
                if 7.5 <= r < 8.5:
                    window = 2 <= y <= 4 and (round(math.degrees(math.atan2(z - c, x - c))) // 15) % 3 == 0
                    room.put(x, y, z, WINDOW if window else (RED if y == 3 else QUARTZ))
                elif r < 7.5 and y == 1:
                    room.put(x, y, z, "minecraft:polished_deepslate")
            if r < 2.5:
                for y in range(2, 7):
                    room.put(x, y, z, "minecraft:tinted_glass" if r >= 1.5 else LIGHT)
    for a in range(0, 360, 45):
        x = round(c + 12 * math.cos(math.radians(a + 22.5)))
        z = round(c + 12 * math.sin(math.radians(a + 22.5)))
        room.pillar(x, z, IRON, {"axis": "y"})
    for x, z in ((4, 4), (35, 4), (4, 35), (35, 35)):
        room.tank(x - 1, z - 1, 2, 4)
    for x, z in ((19, 6), (6, 19), (32, 20), (20, 32), (9, 9), (30, 9), (9, 30), (30, 30), (12, 26), (27, 13),
                 (13, 13), (26, 27)):
        room.mob(x, z)
    room.chest(2, 1, 9, "east")
    return room


def sample_vault():
    """Sample racks: ore specimens on pedestals behind glass, labelled and forgotten."""
    room = Room("sample_vault", STYLE, 32, 10, 32, "ore")
    for x0 in (4, 12, 20, 26):
        for z in range(4, 28, 3):
            if 13 <= z <= 18:
                continue
            x = x0
            room.put(x, 1, z, "minecraft:polished_andesite")
            room.ore(x, 2, z)
            if room.rng.random() < 0.6:
                room.ore(x, 3, z)
            room.put(x, 4, z, "minecraft:smooth_stone_slab", {"type": "bottom"})
            for dx, dz in ((1, 0), (-1, 0)):
                room.put(x + dx, 2, z + dz, "minecraft:glass_pane")
                room.put(x + dx, 3, z + dz, "minecraft:glass_pane")
    for x, z in ((8, 8), (23, 23), (16, 6), (16, 26), (8, 23), (23, 8)):
        room.mob(x, z)
    room.chest(16, 1, 16, "south")
    return room


def meteor_crater():
    """Where a meteorite came through the roof: a scorched lump of rock and ore, scaffolds around it."""
    room = Room("meteor_crater", STYLE, 34, 12, 34, "ore")
    cx, cz, cy = 17, 17, 3
    surface = []
    for x in range(8, 27):
        for z in range(8, 27):
            for y in range(1, 9):
                r = math.sqrt((x - cx + 0.5) ** 2 + (z - cz + 0.5) ** 2 + ((y - cy) * 1.3) ** 2)
                if r <= 6 + room.rng.uniform(-0.6, 0.4):
                    if room.put(x, y, z, room.pick({"minecraft:blackstone": 4, "minecraft:basalt": 2,
                                                    "minecraft:crying_obsidian": 0.5, "minecraft:magma_block": 1,
                                                    "minecraft:tuff": 1})):
                        surface.append((x, y, z))
    room.rng.shuffle(surface)
    count = 0
    for x, y, z in surface:
        if count >= 26:
            break
        if any(room.free(x + dx, y + dy, z + dz) for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1),
                                                                     (0, 1, 0))):
            room.ore(x, y, z)
            count += 1
    # Scorched, cracked floor around it
    for x in range(4, 30):
        for z in range(4, 30):
            r = math.hypot(x - cx + 0.5, z - cz + 0.5)
            if r < 11 and room.rng.random() < 0.5:
                room.set(x, 0, z, room.pick({"minecraft:blackstone": 2, "minecraft:cracked_deepslate_tiles": 1,
                                             "minecraft:basalt": 1}))
    # Measuring scaffolds
    for x, z in ((6, 6), (27, 6), (6, 27), (27, 27)):
        room.pillar(x, z, "minecraft:scaffolding", None, 1, 6)
        room.put(x, 7, z, "minecraft:lightning_rod")
    room.chest(2, 1, 2, "south")
    for x, z in ((4, 17), (30, 17), (17, 4), (17, 30), (10, 10), (24, 24)):
        room.mob(x, z)
    return room


def archive():
    """Shelves of files and a safe with the institute's most valuable work."""
    room = Room("archive", STYLE, 24, 9, 24, "treasure")
    for x in (4, 8, 15, 19):
        for z in range(3, 21):
            if 9 <= z <= 14:
                continue
            for y in range(1, 5):
                room.put(x, y, z, "minecraft:bookshelf" if (y + z) % 3 else "minecraft:barrel",
                         None if (y + z) % 3 else {"facing": "east" if x < 12 else "west"})
    room.put(11, 1, 20, "minecraft:lectern", {"facing": "north"})
    room.chest(11, 1, 21, "north", treasure=True)
    room.chest(12, 1, 21, "north", treasure=True)
    room.put(10, 1, 21, IRON, {"axis": "y"})
    room.put(13, 1, 21, IRON, {"axis": "y"})
    for x in range(10, 14):
        room.put(x, 2, 21, IRON, {"axis": "x"})
    room.chest(2, 1, 2, "south")
    for x, z in ((6, 6), (17, 17), (11, 7), (6, 18), (17, 5)):
        room.mob(x, z)
    return room


def prototype_bay():
    """An engine prototype on its test stand, the parts it was built from on the racks."""
    room = Room("prototype_bay", STYLE, 28, 12, 28, "treasure")
    cx, cz = 13, 13
    for x in range(cx - 1, cx + 3):
        for z in range(cz - 1, cz + 3):
            room.put(x, 1, z, IRON, {"axis": "y"})
            for y in range(4, 8):
                if (x in (cx - 1, cx + 2)) != (z in (cz - 1, cz + 2)) or y == 4:
                    room.put(x, y, z, "ctcdungeons:rusty_tank")
    for x in (cx, cx + 1):
        for z in (cz, cz + 1):
            room.put(x, 2, z, "minecraft:cauldron")
            room.put(x, 3, z, "minecraft:iron_bars")
    for x, z in ((cx - 2, cz - 2), (cx + 3, cz - 2), (cx - 2, cz + 3), (cx + 3, cz + 3)):
        room.pillar(x, z, "createdeco:industrial_iron_support", {"facing": "up"}, 1, 8)
    for x in range(3, 25, 3):
        for y in (1, 3):
            room.put(x, y, 2, "minecraft:barrel", {"facing": "south"})
            room.put(x, y + 1, 2, DESK, {"type": "bottom"})
    room.chest(22, 1, 24, "north", treasure=True)
    room.chest(5, 1, 24, "north", treasure=True)
    room.chest(24, 1, 13, "west")
    for x, z in ((7, 7), (20, 20), (7, 20), (20, 7), (13, 22)):
        room.mob(x, z)
    return room


def launch_silo():
    """The boss room: a round silo, the burnt-out test rocket in the middle, a gantry ring around it."""
    room = Room("launch_silo", STYLE, 46, 24, 46, "boss", seed="launch_silo")
    c = 22.5
    # Round silo wall inside the box: corners filled
    for x in range(1, 45):
        for z in range(1, 45):
            r = math.hypot(x - c, z - c)
            if r > 21.2:
                for y in range(1, 23):
                    room.put(x, y, z, QUARTZ if y % 6 else RED)
    # Flame trench grates
    for x in range(14, 32):
        for z in (21, 22, 23, 24):
            if abs(x - c) > 4:
                room.set(x, 0, z, "minecraft:magma_block")
    # The wreck: three engine bells on the pad, a fuselage stump, a fallen section
    for ex, ez in ((19, 19), (26, 19), (22, 26)):
        for x in range(ex - 1, ex + 2):
            for z in range(ez - 1, ez + 2):
                room.put(x, 1, z, IRON, {"axis": "y"})
                if (x, z) != (ex, ez):
                    room.put(x, 2, z, "ctcdungeons:rusty_tank")
        room.put(ex, 2, ez, "minecraft:cauldron")
    for x in range(18, 28):
        for z in range(18, 28):
            r = math.hypot(x - c, z - c)
            if 3.6 <= r <= 4.6:
                for y in range(3, 11 + (2 if (x + z) % 3 else 0)):
                    room.put(x, y, z, "ctcdungeons:rusty_tank" if y < 7 else WHITE if y % 4 else RED)
    for i in range(12):
        x, z = 30 + i // 2, 33 - i // 3
        room.put(x, 1, z, WHITE if i % 4 else RED)
        if i % 3 == 0:
            room.put(x, 2, z, WHITE)
    # Gantry ring at y = 10, reached by catwalk stairs
    level = 10
    for x in range(1, 45):
        for z in range(1, 45):
            r = math.hypot(x - c, z - c)
            if 18.2 <= r <= 21.2:
                room.put(x, level, z, CATWALK)
            elif 17.2 <= r < 18.2:
                room.put(x, level + 1, z, "createdeco:industrial_iron_bars")
    for i in range(level - 1):
        x, y = 5 + i, 1 + i
        room.put(x, y, 31, CATWALK_STAIRS, {"facing": "east"})
        room.set(x, level, 31, AIR)
    for a in range(0, 360, 30):
        x = round(c + 19.5 * math.cos(math.radians(a)))
        z = round(c + 19.5 * math.sin(math.radians(a)))
        room.pillar(x, z, "createdeco:industrial_iron_support", {"facing": "up"}, 1, level - 1)
    for a in range(15, 360, 60):
        x = round(c + 20.5 * math.cos(math.radians(a)))
        z = round(c + 20.5 * math.sin(math.radians(a)))
        room.chain_lamp(x, z, 4, LIGHT)
    room.boss(22, 13)
    room.exit(22, 37)
    for x, z in ((12, 12), (33, 12), (12, 33), (33, 32), (8, 22), (37, 23), (22, 8), (15, 30), (30, 15)):
        room.mob(x, z)
    for a in (40, 160, 280):
        room.mob(round(c + 19.6 * math.cos(math.radians(a))), round(c + 19.6 * math.sin(math.radians(a))), level + 1)
    room.chest(20, 1, 40, "north", treasure=True)
    room.chest(25, 1, 40, "north", treasure=True)
    return room


def rooms():
    return [fuel_depot(), test_cells(), control_hall(), ring_corridor(), sample_vault(), meteor_crater(), archive(),
            prototype_bay(), launch_silo()]
