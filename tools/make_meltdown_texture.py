"""Paints the Meltdown Core skin (64 x 32, the blaze model's UV layout). Run python tools/make_meltdown_texture.py.

The head is a scorched reactor pressure cap with a glowing slit and vents; the rods around it are fuel rods, steel
capped, glowing green-white along a hot seam. Original art, drawn pixel by pixel here.
"""
import random

from foundry import ROOT, png

rng = random.Random(4127)
CLEAR = (0, 0, 0, 0)
STEEL = (92, 96, 100)
DARK = (46, 44, 48)
SOOT = (30, 27, 29)
HOT = (255, 196, 64)
CORE = (178, 255, 120)
WHITE = (236, 255, 214)
GREEN = (84, 214, 74)
RUST = (138, 72, 40)

rows = [[CLEAR] * 64 for _ in range(32)]


def put(x, y, c):
    rows[y][x] = c + (255,) if len(c) == 3 else c


def jitter(c, amount=10):
    d = rng.randint(-amount, amount)
    return tuple(max(0, min(255, v + d)) for v in c)


# Head (8 x 8 x 8 cube at 0, 0): top 8..16 x 0..8, bottom 16..24 x 0..8, sides 0..32 x 8..16
for x in range(8, 24):
    for y in range(0, 8):
        u, v = (x - 8) % 8, y
        ring = max(abs(u - 3.5), abs(v - 3.5))
        c = DARK if ring > 3 else STEEL if ring > 1.5 else (HOT if x < 16 else CORE)
        put(x, y, jitter(c, 8))
for x in range(0, 32):
    for y in range(8, 16):
        u, v = x % 8, y - 8
        c = STEEL
        if v in (0, 7) or u in (0, 7):
            c = DARK
        if v == 1 and u % 2 == 0:
            c = RUST
        if 8 <= x < 16:  # front face: a glowing slit with two eyes
            if v == 4 and 1 <= u <= 6:
                c = CORE
            if v == 3 and u in (2, 5):
                c = WHITE
            if v == 5 and 2 <= u <= 5:
                c = GREEN
        elif v in (3, 5) and 2 <= u <= 5:  # vents on the other sides
            c = SOOT
        elif v == 4 and 2 <= u <= 5:
            c = HOT
        put(x, y, jitter(c, 9))

# Rods (2 x 8 x 2 at 0, 16): top 2..4 x 16..18, bottom 4..6 x 16..18, sides 0..8 x 18..26
for x in range(2, 6):
    for y in range(16, 18):
        put(x, y, jitter(STEEL if x < 4 else DARK, 6))
for x in range(0, 8):
    for y in range(18, 26):
        v = y - 18
        if v in (0, 7):
            c = STEEL
        elif v in (1, 6):
            c = DARK
        else:
            c = WHITE if x % 2 == 0 and v in (3, 4) else CORE if x % 2 == 0 else GREEN
        put(x, y, jitter(c, 7))

png(ROOT / "entity" / "meltdown_core.png", rows)
print("wrote", ROOT / "entity" / "meltdown_core.png")
