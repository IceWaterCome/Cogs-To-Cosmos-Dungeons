#!/usr/bin/env python3
"""Generates the placeholder room templates (.nbt) and textures (.png) of the mod.

Run from the repository root:  python tools/make_placeholder_assets.py

The rooms are plain boxes that exercise every marker kind. Replace them with rooms built in game
(see README.md, "Building rooms"); this script is only needed again when the placeholders change.
"""
import gzip
import os
import random
import struct
import zlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "main", "resources")
STRUCTURES = os.path.join(ROOT, "data", "ctcdungeons", "structure", "room")
TEXTURES = os.path.join(ROOT, "assets", "ctcdungeons", "textures")
DATA_VERSION = 3955  # Minecraft 1.21.1

# ---------------------------------------------------------------- NBT


def _payload(value):
    """Returns (tag id, payload bytes) for a Python value."""
    if isinstance(value, bool):
        return 1, struct.pack(">b", int(value))
    if isinstance(value, int):
        return 3, struct.pack(">i", value)
    if isinstance(value, tuple):
        return 11, struct.pack(">i", len(value)) + b"".join(struct.pack(">i", item) for item in value)
    if isinstance(value, float):
        return 6, struct.pack(">d", value)
    if isinstance(value, str):
        raw = value.encode("utf-8")
        return 8, struct.pack(">H", len(raw)) + raw
    if isinstance(value, list):
        if not value:
            return 9, struct.pack(">bi", 0, 0)
        parts = [_payload(item) for item in value]
        return 9, struct.pack(">bi", parts[0][0], len(parts)) + b"".join(part[1] for part in parts)
    if isinstance(value, dict):
        out = b""
        for key, item in value.items():
            tag, payload = _payload(item)
            name = key.encode("utf-8")
            out += struct.pack(">bH", tag, len(name)) + name + payload
        return 10, out + b"\x00"
    raise TypeError(type(value))


def write_nbt(path, root):
    tag, payload = _payload(root)
    with gzip.GzipFile(path, "wb", mtime=0) as out:
        out.write(struct.pack(">bH", tag, 0) + payload)


# ---------------------------------------------------------------- rooms

STONE = "ctcdungeons:dungeon_stone"
LAMP = "ctcdungeons:dungeon_lamp"
AIR = "minecraft:air"


class Room:
    """A box room: floor at y = 0, one block thick walls on the outline, ceiling at y = height - 1."""

    def __init__(self, width, height, depth):
        self.size = (width, height, depth)
        self.blocks = {}
        for x in range(width):
            for y in range(height):
                for z in range(depth):
                    edge = x in (0, width - 1) or y in (0, height - 1) or z in (0, depth - 1)
                    self.blocks[(x, y, z)] = (STONE if edge else AIR, None, None)
        for x in range(3, width - 2, 5):
            for z in range(3, depth - 2, 5):
                self.set(x, height - 1, z, LAMP)

    def set(self, x, y, z, name, props=None, nbt=None):
        self.blocks[(x, y, z)] = (name, props, nbt)

    def marker(self, x, z, metadata, y=1):
        self.set(x, y, z, "minecraft:structure_block", {"mode": "data"},
                 {"id": "minecraft:structure_block", "mode": "DATA", "metadata": metadata})

    def pillar(self, x, z, name, top=None):
        for y in range(1, top if top else self.size[1] - 1):
            self.set(x, y, z, name)

    def save(self, name):
        palette, index, blocks = [], {}, []
        for (x, y, z), (block, props, nbt) in sorted(self.blocks.items()):
            key = (block, tuple(sorted((props or {}).items())))
            if key not in index:
                index[key] = len(palette)
                entry = {"Name": block}
                if props:
                    entry["Properties"] = dict(props)
                palette.append(entry)
            entry = {"pos": [x, y, z], "state": index[key]}
            if nbt:
                entry["nbt"] = nbt
            blocks.append(entry)
        os.makedirs(STRUCTURES, exist_ok=True)
        write_nbt(os.path.join(STRUCTURES, name + ".nbt"), {
            "DataVersion": DATA_VERSION, "size": list(self.size), "palette": palette, "blocks": blocks, "entities": []})


def make_rooms():
    room = Room(16, 7, 16)
    room.marker(8, 8, "spawn")
    room.marker(3, 3, "exit")
    room.save("start")

    room = Room(24, 8, 24)
    for x, z in ((6, 6), (17, 6), (6, 17), (17, 17)):
        room.pillar(x, z, "minecraft:polished_deepslate")
    for x, z in ((4, 4), (19, 4), (4, 19), (19, 19), (8, 11), (15, 12), (11, 8), (12, 15)):
        room.marker(x, z, "mob")
    room.marker(2, 2, "chest east")
    room.save("combat_1")

    room = Room(32, 9, 32)
    for i in range(8, 24):
        if i not in (14, 15, 16, 17):
            for y in range(1, 4):
                room.set(i, y, 10, "minecraft:deepslate_bricks")
                room.set(i, y, 21, "minecraft:deepslate_bricks")
                room.set(10, y, i, "minecraft:deepslate_bricks")
                room.set(21, y, i, "minecraft:deepslate_bricks")
    for x, z in ((4, 4), (27, 4), (4, 27), (27, 27), (13, 13), (18, 13), (13, 18), (18, 18), (6, 15), (25, 16)):
        room.marker(x, z, "mob")
    room.marker(15, 15, "chest south")
    room.save("combat_2")

    room = Room(20, 8, 20)
    rng = random.Random(7)
    for px, pz in ((4, 4), (14, 4), (4, 14), (14, 14)):
        for dx in range(2):
            for dz in range(2):
                for y in range(1, 7):
                    if rng.random() < 0.6:
                        room.marker(px + dx, pz + dz, "ore", y)
                    else:
                        room.set(px + dx, y, pz + dz, "minecraft:stone")
    for i in (2, 5, 14, 17):  # clear of the doorways in the middle of each wall
        room.marker(i, 1, "ore", 1)
        room.marker(i, 18, "ore", 1)
    for x, z in ((8, 3), (11, 16), (3, 11), (16, 8)):
        room.marker(x, z, "mob")
    room.save("ore_1")

    room = Room(16, 7, 16)
    room.marker(2, 2, "chest south")
    room.marker(13, 2, "chest south")
    room.marker(2, 13, "chest north")
    room.marker(13, 13, "treasure north")
    for x, z in ((5, 5), (10, 5), (5, 10), (10, 10)):
        room.marker(x, z, "mob")
    room.save("treasure_1")

    room = Room(36, 12, 36)
    for x, z in ((8, 8), (27, 8), (8, 27), (27, 27)):
        room.pillar(x, z, "minecraft:polished_deepslate")
        room.set(x, 5, z, LAMP)
    room.marker(18, 18, "boss")
    room.marker(18, 30, "exit")
    for x, z in ((6, 14), (29, 14), (6, 21), (29, 21), (14, 6), (21, 29)):
        room.marker(x, z, "mob")
    room.marker(3, 3, "treasure south")
    room.marker(32, 3, "treasure south")
    room.save("boss_1")


# ---------------------------------------------------------------- textures


def write_png(path, pixels):
    """pixels: 16 rows of 16 (r, g, b, a) tuples."""
    raw = b"".join(b"\x00" + b"".join(struct.pack("BBBB", *pixel) for pixel in row) for row in pixels)

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as out:
        out.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 6, 0, 0, 0))
                  + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def shade(color, amount):
    return tuple(max(0, min(255, int(c + amount))) for c in color[:3]) + (255,)


def bricks(base, mortar, seed):
    rng = random.Random(seed)
    rows = []
    for y in range(16):
        row = []
        for x in range(16):
            offset = 4 if (y // 4) % 2 else 0
            if y % 4 == 3 or (x + offset) % 8 == 7:
                row.append(shade(mortar, rng.randint(-4, 4)))
            else:
                row.append(shade(base, rng.randint(-8, 8)))
        rows.append(row)
    return rows


def framed(frame, inner, glow, seed):
    rng = random.Random(seed)
    rows = []
    for y in range(16):
        row = []
        for x in range(16):
            border = min(x, y, 15 - x, 15 - y)
            if border < 2:
                row.append(shade(frame, rng.randint(-6, 6)))
            else:
                distance = abs(x - 7.5) + abs(y - 7.5)
                row.append(shade(inner, glow - distance * glow / 8 + rng.randint(-5, 5)))
        rows.append(row)
    return rows


def key(metal):
    clear = (0, 0, 0, 0)
    shape = [
        "................",
        "...........###..",
        "..........#...#.",
        "..........#...#.",
        "..........#...#.",
        "...........###..",
        "..........##....",
        ".........##.....",
        "........##......",
        ".......##.......",
        "......##........",
        ".....###........",
        "....##.#........",
        "...##...........",
        "..#.#...........",
        "................",
    ]
    return [[shade(metal, (8 - y) * 4) if cell == "#" else clear for cell in line] for y, line in enumerate(shape)]


def make_textures():
    block = os.path.join(TEXTURES, "block")
    item = os.path.join(TEXTURES, "item")
    write_png(os.path.join(block, "dungeon_stone.png"), bricks((58, 62, 78), (34, 36, 48), 1))
    write_png(os.path.join(block, "dungeon_lamp.png"), framed((58, 62, 78), (235, 200, 120), 40, 2))
    write_png(os.path.join(block, "dungeon_exit.png"), framed((58, 62, 78), (70, 200, 140), 50, 3))
    write_png(os.path.join(block, "dungeon_altar.png"), framed((70, 50, 100), (150, 90, 210), 60, 4))
    write_png(os.path.join(block, "dungeon_gate.png"), framed((40, 44, 58), (90, 170, 235), 60, 5))
    write_png(os.path.join(item, "dungeon_key_1.png"), key((150, 155, 150)))
    write_png(os.path.join(item, "dungeon_key_2.png"), key((225, 185, 80)))
    write_png(os.path.join(item, "dungeon_key_3.png"), key((235, 120, 70)))


if __name__ == "__main__":
    make_rooms()
    make_textures()
    print("placeholder rooms and textures written")
