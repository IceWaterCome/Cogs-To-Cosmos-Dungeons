"""Draw the dungeon teleporter item texture (16 x 16): a copper ring around a black vortex, an amethyst on top."""
import math
import os
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "src", "main", "resources",
                   "assets", "ctcdungeons", "textures", "item", "dungeon_teleporter.png")

COPPER = [(0x6d, 0x3a, 0x25), (0xa0, 0x56, 0x34), (0xc8, 0x76, 0x4b), (0xe8, 0x9f, 0x6e)]
VOID = [(0x08, 0x06, 0x0c), (0x16, 0x10, 0x20), (0x2a, 0x1b, 0x3d), (0x45, 0x2a, 0x63)]
AMETHYST = [(0x4a, 0x2a, 0x7a), (0x8a, 0x5c, 0xc9), (0xcf, 0xa0, 0xf3)]


def main():
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    cx, cy = 7.5, 9.0
    for y in range(16):
        for x in range(16):
            dx, dy = x - cx, y - cy
            r = math.hypot(dx, dy)
            if r <= 3.6:
                # Spiral arms: shade by angle plus radius.
                a = math.atan2(dy, dx)
                arm = (math.sin(2 * a + r * 1.6) + 1) / 2
                level = int(arm * 2.2 + (3.6 - r) / 3.6 * 0.9)
                px[x, y] = VOID[min(level, 3)] + (255,)
            elif r <= 5.9:
                # Ring lit from the top left.
                light = (-dx - dy) / max(r, 0.1)
                edge = 0 if r > 5.3 else 1
                shade = 1 + edge + (1 if light > 0.35 else 0) - (1 if light < -0.45 else 0)
                px[x, y] = COPPER[max(0, min(shade, 3))] + (255,)
    # Crystal on top of the ring.
    crystal = {
        (7, 0): 2, (8, 0): 1,
        (6, 1): 2, (7, 1): 2, (8, 1): 1, (9, 1): 0,
        (6, 2): 1, (7, 2): 2, (8, 2): 1, (9, 2): 0,
        (7, 3): 1, (8, 3): 0,
    }
    for (x, y), c in crystal.items():
        px[x, y] = AMETHYST[c] + (255,)
    # A spark in the vortex eye.
    px[7, 9] = AMETHYST[2] + (255,)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    if os.environ.get("PREVIEW"):
        img.resize((256, 256), Image.NEAREST).save(os.environ["PREVIEW"])


if __name__ == "__main__":
    main()
