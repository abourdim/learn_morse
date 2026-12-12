"""Sync the hand-placed board with the schematic WITHOUT moving the user's layout.

- adds footprints that are new in the schematic, places only those (NEW below)
- re-syncs every pad net and every value from the fresh netlist / generator parts
- MOVE: the few deliberate moves (antenna clearance), nothing else
- adds a keepout (no tracks / vias / pour, F.Cu + B.Cu) at the SuperMini antenna end

Positions in the generator frame (board top-left = 100,100); real offset measured from the outline.
Run with KiCad's python, after tools/gen_learn_morse.py --force --sch-only.
"""
import math
import os
import sys
import uuid

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_learn_morse as g      # noqa: E402
import sch_blocks                # noqa: E402
from place_parts import MODELS, strip_changed_footprints   # noqa: E402

PCB = os.path.join(g.PRJ, g.NAME + ".kicad_pcb")
NET = os.path.join(g.PRJ, "checks", g.NAME + ".net")

# ---- NeoPixel rings: 3 x 5050 per ring, 100nF in the gap between two LEDs
RING_C, RING_R, CAP_R = (157.0, 180.0), 5.2, 7.5
NEW = {}
for side, (leds, caps, a0, back) in {"top": ((4, 5, 6), (3, 4, 5), -90.0, False),
                                     "bot": ((7, 8, 9), (6, 7, 8), -30.0, True)}.items():
    for k, (d, c) in enumerate(zip(leds, caps)):
        a = math.radians(a0 + 120 * k)
        rot = -(a0 + 120 * k) - 90          # LED edge tangent to the ring
        NEW[f"D{d}"] = (RING_C[0] + RING_R * math.cos(a), RING_C[1] + RING_R * math.sin(a), rot, back)
        ac = a + math.radians(60)
        NEW[f"C{c}"] = (RING_C[0] + CAP_R * math.cos(ac), RING_C[1] + CAP_R * math.sin(ac), rot - 60, back)
NEW["R25"] = (157.0, 167.5, 0, False)                  # 330R on the data line, just above the ring
NEW["R26"] = (251.2, 157.6, 0, False)                  # chain resistors, end of the resistor row
NEW["R27"] = (255.6, 157.6, 0, False)

# new parts placed automatically at the nearest free spot to the pin they serve (generator frame)
NEAR = {"R28": (218.3, 101.5), "R29": (215.8, 101.5), "C9": (213.2, 101.5),
        "C10": (256.5, 201.0), "C11": (238.7, 201.0), "C12": (196.0, 110.2), "C13": (196.0, 124.5)}

APPLY_MOVES = False   # the user re-placed these by hand afterwards: never re-apply
# ---- antenna clearance: battery holder 7 mm left, LED-line resistors out of its way
MOVE = {"BT1": (219.6, 211.5, 180)}
for i in range(6):
    MOVE[f"R{9 + i}"] = (168.5, 136.0 + 4.0 * i, 0)

# button caps: presets blue, DOT green, DASH red (same colours as the tree LEDs)
CAPS = {f"SW{n}": "blue" for n in range(4, 12)}
CAPS.update({"SW2": "green", "SW3": "red"})

# keepout over the antenna end of U1 (module end at x 232.5, first pads at x 236)
KEEPOUT = (229.0, 179.5, 234.8, 200.5)


def free_spot(b, f, target, clear=0.4):
    """nearest position to target where f's courtyard + clear hits no other courtyard,
    no F.Silkscreen text/graphic and stays 1 mm inside the board edge"""
    cl = pcbnew.FromMM(clear)
    e = b.GetBoardEdgesBoundingBox(); e.Inflate(-pcbnew.FromMM(1.0))
    others = []
    for o in b.GetFootprints():
        if o.GetReference() == f.GetReference() or o.IsFlipped():
            continue
        c = o.GetCourtyard(pcbnew.F_CrtYd)
        others.append(c.BBox() if c.OutlineCount() else o.GetBoundingBox(False))
        if o.Reference().IsVisible():
            others.append(o.Reference().GetBoundingBox())
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            others.append(d.GetBoundingBox())
    step = pcbnew.FromMM(0.5)
    for r in range(0, 60):
        for i in range(-r, r + 1):
            for j in (-r, r) if abs(i) != r else range(-r, r + 1):
                p = pcbnew.VECTOR2I(target.x + i * step, target.y + j * step)
                f.SetPosition(p)
                c = f.GetCourtyard(pcbnew.F_CrtYd)
                bb = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
                bb.Inflate(cl)
                rb = f.Reference().GetBoundingBox()
                if e.Contains(bb.GetOrigin()) and e.Contains(bb.GetEnd()) and \
                        not any(bb.Intersects(o) or rb.Intersects(o) for o in others):
                    return p
    raise RuntimeError("no free spot for " + f.GetReference())


def main():
    netmap = sch_blocks.read_netlist(NET)
    strip_changed_footprints()           # D4-D9: 2020 -> 5050 footprint
    b = pcbnew.LoadBoard(PCB)
    pts = [v for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts
           and d.GetShape() == pcbnew.SHAPE_T_SEGMENT for v in (d.GetStart(), d.GetEnd())]
    ox = pcbnew.ToMM(min(v.x for v in pts)) - 100.0
    oy = pcbnew.ToMM(min(v.y for v in pts)) - 100.0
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

    added, revalued = [], []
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
            f.Value().SetVisible(False)
            b.Add(f)
            added.append(ref)
        mdl = MODELS.get(p["fp"])
        if mdl and ref in NEW:
            if True:
                m = pcbnew.FP_3DMODEL()
                m.m_Filename = mdl[0]
                m.m_Offset = pcbnew.VECTOR3D(*mdl[1])
                m.m_Rotation = pcbnew.VECTOR3D(*mdl[2])
                f.Models().clear()
                f.Models().push_back(m)
        if f.GetValue() != p["value"]:
            revalued.append(f"{ref} {f.GetValue()} -> {p['value']}")
            f.SetValue(p["value"])
        f.SetPath(pcbnew.KIID_PATH("/" + str(uuid.uuid5(uuid.NAMESPACE_URL, "learn_morse/" + ref))))
        for pad in f.Pads():
            n = netmap.get((ref, pad.GetNumber()))
            if n and not n.startswith("unconnected-"):
                pad.SetNet(net(n))
        if ref in NEAR and ref in added:
            f.SetOrientationDegrees(0)
            f.SetPosition(free_spot(b, f, V(*NEAR[ref])))
        if ref in NEW and ref in added:      # place ONLY parts added in this run; never move the user's
            x, y, rot, back = NEW[ref]
            f.SetPosition(V(x, y))
            if back != f.IsFlipped():
                f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
            f.SetOrientationDegrees(rot)
            f.Reference().SetVisible(ref == "R25")
        if ref in CAPS:                      # switch model + its cap
            ms = [m for m in f.Models() if "BTN_CAP" not in m.m_Filename]
            cap = pcbnew.FP_3DMODEL()
            cap.m_Filename = f"${{KIPRJMOD}}/lib/BTN_CAP.3dshapes/cap_12mm_{CAPS[ref]}.wrl"
            f.Models().clear()
            for m in ms + [cap]:
                f.Models().push_back(m)
        if ref in MOVE and APPLY_MOVES:      # one-shot moves (antenna clearance), already applied
            x, y, rot = MOVE[ref]
            f.SetOrientationDegrees(rot)
            f.SetPosition(V(x, y))

    # antenna keepout (replace an older one)
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == "ANTENNA_KEEPOUT":
            b.Remove(z)
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetZoneName("ANTENNA_KEEPOUT")
    ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
    z.SetLayerSet(ls)
    z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    u1 = b.FindFootprintByReference("U1").GetPosition()          # follow U1 wherever it is
    ux, uy = pcbnew.ToMM(u1.x) - ox, pcbnew.ToMM(u1.y) - oy
    x0, y0, x1, y1 = ux - 14.9, uy - 10.5, ux - 9.1, uy + 10.5     # antenna end (U1 at rot -90)
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(V(x, y))
    b.Add(z)

    b.Save(PCB)
    print("offset %.2f %.2f" % (ox, oy))
    print("added:", " ".join(added))
    print("values:", "; ".join(revalued) or "-")


if __name__ == "__main__":
    main()
