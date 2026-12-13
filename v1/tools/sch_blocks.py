"""Readable block schematic for learn_morse (KiCad 9 format).

Every function has its own dashed block with a title; parts are joined with real wires
(junction dots added automatically); nets that travel between blocks use labels.
The LED matrix is drawn as 6 bus lines with every LED wired between its two lines.
"""
import math, re, uuid


def U():
    return str(uuid.uuid4())


def r2(v):
    return round(v + 0.0, 2)


class Sheet:
    def __init__(self, g):
        self.g = g                    # the generator module (parts, get_symbol, ...)
        self.out, self.wires, self.libs, self.pinmap = [], [], {}, {}
        self.sch_uuid = U()
        self.npwr = 0
        self.nflg = 0
        self.placed = {}

    # ------------------------------------------------------------ primitives
    def lib(self, lib_id):
        if lib_id not in self.libs:
            self.libs[lib_id], self.pinmap[lib_id] = self.g.get_symbol(lib_id)
        return self.pinmap[lib_id]

    def _sym(self, lib_id, x, y, rot, ref, value, fp="", props=(), in_bom=True,
             ref_at=None, val_at=None, hide_ref=False, hide_val=False, extra_props=()):
        pins = self.lib(lib_id)
        # stable per reference: the hand-edited PCB keeps its links when the schematic is redrawn
        su = str(uuid.uuid5(uuid.NAMESPACE_URL, "learn_morse/" + ref)) if not ref.startswith("#") else U()
        A = self.out.append
        A(f'\t(symbol\n\t\t(lib_id "{lib_id}")\n\t\t(at {r2(x)} {r2(y)} {rot})\n\t\t(unit 1)\n'
          f'\t\t(exclude_from_sim no)\n\t\t(in_bom {"yes" if in_bom else "no"})\n'
          f'\t\t(on_board {"yes" if in_bom else "no"})\n\t\t(dnp no)\n\t\t(uuid "{su}")\n')

        def prop(k, v, at, hide=False, size=1.27, just=None, bold=False):
            h = "\n\t\t\t\t(hide yes)" if hide else ""
            j = f"\n\t\t\t\t(justify {just})" if just else ""
            b = "\n\t\t\t\t\t(bold yes)" if bold else ""
            A(f'\t\t(property "{k}" "{v}"\n\t\t\t(at {r2(at[0])} {r2(at[1])} {fang})\n'
              f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size {size} {size}){b}\n\t\t\t\t){j}{h}\n\t\t\t)\n\t\t)\n')
        fang = 90 if rot in (90, 270) else 0     # keep field text horizontal on rotated parts
        ra = ref_at or (x + 3.81, y - 1.27, "left")
        va = val_at or (x + 3.81, y + 1.27, "left")
        prop("Reference", ref, ra[:2], hide_ref, just=ra[2] if len(ra) > 2 else None)
        prop("Value", value, va[:2], hide_val, just=va[2] if len(va) > 2 else None)
        prop("Footprint", fp, (x, y), True)
        prop("Datasheet", "", (x, y), True)
        for k, v in props:
            prop(k, v, (x, y), True)
        for k, v, at, size in extra_props:
            prop(k, v, at[:2], False, size=size, just=at[2] if len(at) > 2 else None, bold=True)
        for num in pins:
            A(f'\t\t(pin "{num}"\n\t\t\t(uuid "{U()}")\n\t\t)\n')
        A(f'\t\t(instances\n\t\t\t(project "{self.g.NAME}"\n\t\t\t\t(path "/{self.sch_uuid}"\n'
          f'\t\t\t\t\t(reference "{ref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
        res = {}
        c, s = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
        for num, (px, py, ang) in pins.items():
            rx, ry = px * c - py * s, px * s + py * c
            o = math.radians(ang + rot + 180)
            res[num] = (r2(x + rx), r2(y - ry), (round(math.cos(o)), -round(math.sin(o))))
        return su, res

    def part(self, ref, x, y, rot=0, **kw):
        p = next(q for q in self.g.parts if q["ref"] == ref)
        props = [("Description", p["desc"])] + ([("LCSC", p["lcsc"])] if p["lcsc"] else [])
        su, pins = self._sym(p["lib_id"], x, y, rot, ref, p["value"], p["fp"], props, **kw)
        p["uuid"] = su
        self.placed[ref] = pins
        return pins

    def pin(self, ref, num):
        return self.placed[ref][num][:2]

    def wire(self, *pts):
        pts = [(r2(a), r2(b)) for a, b in pts]
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            assert a[0] == b[0] or a[1] == b[1], ("diagonal wire", a, b)
            self.wires.append((a, b))

    def label(self, net, x, y, d=(-1, 0)):
        la = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[d]
        just = "left" if la in (0, 90) else "right"
        self.out.append(f'\t(label "{net}"\n\t\t(at {r2(x)} {r2(y)} {la})\n\t\t(effects\n\t\t\t(font\n'
                        f'\t\t\t\t(size 1.27 1.27)\n\t\t\t)\n\t\t\t(justify {just} bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

    def power(self, net, x, y):
        self.npwr += 1
        below = net == "GND"
        self._sym(f"power:{net}", x, y, 0, f"#PWR0{self.npwr:02d}", net, in_bom=False,
                  ref_at=(x, y + 5), hide_ref=True,
                  val_at=(x, y + 3.81, None) if below else (x, y - 3.81, None))

    def flag(self, x, y):
        self.nflg += 1
        self._sym("power:PWR_FLAG", x, y, 0, f"#FLG0{self.nflg}", "PWR_FLAG", in_bom=False,
                  ref_at=(x, y - 5), hide_ref=True, val_at=(x, y - 3.81, None), hide_val=True)

    def nc(self, x, y):
        self.out.append(f'\t(no_connect\n\t\t(at {r2(x)} {r2(y)})\n\t\t(uuid "{U()}")\n\t)\n')

    def text(self, t, x, y, size=1.27, bold=False, color=None):
        b = "\n\t\t\t\t(bold yes)" if bold else ""
        self.out.append(f'\t(text "{t}"\n\t\t(exclude_from_sim no)\n\t\t(at {r2(x)} {r2(y)} 0)\n\t\t(effects\n'
                        f'\t\t\t(font\n\t\t\t\t(size {size} {size}){b}\n\t\t\t)\n\t\t\t(justify left bottom)\n'
                        f'\t\t)\n\t\t(uuid "{U()}")\n\t)\n')

    def box(self, x1, y1, x2, y2, title, sub=""):
        self.out.append(f'\t(rectangle\n\t\t(start {r2(x1)} {r2(y1)})\n\t\t(end {r2(x2)} {r2(y2)})\n'
                        f'\t\t(stroke\n\t\t\t(width 0.3)\n\t\t\t(type dash)\n\t\t)\n\t\t(fill\n\t\t\t(type none)\n'
                        f'\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
        self.text(title, x1 + 2, y1 + 5, 2.3, True)
        if sub:
            self.text(sub, x1 + 2, y1 + 8.5, 1.27)

    # ------------------------------------------------------------ helpers
    def stub(self, ref, num, net=None, length=5.08):
        """wire out of a pin, then label / power symbol / no-connect."""
        x, y, (dx, dy) = self.placed[ref][num]
        if net is None:
            net = next(q for q in self.g.parts if q["ref"] == ref)["pins"][num]
        if net is None:
            self.nc(x, y)
            return
        ex, ey = x + dx * length, y + dy * length
        if net in ("+5V", "+3V3", "GND"):
            ex, ey = x + dx * 2.54, y + dy * 2.54
            self.wire((x, y), (ex, ey))
            want = 1 if net == "GND" else -1
            if dy != want:                      # bend so the symbol points the right way
                self.wire((ex, ey), (ex, ey + want * 2.54))
                ey += want * 2.54
            self.power(net, ex, ey)
            return
        self.wire((x, y), (ex, ey))
        self.label(net, ex, ey, (dx, dy))

    # ------------------------------------------------------------ junctions + output
    def finish(self, path):
        pts = {}
        for a, b in self.wires:
            pts[a] = pts.get(a, 0) + 1
            pts[b] = pts.get(b, 0) + 1
        junc = set()
        for p, n in pts.items():
            inner = 0
            for a, b in self.wires:
                if p in (a, b):
                    continue
                if a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]):
                    inner += 1
                if a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                    inner += 1
            if inner or n >= 3:
                junc.add(p)
        # split wires at junctions that sit inside them (KiCad connects only at ends/junctions)
        A = self.out.append
        for a, b in self.wires:
            cuts = sorted([p for p in junc if p not in (a, b) and (
                (a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1])) or
                (a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0])))],
                key=lambda p: abs(p[0] - a[0]) + abs(p[1] - a[1]))
            seq = [a] + cuts + [b]
            for s, e in zip(seq, seq[1:]):
                A(f'\t(wire\n\t\t(pts\n\t\t\t(xy {s[0]} {s[1]}) (xy {e[0]} {e[1]})\n\t\t)\n'
                  f'\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
        for p in sorted(junc):
            A(f'\t(junction\n\t\t(at {p[0]} {p[1]})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{U()}")\n\t)\n')
        head = (f'(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")\n'
                f'\t(uuid "{self.sch_uuid}")\n\t(paper "A3")\n'
                f'\t(title_block\n\t\t(title "52 learn morse - Morse tree card")\n\t\t(rev "v1")\n'
                f'\t\t(comment 1 "ESP32-C3 SuperMini - 27 charlieplexed 3mm LEDs - OLED 128x64 - buzzer - 8 preset keys - 2 menu knobs")\n\t)\n'
                "\t(lib_symbols\n" + "\n".join(self.libs.values()) + "\n\t)\n")
        tail = '\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n'
        open(path, "w", encoding="utf-8", newline="\n").write(head + "".join(self.out) + tail)


def write_sch_blocks(g, path):
    S = Sheet(g)
    P = S.pin

    # ================================================================ POWER
    S.box(10.16, 10.16, 116.84, 96.52, "POWER", "3xAAA (BT1 or J4), J2 / J3 battery input, USB-C J1 or the SuperMini USB-C")
    S.part("BT1", 25.4, 60.96, ref_at=(29.21, 59.69, "left"), val_at=(29.21, 62.23, "left"))
    S.part("SW1", 50.8, 43.18, ref_at=(55.88, 43.18, "left"), val_at=(55.88, 45.72, "left"))
    S.part("D1", 66.04, 30.48, 180, ref_at=(66.04, 26.67, None), val_at=(66.04, 34.29, None))
    S.part("C1", 83.82, 38.1)
    bx, by = P("BT1", "1")
    S.wire((bx, by), (bx, 48.26), (38.1, 48.26)); S.wire((38.1, 48.26), P("SW1", "COM"))
    S.label("VBAT", 38.1, 48.26, (0, -1))
    S.stub("BT1", "2")
    S.nc(*P("SW1", "2"))
    # external battery input: JST-PH (J3 here, J2 on the board) and screw terminal (J4 here, J3 on the board)
    S.part("J3", 55.88, 60.96, ref_at=(53.34, 60.96, "right"), val_at=(53.34, 63.5, "right"))
    S.stub("J3", "1"); S.stub("J3", "2")
    S.part("J4", 91.44, 60.96, ref_at=(93.98, 60.96, "left"), val_at=(93.98, 63.5, "left"))
    S.stub("J4", "1"); S.stub("J4", "2")
    # socket for the wired 3xAAA holder C5290185 (J5 here, J4 on the board)
    S.part("J5", 27.94, 78.74, ref_at=(25.4, 78.74, "right"), val_at=(25.4, 81.28, "right"))
    S.stub("J5", "1"); S.stub("J5", "2")
    S.text("J2 JST-PH / J3 screw: external 3.6-5.5 V battery;", 45.72, 73.66)
    S.text("J4 XH: wired 3xAAA holder (LCSC C5290185).", 45.72, 76.2)
    S.text("Use one battery source at a time, never two.", 45.72, 78.74)
    sx, sy = P("SW1", "1")
    S.wire((sx, sy), (sx, 30.48), P("D1", "2"))
    kx, ky = P("D1", "1")
    S.wire((kx, ky), (83.82, ky)); S.wire((83.82, ky), P("C1", "1")); S.wire((83.82, ky), (99.06, ky))
    S.power("+5V", 99.06, ky)
    S.stub("C1", "2")
    S.text("D1 stops USB 5V pushing current into the cells.", 14, 92, 1.27)
    for i, net in enumerate(("+5V", "+3V3", "GND")):          # power flags for ERC
        x = 60.96 + 15.24 * i
        S.wire((x, 83.82), (x + 5.08, 83.82))
        S.power(net, x, 83.82)
        S.flag(x + 5.08, 83.82)

    # ================================================================ USB-C POWER (J2)
    S.box(299.72, 256.54, 408.94, 287.02, "USB-C POWER", "6-pin, power only")
    jx, jy = 322.58, 269.24
    S.part("J2", jx, jy, ref_at=(338.0, 264.2, None), val_at=(338.0, 284.5, None))
    for n in ("A5", "A9", "B5", "B9"):          # CC1 VUSB CC2 VUSB -> labels
        S.stub("J2", n)
    gx, gy = P("J2", "A12")                      # GND on the left: long wire past the labels
    S.wire((gx, gy), (304.8, gy)); S.power("GND", 304.8, gy)
    rx = 358.14                                  # GND_2 + shell pins tied together on the right
    for n in ("B12", "MH1", "MH2", "MH3", "MH4"):
        x, y = P("J2", n); S.wire((x, y), (rx, y))
    S.wire((rx, P("J2", "B12")[1]), (rx, P("J2", "MH4")[1]), (rx, P("J2", "MH4")[1] + 2.54))
    S.power("GND", rx, P("J2", "MH4")[1] + 2.54)
    S.part("R23", 368.3, 276.86); S.stub("R23", "1"); S.stub("R23", "2")
    S.part("R24", 378.46, 276.86); S.stub("R24", "1"); S.stub("R24", "2")
    S.part("D3", 396.24, 271.78, 180, ref_at=(396.24, 267.97, None), val_at=(396.24, 275.59, None))
    S.stub("D3", "2"); S.stub("D3", "1")
    S.text("5.1k on CC1/CC2: a USB-C charger gives 5V.", 362, 284.5, 1.0)

    # ================================================================ BRAIN
    S.box(121.92, 10.16, 233.68, 96.52, "BRAIN", "ESP32-C3 SuperMini (USB-C = power + programming)")
    S.part("U1", 177.8, 50.8, ref_at=(177.8, 33.02, None), val_at=(177.8, 73.66, None))
    for n in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "20", "21"):
        S.stub("U1", n)
    x, y = P("U1", "5V"); S.wire((x, y), (205.74, y), (205.74, 27.94)); S.power("+5V", 205.74, 27.94)
    x, y = P("U1", "3.3"); S.wire((x, y), (215.9, y)); S.wire((215.9, y), (215.9, 27.94))
    S.power("+3V3", 215.9, 27.94)
    S.part("C2", 223.52, 48.26)
    S.wire((215.9, y), (223.52, y), P("C2", "1")); S.stub("C2", "2")
    x, y = P("U1", "G"); S.wire((x, y), (200.66, y), (200.66, 71.12)); S.power("GND", 200.66, 71.12)
    S.text("GPIO2 / GPIO8 / GPIO9 are strapping pins: kept high at boot.", 125, 92, 1.27)
    S.part("C10", 228.6, 77.47); S.stub("C10", "1"); S.stub("C10", "2")

    # ================================================================ OLED
    S.box(238.76, 10.16, 320.04, 96.52, "DISPLAY", "OLED 128x64 SSD1306, I2C 0x3C")
    S.part("U2", 289.56, 50.8, ref_at=(297.18, 43.18, "left"), val_at=(270.0, 72.0, "left"))
    S.stub("U2", "3"); S.stub("U2", "4"); S.stub("U2", "2"); S.stub("U2", "1")
    S.text("Module pin order GND-VCC-SCL-SDA (check yours!)", 242, 88, 1.27)
    S.text("R28/R29 4.7k I2C pull-ups, C9 100nF at the module.", 242, 92, 1.27)
    for ref, x in (("R28", 251.46), ("R29", 261.62)):
        S.part(ref, x, 40.64); S.stub(ref, "1"); S.stub(ref, "2")
    S.part("C9", 251.46, 66.04); S.stub("C9", "1"); S.stub("C9", "2")

    # ================================================================ BUZZER
    S.box(325.12, 10.16, 408.94, 96.52, "SOUND", "passive buzzer, PWM tone on GPIO10")
    S.part("BZ1", 373.38, 45.72, ref_at=(375.92, 44.45, "left"), val_at=(375.92, 50.8, "left"))
    S.part("D2", 355.6, 45.72, 270, ref_at=(350.52, 44.45, "right"), val_at=(350.52, 46.99, "right"))
    S.part("Q1", 360.68, 63.5, ref_at=(365.76, 62.23, "left"), val_at=(365.76, 64.77, "left"))
    S.part("R19", 345.44, 63.5, 90, ref_at=(345.44, 59.69, None), val_at=(345.44, 67.31, None))
    dk, da = P("D2", "1"), P("D2", "2")
    b1, b2 = P("BZ1", "1"), P("BZ1", "2")
    S.wire(dk, (dk[0], 35.56), (363.22, 35.56)); S.wire((363.22, 35.56), (b1[0], 35.56), b1)
    S.wire((363.22, 35.56), (363.22, 27.94)); S.power("+5V", 363.22, 27.94)
    S.wire(da, (da[0], 53.34), (363.22, 53.34)); S.wire(b2, (b2[0], 53.34), (363.22, 53.34))
    S.wire((363.22, 53.34), P("Q1", "3"))
    S.stub("Q1", "2")
    S.wire(P("R19", "2"), (351.79, 63.5), P("Q1", "1"))
    S.part("R30", 351.79, 69.85, ref_at=(354.33, 68.58, "left"), val_at=(354.33, 71.12, "left"))
    S.wire((351.79, 63.5), P("R30", "1"))
    S.stub("R30", "2")
    S.stub("R19", "1")

    # ================================================================ LED MATRIX (charlieplex)
    S.box(10.16, 101.6, 408.94, 190.5, "LED MATRIX",
          "27 x 3mm LEDs charlieplexed on 6 lines (GPIO1,5,6,7,21,20) - scanned, one LED on at a time."
          "   green = letter ends in DOT (GaP yellow-green, Vf~2.1V)   red = ends in DASH   yellow = START")
    bus_y = [116.84 + 7.62 * k for k in range(6)]
    xs = [50.8 + 12.7 * i for i in range(27)]
    x_end = xs[-1] + 5.08
    cp_refs = [p["ref"] for p in g.parts if p["value"] == "100"]
    for k, ref in enumerate(cp_refs):
        S.part(ref, 35.56, bus_y[k], 90, ref_at=(35.56, bus_y[k] - 2.2, None), val_at=(35.56, bus_y[k] + 2.9, None))
        S.stub(ref, "1")
        S.wire(P(ref, "2"), (x_end, bus_y[k]))
        S.label(f"LX{k}", x_end, bus_y[k], (1, 0))
    leds = [p for p in g.parts if p["ref"].startswith("LED")]
    for i, p in enumerate(leds):
        x = xs[i]
        letter = p["desc"].split()[-1]
        S.part(p["ref"], x, 167.64, 90, ref_at=(x + 1.27, 181.61, None), val_at=(x, 186, None), hide_val=True,
               extra_props=[("Letter", letter, (x - 2.2, 168.3, "right"), 1.8 if len(letter) == 1 else 1.1)])
        a = int(p["pins"]["2"][2:]); c = int(p["pins"]["1"][2:])
        ax, ay = P(p["ref"], "2"); kx, ky = P(p["ref"], "1")
        S.wire((ax, ay), (ax, bus_y[a]))
        S.wire((kx, ky), (kx, 173.99), (kx + 2.54, 173.99), (kx + 2.54, bus_y[c]))

    # ================================================================ PRESET + MORSE KEYS
    S.box(10.16, 195.58, 160.02, 287.02, "KEYS",
          "8 presets + DOT + DASH on ONE ADC (GPIO0) - divider of 13 identical 1k")
    yb = 220.98
    xs = [30.48 + 10.16 * k for k in range(10)]
    S.part("R22", 22.86, 210.82)
    S.wire((17.78, yb), (22.86, yb)); S.wire((22.86, yb), (25.4, yb)); S.wire((25.4, yb), (xs[0], yb))
    S.stub("R22", "1"); S.wire(P("R22", "2"), (22.86, yb))
    for a_, b_ in zip(xs, xs[1:]):
        S.wire((a_, yb), (b_, yb))
    S.label("KEYS_ADC", 17.78, yb, (-1, 0))
    S.part("C11", 25.4, 226.06, ref_at=(26.67, 224.79, "left"), val_at=(14.0, 228.0, "left"))
    S.wire(P("C11", "1"), (25.4, yb)); S.stub("C11", "2")
    yc = 248.92                                   # divider chain line
    keys = [f"SW{4 + k}" for k in range(8)] + ["SW2", "SW3"]
    for k, (x, swref) in enumerate(zip(xs, keys)):
        S.part(swref, x, 231.14, 270, ref_at=(x + 1.27, 229.87, "left"), val_at=(x + 1.27, 232.41, "left"))
        S.wire(P(swref, "1"), (x, yb))
        S.wire(P(swref, "2"), (x, yc))
        S.text(f"{g.TAP_MV[k] / 1000:.2f}V", x - 2.6, yc + 8.0, 1.0)
    S.wire((xs[0], yc), (xs[0], yc + 2.54)); S.power("GND", xs[0], yc + 2.54)
    refs = g.CHAIN_REFS
    taps = xs + [xs[9] + 10.16]
    for k in range(10):                           # horizontal part of the chain: tap k -> tap k+1
        ref = refs[k]
        mx = (taps[k] + taps[k + 1]) / 2
        S.part(ref, mx, yc, 90, ref_at=(mx, yc - 2.2, None), val_at=(mx, yc + 2.9, None))
        S.wire((taps[k], yc), P(ref, "1")); S.wire(P(ref, "2"), (taps[k + 1], yc))
    xt = taps[10]                                 # last three go up to +3V3
    for j, yy in enumerate((245.11, 237.49, 229.87)):
        S.part(refs[10 + j], xt, yy, 180, ref_at=(xt + 2.0, yy - 1.27, "left"), val_at=(xt + 2.0, yy + 1.27, "left"))
    S.wire(P(refs[10], "1"), (xt, yc))
    S.wire(P(refs[11], "1"), P(refs[10], "2"))
    S.wire(P(refs[12], "1"), P(refs[11], "2"))
    S.stub(refs[12], "2")
    S.text("no key = 3.3V (R22 100k) | key k -> tap k ~ k x 0.25V | DOT tap 8, DASH tap 9", 14, 283, 1.27)

    # ================================================================ NEOPIXELS
    S.box(165.1, 195.58, 294.64, 287.02, "NEOPIXELS", "6 x XL-5050RGBC-2812B on GPIO2: D4-D6 top ring, D7-D9 bottom")
    yn = 228.6
    S.label("NEO", 167.64, yn, (-1, 0))
    S.part("R25", 177.8, yn, 90, ref_at=(177.8, yn - 2.2, None), val_at=(177.8, yn + 2.9, None))
    S.part("R15", 170.18, 218.44)
    S.wire((167.64, yn), (170.18, yn)); S.wire((170.18, yn), P("R25", "1"))
    S.wire(P("R15", "2"), (170.18, yn)); S.stub("R15", "1")
    prev = P("R25", "2")
    for i in range(6):
        x = 193.04 + 17.78 * i
        d, c = f"D{4 + i}", f"C{3 + i}"
        S.part(d, x, yn, ref_at=(x + 1.27, yn - 9.5, "left"), val_at=(x - 6.0, yn + 11.5, "left"))
        S.wire(prev, P(d, "4"))
        S.stub(d, "1"); S.stub(d, "3")
        S.part(c, x, 262.89, ref_at=(x + 2.0, 261.62, "left"), val_at=(x + 2.0, 264.16, "left"))
        S.stub(c, "1"); S.stub(c, "2")
        prev = P(d, "2")
    S.nc(*prev)
    S.text("one 100nF per LED | 330R on DIN | R15 keeps GPIO2 high at boot", 168, 283, 1.27)

    # ================================================================ MENU KNOBS
    S.box(299.72, 195.58, 344.42, 252.73, "MENU KNOBS", "RK09K 10k")
    for ref, x in (("C12", 318.77), ("C13", 323.85)):
        S.part(ref, x, 218.44, ref_at=(x + 0.8, 224.5, "left"), val_at=(x + 0.8, 226.5, "left"))
        S.stub(ref, "1"); S.stub(ref, "2")
    for i, x in enumerate((309.88, 332.74)):
        rv, rt = f"RV{i + 1}", f"R{16 + i}"
        S.part(rt, x, 215.9)
        S.part(rv, x, 233.68, 180, ref_at=(x + 2.54, 229.87, "left"), val_at=(x - 8.0, 250.5, "left"))
        S.stub(rt, "1"); S.wire(P(rt, "2"), P(rv, "3"))
        S.stub(rv, "1"); S.stub(rv, "2")

    # ================================================================ NOTES
    S.box(347.98, 195.58, 408.94, 252.73, "PIN MAP")
    lines = ["GPIO0  KEYS_ADC  presets+DOT/DASH", "GPIO1,5,6,7,21,20  CP0..5  LEDs",
             "GPIO2  NEO  NeoPixel data", "GPIO3 / 4  POT1 / POT2  knobs",
             "GPIO8 / 9  SDA / SCL  OLED", "GPIO10  BUZ  buzzer PWM"]
    for i, t in enumerate(lines):
        S.text(t, 350.5, 213 + 6 * i, 1.27)

    S.finish(path)
    return S.sch_uuid


def read_netlist(path):
    """{(ref, pin): netname} from a kicadsexpr netlist."""
    t = open(path, encoding="utf-8").read()
    res = {}
    for m in re.finditer(r'\(net\s+\(code\s+"?\d+"?\)\s+\(name\s+"([^"]*)"\)', t):
        start = m.start()
        depth, i = 0, start
        while True:
            ch = t[i]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            elif ch == '"':
                i += 1
                while t[i] != '"':
                    i += 2 if t[i] == "\\" else 1
            i += 1
        blk = t[start:i]
        for n in re.finditer(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', blk):
            res[(n.group(1), n.group(2))] = m.group(1)
    return res
