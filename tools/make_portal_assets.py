#!/usr/bin/env python3
"""Generate one looping flow field for the square portals up to 9 x 9. Standard library only."""
import json
import math
from pathlib import Path

from foundry import png

ASSETS = Path(__file__).resolve().parents[1] / "src/main/resources/assets/ctcdungeons"
SIZE = 128
FRAMES = 32
BASE = "ctcdungeons:block/dungeon_portal"


def frame(index):
    # Use the central 108 pixels for 36 px per default tile or 12 px at 9 x 9.
    time = math.tau * index / FRAMES
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            u, v = (x-63.5)/54, (y-63.5)/54
            r = math.hypot(u, v)
            angle = math.atan2(v, u)
            bend = .38*math.sin(3*angle+6*r-time) + .24*math.sin(5*angle-9*r+time)
            spiral = 3*angle + 13*r + bend + time
            mist = (.5+.5*math.cos(spiral))**3
            thread = (.5+.5*math.cos(2*spiral + 2*math.sin(angle+time)))**6
            eddy = (.5+.5*math.sin(7*angle+23*r+2*time))**3
            # Black, quiet eye. Thin graphite eddies break into the surrounding stone.
            fade = min(1, max(0, (r-.19)/.7))
            fade = fade*fade*(3-2*fade)
            rim = max(0, min(1, (1.19-r)*3.8))
            value = fade*(17+10*r + rim*(27*mist+15*thread+10*eddy))
            tint = fade*rim*(3+6*mist)
            row.append((int(value*.91), int(value*.95), int(value+tint), 255))
        rows.append(row)
    return rows


def write(path, data):
    (ASSETS / path).write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")


def model(uv):
    faces = {side: {"texture": "#void", "uv": uv if side == "up" else [7, 7, 9, 9], "cullface": side}
             for side in ("north", "south", "west", "east", "up", "down")}
    return {"parent": "minecraft:block/block", "textures": {"void": BASE, "particle": BASE},
            "elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}]}


def fringe(index):
    """One periodic strip and its matching corner, packed into the same sprite."""
    phase = math.tau*index/FRAMES
    rows = []
    for y in range(32):
        row = []
        for x in range(32):
            u = math.tau*(x+.5)/32
            if y < 8:
                d = (7.5-y)/8
                wave = math.sin(u)*(.18*math.sin(3*u+phase)+.09*math.cos(5*u-2*phase))
                d /= .92+wave
            elif 12 <= y < 20 and x < 8:
                d = math.hypot(7.5-x, 19.5-y)/(8*.92)
            else:
                d = 1
            fade = min(1, max(0, d))
            alpha = 1-fade*fade*(3-2*fade)
            row.append((24, 25, 29, int(252*alpha)))
        rows.append(row)
    return rows


def lip_model(corner):
    # Slight height bias keeps coplanar stone from flickering through the overlay.
    start = [-4, 16.04, -4] if corner else [0, 16.04, -4]
    end = [0, 16.04, 0] if corner else [16, 16.04, 0]
    uv = [0, 6, 4, 10] if corner else [0, 0, 16, 4]
    return {"parent": "minecraft:block/block", "render_type": "minecraft:translucent",
            "ambientocclusion": False, "textures": {"mist": BASE+"_mist", "particle": BASE},
            "elements": [{"from": start, "to": end,
                          "faces": {"up": {"texture": "#mist", "uv": uv}}}]}


def main():
    for suffix, draw in (("", frame), ("_mist", fringe)):
        path = "textures/block/dungeon_portal"+suffix+".png"
        png(ASSETS / path, [row for i in range(FRAMES) for row in draw(i)])
        write(path+".mcmeta", {"animation": {"frametime": 3, "interpolate": True}})
    write("models/item/dungeon_portal.json", {"parent": BASE})
    parts = []
    borders = [[] for _ in range(8)]
    for side in range(1, 10):
        def edge(i):
            return round(1.25 + 13.5*i/side, 6)

        for z in range(side):
            for x in range(side):
                suffix = "" if side == 1 else f"_{x}{z}" if side == 3 else f"_{side}_{x}{z}"
                uv = [edge(x), edge(z), edge(x+1), edge(z+1)]
                write(f"models/block/dungeon_portal{suffix}.json", model(uv))
                tile = str(len(parts))
                parts.append({"when": {"tile": tile}, "apply": {"model": BASE+suffix}})
                edges = [z == 0, x == side-1, z == side-1, x == 0]
                for i, exposed in enumerate(edges):
                    if exposed:
                        borders[i].append(tile)
                        if edges[i-1]:
                            borders[i+4].append(tile)
    for corner, suffix in enumerate(("_edge", "_corner")):
        write(f"models/block/dungeon_portal{suffix}.json", lip_model(corner))
        for i in range(4):
            parts.append({"when": {"tile": "|".join(borders[4*corner+i])},
                          "apply": {"model": BASE+suffix, "y": 90*i}})
    write("blockstates/dungeon_portal.json", {"multipart": parts})


if __name__ == "__main__":
    main()
