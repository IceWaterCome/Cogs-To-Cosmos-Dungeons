#!/usr/bin/env python3
"""Draws the dungeon portal: an animated black void with faint drifting motes. Run from the repository root:
python tools/make_portal_assets.py (standard library only)."""
import json
import math
import random
from pathlib import Path

from foundry import png

ASSETS = Path(__file__).resolve().parents[1] / "src/main/resources/assets/ctcdungeons"
SIZE = 16
FRAMES = 16


def frame(index):
    rng = random.Random(11)
    rows = []
    phase = index / FRAMES * 2 * math.pi
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            # A slow swirl of near-black with a cold violet tint
            swirl = math.sin((x + y) * 0.55 + phase) + math.cos((x - y) * 0.45 - phase * 0.5)
            v = 10 + int(4 * swirl) + rng.randint(0, 3)
            row.append((v, max(0, v - 3), v + 6 + int(3 * swirl), 255))
        rows.append(row)
    # Motes drifting upwards: each has its own column, speed and colour
    motes = random.Random(23)
    for _ in range(9):
        x = motes.randrange(SIZE)
        start = motes.randrange(SIZE)
        speed = motes.choice((1, 1, 2))
        colour = motes.choice(((96, 70, 150), (70, 110, 160), (140, 110, 200)))
        y = (start - index * speed) % SIZE
        rows[y][x] = colour + (255,)
        rows[(y + 1) % SIZE][x] = tuple(c // 2 for c in colour) + (255,)
    return rows


def main():
    strip = []
    for index in range(FRAMES):
        strip.extend(frame(index))
    texture = ASSETS / "textures/block/dungeon_portal.png"
    png(texture, strip)
    (ASSETS / "textures/block/dungeon_portal.png.mcmeta").write_text(
        json.dumps({"animation": {"frametime": 3, "interpolate": True}}, indent=2) + "\n", encoding="utf-8")
    (ASSETS / "models/block/dungeon_portal.json").write_text(json.dumps(
        {"parent": "minecraft:block/cube_all", "textures": {"all": "ctcdungeons:block/dungeon_portal"}},
        indent=2) + "\n", encoding="utf-8")
    (ASSETS / "models/item/dungeon_portal.json").write_text(json.dumps(
        {"parent": "ctcdungeons:block/dungeon_portal"}, indent=2) + "\n", encoding="utf-8")
    (ASSETS / "blockstates/dungeon_portal.json").write_text(json.dumps(
        {"variants": {"": {"model": "ctcdungeons:block/dungeon_portal"}}}, indent=2) + "\n", encoding="utf-8")
    print("dungeon portal written")


if __name__ == "__main__":
    main()
