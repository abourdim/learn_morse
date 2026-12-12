"""Place ONLY the listed parts on the hand-edited board; everything else stays where the user put it.
Positions are in the generator frame (board top-left corner at 100,100); the board's real offset is
measured from its outline. Run with KiCad's python:  python.exe tools/place_offboard.py
"""
import os
import pcbnew

PCB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "learn_morse.kicad_pcb")

PLACE = {   # ref: (x, y, rot) - chosen from what each part connects to
    # SuperMini bottom pin row is at y 197.6: 3V3 x 248.7, 5V x 253.8 -> decoupling right under it
    "C2": (246.5, 202.0, 0),
    # USB-C J2 CC pads face left at x 252.7, y ~204-205
    "R24": (246.5, 206.6, 0), "R23": (246.5, 211.2, 0),
    # +5V bulk next to the D1/D3 cathodes and the 5V pin
    "C1": (246.5, 215.8, 0),
    # LED-line resistors: foot of the tree, between DASH and the battery (LX up into the tree,
    # CP lines run under the battery holder to the SuperMini)
    "R9": (171.5, 184.0, 0), "R10": (171.5, 188.0, 0), "R11": (171.5, 192.0, 0),
    "R12": (171.5, 196.0, 0), "R13": (171.5, 200.0, 0), "R14": (171.5, 204.0, 0),
}


def main():
    b = pcbnew.LoadBoard(PCB)
    pts = [v for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts
           and d.GetShape() == pcbnew.SHAPE_T_SEGMENT for v in (d.GetStart(), d.GetEnd())]
    ox = pcbnew.ToMM(min(v.x for v in pts)) - 100.0
    oy = pcbnew.ToMM(min(v.y for v in pts)) - 100.0
    for ref, (x, y, rot) in PLACE.items():
        f = b.FindFootprintByReference(ref)
        f.SetOrientationDegrees(rot)
        f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + ox), pcbnew.FromMM(y + oy)))
    b.Save(PCB)
    print("offset %.2f %.2f, placed %d parts" % (ox, oy, len(PLACE)))


if __name__ == "__main__":
    main()
