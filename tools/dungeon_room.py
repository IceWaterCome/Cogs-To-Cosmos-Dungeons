"""The room builder shared by the dungeon room generators (tools/make_dungeon_rooms.py, rooms_*.py).

A room is a closed box: floor at y = 0, ceiling at y = height - 1, walls on the outline. The run wraps it in dungeon
stone and cuts a 4 x 4 doorway into the middle of every wall that has a tunnel, so the middle of each wall stays free
of anything but the wall itself (see Room.door_zone). Rooms are not rotated.

Markers are structure blocks in Data mode; the run turns them into chests, ores, mobs and so on (README.md, "Building
rooms"). Only decoration is used: vanilla blocks, Create Deco, and this mod's rusty look-alikes, never Create machines.
"""
import json
import os
import random

from make_placeholder_assets import DATA_VERSION, ROOT, write_nbt

STRUCTURES = os.path.join(ROOT, "data", "ctcdungeons", "structure", "room")
DEFINITIONS = os.path.join(ROOT, "data", "ctcdungeons", "ctcdungeons", "room")
AIR = "minecraft:air"
FACINGS = ("north", "east", "south", "west")
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}
STEP = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}


class Room:
    def __init__(self, name, style, width, height, depth, kind, weight=10, seed=None):
        assert width % 2 == 0 and depth % 2 == 0 and 8 <= width <= 46 and 8 <= depth <= 46, name
        assert height >= 7, name
        self.name = name
        self.style = style
        self.w, self.h, self.d = width, height, depth
        self.kind = kind
        self.weight = weight
        self.rng = random.Random(seed if seed is not None else name)
        self.blocks = {}
        self.markers = {}
        style.shell(self)

    # ------------------------------------------------------------ blocks

    def inside(self, x, y, z):
        return 0 <= x < self.w and 0 <= y < self.h and 0 <= z < self.d

    def set(self, x, y, z, name, props=None, nbt=None):
        if not self.inside(x, y, z):
            return
        self.blocks[(x, y, z)] = (name, {k: str(v).lower() for k, v in (props or {}).items()}, nbt)
        self.markers.pop((x, y, z), None)

    def get(self, x, y, z):
        entry = self.blocks.get((x, y, z))
        return entry[0] if entry else AIR

    def free(self, x, y, z):
        return self.inside(x, y, z) and self.get(x, y, z) == AIR and (x, y, z) not in self.markers

    def interior(self, x, y, z):
        return 1 <= x <= self.w - 2 and 1 <= y <= self.h - 2 and 1 <= z <= self.d - 2

    def door_zone(self, x, y, z, depth=3):
        """The space in front of each doorway, which must stay open: 6 wide, 5 high, `depth` deep."""
        if not 1 <= y <= 5:
            return False
        cx, cz = self.w // 2, self.d // 2
        if cx - 3 <= x <= cx + 2 and (z <= depth or z >= self.d - 1 - depth):
            return True
        return cz - 3 <= z <= cz + 2 and (x <= depth or x >= self.w - 1 - depth)

    def put(self, x, y, z, name, props=None, nbt=None):
        """Sets a block inside the room unless it would block a doorway."""
        if self.interior(x, y, z) and not self.door_zone(x, y, z):
            self.set(x, y, z, name, props, nbt)
            return True
        return False

    def fill(self, x0, y0, z0, x1, y1, z1, name, props=None, guard=True):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    if guard:
                        self.put(x, y, z, name, props)
                    else:
                        self.set(x, y, z, name, props)

    def pick(self, weights):
        total = sum(weights.values())
        roll = self.rng.uniform(0, total)
        for name, weight in weights.items():
            roll -= weight
            if roll <= 0:
                return name
        return next(iter(weights))

    # ------------------------------------------------------------ markers

    def marker(self, x, y, z, metadata):
        assert self.interior(x, y, z), (self.name, x, y, z, metadata)
        self.blocks.pop((x, y, z), None)
        self.markers[(x, y, z)] = metadata

    def standable(self, x, y, z, headroom=2):
        return self.interior(x, y, z) and all(self.free(x, y + dy, z) for dy in range(headroom)) \
            and self.get(x, y - 1, z) not in (AIR, "minecraft:water", "minecraft:lava") \
            and (x, y - 1, z) not in self.markers and not self.door_zone(x, y, z, depth=2)

    def mob(self, x, z, y=1):
        """A mob marker at the spot, or at the nearest spot where a mob can stand (same floor level)."""
        for radius in range(0, 6):
            spots = [(x + dx, z + dz) for dx in range(-radius, radius + 1) for dz in range(-radius, radius + 1)
                     if max(abs(dx), abs(dz)) == radius]
            for sx, sz in spots:
                if self.standable(sx, y, sz) and not self.near_marker(sx, y, sz, 0):
                    self.marker(sx, y, sz, "mob")
                    return
        raise SystemExit(f"room {self.name}: no place for a mob near {x},{y},{z}")

    def clear_above(self, x, y, z, height):
        for dy in range(height):
            if self.interior(x, y + dy, z):
                self.set(x, y + dy, z, AIR)

    def chest(self, x, y, z, facing="south", treasure=False):
        self.marker(x, y, z, ("treasure " if treasure else "chest ") + facing)

    def ore(self, x, y, z):
        self.marker(x, y, z, "ore")

    def spawn(self, x, z, y=1):
        self.clear_above(x, y, z, 2)
        self.marker(x, y, z, "spawn")

    def exit(self, x, z, y=1):
        self.clear_above(x, y, z, 2)
        self.marker(x, y, z, "exit")

    def boss(self, x, z, y=1):
        self.clear_above(x, y, z, 4)
        self.marker(x, y, z, "boss")

    # ------------------------------------------------------------ shapes

    def pillar(self, x, z, name, props=None, y0=1, y1=None):
        for y in range(y0, (self.h - 2 if y1 is None else y1) + 1):
            self.put(x, y, z, name, props)

    def lantern(self, x, y, z, hanging=True):
        self.put(x, y, z, "minecraft:lantern", {"hanging": hanging})

    def chain_lamp(self, x, z, length=2, lamp="minecraft:lantern"):
        top = self.h - 2
        for y in range(top, top - length, -1):
            self.put(x, y, z, "minecraft:chain", {"axis": "y"})
        if lamp == "minecraft:lantern":
            self.lantern(x, top - length, z)
        else:
            self.put(x, top - length, z, lamp)

    def scatter(self, name, count, area=None, y=1, props=None, on=None):
        """Puts a block on free floor spots: count of them, inside area (x0, z0, x1, z1)."""
        x0, z0, x1, z1 = area or (1, 1, self.w - 2, self.d - 2)
        placed = tries = 0
        while placed < count and tries < count * 30:
            tries += 1
            x, z = self.rng.randint(x0, x1), self.rng.randint(z0, z1)
            below = self.get(x, y - 1, z)
            if self.free(x, y, z) and not self.door_zone(x, y, z) and below != AIR \
                    and (on is None or below in on) and not self.near_marker(x, y, z, 1):
                self.put(x, y, z, name, props)
                placed += 1

    def near_marker(self, x, y, z, radius):
        return any(abs(mx - x) <= radius and abs(my - y) <= radius + 1 and abs(mz - z) <= radius
                   for (mx, my, mz) in self.markers)

    def pipe(self, points):
        """A rusty pipe through a list of (x, y, z) corners, straight runs between them; corners must line up."""
        cells = [points[0]]
        for a, b in zip(points, points[1:]):
            step = tuple((b[k] > a[k]) - (b[k] < a[k]) for k in range(3))
            assert sum(1 for v in step if v) <= 1, (self.name, a, b)
            cell = a
            while cell != b:
                cell = tuple(cell[k] + step[k] for k in range(3))
                cells.append(cell)
        names = {(1, 0, 0): "east", (-1, 0, 0): "west", (0, 1, 0): "up", (0, -1, 0): "down", (0, 0, 1): "south",
                 (0, 0, -1): "north"}
        for i, cell in enumerate(cells):
            props = {side: "false" for side in names.values()}
            for j in (i - 1, i + 1):
                if 0 <= j < len(cells):
                    d = tuple(cells[j][k] - cell[k] for k in range(3))
                    if d in names:
                        props[names[d]] = "true"
            if i in (0, len(cells) - 1) and len(cells) > 1:
                # Open ends run into the wall, floor or ceiling
                d = tuple(cell[k] - cells[1 if i == 0 else i - 1][k] for k in range(3))
                if d in names:
                    props[names[d]] = "true"
            self.put(*cell, "ctcdungeons:rusty_pipe", props)

    def tank(self, x0, z0, size, height, y0=1):
        for x in range(x0, x0 + size):
            for z in range(z0, z0 + size):
                for y in range(y0, y0 + height):
                    self.put(x, y, z, "ctcdungeons:rusty_tank")

    def crates(self, x0, z0, w, d, tall, wood="minecraft:spruce_planks"):
        """A stack of crates and barrels, uneven on top."""
        for x in range(x0, x0 + w):
            for z in range(z0, z0 + d):
                for y in range(1, 1 + self.rng.randint(1, tall)):
                    self.put(x, y, z, self.pick({wood: 3, "minecraft:barrel": 2}))

    def stairs(self, x, z, facing, y0, y1, name):
        """A straight staircase going up towards `facing` from (x, y0 + 1, z), one block wide."""
        dx, dz = STEP[facing]
        for i in range(y1 - y0):
            self.put(x + dx * i, y0 + 1 + i, z + dz * i, name, {"facing": facing, "half": "bottom"})
            for y in range(y0 + 1, y0 + 1 + i):
                self.put(x + dx * i, y, z + dz * i, self.style.solid)

    # ------------------------------------------------------------ saving

    def validate(self):
        problems = []
        for (x, y, z), metadata in self.markers.items():
            kind = metadata.split()[0]
            if kind in ("mob", "spawn", "boss", "exit"):
                need = 4 if kind == "boss" else 2
                for dy in range(need):
                    if (x, y + dy, z) != (x, y, z) and self.get(x, y + dy, z) != AIR:
                        problems.append(f"{metadata} at {x},{y},{z} has no headroom ({self.get(x, y + dy, z)})")
                        break
                if self.get(x, y - 1, z) == AIR and (x, y - 1, z) not in self.markers:
                    problems.append(f"{metadata} at {x},{y},{z} floats")
        for (x, y, z), (name, _, _) in self.blocks.items():
            if name != AIR and self.interior(x, y, z) and self.door_zone(x, y, z, depth=2):
                problems.append(f"{name} at {x},{y},{z} blocks a doorway")
        counts = {}
        for metadata in self.markers.values():
            counts[metadata.split()[0]] = counts.get(metadata.split()[0], 0) + 1
        need = {"start": ("spawn", "exit"), "boss": ("boss", "exit", "mob"), "combat": ("mob",),
                "ore": ("ore", "mob"), "treasure": ("treasure", "mob")}[self.kind]
        for kind in need:
            if not counts.get(kind):
                problems.append(f"no {kind} marker")
        if problems:
            raise SystemExit(f"room {self.name}:\n  " + "\n  ".join(problems[:20]))
        return counts

    def save(self, zone):
        counts = self.validate()
        palette, index, blocks = [], {}, []
        entries = dict(self.blocks)
        for pos, metadata in self.markers.items():
            entries[pos] = ("minecraft:structure_block", {"mode": "data"},
                            {"id": "minecraft:structure_block", "mode": "DATA", "metadata": metadata})
        for (x, y, z), (name, props, nbt) in sorted(entries.items(), key=lambda item: (item[0][1], item[0][2], item[0][0])):
            if name == AIR and not self.interior(x, y, z):
                continue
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
        # Air inside the room is saved too, so the room is the same wherever it is placed
        path = os.path.join(STRUCTURES, zone, self.name + ".nbt")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_nbt(path, {"DataVersion": DATA_VERSION, "size": [self.w, self.h, self.d], "palette": palette,
                         "blocks": blocks, "entities": []})
        definition = {"type": self.kind, "template": f"ctcdungeons:room/{zone}/{self.name}", "weight": self.weight,
                      "zones": [zone]}
        path = os.path.join(DEFINITIONS, zone, self.name + ".json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as out:
            json.dump(definition, out, indent=2)
            out.write("\n")
        summary = ", ".join(f"{count} {kind}" for kind, count in sorted(counts.items()))
        print(f"  {zone}/{self.name}: {self.w}x{self.h}x{self.d} {self.kind}, {summary}")


class Style:
    """The look of one zone: what walls, floor and ceiling are made of."""
    solid = "minecraft:stone"

    def wall(self, room, x, y, z):
        raise NotImplementedError

    def floor(self, room, x, z):
        raise NotImplementedError

    def ceiling(self, room, x, z):
        raise NotImplementedError

    def shell(self, room):
        for x in range(room.w):
            for z in range(room.d):
                for y in range(room.h):
                    edge_x = x in (0, room.w - 1)
                    edge_z = z in (0, room.d - 1)
                    if y == 0:
                        room.set(x, y, z, *self.floor(room, x, z))
                    elif y == room.h - 1:
                        room.set(x, y, z, *self.ceiling(room, x, z))
                    elif edge_x or edge_z:
                        room.set(x, y, z, *self.wall(room, x, y, z))
                    else:
                        room.set(x, y, z, AIR)
