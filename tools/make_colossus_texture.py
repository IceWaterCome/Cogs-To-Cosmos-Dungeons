#!/usr/bin/env python3
"""Bakes the Certus Colossus skin from the labelled boxes of its rig (client/CertusColossusRenderer.java).

Run from the repository root:  python tools/make_colossus_texture.py

Each box is painted by its label (the comment after it): pale certus quartz for the body, darker basalt joints,
sky stone feet, a fluix core and eye. Faces get a bevel and crystal facets.
"""
import random
import re
from pathlib import Path

from foundry import png

ROOT = Path(__file__).resolve().parents[1]
RIG = ROOT / "src/main/java/com/cogstocosmos/dungeons/client/CertusColossusRenderer.java"
OUT = ROOT / "src/main/resources/assets/ctcdungeons/textures/entity/certus_colossus.png"
W, H = 256, 128

QUARTZ = "b9d4e6"
PALE = "dcebf5"
BASALT = "3d3f47"
SKY = "26262b"
FLUIX = "a44fe0"
GLOW = "f0c8ff"
COLOURS = {
    "torso": QUARTZ, "waist": BASALT, "core": FLUIX, "spike": PALE, "shard": PALE, "face": QUARTZ,
    "brow": BASALT, "horn": PALE, "eye": GLOW, "upper": QUARTZ, "forearm": QUARTZ, "fist": BASALT,
    "pauldron": PALE, "leg": QUARTZ, "foot": SKY,
}
# Boxes whose faces carry crystal facets: diagonal light and dark bands
FACETED = {"torso", "spike", "shard", "horn", "upper", "forearm", "pauldron", "leg"}


def shade(hex_colour, amount):
    return tuple(max(0, min(255, c + amount)) for c in bytes.fromhex(hex_colour)) + (255,)


def main():
    atlas = [[(0, 0, 0, 0)] * W for _ in range(H)]
    rng = random.Random(4242)
    seen = set()
    for u, v, args, label in re.findall(r"texOffs\((\d+), (\d+)\)\.addBox\(([^)]+)\).*?// (\w+)", RIG.read_text()):
        u, v = int(u), int(v)
        w, h, d = (int(float(a.strip().rstrip("F"))) for a in args.split(",")[-3:])
        if (u, v) in {(s[0], s[1]) for s in seen}:
            continue  # boxes sharing a texture region (the second spike, the second pauldron of a side)
        seen.add((u, v, w, h, d, label))
        base = COLOURS[label]
        faces = [(d, 0, w, d, "top"), (d + w, 0, w, d, "bottom"), (0, d, d, h, "side"), (d, d, w, h, "front"),
                 (d + w, d, d, h, "side"), (2 * d + w, d, w, h, "back")]
        for a, b, fw, fh, face in faces:
            for y in range(fh):
                for x in range(fw):
                    n = rng.randrange(-7, 8)
                    edge = min(x, fw - 1 - x, y, fh - 1 - y)
                    if edge == 0:
                        n += 20 if (y == 0 or x == 0) else -28
                    if face == "top":
                        n += 14
                    elif face == "bottom":
                        n -= 22
                    colour = base
                    if label in FACETED:
                        band = (x + y * 2 + u) % 9
                        n += 18 if band == 0 else -12 if band in (4, 5) else 0
                        if rng.random() < .03:
                            colour = PALE
                    if label == "core" and face == "front":
                        cx, cy = (fw - 1) / 2, (fh - 1) / 2
                        if abs(x - cx) + abs(y - cy) < 2.6:
                            colour = GLOW
                    if label == "eye" and face == "front":
                        colour = GLOW if 1 <= x <= fw - 2 else FLUIX
                    if label in ("waist", "fist", "brow") and rng.random() < .1:
                        colour = SKY
                    if label == "fist" and face == "front" and x in (3, 7, 11) and y > 1:
                        n -= 30
                    if label == "torso" and face == "front" and 10 <= x <= 15 and 4 <= y <= 11:
                        colour = BASALT  # socket around the core
                    row = atlas[v + b + y]
                    assert row[u + a + x][3] == 0, (label, face, x, y)
                    row[u + a + x] = shade(colour, n)
    assert len(seen) == 16, len(seen)
    png(OUT, atlas)
    print(f"wrote {OUT.relative_to(ROOT)} ({len(seen)} boxes)")


if __name__ == "__main__":
    main()
