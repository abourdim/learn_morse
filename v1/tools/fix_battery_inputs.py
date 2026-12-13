"""One-off: one SS14 per battery source (BT1 -> D1, J1 -> D9, J2 -> D10), SW1 pin 1 straight to +5V.
Edits learn_morse.kicad_pcb in place: moves D1, adds D9/D10 copied from D1, sets pad nets from the
schematic netlist, removes the VBAT tracks for Freerouting and bridges SW1.1 to +5V. Not ref-keyed
beyond the parts it names. Run once with KiCad python."""
import pcbnew
P = "learn_morse.kicad_pcb"
b = pcbnew.LoadBoard(P); F = pcbnew.FromMM; M = pcbnew.ToMM
def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
VBAT, AAA, J1A, J2A, P5 = net("/VBAT"), net("Net-(BT1-+)"), net("Net-(D9-A)"), net("Net-(D10-A)"), net("+5V")
D1 = b.FindFootprintByReference("D1")
def setpad(fp, num, n):
    for p in fp.Pads():
        if p.GetNumber() == num: p.SetNet(n)
# new diodes from D1
for ref, uid, pos, rot in [("D9", "ce84a025-763f-4b92-9552-f090bfd5c92d", (162.5, 141.0), 0),
                           ("D10", "23edf0cf-c26a-4ec9-b8e2-eaaf95358271", (167.6, 128.71), 0)]:
    fp = pcbnew.Cast_to_FOOTPRINT(D1.Duplicate()) if hasattr(pcbnew, "Cast_to_FOOTPRINT") else D1.Duplicate()
    fp.SetReference(ref); fp.SetPath(pcbnew.KIID_PATH("/" + uid))
    b.Add(fp); fp.SetOrientationDegrees(rot); fp.SetPosition(pcbnew.VECTOR2I(F(pos[0]), F(pos[1])))
    setpad(fp, "1", VBAT); setpad(fp, "2", J1A if ref == "D9" else J2A)
    fp.SetField("Description", f"{'J1' if ref == 'D9' else 'J2'} to VBAT: one diode per source, blocks a reversed plug and back-feed") if hasattr(fp, "SetField") else None
D1.SetOrientationDegrees(180); D1.SetPosition(pcbnew.VECTOR2I(F(157.5), F(135.3)))
setpad(D1, "1", VBAT); setpad(D1, "2", AAA)
for ref, num, n in [("BT1", "1", AAA), ("J1", "1", J1A), ("J2", "1", J2A), ("SW1", "1", P5), ("SW1", "COM", VBAT)]:
    setpad(b.FindFootprintByReference(ref), num, n)
# tracks: drop every VBAT track and the D1-A stub left of the via; old D1-A becomes +5V
old = b.FindNet("Net-(D1-A)")
gone = 0
for t in list(b.GetTracks()):
    n = t.GetNetname()
    s, e = t.GetStart(), t.GetEnd()
    if n == "/VBAT":
        b.Remove(t); gone += 1
    elif n == "Net-(D1-A)":
        if t.GetClass() != "PCB_VIA" and min(M(s.x), M(e.x)) < 171.5:
            b.Remove(t); gone += 1
        else:
            t.SetNet(P5)
tr = pcbnew.PCB_TRACK(b); tr.SetStart(pcbnew.VECTOR2I(F(172.15), F(130.37))); tr.SetEnd(pcbnew.VECTOR2I(F(173.09), F(130.37)))
tr.SetWidth(F(0.5)); tr.SetLayer(pcbnew.F_Cu); tr.SetNet(P5); b.Add(tr)
b.Save(P)
print("removed", gone, "tracks; D9, D10 added; D1 moved")
