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
        os.makedirs(os.path.dirname(os.path.join(TEX, name)), exist_ok=True)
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
    """Rails turning from the south edge to the east edge, as the game's curved rail model expects: two arcs around
    the south-east corner (the straight rails sit 5 pixels either side of the middle), with radial ties."""
    c = Canvas(17, (0, 0, 0), 0)
    for y in range(16):
        for x in range(16):
            c.put(x, y, (0, 0, 0), 0)
    # Three ties, from just inside the inner rail to just outside the outer one, so they do not crowd at the corner
    ties = [math.radians(a) for a in (12, 45, 78)]
    for y in range(16):
        for x in range(16):
            dx, dy = 16 - (x + 0.5), 16 - (y + 0.5)
            r, a = math.hypot(dx, dy), math.atan2(dy, dx)
            if 3.0 <= r <= 15.0 and any(abs(a - t0) * r <= 1.1 for t0 in ties):
                c.put(x, y, shade(WOOD, c.rng.randint(-8, 6)))
    for y in range(16):
        for x in range(16):
            r = math.hypot(16 - (x + 0.5), 16 - (y + 0.5))
            for radius in (3.0, 13.0):
                if radius - 1.0 <= r < radius + 1.0:
                    c.put(x, y, shade(IRON, (10 if r < radius else -14) + c.rng.randint(-6, 6)))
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

    # Overlapping disks and crossing teeth would share top and bottom faces and flicker (z-fighting), so each one
    # is a little thinner than the one before.
    def bars(length, angles_x, angles_z):
        out = []
        for k, (along, angle) in enumerate([("x", a) for a in angles_x] + [("z", a) for a in angles_z]):
            y0, y1 = 6.5 + 0.06 * k, 9.5 - 0.06 * k
            lo, hi = 8 - length / 2, 8 + length / 2
            f, t2 = ((lo, y0, 6.5), (hi, y1, 9.5)) if along == "x" else ((6.5, y0, lo), (9.5, y1, hi))
            out.append(el(f, t2, "cog", ("y", angle) if angle else None))
        return out

    cog = [shaft, el((2, 6, 2), (14, 10, 14), "cog"), el((2, 6.04, 2), (14, 9.96, 14), "cog", ("y", 45)),
           el((5, 5.5, 5), (11, 10.5, 11), "cog")] + bars(18, (0, 45, -45), (0,))
    cog_tex = {"axle": t("rusty_axle"), "end": t("rusty_axle_end"), "cog": t("rusty_cog"), "particle": t("rusty_cog")}
    model("rusty_cogwheel", cog_tex, cog)

    large = [shaft, el((-2, 6, -2), (18, 10, 18), "cog"), el((-2, 6.04, -2), (18, 9.96, 18), "cog", ("y", 45)),
             el((3, 5, 3), (13, 11, 13), "cog")] + bars(30, (0, 22.5, 45, -22.5, -45), (0, 22.5, -22.5))
    model("rusty_large_cogwheel", cog_tex, large)

    model("rusty_gearbox", {"plate": t("rusty_plate"), "hole": t("rusty_gearbox"), "particle": t("rusty_plate")},
          [el((0, 0, 0), (16, 16, 16), {"side": "hole", "up": "plate", "down": "plate"})])

    pipe = {"pipe": t("rusty_pipe"), "particle": t("rusty_pipe")}
    model("rusty_pipe_core", pipe, [el((4, 4, 4), (12, 12, 12), "pipe")])
    model("rusty_pipe_arm", pipe, [el((5, 12, 5), (11, 16, 11), "pipe", faces=("north", "south", "west", "east")),
                                   el((4, 15, 4), (12, 16, 12), "pipe")])

    model("rusty_pump", {"plate": t("rusty_plate"), "pipe": t("rusty_pipe"), "particle": t("rusty_plate")},
          [el((3, 3, 3), (13, 13, 13), "plate"), el((2, 0, 2), (14, 3, 14), "pipe"), el((2, 13, 2), (14, 16, 14), "pipe"),
           el((6, 13.5, 0), (10, 15, 2), "plate")])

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
    for name in ("rusty_pump", "rusty_steam_engine", "rusty_bearing", "rusty_hand_crank"):
        state(name, {f"facing={f}": {"model": t(name), **r} for f, r in FACING.items()})
    for name in ("rusty_press", "rusty_basin"):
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
            parent = {"rusty_pipe": t("rusty_pipe_core"), "rusty_tank": t("rusty_tank/item"),
                      "rusty_sail_frame": t("sail/frame_item"), "torn_sail": t("sail/sail_item")}.get(name, t(name))
            write(os.path.join(ITEMS, name + ".json"), {"parent": parent})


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


# ---------------------------------------------------------------- connected tanks and sails
#
# A tank face shows a seam only along the edges where no other tank block continues; a sail shows frame bars only
# where no other sail continues. Each face (tank) or edge (sail) is its own multipart piece chosen by the block's six
# connection flags, and each piece picks one of a few weighted, randomly placed damage variants.

DIRS = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, 1, 0),
        "down": (0, -1, 0)}
NAME_OF = {v: k for k, v in DIRS.items()}
EDGES = ("top", "bottom", "left", "right")
TANK_VARIANTS = ((0, 5), (1, 2), (2, 1))  # (variant, weight): clean, streaked, dented and holed
SAIL_VARIANTS = ((0, 4), (1, 2), (2, 1))  # a few holes, a long tear, shredded


def turn(direction, rot):
    """Where a model direction ends up under a block state rotation (x first, then y, as the game does)."""
    x, y, z = DIRS[direction]
    for _ in range(rot.get("x", 0) // 90):
        x, y, z = x, z, -y
    for _ in range(rot.get("y", 0) // 90):
        x, z = -z, x
    return NAME_OF[(x, y, z)]


def masks():
    """Every combination of edges that get a seam or bar, as a short name like 'tbl-'."""
    for bits in range(16):
        edges = [EDGES[i] for i in range(4) if bits & (1 << i)]
        yield edges, "".join(e[0] if e in edges else "-" for e in EDGES)


def tank_face(material, variant, edges):
    c = Canvas(100 + variant * 10 + (material == "top"), COPPER, 10)
    c.rust(6, 3.2, color=PATINA, strength=0.75)
    c.rust(3, 2.4, color=RUST, strength=0.7)
    if variant == 1:
        c.streaks(9, PATINA)
        c.streaks(5, RUST_DARK)
        c.rust(4, 2.5, color=RUST_DARK, strength=0.6)
    if variant == 2:
        for (x, y) in ((5, 6), (6, 6), (5, 7), (6, 7), (7, 7), (6, 8), (10, 10), (11, 10)):
            c.put(x, y, shade(HOLE, c.rng.randint(-6, 6)))
        for (x, y) in ((4, 5), (5, 5), (7, 6), (8, 7), (7, 8), (5, 8), (4, 7), (9, 9), (12, 10), (10, 11), (11, 11)):
            c.put(x, y, shade(RUST_LIGHT, c.rng.randint(-10, 10)))
        c.circle(11.5, 4.5, 0, 2.6, shade(COPPER, -36), 0.6)
    run = {"top": [(x, 0) for x in range(16)], "bottom": [(x, 15) for x in range(16)],
           "left": [(0, y) for y in range(16)], "right": [(15, y) for y in range(16)]}
    inner = {"top": (0, 1), "bottom": (0, -1), "left": (1, 0), "right": (-1, 0)}
    for edge in edges:
        for x, y in run[edge]:
            c.darken(x, y, 40)
        if material == "side":
            dx, dy = inner[edge]
            for k, (x, y) in enumerate(run[edge]):
                c.darken(x + dx, y + dy, 12)
                if k % 4 == 2:
                    c.rivet(x + dx, y + dy)
        else:
            dx, dy = inner[edge]
            for x, y in run[edge]:
                c.darken(x + dx, y + dy, 22)
    return c


def sail_canvas(variant):
    c = Canvas(200 + variant, CANVAS, 8)
    c.rust(4, 3.5, color=(150, 132, 100), strength=0.5)
    c.rust(2, 2.0, color=RUST, strength=0.35)
    if variant == 0:
        c.holes(2, 1.3)
    elif variant == 1:
        for x in range(16):
            y = int(5 + 4 * math.sin(x / 3.0) + c.rng.randint(0, 1))
            for dy in range(-1, 2):
                c.put(x, y + dy, (0, 0, 0), 0)
            c.darken(x, y + 2, 40)
            c.darken(x, y - 2, 40)
        c.holes(1, 1.2)
    else:
        for x in range(16):
            if x % 5 in (1, 2) or c.rng.random() < 0.15:
                for y in range(16):
                    if y > 3 + (x * 7) % 5 or c.rng.random() < 0.2:
                        c.put(x, y, (0, 0, 0), 0)
    return c


def connected():
    for material in ("side", "top"):
        for edges, name in masks():
            for variant, _ in TANK_VARIANTS:
                tex = f"rusty_tank/{material}_{name}_{variant}"
                face = tank_face(material, variant, edges)
                face.save(tex)
                if material == "side":
                    plane = {"from": [0, 0, 0], "to": [16, 16, 0],
                             "faces": {"north": {"texture": "#t", "cullface": "north"}}}
                else:
                    plane = {"from": [0, 16, 0], "to": [16, 16, 16],
                             "faces": {"up": {"texture": "#t", "cullface": "up"}}}
                write(os.path.join(MODELS, tex + ".json"),
                      {"parent": "block/block", "textures": {"t": t(tex), "particle": t(tex)}, "elements": [plane]})
    full = "tblr"
    write(os.path.join(MODELS, "rusty_tank", "item.json"), {"parent": "block/cube_bottom_top", "textures": {
        "side": t(f"rusty_tank/side_{full}_0"), "top": t(f"rusty_tank/top_{full}_0"),
        "bottom": t(f"rusty_tank/top_{full}_0")}})

    # Which world direction each texture edge of a face looks at (default uv, then the piece's rotation)
    parts = []
    faces = [(f, {"y": r}, "side", {"top": "up", "bottom": "down", "left": "east", "right": "west"})
             for f, r in (("north", 0), ("east", 90), ("south", 180), ("west", 270))]
    faces += [("up", {}, "top", {"top": "north", "bottom": "south", "left": "west", "right": "east"}),
              ("down", {"x": 180}, "top", {"top": "north", "bottom": "south", "left": "west", "right": "east"})]
    for face, rot, material, looks in faces:
        for edges, name in masks():
            when = {face: "false"}
            for edge in EDGES:
                when[turn(looks[edge], rot)] = "false" if edge in edges else "true"
            apply = [{"model": t(f"rusty_tank/{material}_{name}_{v}"), "weight": w, **rot} for v, w in TANK_VARIANTS]
            parts.append({"when": when, "apply": apply})
    write(os.path.join(STATES, "rusty_tank.json"), {"multipart": parts})

    # Sails: pieces drawn for facing up; bars on the north/south edges run the full width, west/east bars stop
    # short of the corners and get corner pieces when the bar across is missing, so no two bars overlap.
    wood = {"wood": t("rusty_wood"), "particle": t("rusty_wood")}
    pieces = {"bar_north": ((0, 6, 0), (16, 9, 2)), "bar_south": ((0, 6, 14), (16, 9, 16)),
              "bar_west": ((0, 6, 2), (2, 9, 14)), "bar_east": ((14, 6, 2), (16, 9, 14)),
              "corner_west_north": ((0, 6, 0), (2, 9, 2)), "corner_west_south": ((0, 6, 14), (2, 9, 16)),
              "corner_east_north": ((14, 6, 0), (16, 9, 2)), "corner_east_south": ((14, 6, 14), (16, 9, 16))}
    for piece, (f, to) in pieces.items():
        model("sail/" + piece, wood, [el(f, to, "wood")])
    for variant, _ in SAIL_VARIANTS:
        sail_canvas(variant).save(f"sail/canvas_{variant}")
        model(f"sail/canvas_{variant}", {"canvas": t(f"sail/canvas_{variant}"), "particle": t(f"sail/canvas_{variant}")},
              [el((0, 7, 0), (16, 8, 16), "canvas", faces=("up", "down"))], cutout=True)
    bars = [el(*pieces[p], "wood") for p in ("bar_north", "bar_south", "bar_west", "bar_east")]
    model("sail/frame_item", wood, bars)
    model("sail/sail_item", {**wood, "canvas": t("sail/canvas_0")},
          bars + [el((2, 7, 2), (14, 8, 14), "canvas", faces=("up", "down"))], cutout=True)

    for block, canvas in (("rusty_sail_frame", False), ("torn_sail", True)):
        parts = []
        for facing, rot in FACING.items():
            for side in ("north", "south", "west", "east"):
                parts.append({"when": {"facing": facing, turn(side, rot): "false"},
                              "apply": {"model": t("sail/bar_" + side), **rot}})
            for side in ("west", "east"):
                for end in ("north", "south"):
                    parts.append({"when": {"facing": facing, turn(side, rot): "false", turn(end, rot): "true"},
                                  "apply": {"model": t(f"sail/corner_{side}_{end}"), **rot}})
            if canvas:
                parts.append({"when": {"facing": facing},
                              "apply": [{"model": t(f"sail/canvas_{v}"), "weight": w, **rot} for v, w in SAIL_VARIANTS]})
        write(os.path.join(STATES, block + ".json"), {"multipart": parts})


if __name__ == "__main__":
    textures()
    models()
    blockstates()
    connected()
    items()
    lang()
    print("rusty blocks written")
