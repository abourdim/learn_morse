"""Copy the silkscreen marks of the project library footprints onto the board copies
(NeoPixel corner mark at pad 3, SOD-123 cathode bar). Matches footprints by library id, not reference.
The library footprint is placed like the board one by KiCad itself (flip, rotate, move), so the copied
marks are exact; the variant whose pads land on the board pads is used."""
import pcbnew
P = "learn_morse.kicad_pcb"; LIB = "lib/haksys.pretty"
b = pcbnew.LoadBoard(P)
def pads(fp):
    return sorted((p.GetNumber(), p.GetPosition().x, p.GetPosition().y) for p in fp.Pads())
def placed(name, fp):
    """Return (library footprint placed with KiCad's own rotate/move, mirror function) matching the board pads."""
    th = fp.GetOrientationDegrees(); cx, cy = fp.GetPosition().x, fp.GetPosition().y
    mirrors = [lambda x, y: (x, y)] if not fp.IsFlipped() else [lambda x, y: (2 * cx - x, y), lambda x, y: (x, 2 * cy - y)]
    for ang in (th, -th, 180 - th, th + 180, 180 + th):
        lf = pcbnew.FootprintLoad(LIB, name)
        lf.SetOrientationDegrees(ang); lf.SetPosition(fp.GetPosition())
        for mir in mirrors:
            got = sorted((p.GetNumber(),) + mir(p.GetPosition().x, p.GetPosition().y) for p in lf.Pads())
            if all(abs(a[1] - c[1]) <= 2 and abs(a[2] - c[2]) <= 2 for a, c in zip(got, pads(fp))):
                return lf, mir
    raise SystemExit("no match for " + fp.GetReference())
SILK = (pcbnew.F_SilkS, pcbnew.B_SilkS)
for name in ("led_tx1812cxa_5050_hand_soldering", "D_SOD-123_HandSolder"):
    for fp in b.GetFootprints():
        if str(fp.GetFPID().GetLibItemName()) != name:
            continue
        lf, mir = placed(name, fp); V = lambda p: pcbnew.VECTOR2I(*mir(p.x, p.y))
        lay = pcbnew.B_SilkS if fp.IsFlipped() else pcbnew.F_SilkS
        for g in [g for g in fp.GraphicalItems() if g.GetLayer() in SILK and g.GetClass() == "PCB_SHAPE"]:
            fp.Remove(g)
        n = 0
        for g in lf.GraphicalItems():
            if g.GetLayer() not in SILK or g.GetClass() != "PCB_SHAPE":
                continue
            s = pcbnew.PCB_SHAPE(fp); s.SetShape(g.GetShape()); s.SetLayer(lay); s.SetWidth(g.GetWidth())
            if g.GetShape() == pcbnew.SHAPE_T_POLY:
                ol = g.GetPolyShape().Outline(0); pts = [V(ol.CPoint(k)) for k in range(ol.PointCount())]
                s.SetPolyPoints(pts[::-1] if fp.IsFlipped() else pts); s.SetFilled(g.IsFilled())
            else:
                s.SetStart(V(g.GetStart())); s.SetEnd(V(g.GetEnd()))
            fp.Add(s); n += 1
        print(fp.GetReference(), n, "back" if fp.IsFlipped() else "front")
b.Save(P)
