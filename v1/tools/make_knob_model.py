"""Write a simple stand-in 3D model (VRML) for the ALPS RK09K vertical pot (LCSC C209770).
KiCad ships no model for Potentiometer_Alps_RK09K_Single_Vertical. Geometry follows the footprint's
F.Fab outline: body x 1..13, y -2.4..7.4 (mm, footprint frame), shaft centre (7.5, 2.5), d 6.
VRML units in KiCad are 0.1 inch; model +Y is PCB -Y.
"""
import math, os

U = 1 / 2.54
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "lib", "POT_3D.3dshapes", "RK09K_Vertical_standin.wrl")


def shape(pts, faces, rgb, shin=0.2):
    c = ", ".join(f"{x*U:.4f} {-y*U:.4f} {z*U:.4f}" for x, y, z in pts)
    f = ", ".join(" ".join(str(i) for i in face) + " -1" for face in faces)
    r, g, b = rgb
    return (f"Shape {{ appearance Appearance {{ material Material {{ diffuseColor {r} {g} {b} "
            f"specularColor 0.3 0.3 0.3 shininess {shin} }} }}\n"
            f"  geometry IndexedFaceSet {{ solid FALSE coord Coordinate {{ point [ {c} ] }}\n"
            f"  coordIndex [ {f} ] }} }}\n")


def box(x1, y1, z1, x2, y2, z2, rgb):
    p = [(x1, y1, z1), (x2, y1, z1), (x2, y2, z1), (x1, y2, z1),
         (x1, y1, z2), (x2, y1, z2), (x2, y2, z2), (x1, y2, z2)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return shape(p, f, rgb)


def cyl(cx, cy, r, z1, z2, rgb, n=32):
    p = []
    for z in (z1, z2):
        for i in range(n):
            a = 2 * math.pi * i / n
            p.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    p += [(cx, cy, z1), (cx, cy, z2)]
    f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    f += [(2 * n, (i + 1) % n, i) for i in range(n)] + [(2 * n + 1, n + i, n + (i + 1) % n) for i in range(n)]
    return shape(p, f, rgb)


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    parts = [
        box(1.0, -2.4, 0.0, 13.0, 7.4, 5.0, (0.12, 0.12, 0.12)),        # resin body
        box(1.0, -2.4, 5.0, 13.0, 7.4, 6.5, (0.72, 0.72, 0.74)),        # metal cover
        cyl(7.5, 2.5, 3.5, 6.5, 7.5, (0.72, 0.72, 0.74)),               # shaft collar
        cyl(7.5, 2.5, 3.0, 7.5, 15.0, (0.80, 0.80, 0.82)),              # shaft
    ]
    for y in (0.0, 2.5, 5.0):                                           # three pins
        parts.append(box(-0.4, y - 0.4, -3.0, 0.4, y + 0.4, 1.5, (0.85, 0.85, 0.85)))
        parts.append(box(-0.4, y - 0.4, 1.0, 1.2, y + 0.4, 1.8, (0.85, 0.85, 0.85)))
    for y in (-1.9, 6.9):                                               # mounting tabs
        parts.append(box(6.0, y - 0.15, -3.0, 8.0, y + 0.15, 2.0, (0.72, 0.72, 0.74)))
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("#VRML V2.0 utf8\n# stand-in for ALPS RK09K1130A6S vertical (generated)\n")
        fh.writelines(parts)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
