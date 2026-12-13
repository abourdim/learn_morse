"""Patch the hand-edited learn_morse.kicad_pcb in place (never regenerate it):
- add footprints that are new in the schematic (J2 USB-C, R23, R24, D3)
- re-link every footprint to its schematic symbol (stable uuid per reference) and refresh pad nets
- place the parts that were waiting beside the board

Positions below are in the generator's frame (board at 100,100); the offset of the saved board
(the user moved it in KiCad) is measured from U2 and applied, so nothing the user moved is touched.
Run with KiCad's python:  python.exe tools/place_parts.py
"""
import os, re, sys, shutil, uuid
import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_learn_morse as g
import sch_blocks

PCB = os.path.join(g.PRJ, g.NAME + ".kicad_pcb")
NET = os.path.join(g.PRJ, "checks", g.NAME + ".net")

BOARD_RIGHT, BOARD_BOTTOM = 260.0, 221.0   # left half (x<172) stays the bare Morse card
BTN = (6.25, 2.5)        # SW_PUSH-12mm: origin on pad 1, body centre at (+6.25, +2.5)

def btn(cx, cy):
    return (cx - BTN[0], cy - BTN[1], 0)

KEY_X = [184.5, 205.5, 226.5, 247.5]       # 4 x 2 preset grid, centred in the right half
KEY_Y = [143.0, 166.0]
PRESET_AT = [(KEY_X[k % 4], KEY_Y[k // 4]) for k in range(8)]
MORSE_Y = 200.0                            # DOT, logo, DASH row on the left
PLACE = {   # ref: (x, y, rot) in generator frame
    # top band, centred on y=116: OLED | knobs | C2 | SuperMini | LED-line resistors | buzzer
    "U2": (188.5, 116.0, 0), "RV1": (204.5, 107.25, 0), "RV2": (204.5, 121.75, 0),
    # SuperMini turned so its USB-C opens on the right edge; buzzer + driver under it
    "C2": (221.0, 116.0, 90), "U1": (247.1, 112.0, 270),
    "BZ1": (240.0, 129.0, 0), "Q1": (255.0, 125.0, 0), "R19": (255.0, 129.5, 0), "D2": (255.0, 134.0, 0),
    # keys
    "SW2": btn(111.0, MORSE_Y), "SW3": btn(159.0, MORSE_Y),
    # bottom band: battery (turned so its pads face the power corner) | power corner on the edge
    "BT1": (226.6, 211.5, 180),
    "SW1": (238.0, 216.5, 0), "D1": (238.0, 209.5, 0), "C1": (244.5, 209.0, 90),
    "J2": (251.0, 221.0, 0), "R23": (249.0, 209.5, 90), "R24": (253.0, 209.5, 90),
    "D3": (251.0, 202.0, 0),
}
for k, (x, y) in enumerate(PRESET_AT):
    PLACE[f"SW{4 + k}"] = btn(x, y)
for i, ref in enumerate(["R9", "R10", "R11", "R12", "R13", "R14"]):   # between the knobs and the SuperMini
    PLACE[ref] = (228.5, 106.0 + 4.0 * i, 0)
ROW = ["R16", "R17", "R15", "R18", "R22", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R20", "R21"]
for i, ref in enumerate(ROW):            # one centred row between the two key rows
    PLACE[ref] = (216.0 + 4.4 * (i - (len(ROW) - 1) / 2), 157.6, 0)
K3D = "${KICAD9_3DMODEL_DIR}"
MODELS = {   # footprint -> (model, offset mm, rotate deg); the libraries ship none / a missing one
    "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm": ("${KIPRJMOD}/lib/LED_3D.3dshapes/WS2812B-2020_standin.wrl", (0, 0, 0), (0, 0, 0)),
    "ESP32-C3_SUPERMINI:MODULE_ESP32-C3_SUPERMINI":
        ("${KIPRJMOD}/lib/ESP32-C3_SUPERMINI.3dshapes/ESP32-C3_SUPERMINI.step", (0, 0, 0), (-90, 0, 0)),
    "SK12D07VG4:SK12D07VG4": ("${KIPRJMOD}/lib/SK12D07VG4.3dshapes/SK12D07VG4_standin.step", (0, 0, 0), (0, 0, 0)),
    "haksys:USB_C_Receptacle_HRO_TYPE-C-31-M-17_HandSolder":     # GCT USB4125 6P: same pads, shifted 3.4 mm towards the board edge
        (K3D + "/Connector_USB.3dshapes/USB_C_Receptacle_GCT_USB4125-xx-x_6P_TopMnt_Horizontal.step", (0, 3.4, 0), (0, 0, 0)),
    "Button_Switch_THT:SW_PUSH-12mm":
        (K3D + "/Button_Switch_THT.3dshapes/SW_PUSH-12mm_Wuerth-430476085716.step", (0, 0, 0), (0, 0, 0)),
    "Potentiometer_THT:Potentiometer_Alps_RK09K_Single_Vertical":
        ("${KIPRJMOD}/lib/POT_3D.3dshapes/RK09K_Vertical_standin.wrl", (0, 0, 0), (0, 0, 0)),
}
HIDE_REF = {f"SW{n}" for n in range(2, 12)}   # keys are labelled by their words


def strip_changed_footprints():
    """drop footprints whose library footprint changed in the schematic, as text, before pcbnew
    loads the board (removing footprints through pcbnew's python bindings breaks later calls).
    They are then added fresh like any new part."""
    want = {p["ref"]: p["fp"] for p in g.parts if p["fp"]}
    txt = open(PCB, encoding="utf-8").read()
    out, i, dropped = [], 0, []
    while True:
        j = txt.find("\n\t(footprint ", i)
        if j < 0:
            out.append(txt[i:]); break
        d, k = 0, j + 1
        while True:
            ch = txt[k]
            if ch == "(": d += 1
            elif ch == ")":
                d -= 1
                if d == 0: break
            elif ch == '"':
                k = txt.index('"', k + 1)
            k += 1
        blk = txt[j:k + 1]
        lib = re.match(r'\n\t\(footprint "([^"]+)"', blk).group(1)
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
        out.append(txt[i:j])
        if ref in want and want[ref] != lib:
            dropped.append(ref)
        else:
            out.append(blk)
        i = k + 1
    if dropped:
        open(PCB, "w", encoding="utf-8", newline="\n").write("".join(out))
    print("footprints swapped:", dropped)


def main():
    netmap = sch_blocks.read_netlist(NET)
    if not os.path.exists(PCB + ".before_place"):
        shutil.copy2(PCB, PCB + ".before_place")
    strip_changed_footprints()
    b = pcbnew.LoadBoard(PCB)
    # offset of the saved board from the generator frame: its top-left corner was at (100, 100)
    # (the outline's left and top edges are never moved by this script)
    pts = [v for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts
           and d.GetShape() == pcbnew.SHAPE_T_SEGMENT for v in (d.GetStart(), d.GetEnd())]
    ox, oy = pcbnew.ToMM(min(v.x for v in pts)) - 100.0, pcbnew.ToMM(min(v.y for v in pts)) - 100.0
    V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x + ox), pcbnew.FromMM(y + oy))

    def net(name):
        ni = b.FindNet(name)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, name)
            b.Add(ni)
        return ni

    def libdir(nick):
        local = os.path.join(g.LIB, nick + ".pretty")
        return local if os.path.isdir(local) else f"{g.KFP}/{nick}.pretty"

    added, placed = [], []
    for p in g.parts:
        if not p["fp"]:
            continue
        ref = p["ref"]
        f = b.FindFootprintByReference(ref)
        if f is None:
            nick, name = p["fp"].split(":")
            f = pcbnew.FootprintLoad(libdir(nick), name)
            f.SetFPID(pcbnew.LIB_ID(nick, name))
            f.SetReference(ref)
            f.SetValue(p["value"])
            f.Value().SetVisible(False)
            b.Add(f)
            added.append(ref)
        f.SetPath(pcbnew.KIID_PATH("/" + str(uuid.uuid5(uuid.NAMESPACE_URL, "learn_morse/" + ref))))
        for pad in f.Pads():
            n = netmap.get((ref, pad.GetNumber()))
            if n and not n.startswith("unconnected-"):
                pad.SetNet(net(n))
        mdl = MODELS.get(p["fp"])
        if mdl:
            m = pcbnew.FP_3DMODEL()
            m.m_Filename = mdl[0]
            m.m_Offset = pcbnew.VECTOR3D(*mdl[1])
            m.m_Rotation = pcbnew.VECTOR3D(*mdl[2])
            f.Models().clear()
            f.Models().push_back(m)
        if ref in PLACE:
            x, y, rot = PLACE[ref]
            f.SetOrientationDegrees(rot)
            f.SetPosition(V(x, y))
            placed.append(ref)
            if ref in HIDE_REF:
                f.Reference().SetVisible(False)
    # stretch the outline to BOARD_RIGHT / BOARD_BOTTOM (idempotent)
    edges = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    for axis, target in ((0, BOARD_RIGHT + ox), (1, BOARD_BOTTOM + oy)):
        c = lambda v: v.x if axis == 0 else v.y
        cur = max(pcbnew.ToMM(max(c(d.GetStart()), c(d.GetEnd()))) for d in edges)
        dv = pcbnew.FromMM(target - cur)
        if abs(dv) < 1000:
            continue
        lim = pcbnew.FromMM(cur - 10)
        mv = (lambda v: pcbnew.VECTOR2I(v.x + dv, v.y)) if axis == 0 else (lambda v: pcbnew.VECTOR2I(v.x, v.y + dv))
        for d in edges:
            if d.GetShape() == pcbnew.SHAPE_T_ARC:
                if c(d.GetCenter()) > lim:
                    d.Move(mv(pcbnew.VECTOR2I(0, 0)))
                continue
            if c(d.GetStart()) > lim: d.SetStart(mv(d.GetStart()))
            if c(d.GetEnd()) > lim: d.SetEnd(mv(d.GetEnd()))

    # logo between DOT and DASH: the silk shapes below the tree on the left
    logo = []
    drawings = list(b.GetDrawings())
    for d in drawings:
        if d.GetLayer() != pcbnew.F_SilkS or d.GetClass() == "PCB_TEXT":
            continue
        bb = d.GetBoundingBox()
        if (pcbnew.FromMM(120 + ox) < bb.GetX() and bb.GetRight() < pcbnew.FromMM(150 + ox)
                and bb.GetY() > pcbnew.FromMM(179.5 + oy)):
            logo.append(d)
    if logo:
        cy = (min(d.GetBoundingBox().GetY() for d in logo) + max(d.GetBoundingBox().GetBottom() for d in logo)) // 2
        dy = pcbnew.FromMM(MORSE_Y + oy) - cy
        for d in logo:
            d.Move(pcbnew.VECTOR2I(0, dy))

    # key labels: the texts already exist - move / restyle them (no delete + re-create)
    want = {}
    for k, (x, y) in enumerate(PRESET_AT):
        w = g.PRESETS[k]
        want[f"{k+1} {w}"] = (x, y + 8.3, 1.4)
        want[" ".join(g.CODES[ch] for ch in w)] = (x, y + 10.8, 1.2)   # single space: fits the 21 mm cell
    want.update({"DOT .": (111.0, MORSE_Y + 8.5, 1.4), "DASH -": (159.0, MORSE_Y + 8.5, 1.4),
                 "MENU": (211.5, 131.6, 1.0)})
    for d in drawings:
        key = " ".join(d.GetText().split()) if d.GetClass() == "PCB_TEXT" else None
        if key and d.GetLayer() == pcbnew.F_SilkS and key in want:
            x, y, size = want[key]
            d.SetText(key)
            t = d.Cast()
            t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
            t.SetTextThickness(pcbnew.FromMM(0.15 if size < 1.2 else 0.22))
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
            t.SetPosition(V(x, y))

    b.Save(PCB)
    print("offset of saved board: %.2f, %.2f" % (ox, oy))
    print("added:", added)
    print("placed:", len(placed), placed)


if __name__ == "__main__":
    main()
