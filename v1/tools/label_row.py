"""Resistor row under the preset keys: every reference visible, 0.6 mm text, all on one line,
centred over its part. The row = every footprint on the 1k divider's row (same y), found without references."""
import os
import pcbnew

PCB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "learn_morse.kicad_pcb")
F = pcbnew.FromMM
SIZE, THICK, ABOVE = 0.6, 0.1, 1.3      # mm


def main():
    b = pcbnew.LoadBoard(PCB)
    # the row = the y shared by most 1k resistors (the key divider), whatever their references
    from collections import Counter
    ys = Counter(f.GetPosition().y for f in b.GetFootprints() if f.GetValue() == "1k")
    y = ys.most_common(1)[0][0]
    row = sorted((f for f in b.GetFootprints() if abs(f.GetPosition().y - y) < F(0.05)),
                 key=lambda f: f.GetPosition().x)
    for f in row:
        t = f.Reference()
        t.SetVisible(True)
        t.SetTextSize(pcbnew.VECTOR2I(F(SIZE), F(SIZE)))
        t.SetTextThickness(F(THICK))
        t.SetTextAngleDegrees(0)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        t.SetPosition(pcbnew.VECTOR2I(f.GetPosition().x, y - F(ABOVE)))
    b.Save(PCB)
    print("row:", " ".join(f.GetReference() for f in row))


if __name__ == "__main__":
    main()
