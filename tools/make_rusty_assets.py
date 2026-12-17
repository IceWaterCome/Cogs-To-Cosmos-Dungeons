#!/usr/bin/env python3
"""Draws the rusty decoration blocks: textures, block and item models, block states and names.

Run from the repository root:  python tools/make_rusty_assets.py   (needs Pillow)

Everything here is drawn from scratch: shapes are simple boxes, textures are made from noise, seams and rivets.
"""
import json
import math
import os
import random

from PIL import Image

ROOT = os.path.join(os.path.dirname(__file__), "..", "src", "main", "resources", "assets", "ctcdungeons")
TEX = os.path.join(ROOT, "textures", "block")
MODELS = os.path.join(ROOT, "models", "block")
ITEMS = os.path.join(ROOT, "models", "item")
STATES = os.path.join(ROOT, "blockstates")

IRON = (96, 90, 86)
RUST = (138, 70, 36)
RUST_DARK = (84, 44, 28)
RUST_LIGHT = (178, 102, 52)
COPPER = (150, 92, 62)
PATINA = (82, 140, 118)
WOOD = (84, 62, 42)
CANVAS = (206, 196, 170)
HOLE = (28, 24, 22)


# ---------------------------------------------------------------- drawing


def clamp(c):
    return max(0, min(255, int(c)))


def mix(a, b, t):
    return tuple(clamp(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, amount):
    return tuple(clamp(v + amount) for v in c[:3])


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

    def rivet(self, x, y):
        self.put(x, y, shade(self.get(x, y), 34))
        self.darken(x + 1, y + 1, 30)

    def hline(self, y, amount):
        for x in range(16):
            self.darken(x, y, amount)

    def vline(self, x, amount):
        for y in range(16):
            self.darken(x, y, amount)

    def circle(self, cx, cy, r0, r1, color, t=1.0):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if r0 <= d < r1:
                    self.tint(x, y, color, t)

    def holes(self, count, size=1.6):
        """Tears: transparent spots with frayed edges."""
        for _ in range(count):
            cx, cy = self.rng.uniform(3, 13), self.rng.uniform(3, 13)
            r = self.rng.uniform(size * 0.7, size * 1.4)
            for y in range(16):
                for x in range(16):
                    d = math.hypot(x + 0.5 - cx, (y + 0.5 - cy) * 1.3) + self.rng.uniform(-0.6, 0.6)
                    if d < r:
                        self.put(x, y, (0, 0, 0), 0)
                    elif d < r + 1:
                        self.darken(x, y, 40)

    def save(self, name):
        os.makedirs(TEX, exist_ok=True)
        image = Image.new("RGBA", (16, 16))
        image.putdata([p for row in self.px for p in row])
        image.save(os.path.join(TEX, name + ".png"))


def plate(seed, base=IRON, rust=5):
    c = Canvas(seed, base)
    c.rust(rust)
    c.streaks(3)
    c.border(26)
    for x, y in ((2, 2), (13, 2), (2, 13), (13, 13)):
        c.rivet(x, y)
    return c


def textures():
    plate(1).save("rusty_plate")

    c = plate(2, rust=3)
    c.circle(8, 8, 0, 5, HOLE)
    c.circle(8, 8, 5, 6, shade(IRON, -30))
    for y in range(6, 10):
        for x in range(6, 10):
            c.put(x, y, shade(RUST, c.rng.randint(-14, 8)))
    c.save("rusty_gearbox")

    c = Canvas(3, IRON, 6)
    for y in range(16):
        for x in range(16):
            band = (-26, -6, 14, -6)[x % 4]
            c.put(x, y, shade(IRON, band + c.rng.randint(-6, 6)))
    c.rust(4, 2.2)
    c.save("rusty_axle")

    c = Canvas(4, IRON, 6)
    c.circle(8, 8, 0, 9, shade(IRON, -8))
    c.circle(8, 8, 5, 6.5, shade(IRON, -34))
    c.rust(3, 2.5)
    c.save("rusty_axle_end")

    c = Canvas(5, shade(IRON, -6), 12)
    c.rust(7, 3.0, strength=0.9)
    c.streaks(4, RUST_DARK)
    c.save("rusty_cog")

    c = Canvas(6, COPPER, 10)
    c.rust(5, 3.0, color=PATINA, strength=0.8)
    c.rust(2, 2.0, color=RUST_DARK, strength=0.6)
    for y in (0, 7, 8, 15):
        c.hline(y, 22)
    c.save("rusty_pipe")

    c = Canvas(7, COPPER, 10)
    c.rust(6, 3.2, color=PATINA, strength=0.75)
    c.rust(3, 2.4, color=RUST, strength=0.7)
    c.streaks(5, PATINA)
    c.hline(0, 34)
    c.hline(15, 34)
    c.vline(0, 22)
    for x in (2, 6, 10, 14):
        c.rivet(x, 1)
        c.rivet(x, 13)
    c.save("rusty_tank")

    c = Canvas(8, COPPER, 8)
    c.rust(5, 3.0, color=PATINA, strength=0.7)
    c.border(30, 2)
    c.circle(8, 8, 3, 4.2, shade(COPPER, -40))
    c.save("rusty_tank_top")

    c = plate(9, base=shade(IRON, -12), rust=4)
    for x in (4, 8, 12):
        c.vline(x, 16)
    c.save("rusty_press")

    c = Canvas(10, shade(IRON, 8), 8)
    c.rust(3, 2.0, strength=0.6)
    c.border(30)
    c.save("rusty_press_head")

    c = plate(11, base=shade(IRON, -18), rust=6)
    c.save("rusty_basin")

    c = Canvas(12, COPPER, 10)
    c.rust(5, 3.0, color=PATINA, strength=0.7)
    for y in (2, 3, 12, 13):
        c.hline(y, 36)
    c.streaks(3, RUST_DARK)
    c.save("rusty_engine")

    c = plate(13, rust=4)
    c.circle(8, 8, 4, 6.5, shade(IRON, -26))
    c.circle(8, 8, 0, 2.5, RUST, 0.8)
    c.save("rusty_bearing")

    c = Canvas(14, CANVAS, 8)
    c.rust(4, 3.5, color=(150, 132, 100), strength=0.5)
    c.rust(2, 2.0, color=RUST, strength=0.35)
    for y in range(16):
        for x in range(16):
            if x in (0, 15) or y in (0, 15):
                if c.rng.random() < 0.45:
                    c.put(x, y, (0, 0, 0), 0)
    c.holes(3)
    c.save("torn_sail")

    c = Canvas(15, WOOD, 8)
    for y in range(16):
        for x in range(16):
            if (x * 7 + y * 3 + c.rng.randint(0, 3)) % 11 == 0:
                c.darken(x, y, 14)
    c.border(20)
    c.rust(2, 2.0, color=(60, 52, 40), strength=0.5)
    c.save("rusty_wood")

    rail_straight().save("rusty_rail")
    rail_corner().save("rusty_rail_corner")


def rail_straight():
    c = Canvas(16, (0, 0, 0), 0)
    for y in range(16):
        for x in range(16):
            c.put(x, y, (0, 0, 0), 0)
    for y0 in (1, 5, 9, 13):
        for y in (y0, y0 + 1):
            for x in range(1, 15):
                c.put(x, y, shade(WOOD, c.rng.randint(-10, 6) - (8 if y == y0 + 1 else 0)))
    for x0 in (2, 12):
        for y in range(16):
            for x in (x0, x0 + 1):
                c.put(x, y, shade(IRON, (10 if x == x0 else -14) + c.rng.randint(-6, 6)))
    for y in range(16):
        for x in (2, 3, 12, 13):
            if c.rng.random() < 0.45:
                c.tint(x, y, RUST, 0.8)
    return c


def rail_corner():
    """Rails turning from the south edge to the east edge, as the game's curved rail model expects."""
    c = Canvas(17, (0, 0, 0), 0)
    for y in range(16):
        for x in range(16):
            c.put(x, y, (0, 0, 0), 0)
    for k in range(5):
        a = math.radians(9 + k * 18)
        for r10 in range(10, 150):
            r = r10 / 10
            x, y = int(16 - r * math.cos(a)), int(16 - r * math.sin(a))
            c.put(x, y, shade(WOOD, c.rng.randint(-10, 6)))
            x2, y2 = int(16 - r * math.cos(a + 0.09)), int(16 - r * math.sin(a + 0.09))
            c.put(x2, y2, shade(WOOD, -10))
    for radius in (2.5, 13.5):
        for y in range(16):
            for x in range(16):
                d = math.hypot(x + 0.5 - 16, y + 0.5 - 16)
                if radius - 1 <= d < radius + 1:
                    c.put(x, y, shade(IRON, (10 if d < radius else -14) + c.rng.randint(-6, 6)))
                    if c.rng.random() < 0.45:
                        c.tint(x, y, RUST, 0.8)
    return c


# ---------------------------------------------------------------- models

FACES = ("north", "south", "west", "east", "up", "down")


def face_uv(face, f, t):
    """The default uv of a face, clamped into the texture when the element reaches outside the block."""
    (x0, y0, z0), (x1, y1, z1) = f, t
    if face in ("up", "down"):
        u0, v0, u1, v1 = x0, z0, x1, z1
    elif face in ("north", "south"):
        u0, v0, u1, v1 = x0, 16 - y1, x1, 16 - y0
    else:
        u0, v0, u1, v1 = z0, 16 - y1, z1, 16 - y0
    if min(u0, v0) < 0 or max(u1, v1) > 16:
        w, h = min(16, u1 - u0), min(16, v1 - v0)
        u0, v0, u1, v1 = 0, 0, w, h
    return [u0, v0, u1, v1]


def el(f, t, textures, rotation=None, faces=FACES):
    """An element; textures is one texture variable or a dict of face -> variable."""
    element = {"from": list(f), "to": list(t), "faces": {}}
    for face in faces:
        tex = textures if isinstance(textures, str) else textures.get(face, textures.get("side"))
        if tex:
            element["faces"][face] = {"texture": "#" + tex, "uv": face_uv(face, f, t)}
    if rotation:
        axis, angle = rotation
        element["rotation"] = {"angle": angle, "axis": axis, "origin": [8, 8, 8]}
    return element


def model(name, textures, elements, cutout=False):
    data = {"parent": "block/block", "textures": textures, "elements": elements}
    if cutout:
        data["render_type"] = "minecraft:cutout"
    write(os.path.join(MODELS, name + ".json"), data)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as out:
        json.dump(data, out, indent=2)
        out.write("\n")


def t(name):
    return "ctcdungeons:block/" + name


def models():
    shaft = el((6, 0, 6), (10, 16, 10), {"side": "axle", "up": "end", "down": "end"})
    model("rusty_shaft", {"axle": t("rusty_axle"), "end": t("rusty_axle_end"), "particle": t("rusty_axle")}, [shaft])

    cog = [shaft, el((2, 6, 2), (14, 10, 14), "cog"), el((2, 6, 2), (14, 10, 14), "cog", ("y", 45)),
           el((-1, 6.5, 6.5), (17, 9.5, 9.5), "cog"), el((6.5, 6.5, -1), (9.5, 9.5, 17), "cog"),
           el((-1, 6.5, 6.5), (17, 9.5, 9.5), "cog", ("y", 45)),
           el((-1, 6.5, 6.5), (17, 9.5, 9.5), "cog", ("y", -45)),
           el((5, 5.5, 5), (11, 10.5, 11), "cog")]
    cog_tex = {"axle": t("rusty_axle"), "end": t("rusty_axle_end"), "cog": t("rusty_cog"), "particle": t("rusty_cog")}
    model("rusty_cogwheel", cog_tex, cog)

    large = [shaft, el((-2, 6, -2), (18, 10, 18), "cog"), el((-2, 6, -2), (18, 10, 18), "cog", ("y", 45)),
             el((3, 5, 3), (13, 11, 13), "cog")]
    for angle in (0, 22.5, 45, -22.5, -45):
        large.append(el((-7, 6.5, 6.5), (23, 9.5, 9.5), "cog", ("y", angle) if angle else None))
    for angle in (0, 22.5, -22.5):
        large.append(el((6.5, 6.5, -7), (9.5, 9.5, 23), "cog", ("y", angle) if angle else None))
    model("rusty_large_cogwheel", cog_tex, large)

    model("rusty_gearbox", {"plate": t("rusty_plate"), "hole": t("rusty_gearbox"), "particle": t("rusty_plate")},
          [el((0, 0, 0), (16, 16, 16), {"side": "hole", "up": "plate", "down": "plate"})])

    pipe = {"pipe": t("rusty_pipe"), "particle": t("rusty_pipe")}
    model("rusty_pipe_core", pipe, [el((4, 4, 4), (12, 12, 12), "pipe")])
    model("rusty_pipe_arm", pipe, [el((5, 12, 5), (11, 16, 11), "pipe", faces=("north", "south", "west", "east")),
                                   el((4, 15, 4), (12, 16, 12), "pipe")])

    model("rusty_pump", {"plate": t("rusty_plate"), "pipe": t("rusty_pipe"), "particle": t("rusty_plate")},
          [el((3, 3, 3), (13, 13, 13), "plate"), el((2, 0, 2), (14, 3, 14), "pipe"), el((2, 13, 2), (14, 16, 14), "pipe"),
           el((6, 13, 0), (10, 15, 3), "plate")])

    write(os.path.join(MODELS, "rusty_tank.json"), {"parent": "block/cube_bottom_top", "textures": {
        "side": t("rusty_tank"), "top": t("rusty_tank_top"), "bottom": t("rusty_tank_top")}})

    model("rusty_press", {"side": t("rusty_press"), "top": t("rusty_gearbox"), "head": t("rusty_press_head"),
                          "particle": t("rusty_press")},
          [el((0, 10, 0), (16, 16, 16), {"side": "side", "up": "top", "down": "side"}),
           el((6, 6, 6), (10, 10, 10), "head"), el((3, 2, 3), (13, 6, 13), "head"), el((2, 0, 2), (14, 2, 14), "side")])

    basin = {"b": t("rusty_basin"), "particle": t("rusty_basin")}
    model("rusty_basin", basin,
          [el((1, 0, 1), (15, 2, 15), "b"), el((1, 2, 1), (15, 14, 3), "b"), el((1, 2, 13), (15, 14, 15), "b"),
           el((1, 2, 3), (3, 14, 13), "b"), el((13, 2, 3), (15, 14, 13), "b")])

    model("rusty_steam_engine", {"plate": t("rusty_plate"), "body": t("rusty_engine"), "axle": t("rusty_axle"),
                                 "particle": t("rusty_engine")},
          [el((1, 0, 1), (15, 3, 15), "plate"), el((3, 3, 3), (13, 13, 13), "body"), el((4, 13, 4), (12, 15, 12), "body"),
           el((7, 15, 7), (9, 16, 9), "axle"), el((1, 5, 6), (3, 11, 10), "plate"), el((13, 5, 6), (15, 11, 10), "plate")])

    model("rusty_bearing", {"plate": t("rusty_plate"), "top": t("rusty_bearing"), "hole": t("rusty_gearbox"),
                            "particle": t("rusty_plate")},
          [el((0, 0, 0), (16, 16, 16), {"side": "plate", "up": "top", "down": "hole"})])

    frame = [el((0, 6, 0), (16, 9, 2), "wood"), el((0, 6, 14), (16, 9, 16), "wood"),
             el((0, 6, 2), (2, 9, 14), "wood"), el((14, 6, 2), (16, 9, 14), "wood")]
    model("rusty_sail_frame", {"wood": t("rusty_wood"), "particle": t("rusty_wood")}, frame)
    model("torn_sail", {"wood": t("rusty_wood"), "canvas": t("torn_sail"), "particle": t("torn_sail")},
          frame + [el((2, 7, 2), (14, 8, 14), "canvas", faces=("up", "down"))], cutout=True)

    model("rusty_hand_crank", {"plate": t("rusty_plate"), "wood": t("rusty_wood"), "particle": t("rusty_wood")},
          [el((5, 0, 5), (11, 2, 11), "plate"), el((7, 2, 7), (9, 8, 9), "wood"), el((7, 6, 9), (9, 8, 15), "wood"),
           el((7, 8, 13), (9, 12, 15), "wood")])

    for name, parent, texture in (("rusty_rail", "block/rail_flat", "rusty_rail"),
                                  ("rusty_rail_corner", "block/rail_curved", "rusty_rail_corner"),
                                  ("rusty_rail_raised_ne", "block/template_rail_raised_ne", "rusty_rail"),
                                  ("rusty_rail_raised_sw", "block/template_rail_raised_sw", "rusty_rail")):
        write(os.path.join(MODELS, name + ".json"),
              {"parent": parent, "textures": {"rail": t(texture)}, "render_type": "minecraft:cutout"})


# ---------------------------------------------------------------- block states and items

FACING = {"up": {}, "down": {"x": 180}, "north": {"x": 90}, "south": {"x": 90, "y": 180},
          "east": {"x": 90, "y": 90}, "west": {"x": 90, "y": 270}}
AXIS = {"y": {}, "x": {"x": 90, "y": 90}, "z": {"x": 90}}


def state(name, variants):
    write(os.path.join(STATES, name + ".json"), {"variants": variants})


def blockstates():
    for name in ("rusty_shaft", "rusty_cogwheel", "rusty_large_cogwheel", "rusty_gearbox"):
        state(name, {f"axis={a}": {"model": t(name).replace("block/", "block/"), **r} for a, r in AXIS.items()})
    for name in ("rusty_pump", "rusty_steam_engine", "rusty_bearing", "rusty_sail_frame", "torn_sail",
                 "rusty_hand_crank"):
        state(name, {f"facing={f}": {"model": t(name), **r} for f, r in FACING.items()})
    for name in ("rusty_tank", "rusty_press", "rusty_basin"):
        state(name, {"": {"model": t(name)}})
    parts = [{"apply": {"model": t("rusty_pipe_core")}}]
    for f, r in FACING.items():
        parts.append({"when": {f: "true"}, "apply": {"model": t("rusty_pipe_arm"), **r}})
    write(os.path.join(STATES, "rusty_pipe.json"), {"multipart": parts})
    state("rusty_rail", {
        "shape=north_south": {"model": t("rusty_rail")},
        "shape=east_west": {"model": t("rusty_rail"), "y": 90},
        "shape=ascending_east": {"model": t("rusty_rail_raised_ne"), "y": 90},
        "shape=ascending_west": {"model": t("rusty_rail_raised_sw"), "y": 90},
        "shape=ascending_north": {"model": t("rusty_rail_raised_ne")},
        "shape=ascending_south": {"model": t("rusty_rail_raised_sw")},
        "shape=south_east": {"model": t("rusty_rail_corner")},
        "shape=south_west": {"model": t("rusty_rail_corner"), "y": 90},
        "shape=north_west": {"model": t("rusty_rail_corner"), "y": 180},
        "shape=north_east": {"model": t("rusty_rail_corner"), "y": 270},
    })


NAMES = {
    "rusty_shaft": ("Rusty Shaft", "锈蚀传动杆"),
    "rusty_cogwheel": ("Rusty Cogwheel", "锈蚀齿轮"),
    "rusty_large_cogwheel": ("Rusty Large Cogwheel", "锈蚀大齿轮"),
    "rusty_gearbox": ("Rusty Gearbox", "锈蚀齿轮箱"),
    "rusty_pump": ("Rusty Pump", "锈蚀泵"),
    "rusty_pipe": ("Rusty Pipe", "锈蚀管道"),
    "rusty_tank": ("Rusty Tank", "锈蚀储罐"),
    "rusty_press": ("Rusty Press", "锈蚀压机"),
    "rusty_basin": ("Rusty Basin", "锈蚀工作盆"),
    "rusty_steam_engine": ("Rusty Steam Engine", "锈蚀蒸汽机"),
    "rusty_bearing": ("Rusty Bearing", "锈蚀轴承"),
    "rusty_sail_frame": ("Rotten Sail Frame", "腐朽帆框"),
    "torn_sail": ("Torn Sail", "破损的帆"),
    "rusty_hand_crank": ("Rusty Hand Crank", "锈蚀手摇曲柄"),
    "rusty_rail": ("Rusty Rail", "锈蚀铁轨"),
}


def items():
    for name in NAMES:
        if name == "rusty_rail":
            write(os.path.join(ITEMS, name + ".json"),
                  {"parent": "item/generated", "textures": {"layer0": t("rusty_rail")}})
        else:
            write(os.path.join(ITEMS, name + ".json"), {"parent": "ctcdungeons:block/" + name
                                                        if name != "rusty_pipe" else t("rusty_pipe_core")})


def lang():
    for code, index, tooltip in (("en_us", 0, "Decoration from a ruin: does nothing, drops nothing"),
                                 ("zh_cn", 1, "废墟里的装饰：没有功能，破坏后不掉落")):
        path = os.path.join(ROOT, "lang", code + ".json")
        with open(path, encoding="utf-8") as src:
            data = json.load(src)
        for name, names in NAMES.items():
            data["block.ctcdungeons." + name] = names[index]
        data["tooltip.ctcdungeons.rusty"] = tooltip
        with open(path, "w", encoding="utf-8") as out:
            json.dump(data, out, indent=2, ensure_ascii=False)
            out.write("\n")


if __name__ == "__main__":
    textures()
    models()
    blockstates()
    items()
    lang()
    print("rusty blocks written")
