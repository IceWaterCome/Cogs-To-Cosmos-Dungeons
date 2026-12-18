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
    # At the default 3 x 3 size, 54 stepped samples across the pit approximate
    # the pixel pitch of the surrounding stone. Neighbouring tiles share the same field.
    t = math.tau*index/FRAMES
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            u, v = (x//2-31.5)/27, (y//2-31.5)/27
            a = math.atan2(v, u)
            r = math.hypot(u, v)
            # Stationary, chipped rock edge; only the wisps move over it.
            chip = ((x//2*7919 ^ y//2*3571) % 97)/97 - .5
            radius = r + .047*math.sin(5*a+.8) + .045*math.cos(9*a) + .028*math.sin(17*a) + .13*chip
            flow = 3*a + 10*r + t + .6*math.sin(4*a-7*r+t) + .48*chip
            wisp = (.5+.5*math.cos(flow))**3
            curl = (.5+.5*math.sin(7*a+21*r+2*t+.8*math.cos(flow)))**4
            # Reveal the actual block beneath the vortex well before the tile boundary.
            mask = min(1, max(0, (1.01-radius+.08*wisp)/.39))
            mask *= min(1, max(0, (1.01-max(abs(u), abs(v)))/.14))
            opacity = mask*mask*(3-2*mask)
            fade = min(1, max(0, (radius-.17)*2.1))
            value = max(0, int(fade*(9+22*wisp+12*curl+9*chip)/4)*4)
            row.append((value, value, value+int(fade*(3+5*wisp)), round(255*opacity)))
        rows.append(row)
    return rows


def write(path, data):
    (ASSETS / path).write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")


def model(uv):
    # Independent translucent layer so the four corners reveal real blackstone,
    # including any texture pack installed on the client.
    return {"parent": "minecraft:block/block", "render_type": "minecraft:translucent",
            "ambientocclusion": False, "textures": {"void": BASE, "particle": BASE},
            "elements": [{"from": [0, 16.04, 0], "to": [16, 16.04, 16],
                          "faces": {"up": {"texture": "#void", "uv": uv}}}]}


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
            row.append((10, 10, 14, int(48*alpha)))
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
    write("models/item/dungeon_portal.json", {"parent": "minecraft:block/cube_all",
          "render_type": "minecraft:translucent", "textures": {"all": BASE}})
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
    parts.insert(0, {"apply": {"model": "minecraft:block/blackstone"}})
    for corner, suffix in enumerate(("_edge", "_corner")):
        write(f"models/block/dungeon_portal{suffix}.json", lip_model(corner))
        for i in range(4):
            parts.append({"when": {"tile": "|".join(borders[4*corner+i])},
                          "apply": {"model": BASE+suffix, "y": 90*i}})
    write("blockstates/dungeon_portal.json", {"multipart": parts})


if __name__ == "__main__":
    main()
