"""Import the Freerouting session into the board, then refill the GND pours."""
import os, pcbnew
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(H, "learn_morse.kicad_pcb")
b = pcbnew.LoadBoard(P)
for t in list(b.GetTracks()):
    b.Remove(t)
ok = pcbnew.ImportSpecctraSES(b, os.path.join(H, "checks", "learn_morse.ses"))
print("import", ok, "tracks+vias", len(b.GetTracks()))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(P)
