"""16 px weathered metal for machinery, connected tanks and deck plates."""
import math
import random

from foundry import ROOT, png, shade

IRON = (101, 105, 101)
RUST = (138, 70, 36)
RUST_DARK = (84, 44, 28)
COPPER = (179, 99, 72)
PATINA = (82, 140, 118)
WOOD = (103, 76, 43)
HOLE = (28, 24, 22)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i]-a[i])*t) for i in range(3))


class Canvas:
    def __init__(self, seed, base=IRON, noise=10):
        self.rng = random.Random(seed)
        self.px = [[shade(base, self.rng.randint(-noise, noise)) + (255,) for _ in range(16)] for _ in range(16)]

    def get(self, x, y):
        return self.px[y][x]

    def put(self, x, y, color, alpha=255):
        if 0 <= x < 16 and 0 <= y < 16:
            self.px[y][x] = tuple(color[:3]) + (alpha,)

    def tint(self, x, y, color, t):
        if 0 <= x < 16 and 0 <= y < 16:
            old = self.px[y][x]
            self.px[y][x] = mix(old, color, t) + (old[3],)

    def darken(self, x, y, amount):
        if 0 <= x < 16 and 0 <= y < 16:
            old = self.px[y][x]
            self.px[y][x] = shade(old, -amount) + (old[3],)

    def rust(self, patches=5, size=3.0, color=RUST, strength=0.85):
        """Blotches of rust: soft-edged blobs with darker cores."""
        for _ in range(patches):
            cx, cy = self.rng.uniform(0, 16), self.rng.uniform(0, 16)
            r = self.rng.uniform(size * 0.6, size * 1.4)
            for y in range(16):
                for x in range(16):
                    d = math.hypot(x + 0.5 - cx, y + 0.5 - cy) + self.rng.uniform(-0.8, 0.8)
                    if d < r:
                        t = strength * min(1.0, (r - d) / r * 1.8)
                        c = mix(color, RUST_DARK, 0.4) if d < r * 0.35 else color
                        self.tint(x, y, shade(c, self.rng.randint(-10, 10)), t)

    def streaks(self, count=3, color=RUST):
        """Rust running down from a point."""
        for _ in range(count):
            x, y = self.rng.randrange(16), self.rng.randrange(10)
            for k in range(self.rng.randint(3, 8)):
                self.tint(x, y + k, color, 0.6 - k * 0.06)

    def border(self, amount=28, width=1):
        for y in range(16):
            for x in range(16):
                if min(x, y, 15 - x, 15 - y) < width:
                    self.darken(x, y, amount)

    def hline(self, y, amount):
        for x in range(16):
            self.darken(x, y, amount)

    def vline(self, x, amount):
        for y in range(16):
            self.darken(x, y, amount)

    def save(self, name):
        png(ROOT / "block" / (name+".png"), self.px)


def grain(seed, base, vertical=False):
    """Short, stepped runs of colour keep grain readable at Minecraft scale."""
    c = Canvas(seed, base, 0)
    for row in range(16):
        bias = c.rng.choice((-8, -4, 0, 4, 8))
        for k in range(16):
            if k == 0 or c.rng.randrange(4) == 0:
                tone = bias+c.rng.choice((-11, -5, 0, 6, 11))
            x, y = (row, k) if vertical else (k, row)
            c.put(x, y, shade(base, tone))
    return c


def frame(c, edges):
    # Recess the infill into a two-pixel cast rim. Shared edges stay open.
    for y in range(16):
        for x in range(16):
            distance = {"top": y, "bottom": 15-y, "left": x, "right": 15-x}
            d = min((distance[e] for e in edges), default=16)
            if d >= 3:
                continue
            lit = min(x, y) == d
            tone = ((-26, 35, -47) if lit else (-36, 6, -52))[d]
            c.put(x, y, shade(IRON, tone+c.rng.choice((-6, 0, 0, 5))))
            if d == 1 and (x in (3, 12) or y in (3, 12)):
                c.put(x, y, (61, 62, 56))
    return c


def casing(seed):
    c = grain(seed, WOOD, True)
    for x in (5, 10):
        c.vline(x, 29)
        c.vline(x+1, -10)
    return frame(c, ("top", "bottom", "left", "right"))


PIPE_FINISHES = ("", "_dull", "_oxide", "_pitted")


def machinery():
    casing(1).save("rusty_plate")
    for seed, name in ((2, "gearbox"), (13, "bearing")):
        c = casing(seed)
        for y in range(3, 13):
            for x in range(3, 13):
                u, v = abs(x-7.5), abs(y-7.5)
                if u+v > 7:
                    continue
                c.put(x, y, shade(IRON, 26 if x+y < 14 else -14))
                if max(u, v) < 3:
                    c.put(x, y, HOLE)
                if max(u, v) < 2:
                    c.put(x, y, shade(COPPER if seed == 13 else IRON, 19 if y == 6 else -11))
        c.save("rusty_"+name)

    c = grain(3, IRON, True)
    for x, amount in enumerate((21, -24, -5, 29), 6):
        c.vline(x, amount)
    c.rust(2, 1.7, strength=.52)
    c.save("rusty_axle")

    c = grain(4, IRON)
    for y in range(6, 10):
        for x in range(6, 10):
            c.put(x, y, shade(IRON, -44 if x in (7, 8) and y in (7, 8) else 35 if x+y < 15 else -6))
    c.save("rusty_axle_end")

    grain(5, (111, 80, 45)).save("rusty_cog")
    grain(14, (127, 93, 54), True).save("rusty_tooth")
    grain(15, WOOD, True).save("rusty_wood")
    c = grain(16, IRON)
    for y in range(4, 12):
        for x in range(4, 12):
            d = max(abs(x-7.5), abs(y-7.5))
            if d == 3.5:
                c.put(x, y, shade(IRON, -33))
            elif d == 2.5:
                c.put(x, y, shade(IRON, 39 if x+y < 15 else -17))
    c.save("rusty_hub")

    for i, suffix in enumerate(PIPE_FINISHES):
        c = grain(6+i*17, COPPER, True)
        c.rust(1+i, 1.9, color=PATINA, strength=.75)
        c.save("rusty_pipe"+suffix)
    c = grain(18, IRON)
    for x in (4, 11):
        c.vline(x, 27)
    c.save("rusty_band")

    c = casing(9)
    for x in (4, 11):
        c.vline(x, 16)
    c.save("rusty_press")
    for name, tone in (("press_head", 15), ("basin", -16)):
        c = grain(10, shade(IRON, tone))
        c.border(26)
        c.rust(2, 2, strength=.4)
        c.save("rusty_"+name)
    c = grain(12, COPPER, True)
    for y in (3, 11):
        c.hline(y, 40)
        c.hline(y+1, -24)
    c.rust(3, 2, color=PATINA)
    c.save("rusty_engine")


def sheet(material, variant, edges, deck=False):
    seed = 100 + variant*10 + (material == "top") + 300*deck
    c = grain(seed, (103, 106, 101) if deck else COPPER)
    if deck:
        c.rust(variant % 3 + 1, 2.1, strength=.55)
        for y in range(1, 16, 4):
            for x in range(1, 16, 4):
                if c.rng.random() < .22:
                    continue
                c.darken(x, y, -13)
                c.darken(x+1, y+(1 if (x+y)%8 == 2 else -1), 13)
    else:
        c.rust(1+variant%3, 2.4, color=PATINA, strength=.76)
        if variant >= 3:
            c.streaks(2, RUST_DARK)
        if edges:
            c.rust(2, 2.2, color=PATINA, strength=.65)
    return frame(c, edges)
