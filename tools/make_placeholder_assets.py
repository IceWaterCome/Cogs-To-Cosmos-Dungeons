#!/usr/bin/env python3
"""Generates the textures (.png) of the dungeon blocks, and holds the NBT writer the other generators share.

Run from the repository root:  python tools/make_placeholder_assets.py

The dungeon rooms are made by tools/make_dungeon_rooms.py.
"""
import gzip
import os
import struct
from foundry import dungeon as make_textures

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "main", "resources")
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


if __name__ == "__main__":
    make_textures()
    print("dungeon block textures written")
