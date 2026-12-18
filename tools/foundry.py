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
OXIDE = (66, 117, 102)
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


def machinery():
    for i, name in enumerate(("plate", "gearbox", "bearing", "cog", "engine", "press", "press_head",
                              "basin", "pipe", "axle", "axle_end", "wood")):
        t = panel(i)
        if name in ("bearing", "gearbox", "cog", "axle_end"):
            if name == "cog":
                t = Tile(GOLD, i)
                for y in range(32):
                    for x in range(32):
                        t.dot(x, y, shade(GOLD, 35-(x+y)*1.35))
                t.wear(6)
            t.ring(0, 13, INK)
            t.ring(8, 12, GOLD if name != "gearbox" else COPPER)
            t.ring(9, 10, (244, 187, 93))
            t.ring(5, 7, EDGE if name != "cog" else GOLD)
            for x, y in ((6, 16), (16, 6), (26, 16), (16, 26)):
                t.rivet(x, y)
            if name == "bearing":
                t.ring(0, 4, COPPER)
            if name == "axle_end":
                t.bevel(12, 12, 8, 8, EDGE)
                t.rect(15, 14, 16, 17, INK)
        elif name in ("pipe", "axle", "wood"):
            for x in range(32):
                if name == "wood":
                    c = shade((106, 65, 38), t.rng.randrange(-20, 20))
                else:
                    c = shade(COPPER if name == "pipe" else STEEL, [0, 12, 36, 60, 28, 8, -7, -17, -24, -37, -52, -54][(x-10)%12])
                for y in range(32):
                    t.dot(x, y, shade(c, t.rng.randrange(-5, 6)))
            t.wear(5, OXIDE if name == "pipe" else (100, 60, 38))
            if name != "wood":
                for y in ((0, 8, 21, 29) if name == "pipe" else (1, 28)):
                    for j, c in enumerate((INK, GOLD, shade(GOLD, -60))):
                        t.rect(0, y+j, 31, y+j, c)
        elif name == "engine":
            for y in range(7, 25, 4):
                t.bevel(5, y, 22, 4, COPPER)
            t.rect(14, 6, 17, 25, INK)
            t.rect(15, 6, 16, 25, GOLD)
        elif name == "basin":
            t.bevel(2, 2, 28, 28, EDGE)
            t.bevel(5, 5, 22, 22, INK)
            t.ring(4, 6, STEEL)
            t.wear(8, OXIDE)
        elif name.startswith("press"):
            for y in (5, 21):
                t.rect(0, y-1, 31, y+5, INK)
                for x in range(32):
                    for k in range(5):
                        if (x+k)%10 < 5:
                            t.dot(x, y+k, shade(GOLD, -k*8))
            t.bevel(10, 11, 12, 10, EDGE)
        else:
            for y in range(10, 23, 4):
                t.rect(8, y, 23, y+2, EDGE)
                t.rect(8, y, 23, y+1, INK)
        t.save("rusty_"+name)


def sheet(material, variant, edges, deck=False):
    # Matching, unframed margins on every continuous edge, including mixed variants.
    base = (91, 94, 94) if deck else (147, 82, 55)
    t = Tile(base, 131+variant+(material == "top")*5)
    for _ in range(40):
        x, y = t.rng.randrange(2, 26), t.rng.randrange(2, 28)
        t.rect(x, y, x+t.rng.randrange(1, 5), y+t.rng.randrange(2), shade(base, t.rng.randrange(-10, 10)))
    if deck:
        for y in range(3, 31, 8):
            for x in range(3, 31, 8):
                for k in range(3):
                    u = x+k if (x+y)%16 else x+2-k
                    t.dot(u, y+k, shade(base, 14))
                    t.dot(u, y+k+1, shade(base, -17))
    t.wear([1, 7, 12][variant], COPPER if deck else OXIDE)
    if variant == 1:
        for x in (8, 10, 22):
            for y in range(5, t.rng.randrange(12, 28)):
                t.dot(x, y, shade(base, y-32))
    if variant == 2 and deck:
        for k in range(10):
            t.dot(10+k, 21-k//2, shade(STEEL, -40))
            t.dot(10+k, 22-k//2, EDGE)
    elif variant == 2:
        for x, y in ((11, 13), (14, 15), (21, 23)):
            t.ring(0, 3, COPPER, x, y)
            t.ring(0, 2, INK, x, y)
    for edge in edges:
        for k in range(32):
            for d, c in enumerate((INK, EDGE, STEEL, shade(STEEL, -21), INK)):
                x, y = {"top": (k, d), "bottom": (k, 31-d), "left": (d, k), "right": (31-d, k)}[edge]
                distances = {"top": y, "bottom": 31-y, "left": x, "right": 31-x}
                if min(distances[e] for e in edges) == d:
                    t.dot(x, y, c)
        for k in (7, 24):
            x, y = {"top": (k, 2), "bottom": (k, 29), "left": (2, k), "right": (29, k)}[edge]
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
