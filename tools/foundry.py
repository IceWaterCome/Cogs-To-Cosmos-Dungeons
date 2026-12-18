"""Original 32 px Foundry textures. All coordinates are in pixels, independent of model UVs."""
import math
import random
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "src/main/resources/assets/ctcdungeons/textures"
INK = (30, 29, 33)
STEEL = (84, 88, 92)
EDGE = (154, 155, 147)
GOLD = (195, 132, 58)
COPPER = (164, 86, 49)
CLEAR = (0, 0, 0, 0)


def shade(c, amount):
    return tuple(max(0, min(255, int(v + amount))) for v in c[:3])


def png(path, rows):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data))

    path.parent.mkdir(parents=True, exist_ok=True)
    raw = b"".join(b"\0" + bytes(v for pixel in row for v in pixel) for row in rows)
    header = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 6, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR", header)+chunk(b"IDAT", zlib.compress(raw, 9))+chunk(b"IEND", b""))


class Tile:
    def __init__(self, base=STEEL, seed=0):
        self.rng = random.Random(seed)
        self.rows = [[CLEAR]*32 for _ in range(32)]
        if base != CLEAR:
            for y in range(32):
                for x in range(32):
                    self.dot(x, y, shade(base, self.rng.randrange(-4, 5)))

    def dot(self, x, y, c):
        if 0 <= x < 32 and 0 <= y < 32:
            self.rows[y][x] = c if len(c) == 4 else c+(255,)

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                self.dot(x, y, c)

    def bevel(self, x, y, w, h, c):
        self.rect(x, y, x+w-1, y+h-1, INK)
        self.rect(x+1, y+1, x+w-2, y+h-2, shade(c, -35))
        self.rect(x+1, y+1, x+w-3, y+h-3, shade(c, 45))
        self.rect(x+2, y+2, x+w-3, y+h-3, c)

    def rivet(self, x, y):
        self.rect(x-1, y-1, x+1, y+1, INK)
        self.rect(x-1, y-1, x, y, EDGE)
        self.dot(x-1, y-1, (237, 210, 151))
        self.dot(x, y, STEEL)

    def ring(self, inner, outer, c, cx=15.5, cy=15.5):
        for y in range(32):
            for x in range(32):
                d = math.hypot(x-cx, y-cy)
                if inner <= d < outer:
                    self.dot(x, y, shade(c, (cx+cy-x-y)*1.6 + (26 if d > outer-.85 else 0)))

    def wear(self, count, color=COPPER):
        for _ in range(count):
            x, y = self.rng.randrange(3, 28), self.rng.randrange(3, 28)
            for _ in range(self.rng.randrange(3, 14)):
                self.dot(x, y, shade(color, self.rng.choice([-56, -32, -12, 5])))
                x = min(29, max(2, x+self.rng.choice([-1, 0, 1])))
                y = min(29, max(2, y+self.rng.choice([-1, 0, 1, 1])))

    def save(self, name, folder="block"):
        png(ROOT / folder / (name+".png"), self.rows)


def panel(seed):
    t = Tile(seed=seed)
    t.bevel(0, 0, 32, 32, STEEL)
    t.bevel(3, 3, 26, 26, (65, 68, 74))
    t.wear(7)
    for x in (3, 28):
        for y in (3, 28):
            t.rivet(x, y)
    return t


def sail_canvas(variant):
    t = Tile((201, 183, 147), 55+variant)
    t.wear(12, (174, 141, 99))
    for x in range(32):
        for y in range(32):
            if x in (2, 29) or y in (2, 29):
                t.dot(x, y, (122, 88, 51) if (x+y)%3 else (246, 216, 153))
            cut = ((x-19)**2+(y-12)**2 < 5 or (x-7)**2+(y-24)**2 < 3,
                   2 < x < 29 and abs(y-13-5*math.sin(x/5)) < 1+x%3,
                   y > 5+(x*13)%12 and x%7 in (2, 3, 4))[variant]
            if cut:
                t.dot(x, y, CLEAR)
            elif y and t.rows[y-1][x] == CLEAR:
                t.dot(x, y, (104, 74, 51))
    return t


def dungeon():
    t = Tile(INK)
    for y in range(0, 32, 8):
        for x in range(-8 if y%16 else 0, 32, 16):
            c = shade((76, 76, 81), t.rng.randrange(-10, 11))
            t.rect(x, y, x+14, y+6, shade(c, -16))
            t.rect(x, y, x+13, y+5, shade(c, 20))
            t.rect(x+1, y+1, x+13, y+5, c)
    t.wear(14, (99, 102, 93))
    t.save("dungeon_stone")
    for i, (name, glow) in enumerate((("lamp", (255, 184, 68)), ("gate", (60, 174, 226)),
                                      ("exit", (61, 212, 151)), ("altar", (175, 110, 235)))):
        t = panel(42+i)
        t.ring(0, 14, INK)
        t.ring(10, 13, GOLD)
        t.ring(11, 12, COPPER)
        for a in range(0, 360, 45):
            t.rivet(round(15.5+11*math.cos(math.radians(a))), round(15.5+11*math.sin(math.radians(a))))
        for radius in range(9, 0, -1):
            t.ring(0, radius, shade(glow, 58-radius*14))
        for y in range(7, 25):
            for x in range(7, 25):
                u, v = x-16, y-16
                mark = {"lamp": abs(u) in (2, 6) and u*u+v*v < 84,
                        "gate": abs(u) == 5 and -3 <= v <= 6 or abs(u)-v == 8 and -6 <= v <= -3 or abs(v) <= 1 and abs(u) <= 1,
                        "exit": abs(u+abs(v)-5) <= 1 or abs(v) <= 1 and -6 <= u <= 4,
                        "altar": 5 <= abs(u)+abs(v) <= 7 or abs(u)+abs(v) <= 1}[name]
                if mark:
                    t.dot(x, y, INK if i == 0 else shade(glow, 145))
        t.save("dungeon_"+name)
    for tier, (metal, gem) in enumerate(((EDGE, (87, 191, 208)), (GOLD, (132, 226, 124)),
                                          (COPPER, (246, 135, 76))), 1):
        t = Tile(CLEAR)
        for x in range(3, 22):
            t.rect(x, 26-x, x, 32-x, INK)
            t.rect(x, 27-x, x, 31-x, shade(metal, -44))
            t.rect(x, 27-x, x, 28-x, shade(metal, 47))
        for j in range(tier):
            x = 4+j*4
            t.bevel(x, 30-x, 5, 5, metal)
        t.ring(0, 9, INK, 22, 9)
        t.ring(5, 8, metal, 22, 9)
        t.ring(6, 7, shade(metal, 55), 22, 9)
        for x in range(18, 27):
            for y in range(5, 14):
                if abs(x-22)+abs(y-9) <= 3:
                    t.dot(x, y, shade(gem, (31-x-y)*22))
        t.save(f"dungeon_key_{tier}", "item")
