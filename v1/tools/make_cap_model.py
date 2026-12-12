"""Round button caps for the 12x12 tact switches (A24 style, d 11.6 mm), one WRL per colour.
Origin = footprint origin (pad 1); switch body centre at (+6.25, +2.5), actuator top at z 8.5."""
import os
import math
from make_knob_model import cyl, shape

DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib", "BTN_CAP.3dshapes")
COLOURS = {"blue": (0.10, 0.30, 0.75), "green": (0.10, 0.65, 0.20), "red": (0.80, 0.10, 0.10)}
CX, CY = 6.25, 2.5


def cyl2(cx, cy, r, z1, z2, rgb, n=48):
    """closed cylinder drawn with both face windings (shades correctly from any side)"""
    p = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z)
         for z in (z1, z2) for i in range(n)] + [(cx, cy, z1), (cx, cy, z2)]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    f += [(2 * n, (i + 1) % n, i) for i in range(n)] + [(2 * n + 1, n + i, n + (i + 1) % n) for i in range(n)]
    f += [tuple(reversed(x)) for x in f]
    return shape(p, f, rgb)


def disc(cx, cy, r, z, rgb, n=48):
    p = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n), z) for i in range(n)]
    p.append((cx, cy, z))
    f = [(n, i, (i + 1) % n) for i in range(n)] + [(n, (i + 1) % n, i) for i in range(n)]
    return shape(p, f, rgb)


def main():
    os.makedirs(DIR, exist_ok=True)
    for name, rgb in COLOURS.items():
        dark = tuple(c * 0.75 for c in rgb)
        parts = [cyl2(CX, CY, 5.8, 6.2, 7.4, dark),      # skirt
                 cyl2(CX, CY, 5.3, 7.4, 11.2, rgb),      # body
                 disc(CX, CY, 5.3, 11.21, rgb)]             # top face, both windings
        path = os.path.join(DIR, f"cap_12mm_{name}.wrl")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(f"#VRML V2.0 utf8\n# 12x12 tact switch cap, {name} (generated)\n")
            fh.writelines(parts)
        print("wrote", path)


if __name__ == "__main__":
    main()
