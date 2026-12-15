"""Export what the web simulator needs from the real board: a top render cropped to the board
outline and the position (mm, board top-left = 0,0) of every LED, key, knob, the OLED glass,
the buzzer, the NeoPixels and the tree links. Run with KiCad's python."""
import json
import math
import os
import subprocess
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_learn_morse as g      # noqa: E402

PRJ = g.PRJ
PCB = os.path.join(PRJ, g.NAME + ".kicad_pcb")
OUT = os.path.join(PRJ, "simulator")
CLI = r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe"
M = pcbnew.ToMM


def main():
    b = pcbnew.LoadBoard(PCB)
    pts = [v for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts
           and d.GetShape() == pcbnew.SHAPE_T_SEGMENT for v in (d.GetStart(), d.GetEnd())]
    ex0, ey0 = M(min(v.x for v in pts)), M(min(v.y for v in pts))
    ex1, ey1 = M(max(v.x for v in pts)), M(max(v.y for v in pts))
    ox, oy = ex0 - 100.0, ey0 - 100.0           # generator frame -> board
    P = lambda x, y: (round(x - ex0, 3), round(y - ey0, 3))

    def centre(ref):
        f = b.FindFootprintByReference(ref)
        c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
        bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
        return P(M(bb.GetCenter().x), M(bb.GetCenter().y))

    def local(ref, lx, ly):                      # footprint-local point -> board
        f = b.FindFootprintByReference(ref)
        a = math.radians(f.GetOrientationDegrees())
        x = lx * math.cos(a) + ly * math.sin(a)
        y = -lx * math.sin(a) + ly * math.cos(a)
        return P(M(f.GetPosition().x) + x, M(f.GetPosition().y) + y)

    # find parts by what they are, not by reference (the user re-annotates in KiCad)
    fps = list(b.GetFootprints())
    fpid = lambda f: f.GetFPIDAsString().split(":")[-1]
    one = lambda pred: next(f for f in fps if pred(f))
    nets = lambda f: {p.GetNumber(): p.GetNetname().lstrip("/") for p in f.Pads()}

    def centre_f(f):
        c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
        bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
        return P(M(bb.GetCenter().x), M(bb.GetCenter().y))

    def local_f(f, lx, ly):
        a = math.radians(f.GetOrientationDegrees())
        x = lx * math.cos(a) + ly * math.sin(a)
        y = -lx * math.sin(a) + ly * math.cos(a)
        return P(M(f.GetPosition().x) + x, M(f.GetPosition().y) + y)

    data = {"board": [round(ex1 - ex0, 3), round(ey1 - ey0, 3)], "codes": g.CODES,
            "presets": g.PRESETS, "leds": {}, "keys": {}, "neo": {}, "links": {}}
    pair_to_name = {tuple(v): k for k, v in g.LED_MAP.items()}
    for f in fps:
        if fpid(f) == "LED_D3.0mm":
            n = nets(f)                                   # pin 1 = K, pin 2 = A, nets LXn
            name = pair_to_name[(int(n["2"][2:]), int(n["1"][2:]))]
            data["leds"][name] = {"at": centre_f(f), "colour": "yellow" if name == "START" else
                                  ("red" if g.CODES[name].endswith("-") else "green")}
    for f in fps:
        if fpid(f) == "SW_PUSH-12mm":
            v = f.GetValue()
            k = v if v in ("DOT", "DASH") else f"P{g.PRESETS.index(v) + 1}"
            data["keys"][k] = centre_f(f)
    pots = sorted((f for f in fps if fpid(f).startswith("Potentiometer")), key=lambda f: nets(f)["2"])
    data["knobs"] = [local_f(f, 7.5, 2.5) for f in pots]              # POT1, POT2
    neos = [f for f in fps if f.GetValue().startswith("XL-5050")]
    top = [f for f in neos if not f.IsFlipped()]
    bot = [f for f in neos if f.IsFlipped()]
    for i, f in enumerate(top + bot):
        data["neo"][f"D{4 + i}"] = centre_f(f)                        # D4..D6 front, D7..D9 back
    data["buzzer"] = centre_f(one(lambda f: fpid(f).startswith("Buzzer")))
    data["oled"] = centre_f(one(lambda f: fpid(f).startswith("OLED")))
    data["power_switch"] = centre_f(one(lambda f: fpid(f) == "SK12D07VG4"))
    sm = one(lambda f: "SUPERMINI" in fpid(f))                       # its USB-C opens on the right board edge
    sbb = sm.GetBoundingBox(False)
    data["usb"] = P(M(sbb.GetRight()) - 3.5, M(sbb.GetCenter().y))
    data["supermini"] = centre_f(one(lambda f: "SUPERMINI" in fpid(f)))
    assert len(data["leds"]) == 27 and len(data["keys"]) == 10 and len(pots) == 2, "board parts not found"

    # tree links, same geometry as the silkscreen (generator frame), one polyline per child node
    pos = {n: g.tree_mm(n) for n in g.TREE_PX}
    RC, RW, RH = 2.6, 3.2, 2.3

    def half(n, axis):
        if n == "START" or not g.CODES[n].endswith("-"):
            return RC
        return RW if axis == ("v" if g.vertical_dash(n) else "h") else RH
    G = lambda x, y: P(x + ox, y + oy)
    sx, sy = pos["START"]; ty = pos["T"][1]
    data["links"]["T"] = [G(sx, sy + RC + 0.3), G(sx, ty), G(pos["T"][0] + RW + 0.3, ty)]
    data["links"]["E"] = [G(sx, sy + RC + 0.3), G(sx, ty), G(pos["E"][0] - RC - 0.3, ty)]
    for n, code in g.CODES.items():
        if len(code) == 1:
            continue
        a = g.parent_of(n)
        (ax, ay), (bx, by) = pos[a], pos[n]
        if abs(ax - bx) < 0.01:
            s = 1 if by > ay else -1
            data["links"][n] = [G(ax, ay + s * (half(a, "v") + 0.3)), G(bx, by - s * (half(n, "v") + 0.3))]
        else:
            s = 1 if bx > ax else -1
            data["links"][n] = [G(ax + s * (half(a, "h") + 0.3), ay), G(bx - s * (half(n, "h") + 0.3), by)]

    # top render, then crop to the board outline (orthographic top view)
    os.makedirs(OUT, exist_ok=True)
    full = os.path.join(OUT, "_render.png")
    subprocess.run([CLI, "pcb", "render", "--side", "top", "--width", "3200", "--height", "2600",
                    "--quality", "high", "--background", "transparent", "-o", full, PCB],
                   check=True, capture_output=True)
    # hardware facts the simulator models (same numbers as pins_presets.h)
    data["led_pair"] = {n: list(g.LED_MAP[n]) for n in g.LED_ORDER}
    data["cp_gpio"] = g.CP_GPIO
    data["chain"] = {"n": g.CHAIN_N, "r": g.CHAIN_R, "rs": g.CHAIN_RS, "pullup": g.KEYS_PULLUP,
                     "tap_mv": g.TAP_MV, "dot_dash_mv": g.DOT_DASH_MV}
    data["knob_top_r"], data["knob_r"] = 3300, 10000

    # crop the render to the outline; scale from the board height (USB-C sticks out on the right)
    from PIL import Image
    im = Image.open(full).convert("RGBA")
    a = im.split()[3].point(lambda v: 255 if v > 200 else 0)
    x0, y0, _, y1 = a.getbbox()
    s = (y1 - y0) / data["board"][1]
    crop = im.crop((x0, y0, x0 + round(data["board"][0] * s), y1))
    W = 2000
    crop = crop.resize((W, round(W * data["board"][1] / data["board"][0])), Image.LANCZOS)
    bg = Image.new("RGB", crop.size, (20, 24, 22)); bg.paste(crop, mask=crop.split()[3])
    bg.save(os.path.join(OUT, "board.jpg"), quality=88)
    # OLED glass: 21.6 x 10.7 mm, measured once on the render, fixed offset from the module centre
    cx, cy = data["oled"]
    data["glass"] = [round(cx - 10.76, 2), round(cy - 6.30, 2), 21.6, 10.72]
    os.remove(full)
    with open(os.path.join(OUT, "board.js"), "w", encoding="utf-8") as fh:
        fh.write("// GENERATED by tools/export_sim.py from the KiCad board. Do not edit.\nwindow.BOARD = ")
        json.dump(data, fh, separators=(",", ":"))
        fh.write(";\n")
    print("exported", len(data["leds"]), "LEDs,", len(data["keys"]), "keys,", len(data["links"]), "links")


if __name__ == "__main__":
    main()
