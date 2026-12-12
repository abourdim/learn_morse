"""Stand-in 3D model for the WS2812B-2020 (KiCad 9 ships the footprint but not its model)."""
import os
from make_knob_model import box, cyl

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "lib", "LED_3D.3dshapes", "WS2812B-2020_standin.wrl")


def main():
    parts = [box(-1.0, -1.0, 0.0, 1.0, 1.0, 0.70, (0.95, 0.95, 0.93)),     # white body
             cyl(0.0, 0.0, 0.75, 0.70, 0.84, (1.0, 0.98, 0.85))]          # lens
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("#VRML V2.0 utf8\n# stand-in for WS2812B-2020 (generated)\n")
        fh.writelines(parts)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
