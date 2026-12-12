"""Vertical silkscreen line between the Morse card (left) and the controls (right).
x is the middle of the free gap between the two halves, measured on the board as it is now."""
import os
import pcbnew

PCB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "learn_morse.kicad_pcb")
LEFT = lambda r: r.startswith("LED") or r in ("SW2", "SW3")
M, F = pcbnew.ToMM, pcbnew.FromMM


def main():
    b = pcbnew.LoadBoard(PCB)
    e = b.GetBoardEdgesBoundingBox()
    lx, rx = [], []
    for f in b.GetFootprints():
        bb = f.GetBoundingBox(True)
        (lx if LEFT(f.GetReference()) else rx).append((M(bb.GetRight()), M(bb.GetX())))
    old = []
    for d in b.GetDrawings():
        if d.GetLayer() != pcbnew.F_SilkS:
            continue
        bb = d.GetBoundingBox()
        if d.GetClass() == "PCB_SHAPE" and d.GetShape() == pcbnew.SHAPE_T_SEGMENT \
                and d.GetStart().x == d.GetEnd().x and M(bb.GetHeight()) > 80:
            old.append(d)                        # a previous divider
            continue
        if M(bb.GetRight()) < M(e.GetX()) + 80:
            lx.append((M(bb.GetRight()), M(bb.GetX())))
    for d in old:
        b.Remove(d)
    left = max(r for r, _ in lx)
    right = min(x for r, x in rx if x > left - 1)
    x = round((left + right) / 2, 2)
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.F_SilkS)
    s.SetWidth(F(0.3))
    s.SetStart(pcbnew.VECTOR2I(F(x), e.GetY() + F(3)))
    s.SetEnd(pcbnew.VECTOR2I(F(x), e.GetBottom() - F(3)))
    b.Add(s)
    b.Save(PCB)
    print(f"gap {left:.2f} .. {right:.2f} mm -> divider at x {x}")


if __name__ == "__main__":
    main()
