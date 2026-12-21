#!/usr/bin/env python3
"""Rooms of the Moon crash site dungeon (ctcdungeons:crash_site): the inside of the wrecked freighter Halcyon Drift.

Run from the repository root:  python tools/rooms_wreck.py

Three zones, from the breach where the party climbs in to the bridge at the bow:
  hold    - cargo holds: containers, gantries, spilled ore cargo, regolith pouring through torn plating;
  crew    - crew decks: mess hall, bunks, medical bay, hydroponics, the captain's quarters;
  engine  - drive section and bridge: reactor, thruster bells, coolant pumps, and the bridge where the Wreck
            Warden waits (the boss room).

Every room is a deck section that came down tilted: each has a breach where Moon regolith and rock pushed through a
corner of the hull, buckled floor plates and fallen ceiling beams. The ceilings are high because the instance has Moon
gravity: a player jumps several blocks high in there.

Only decoration is used (vanilla, Create Deco, Ad Astra plating and lamps, this mod's rusty look-alikes), never
machines. The builder is dungeon_room.py; the markers are explained in README.md ("Building rooms").
"""
import math
from collections import deque

from dungeon_room import AIR, Room, Style

# Not createdeco:industrial_iron_hull: that is a round, octagonal piece, not a full block
HULL = "ad_astra:iron_plateblock"
SHEET = "createdeco:industrial_iron_sheet_metal"
ZINC = "createdeco:zinc_sheet_metal"
PLATING = "ad_astra:iron_plating"
STEEL = "ad_astra:steel_plating"
PLATE = "ad_astra:iron_plateblock"
PANEL = "ad_astra:iron_panel"
FACTORY = "ad_astra:iron_factory_block"
PILLAR = "ad_astra:iron_pillar"
MARKED = "ad_astra:marked_iron_pillar"
# Not ad_astra:vent: it keeps puffing smoke particles
VENT = "ad_astra:iron_plateblock"
# ad_astra:cable_duct is a pipe block: its shape update casts the world-gen region to a level and fails in templates
DUCT = "createdeco:zinc_sheet_metal"
CATWALK = "createdeco:industrial_iron_catwalk"
RAILING = "createdeco:industrial_iron_catwalk_railing"
BARS = "createdeco:industrial_iron_bars"
WINDOW = "createdeco:industrial_iron_window"
TANK = "ctcdungeons:rusty_tank"
DECK = "ctcdungeons:weathered_deck"
CHAIN = "minecraft:chain"
REGOLITH = "ad_astra:moon_sand"
MOONSTONE = "ad_astra:moon_stone"
MOONCOBBLE = "ad_astra:moon_cobblestone"
BLACK = "minecraft:black_concrete"
YELLOW = "minecraft:yellow_concrete"
WHITE = "minecraft:white_concrete"
LIGHT = "minecraft:light_gray_concrete"
GRAY = "minecraft:gray_concrete"
SOOT = "minecraft:blackstone"
DIRECTIONS = {"north": (0, 0, -1), "east": (1, 0, 0), "south": (0, 0, 1), "west": (-1, 0, 0),
              "up": (0, 1, 0), "down": (0, -1, 0)}
# Mob markers per room; the tier spawns mobs_per_room of them, the markers only spread them out
MOBS = {"hold": 10, "crew": 11, "engine": 12}


class Hull(Style):
    """A deck of the freighter. Ribs every 6 blocks, a coloured stripe and lamps in the zone's colour."""
    solid = PLATING

    def __init__(self, zone):
        self.zone = zone
        self.panel, self.band, self.lamp_color, self.floor_main = {
            "hold": (PLATING, "minecraft:orange_concrete", "orange", PLATE),
            "crew": (LIGHT, "minecraft:light_blue_concrete", "white", PLATING),
            "engine": (STEEL, "minecraft:red_concrete", "red", STEEL),
        }[zone]
        self.lamp = f"ad_astra:{self.lamp_color}_industrial_lamp"
        self.small_lamp = f"ad_astra:small_{self.lamp_color}_industrial_lamp"

    def wall(self, room, x, y, z):
        k = x if z in (0, room.d - 1) else z
        phase = k % 8
        if phase in (0, 1):
            return (MARKED if y == 4 else PILLAR), {"axis": "y"}
        if y <= 2 or y >= room.h - 4:
            return (SHEET if y == 2 else GRAY), None
        if y == 3 or (phase == 2 and y in (4, 5)):
            return self.band, None
        if 6 <= y <= 8 and 3 <= phase <= 6:
            return (BLACK if y == 6 else WINDOW), None
        return (self.panel if phase != 7 else PANEL), None

    def floor(self, room, x, z):
        dx, dz = abs(x - room.w // 2 + .5), abs(z - room.d // 2 + .5)
        radius = max(dx, dz, (dx + dz) / 1.45)
        if 5 <= radius < 6:
            return (self.band if min(dx, dz) > 1 else WHITE), None
        if min(dx, dz) == 2.5:
            return (WHITE if int(max(dx, dz)) % 5 == 0 else SHEET), None
        if min(dx, dz) < 2:
            return PLATING, None
        return (PANEL if x % 8 == 0 or z % 8 == 0 else self.floor_main), None

    def ceiling(self, room, x, z):
        if x % 6 == 1:
            return MARKED, {"axis": "z"}
        return (GRAY if z % 6 in (3, 4) else PLATE), None


def pressure_frames(r):
    """Faceted vaults and illuminated airlock surrounds above the door clearance."""
    for side in range(4):
        span = r.w if side < 2 else r.d

        def place(k, y, inset, block):
            depth = inset if side % 2 == 0 else (r.d if side < 2 else r.w) - 1 - inset
            x, z = (k, depth) if side < 2 else (depth, k)
            r.put(x, y, z, block)

        for k in range(1, span - 1):
            rib = k % 8 in (0, 1)
            for inset in range(1, 6):
                bottom = r.h - 7 + inset
                for y in range(bottom, r.h - 1):
                    place(k, y, inset, SHEET if rib else LIGHT if inset < 4 else GRAY)
                if rib:
                    place(k, bottom - 1, inset, r.style.band if inset == 3 else STEEL)
            offset = abs(k - span // 2 + .5)
            if offset < 5:
                top = 7 - max(0, int(offset) - 2)
                for y in range(top, 9):
                    place(k, y, 1, r.style.band if y == top else SHEET)
                if offset == 4.5:
                    for y in range(1, top):
                        place(k, y, 1, WHITE if y == 3 else STEEL)


def ship_room(zone, name, kind, w, h, d, breach=None):
    """The shell, ceiling lamps, a breach and some wreckage. breach: corner index 0-3, or None for a random one."""
    r = Room(name, Hull(zone), w, h, d, kind)
    st = r.style
    pressure_frames(r)
    # Ceiling lamps on the ribs, hanging a little
    for x in range(1, w - 1):
        if x % 6 != 1:
            continue
        for z in range(4, d - 4, 6):
            if r.rng.random() < .8:
                r.put(x, h - 2, z, st.lamp, {"face": "ceiling", "facing": "north"})
            else:
                # A lamp torn loose, dangling from its cable
                r.fill(x, h - 4, z, x, h - 2, z, CHAIN)
                r.put(x, h - 5, z, st.small_lamp, {"face": "ceiling", "facing": "north"})
    # Wall lamps beside each doorway
    cx, cz = w // 2, d // 2
    for x, z, facing in ((cx - 5, 1, "south"), (cx + 4, 1, "south"), (cx - 5, d - 2, "north"),
                         (cx + 4, d - 2, "north"), (1, cz - 5, "east"), (1, cz + 4, "east"),
                         (w - 2, cz - 5, "west"), (w - 2, cz + 4, "west")):
        r.put(x, 6, z, st.small_lamp, {"face": "wall", "facing": facing})
    breach_corner(r, r.rng.randrange(4) if breach is None else breach)
    buckle(r)
    if name != "reactor_hall":
        beams(r)
    # Bundled overhead service runs and suspended junction boxes.
    for side in (-1, 1):
        x = cx + side * (w // 2 - 5)
        y = h - 6
        r.pipe([(x, y - 2, 3), (x, y, 3), (x, y, d - 4), (x, y - 2, d - 4)])
        for z in range(5, d - 4, 8):
            r.fill(x, y + 1, z, x, h - 2, z, CHAIN)
            r.put(x, y - 1, z, "ctcdungeons:rusty_gearbox")
            r.fill(x, y - 1, z + 1, x - side * 2, y - 1, z + 1, st.band)
    return r


def breach_corner(r, corner):
    """Moon rock and regolith shoved through one corner of the hull: a slope from the ceiling down to the floor."""
    w, h, d = r.w, r.h, r.d
    x0 = 1 if corner in (0, 3) else w - 2
    z0 = 1 if corner in (0, 1) else d - 2
    sx = 1 if x0 == 1 else -1
    sz = 1 if z0 == 1 else -1
    size = min(w, d) // 3
    for i in range(size + 2):
        for k in range(size + 2):
            dist = math.hypot(i, k)
            top = int(h - 2 - dist * (h - 2) / size + r.rng.random() * 1.5)
            x, z = x0 + sx * i, z0 + sz * k
            for y in range(1, max(0, top) + 1):
                deep = top - y
                r.put(x, y, z, MOONSTONE if deep > 2 else MOONCOBBLE if deep > 0 and r.rng.random() < .5 else REGOLITH)
    # Torn plates around the hole
    for i in range(size + 3):
        for x, z in ((x0 + sx * i, z0 + sz * (size + 2)), (x0 + sx * (size + 2), z0 + sz * i)):
            y = int(h - 2 - (size + 2) * (h - 2) / size * .55) + r.rng.randrange(-1, 2)
            if r.free(x, max(1, y), z) and r.rng.random() < .6:
                r.put(x, max(1, y), z, "minecraft:iron_bars")
    # Regolith spilled across the floor
    r.scatter(REGOLITH, w * d // 40, area=(1, 1, w - 2, d - 2))


def buckle(r):
    """Floor plates pushed up into ridges where the deck folded on impact."""
    for _ in range(r.rng.randrange(1, 3)):
        along_x = r.rng.random() < .5
        line = r.rng.randrange(5, (r.d if along_x else r.w) - 5)
        for t in range(2, (r.w if along_x else r.d) - 2):
            if r.rng.random() < .7:
                x, z = (t, line) if along_x else (line, t)
                if r.free(x, 1, z):
                    r.put(x, 1, z, r.pick({"ad_astra:iron_plating_slab": 3, PLATING: 1}))


def beams(r):
    """Ceiling beams come down at a slant: one end on the floor, the other still in the ceiling."""
    for _ in range(r.rng.randrange(1, 3)):
        x = r.rng.randrange(4, r.w - 4)
        z0 = r.rng.randrange(3, r.d - 10)
        length = r.rng.randrange(6, 10)
        rise = (r.h - 3) / length
        for t in range(length):
            # Each step fills the height the beam climbs over it, so the beam reads as one piece
            for y in range(1 + int(rise * t), 1 + max(int(rise * t) + 1, int(rise * (t + 1)))):
                r.put(x, y, z0 + t, MARKED, {"axis": "y"})


def lamp(r, x, y, z):
    r.put(x, y, z, r.style.lamp, {"face": "floor", "facing": "north"})


def container(r, x0, z0, along_x, color, open_end=False, height=4, length=7):
    """A cargo container of concrete with iron ribs, 3 wide."""
    for t in range(length):
        for s in range(3):
            for y in range(1, height + 1):
                x, z = (x0 + t, z0 + s) if along_x else (x0 + s, z0 + t)
                end = t in (0, length - 1)
                if open_end and t == length - 1 and s == 1 and y <= 2:
                    continue
                inner = s == 1 and 1 < y < height and not end
                if inner:
                    continue
                mat = SHEET if end or t % 3 == 0 and y == height else f"minecraft:{color}_concrete"
                r.put(x, y, z, mat)


def crate_stack(r, x0, z0, w, d, tall):
    for x in range(x0, x0 + w):
        for z in range(z0, z0 + d):
            for y in range(1, 1 + r.rng.randint(1, tall)):
                r.put(x, y, z, r.pick({"minecraft:spruce_planks": 2, "minecraft:barrel": 2, FACTORY: 1}))


def gantry(r, z, height):
    """A loading gantry across the room with a hook on a chain."""
    for x in (3, r.w - 4):
        r.fill(x, 1, z, x, height, z, PILLAR, {"axis": "y"})
    r.fill(3, height + 1, z, r.w - 4, height + 1, z, MARKED, {"axis": "x"})
    hook = r.rng.randrange(6, r.w - 6)
    r.fill(hook, height - 3, z, hook, height, z, CHAIN)
    r.put(hook, height - 4, z, "ctcdungeons:rusty_pump")


def catwalk(r, x0, x1, z, y):
    r.fill(x0, y, z, x1, y, z + 1, CATWALK)
    for x in range(x0, x1 + 1, 4):
        r.fill(x, 1, z, x, y - 1, z, "createdeco:industrial_iron_support")


def table(r, x0, z0, length):
    for t in range(length):
        r.put(x0 + t, 1, z0, "minecraft:spruce_slab", {"type": "top"})
    for t in range(length):
        for dz in (-1, 1):
            if t % 2 == 0:
                r.put(x0 + t, 1, z0 + dz, "minecraft:spruce_stairs",
                      {"facing": "south" if dz < 0 else "north", "half": "bottom"})


def bunk(r, x, z0):
    """A two-high bunk against a wall: a mattress on the floor and one on a shelf above it."""
    for t in range(3):
        r.put(x, 1, z0 + t, "minecraft:white_wool")
        r.put(x, 4, z0 + t, SHEET)
        r.put(x, 5, z0 + t, "minecraft:light_blue_carpet")


def console(r, x, z, facing):
    r.put(x, 1, z, FACTORY)
    r.put(x, 2, z, "minecraft:daylight_detector")
    r.put(x, 3, z, "ad_astra:small_cyan_industrial_lamp", {"face": "floor", "facing": facing})


def bell(r, x, z, radius, low):
    """A thruster bell hanging from the ceiling, its throat glowing."""
    for y in range(low, r.h - 1):
        rad = max(2, radius - (r.h - 2 - y) // 3)
        for i in range(-rad, rad + 1):
            for k in range(-rad, rad + 1):
                dd = round(math.hypot(i, k))
                if dd == rad:
                    r.put(x + i, y, z + k, STEEL if y % 3 else SOOT)
                elif dd < rad and y == low + 1:
                    r.put(x + i, y, z + k, "minecraft:shroomlight")


def service_gallery(r, z, height):
    """A suspended maintenance deck with a stair at the west end and a hanging winch."""
    end = r.w - 6
    for x in range(6, end + 1):
        r.fill(x, height, z, x, height, z + 2, DECK)
        r.fill(x, height + 1, z, x, height + 3, z + 2, AIR)
        if x > 8:
            r.put(x, height + 1, z + 2, BARS)
        if x % 7 == 0:
            r.fill(x, height + 1, z, x, r.h - 2, z, CHAIN)
            r.put(x, height - 1, z + 2, r.style.band)
    for x in (6, 7, 8):
        r.fill(x, 1, z + 3, x, height + 3, z + height + 4, AIR)
        r.stairs(x, z + 2 + height, "north", 0, height, "minecraft:polished_andesite_stairs")
    mid = r.w // 2 + 4
    r.fill(mid - 1, height - 1, z + 2, mid + 1, height, z + 3, FACTORY)
    r.fill(mid, height - 3, z + 3, mid, height - 2, z + 3, CHAIN)
    r.put(mid, height - 4, z + 3, "ctcdungeons:rusty_pump")


def core(r, x, z):
    """Open magnetic cage, stepped coils, overhead coolant feeds and a walkable annulus."""
    for i in range(-10, 11):
        for k in range(-10, 11):
            d = math.hypot(i, k)
            u, v = x + i, z + k
            if d <= 5:
                r.fill(u, 1, v, u, 1, v, STEEL)
            if d < 1.5:
                for y in range(2, 19):
                    r.put(u, y, v, "ad_astra:glowing_steel_pillar" if y % 4 == 0
                          else "minecraft:ochre_froglight")
            for level, radius in ((2, 5), (4, 4), (10, 4), (14, 5), (17, 3)):
                if radius - 1.2 <= d <= radius:
                    r.put(u, level, v, MARKED if (i + k) % 4 == 0 else STEEL)
                    r.put(u, level + 1, v, r.style.band if (i + k) % 3 else FACTORY)
            if 7 <= d < 10:
                r.put(u, 6, v, DECK if d < 9 else SHEET)
                if d >= 9 and min(abs(i), abs(k)) > 1:
                    r.put(u, 7, v, BARS)
                if d < 8 and min(abs(i), abs(k)) == 0:
                    lamp(r, u, 7, v)
    for sx in (-1, 1):
        for sz in (-1, 1):
            u, v = x + 3 * sx, z + 3 * sz
            for y in range(1, 19):
                offset = 1 if 6 <= y <= 9 or 12 <= y <= 14 else 0
                r.fill(u, y, v, u + sx * offset, y, v + sz * offset,
                       TANK if offset else FACTORY)
            r.pipe([(u + sx, 3, v), (u + sx, 16, v), (x + 12 * sx, 16, v),
                    (x + 12 * sx, 16, z + 12 * sz), (x + 12 * sx, 2, z + 12 * sz)])
            r.tank(x + 12 * sx - 1, z + 12 * sz - 1, 2, 3)
            r.fill(x + sx * 6, 1, z + sz * 6, x + sx * 6, 5, z + sz * 6, PILLAR)
            r.fill(x + sx * 6, 7, z + sz * 6, x + sx * 6, 18, z + sz * 6, CHAIN)
    # Check a complete circuit on the deck, including both stair landings.
    route = {(u, v) for u in range(x - 9, x + 10) for v in range(z - 9, z + 10)
             if r.get(u, 6, v) in (DECK, SHEET) and r.free(u, 7, v) and r.free(u, 8, v)}
    for side in (-1, 1):
        queue = [(x - 9, z)]
        seen = set()
        while queue:
            u, v = queue.pop()
            if (u, v) in seen or (u, v) not in route or (v - z) * side < 0:
                continue
            seen.add((u, v))
            queue.extend(((u - 1, v), (u + 1, v), (u, v - 1), (u, v + 1)))
        assert (x + 9, z) in seen, "broken maintenance ring"
    for i in (-1, 0, 1):
        for sign, facing in ((1, "west"), (-1, "east")):
            r.stairs(x + sign * 15, z + i, facing, 0, 6, "minecraft:polished_andesite_stairs")
            for step in range(8):
                y = min(6, step + 1)
                u = x + sign * (15 - step)
                assert all(r.free(u, y + dy, z + i) for dy in (1, 2))


def plants(r, x0, z0, length):
    """A dead hydroponics trough."""
    for t in range(length):
        r.put(x0 + t, 1, z0, "minecraft:podzol")
        r.put(x0 + t, 2, z0, "minecraft:dead_bush" if t % 2 else "minecraft:brown_mushroom")
        for dz in (-1, 1):
            r.put(x0 + t, 1, z0 + dz, "minecraft:glass")


# ------------------------------------------------------------------ hold

def hold():
    r = ship_room("hold", "breach_entry", "start", 30, 14, 30, breach=0)
    for x, z, c in ((19, 5, "orange"), (6, 20, "blue")):
        container(r, x, z, True, c, length=6, height=4)
    r.spawn(15, 18)
    r.exit(18, 21)
    lamp(r, 14, 1, 21)
    r.chest(22, 1, 15, "west")
    yield r

    r = ship_room("hold", "cargo_bay", "combat", 42, 16, 40)
    for i, (x, z) in enumerate(((5, 5), (5, 30), (28, 5), (28, 30))):
        container(r, x, z, True, ("orange", "blue", "red", "green")[i], open_end=i % 2 == 0)
    # One container came loose and lies across the floor, tipped on its side
    container(r, 14, 8, False, "white", height=3, length=6)
    crate_stack(r, 26, 15, 3, 3, 3)
    service_gallery(r, 6, 7)
    yield r

    r = ship_room("hold", "container_stacks", "combat", 40, 18, 42)
    for x in (4, 31):
        for z in (4, 16, 28):
            container(r, x, z, False, r.rng.choice(("orange", "cyan", "gray", "red")), length=7)
            if r.rng.random() < .6:
                for t in range(7):
                    for s in range(3):
                        for y in (5, 6, 7, 8):
                            if y in (5, 8) or s != 1:
                                r.put(x + s, y, z + t, "minecraft:cyan_concrete" if t % 3 else SHEET)
    catwalk(r, 8, 30, 12, 9)
    yield r

    r = ship_room("hold", "loading_gantry", "combat", 44, 18, 36)
    for z in (9, 26):
        gantry(r, z, 12)
    crate_stack(r, 6, 13, 4, 3, 3)
    crate_stack(r, 33, 20, 3, 4, 2)
    container(r, 26, 4, True, "yellow", open_end=True, length=6)
    yield r

    r = ship_room("hold", "torn_hull", "combat", 38, 18, 38, breach=2)
    # A second, smaller breach and a strut row splitting the bay
    breach_corner(r, 0)
    for z in range(8, 30, 4):
        r.pillar(19, z, PILLAR, {"axis": "y"})
    yield r

    r = ship_room("hold", "ore_freight", "ore", 34, 15, 34)
    ore_piles(r)
    yield r

    r = ship_room("hold", "bonded_store", "treasure", 30, 14, 28)
    vault_wall(r)
    yield r

    r = ship_room("hold", "customs_cage", "treasure", 32, 14, 30)
    cage(r)
    yield r


def ore_piles(r):
    """Spilled ore freight: four heaps of rock with ore showing on their sides."""
    for x, z in ((9, 9), (r.w - 10, 9), (9, r.d - 10), (r.w - 10, r.d - 10)):
        for i in range(-4, 5):
            for k in range(-4, 5):
                dd = round(math.hypot(i, k))
                height = max(0, 4 - dd + r.rng.randrange(-1, 2))
                if not height:
                    continue
                r.fill(x + i, 1, z + k, x + i, height, z + k, r.rng.choice((MOONCOBBLE, MOONSTONE, REGOLITH)))
                if dd in (2, 3) and r.rng.random() < .55:
                    r.ore(x + i, height, z + k)
        # The broken crate frame the heap spilled from
        for i in (-3, 3):
            r.fill(x + i, 1, z - 4, x + i, 3, z - 4, "minecraft:stripped_spruce_log", {"axis": "y"})


def vault_wall(r):
    """A strongroom wall with two locked lockers in it."""
    for x in (8, r.w - 9):
        r.fill(x - 2, 1, 5, x + 2, 6, 5, STEEL)
        r.fill(x - 1, 1, 6, x + 1, 1, 6, SHEET)
        r.chest(x, 2, 6, "south", True)
        r.put(x, 5, 6, r.style.small_lamp, {"face": "wall", "facing": "south"})
        crate_stack(r, x - 2, r.d - 7, 4, 2, 2)


def cage(r):
    """A cage of bars in the middle of the room, its two treasure chests inside, doors in its east and west sides."""
    x0, x1, z0, z1 = r.w // 2 - 6, r.w // 2 + 5, r.d // 2 - 5, r.d // 2 + 4
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            edge = x in (x0, x1) or z in (z0, z1)
            if edge and not (x in (x0, x1) and abs(z - r.d // 2) <= 1):
                r.fill(x, 1, z, x, 4, z, BARS)
            if edge:
                r.put(x, 5, z, SHEET)
    r.fill(x0, 5, z0, x1, 5, z1, SHEET)
    r.chest(r.w // 2 - 3, 1, z0 + 2, "south", True)
    r.chest(r.w // 2 + 2, 1, z0 + 2, "south", True)
    r.put(r.w // 2, 4, r.d // 2, r.style.lamp, {"face": "ceiling", "facing": "north"})


# ------------------------------------------------------------------ crew

def crew():
    r = ship_room("crew", "mess_hall", "combat", 40, 15, 36)
    for z in (8, 14, 22, 28):
        table(r, 6, z, 10)
        table(r, 24, z, 10)
    # The galley counter along the north wall, its hood fallen
    r.fill(4, 1, 2, 14, 2, 2, "minecraft:smooth_stone")
    r.fill(26, 1, 2, 35, 1, 2, "minecraft:smoker", {"facing": "south"})
    yield r

    r = ship_room("crew", "bunk_deck", "combat", 36, 15, 40)
    for x in (3, 32):
        for z in range(4, 36, 4):
            if not r.door_zone(x, 1, z):
                bunk(r, x, z)
    for x in (12, 23):
        r.fill(x, 1, 6, x, 6, 14, LIGHT)
        r.fill(x, 1, 25, x, 6, 33, LIGHT)
    yield r

    r = ship_room("crew", "med_bay", "combat", 38, 15, 34)
    for x in range(5, 34, 5):
        for z in (6, 26):
            r.put(x, 1, z, "minecraft:white_wool")
            r.put(x, 2, z, "minecraft:white_carpet")
            r.put(x + 1, 1, z, "minecraft:iron_trapdoor", {"half": "top", "facing": "west"})
            r.put(x, 3, z - 1 if z < 17 else z + 1, "minecraft:white_stained_glass_pane")
    r.fill(14, 1, 14, 23, 1, 19, "minecraft:white_concrete")
    r.put(18, 2, 16, "minecraft:brewing_stand")
    yield r

    r = ship_room("crew", "hydroponics", "combat", 42, 16, 38)
    for z in (7, 13, 24, 30):
        plants(r, 5, z, 12)
        plants(r, 25, z, 12)
    for x in (10, 31):
        r.fill(x, r.h - 4, 3, x, r.h - 4, r.d - 4, "minecraft:glass_pane")
    yield r

    r = ship_room("crew", "promenade", "combat", 44, 18, 36)
    service_gallery(r, 5, 8)
    r.fill(30, 8, 8, 32, 8, 27, DECK)
    r.fill(30, 9, 8, 32, 11, 27, AIR)
    catwalk(r, 6, 38, 28, 8)
    for x in range(8, 38, 6):
        for z in (14, 22):
            r.put(x, 1, z, "minecraft:potted_dead_bush")
    yield r

    r = ship_room("crew", "locker_room", "ore", 32, 14, 32)
    ore_piles(r)
    for z in range(4, 28, 2):
        r.fill(2, 1, z, 2, 3, z, SHEET)
    yield r

    r = ship_room("crew", "captains_quarters", "treasure", 30, 14, 30)
    vault_wall(r)
    r.fill(10, 1, 18, 19, 1, 22, "minecraft:red_carpet")
    r.put(14, 1, 20, "minecraft:lectern", {"facing": "south"})
    yield r

    r = ship_room("crew", "armoury", "treasure", 30, 14, 30)
    cage(r)
    for z in range(6, 24, 3):
        r.fill(r.w - 3, 1, z, r.w - 3, 3, z, BARS)
    yield r


# ------------------------------------------------------------------ engine

def engine():
    r = ship_room("engine", "reactor_hall", "combat", 42, 20, 42)
    core(r, 21, 21)
    for x, z in ((8, 8), (34, 8), (8, 34), (34, 34)):
        r.pillar(x, z, PILLAR, {"axis": "y"})
    yield r

    r = ship_room("engine", "thruster_gallery", "combat", 44, 22, 38)
    for x in (11, 33):
        bell(r, x, 19, 5, 9)
    catwalk(r, 4, 40, 31, 7)
    yield r

    r = ship_room("engine", "coolant_pumps", "combat", 40, 18, 40)
    for x, z in ((8, 8), (31, 8), (8, 31), (31, 31)):
        r.tank(x - 2, z - 2, 4, 6)
        r.pipe([(x, 7, z), (x, 14, z), (20, 14, z)])
    yield r

    r = ship_room("engine", "power_relays", "combat", 38, 16, 38)
    for x in range(6, 33, 6):
        for z in (6, 30):
            r.fill(x, 1, z, x + 1, 5, z + 1, FACTORY)
            r.put(x, 6, z, "ad_astra:small_red_industrial_lamp", {"face": "floor", "facing": "north"})
    r.fill(17, 1, 17, 20, 1, 20, "ad_astra:glowing_steel_pillar", {"axis": "y"})
    yield r

    r = ship_room("engine", "fuel_stores", "ore", 34, 16, 34)
    ore_piles(r)
    for x in (16, 17):
        r.fill(x, 1, 3, x, 6, 3, TANK)
    yield r

    r = ship_room("engine", "flight_recorder", "treasure", 30, 15, 28)
    vault_wall(r)
    console(r, 14, 16, "south")
    console(r, 15, 16, "south")
    yield r

    r = ship_room("engine", "spares_store", "treasure", 32, 15, 30)
    cage(r)
    for x in (6, 25):
        r.tank(x, 20, 2, 4)
    yield r

    yield bridge()


def bridge():
    """The boss room: the bridge, consoles in two tiers facing the cracked forward windows, the captain's chair in
    the middle and cover pillars for the Warden's cannon."""
    r = ship_room("engine", "bridge", "boss", 46, 22, 46, breach=3)
    w, d = r.w, r.d
    # Panoramic star field with a blue Earth rising above the lunar horizon.
    for x in range(3, w - 3):
        for y in range(6, 19):
            u, v = x - 15, y - 13
            radius = u * u + v * v
            mat = WHITE if (x * 31 + y * 17) % 47 == 0 else BLACK
            if radius <= 30:
                mat = "minecraft:light_blue_concrete" if radius >= 21 else "minecraft:blue_concrete"
                if (u + 3 * v) % 11 < 2:
                    mat = WHITE
                if u - v > 3:
                    mat = GRAY
            if y <= 7 + (x // 4) % 3:
                mat = MOONSTONE
            if x in (3, 22, 23, 34, 42) or y in (6, 18):
                mat = STEEL
            r.set(x, y, 0, mat)
            if y >= 9:
                r.set(x, y, 1, "minecraft:glass")
                for z in range(2, 6):
                    r.set(x, y, z, AIR)
    # Two tiers of consoles in front of them, gaps for the north door
    for x in range(4, w - 4):
        if abs(x - w // 2) > 4:
            console(r, x, 4, "north")
            if x % 3:
                console(r, x, 7, "north")
    # Cover: four pillars and the toppled navigation table
    for x, z in ((12, 16), (33, 16), (12, 32), (33, 32)):
        for i in range(2):
            for k in range(2):
                r.pillar(x + i, z + k, STEEL)
    r.fill(19, 1, 38, 26, 2, 39, FACTORY)
    r.put(22, 1, 23, "minecraft:smooth_quartz_stairs", {"facing": "north", "half": "bottom"})
    r.boss(23, 24)
    r.exit(23, 41)
    r.chest(17, 1, 41, "north", True)
    r.chest(29, 1, 41, "north", True)
    return r


# ------------------------------------------------------------------ checking

def finish(r):
    """Encounter markers only on the floor that reaches all four doors; deck and tank blocks connect."""
    cx, cz = r.w // 2, r.d // 2

    def walkable(x, z):
        return r.free(x, 1, z) and r.free(x, 2, z)

    queue = deque([(cx, 1)])
    seen = set()
    while queue:
        x, z = queue.popleft()
        if (x, z) in seen or not walkable(x, z):
            continue
        seen.add((x, z))
        queue.extend([(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)])
    assert {(cx, r.d - 2), (1, cz), (r.w - 2, cz)} <= seen, f"{r.name}: a doorway is cut off"
    for (x, y, z), tag in r.markers.items():
        if not tag.startswith("ore"):
            assert any((x + i, z + k) in seen for i, k in ((1, 0), (-1, 0), (0, 1), (0, -1), (0, 0))), \
                (r.name, tag, x, z)
    if r.kind != "start":
        spots = [(x, z) for x, z in sorted(seen) if r.standable(x, 1, z, 3)
                 and not r.near_marker(x, 1, z, 2) and min(x, z, r.w - 1 - x, r.d - 1 - z) >= 4]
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
    for (x, y, z), (name, _, _) in list(r.blocks.items()):
        if name in (TANK, DECK):
            props = {side: r.get(x + dx, y + dy, z + dz) == name for side, (dx, dy, dz) in DIRECTIONS.items()}
            r.set(x, y, z, name, props)
    r.validate()
    return r


def rooms():
    for group in (hold, crew, engine):
        for room in group():
            yield finish(room)


if __name__ == "__main__":
    for room in rooms():
        room.save(room.style.zone)
