"""Clear the DRC leftovers after routing: solid GND links, silk off pads, clipped labels hidden."""
import os, pcbnew
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(H, "learn_morse.kicad_pcb")
b = pcbnew.LoadBoard(P)
M = pcbnew.FromMM
SOLID = {("C8", "2"), ("C13", "2"), ("C1", "2"), ("R18", "1"), ("J1", "MH4")}
SILK = {"SW1", "D3", "D4", "D5", "D6", "D7", "D8"}
HIDE = {"U1", "SW1"}
n = 0
gone = []
for f in list(b.GetFootprints()):
    ref = f.GetReference()
    if f.GetPadCount() == 0:
        continue
    boxes = []
    for p in f.Pads():
        if (ref, p.GetNumber()) in SOLID:          # 1. one thermal spoke only -> solid link to the GND pour
            p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        bb = p.GetBoundingBox()
        boxes.append((bb.GetLeft() - M(0.15), bb.GetTop() - M(0.15), bb.GetRight() + M(0.15), bb.GetBottom() + M(0.15)))
    if ref in SILK:                                  # 2. footprint silk lines lying on pads
        for g in list(f.GraphicalItems()):
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and g.GetClass() == "MGRAPHIC" or \
               (g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and isinstance(g, pcbnew.PCB_SHAPE)):
                gb = g.GetBoundingBox()
                if any(gb.GetLeft() <= x1 and gb.GetRight() >= x0 and gb.GetTop() <= y1 and gb.GetBottom() >= y0
                       for x0, y0, x1, y1 in boxes):
                    gone.append((f, g)); n += 1
    if ref in HIDE:                                  # 3. labels clipped by the edge or the mask
        f.Reference().SetVisible(False)
for f, g in gone:
    f.Remove(g)
print("silk segments removed", n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(P)
