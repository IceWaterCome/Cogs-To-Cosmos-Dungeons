#!/usr/bin/env python3
"""Bakes the Wreck Warden skin from the labelled boxes of its rig (client/WreckWardenRenderer.java).

Run from the repository root:  python tools/make_warden_texture.py

Each box gets its own colour by its label comment; the six faces are shaded (lit top, dark bottom), edged, scuffed and
dented. The hull and plate wear yellow and black security livery, the visor glows red, the muzzle is heat-scorched.
"""
import random
import re
from pathlib import Path

from foundry import png

ROOT = Path(__file__).resolve().parents[1]
RIG = ROOT / "src/main/java/com/cogstocosmos/dungeons/client/WreckWardenRenderer.java"
OUT = ROOT / "src/main/resources/assets/ctcdungeons/textures/entity/wreck_warden.png"
W, H = 256, 64

COLORS = dict(hull="4b5157", plate="c9962e", pelvis="3d4247", pack="565c61", stack="2e2b2a", dome="5d646a",
              visor="e8382a", shoulder="c9962e", arm="3f4449", barrel="31363b", muzzle="9a4a24", fore="4b5157",
              talon="aab0b4", thigh="4b5157", shin="3f4449", foot="2f3337")
ARMOUR = {"hull", "plate", "shoulder", "pelvis", "thigh", "foot", "pack", "fore"}


def shade(hex_color, n):
    return tuple(max(0, min(255, c + n)) for c in bytes.fromhex(hex_color)) + (255,)


def main():
    atlas = [[(0, 0, 0, 0)] * W for _ in range(H)]
    rng = random.Random(1907)
    seen = set()
    pattern = r"texOffs\((\d+), (\d+)\)\.addBox\(([^)]+)\).*?// (\w+)"
    for u, v, args, label in re.findall(pattern, RIG.read_text(encoding="utf-8")):
        u, v = int(u), int(v)
        w, h, d = (int(float(a.strip().rstrip("F"))) for a in args.split(",")[-3:])
        if (u, v) in seen:
            continue
        seen.add((u, v))
        base = COLORS[label]
        # Faces in the vanilla cube UV order: top, bottom, then east, north (front), west, south
        faces = [("top", d, 0, w, d), ("bottom", d + w, 0, w, d), ("side", 0, d, d, h), ("front", d, d, w, h),
                 ("side", d + w, d, d, h), ("back", 2 * d + w, d, w, h)]
        for face, a, b, fw, fh in faces:
            for y in range(fh):
                for x in range(fw):
                    color = base
                    n = rng.randrange(-5, 6) + {"top": 14, "bottom": -22}.get(face, 0)
                    n += 6 if y < fh // 3 else -4 if y > fh * 2 // 3 else 0
                    edge = min(x, fw - 1 - x, y, fh - 1 - y)
                    if edge == 0:
                        n += 18 if y == 0 or x == 0 else -24
                    if label in ARMOUR and face in ("front", "side", "back"):
                        # Panel seams and rivets
                        if fh > 6 and y % 6 == 5:
                            n -= 18
                        if fw > 6 and x % 8 == 0 and y % 6 == 2:
                            color, n = "d8d2c0", 0
                    if label in ("hull", "plate", "shoulder") and face == "front" and fh > 6:
                        # Security livery: a hazard band across the lower part
                        if fh - 5 <= y <= fh - 3:
                            color = "e0b021" if (x + y) % 6 < 3 else "1d1c1d"
                            n = rng.randrange(-4, 5)
                    if label == "pack" and face == "back" and 3 <= y <= fh - 4 and x % 3 == 1:
                        color, n = "1d1c1d", 0
                    if label == "stack" and face == "top":
                        color, n = "120f0f", 0
                    if label == "stack" and y > fh - 3:
                        color = "c9962e"
                    if label == "visor":
                        color, n = ("ff6a4a" if x % 3 == 1 else "e8382a"), 0
                    if label == "dome" and face == "front" and 2 <= y <= 3:
                        color, n = "ff5a3a", 0
                    if label == "muzzle" and face in ("bottom",):
                        color, n = "ff9a3a" if (x + y) % 2 else "3a2118", 0
                    if label == "barrel" and face != "top" and y % 4 == 0:
                        n -= 16
                    if label == "barrel" and y > fh - 4:
                        color = "6a3a22"
                    if label == "talon" and y > fh - 3:
                        color = "d9dde0"
                    if label in ARMOUR and rng.random() < .05:
                        color, n = rng.choice(("7a4a2a", "2a2a2c", "8c8f91")), rng.randrange(-6, 6)
                    row = atlas[v + b + y]
                    assert row[u + a + x][3] == 0, (label, face, x, y)
                    row[u + a + x] = shade(color, n)
    png(OUT, atlas)
    print("wrote", OUT.relative_to(ROOT), "from", len(seen), "boxes")


if __name__ == "__main__":
    main()
