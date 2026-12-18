#!/usr/bin/env python3
"""Draws the rusty decoration blocks: textures, block and item models, block states and names.

Run from the repository root:  python tools/make_rusty_assets.py

Everything here is drawn from scratch: shapes are simple boxes, textures are made from noise, seams and rivets.
"""
from itertools import combinations
import json
import os
from foundry import dungeon, sail_canvas
from weathered import PIPE_FINISHES, machinery, sheet

ROOT = os.path.join(os.path.dirname(__file__), "..", "src", "main", "resources", "assets", "ctcdungeons")
MODELS = os.path.join(ROOT, "models", "block")
ITEMS = os.path.join(ROOT, "models", "item")
STATES = os.path.join(ROOT, "blockstates")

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

    # Build a recessed web, octagonal rim and separate teeth. Each adjoining
    # segment has slightly different thickness to keep overlapping faces apart.
    cog_tex = {"axle": t("rusty_axle"), "end": t("rusty_axle_end"),
               "cog": t("rusty_cog"), "particle": t("rusty_cog")}

    def wheel(large):
        outer, tip, hub = (11, 15, 4) if large else (6, 9, 3)
        half = 4.6 if large else 2.5
        parts = [shaft, el((8-hub, 5, 8-hub), (8+hub, 11, 8+hub), "plate")]
        for axis in (0, 2):
            for sign in (-1, 1):
                def segment(start, end, width, depth, angle, finish="cog"):
                    lo, hi = sorted((8+sign*start, 8+sign*end))
                    a, b = [8-width, 8-depth, 8-width], [8+width, 8+depth, 8+width]
                    a[axis], b[axis] = lo, hi
                    parts.append(el(a, b, finish, ("y", angle) if angle else None))

                for angle in (0, 45):
                    segment(0, outer-1, 1.25, 1.2+axis*.025+angle*.002, angle)
                    segment(outer-2.6, outer, half, 2 if angle == 0 else 1.94, angle)
                for angle in ((0, 45, 22.5, -22.5) if large else (0, 45)):
                    segment(outer-.75, tip, 1.45, 1.65, angle, "tooth")
        return parts

    cog_tex["plate"] = t("rusty_hub")
    cog_tex["tooth"] = t("rusty_tooth")
    model("rusty_cogwheel", cog_tex, wheel(False))
    model("rusty_large_cogwheel", cog_tex, wheel(True))

    model("rusty_gearbox", {"plate": t("rusty_plate"), "hole": t("rusty_gearbox"), "particle": t("rusty_plate")},
          [el((0, 0, 0), (16, 16, 16), {"side": "hole", "up": "plate", "down": "plate"})])

    # Straight runs and tees share the same six-pixel bore. A single collar
    # surrounds the centre only on two-way, perpendicular elbows.
    for suffix in PIPE_FINISHES:
        metal = {"pipe": t("rusty_pipe"+suffix), "particle": t("rusty_pipe")}
        model("rusty_pipe_core"+suffix, metal, [el((5, 5, 5), (11, 11, 11), "pipe")])
        model("rusty_pipe_arm"+suffix, metal, [
            el((5, 11, 5), (11, 16, 11), "pipe", faces=("north", "south", "west", "east"))])
    model("rusty_pipe_elbow", {"band": t("rusty_band"), "particle": t("rusty_pipe")},
          [el((4, 4, 4), (12, 12, 12), "band")])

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
    parts = [{"apply": [{"model": t("rusty_pipe_core"+s)} for s in PIPE_FINISHES]}]
    for f, r in FACING.items():
        parts.append({"when": {f: "true"}, "apply": [{"model": t("rusty_pipe_arm"+s), **r} for s in PIPE_FINISHES]})
    elbows = []
    for a, b in combinations(FACING, 2):
        if not any(i*j for i, j in zip(DIRS[a], DIRS[b])):
            elbows.append({f: str(f in (a, b)).lower() for f in FACING})
    parts.append({"when": {"OR": elbows}, "apply": {"model": t("rusty_pipe_elbow")}})
    write(os.path.join(STATES, "rusty_pipe.json"), {"multipart": parts})


NAMES = {
    "weathered_deck": ("Weathered Steel Deck", "风化钢甲板"),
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
}


def items():
    for name in NAMES:
        parent = {"weathered_deck": t("weathered_deck/item"), "rusty_pipe": t("rusty_pipe_core"), "rusty_tank": t("rusty_tank/item"),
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
SHEET_VARIANTS = tuple((i, 1) for i in range(6))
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


def connected_sheet(block):
    for material in ("side", "top"):
        for edges, name in masks():
            for variant, _ in SHEET_VARIANTS:
                tex = f"{block}/{material}_{name}_{variant}"
                face = sheet(material, variant, edges, block == "weathered_deck")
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
    write(os.path.join(MODELS, block, "item.json"), {"parent": "block/cube_bottom_top", "textures": {
        "side": t(f"{block}/side_{full}_0"), "top": t(f"{block}/top_{full}_0"),
        "bottom": t(f"{block}/top_{full}_0")}})

    # Which world direction each texture edge of a face looks at (default uv, then the piece's rotation)
    parts = []
    faces = [(f, {"y": r}, "side", {"top": "up", "bottom": "down", "left": "east", "right": "west"})
             for f, r in (("north", 0), ("east", 90), ("south", 180), ("west", 270))]
    faces += [("up", {}, "top", {"top": "north", "bottom": "south", "left": "west", "right": "east"}),
              ("down", {"x": 180}, "top", {"top": "north", "bottom": "south", "left": "west", "right": "east"})]
    for face, rot, material, looks in faces:
        for edges, name in masks():
            # The face itself is always drawn; the game culls it against a neighbouring plate (a full block), so a
            # stale connection flag can never leave a hole. The flags only decide where the seams go.
            when = {}
            for edge in EDGES:
                when[turn(looks[edge], rot)] = "false" if edge in edges else "true"
            apply = [{"model": t(f"{block}/{material}_{name}_{v}"), "weight": w, **rot} for v, w in SHEET_VARIANTS]
            parts.append({"when": when, "apply": apply})
    write(os.path.join(STATES, block + ".json"), {"multipart": parts})


def connected():
    connected_sheet("rusty_tank")
    connected_sheet("weathered_deck")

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
    machinery()
    dungeon()
    models()
    blockstates()
    connected()
    items()
    lang()
    print("rusty blocks written")
