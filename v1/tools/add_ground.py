"""GND copper pour on F.Cu and B.Cu over the whole board, then fill.
The antenna keepout (rule area) keeps the pour away from the SuperMini antenna."""
import os
import pcbnew

PCB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "learn_morse.kicad_pcb")
F = pcbnew.FromMM
NAMES = {pcbnew.F_Cu: "GND_TOP", pcbnew.B_Cu: "GND_BOTTOM"}


def main():
    b = pcbnew.LoadBoard(PCB)
    gnd = b.FindNet("GND")
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() and z.GetZoneName() in NAMES.values():
            b.Remove(z)
    e = b.GetBoardEdgesBoundingBox()
    for layer, name in NAMES.items():
        z = pcbnew.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetZoneName(name)
        z.SetLocalClearance(F(0.3))
        z.SetMinThickness(F(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(F(0.5))
        z.SetThermalReliefSpokeWidth(F(0.5))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetAssignedPriority(0)
        ol = z.Outline(); ol.NewOutline()
        for x, y in ((e.GetX(), e.GetY()), (e.GetRight(), e.GetY()),
                     (e.GetRight(), e.GetBottom()), (e.GetX(), e.GetBottom())):
            ol.Append(pcbnew.VECTOR2I(x, y))
        b.Add(z)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(PCB)
    print("GND pours:", ", ".join(NAMES.values()))


if __name__ == "__main__":
    main()
