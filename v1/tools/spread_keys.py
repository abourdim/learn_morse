"""Spread the 8 preset keys evenly across the right block (divider line -> board edge) and make
the key names / Morse codes as large as the widest code allows. Rows (y) are not changed.
Works on the board as saved; only SW4..SW11 and their two labels move."""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_learn_morse as g      # noqa: E402

PCB = os.path.join(g.PRJ, g.NAME + ".kicad_pcb")
M, F = pcbnew.ToMM, pcbnew.FromMM
BTN = (6.25, 2.5)                # SW_PUSH-12mm: body centre relative to the footprint origin
MARGIN, GAP = 1.0, 1.2           # mm: block margin, minimum space between two codes
NAME_H, CODE_H, CODE_T = 1.6, 1.7, 0.30


def main():
    b = pcbnew.LoadBoard(PCB)
    e = b.GetBoardEdgesBoundingBox()
    div = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.F_SilkS and d.GetClass() == "PCB_SHAPE"
           and d.GetShape() == pcbnew.SHAPE_T_SEGMENT and d.GetStart().x == d.GetEnd().x
           and M(d.GetBoundingBox().GetHeight()) > 80]
    x0 = M(div[0].GetStart().x) + MARGIN
    x1 = M(e.GetRight()) - MARGIN
    pitch = (x1 - x0) / 4
    cols = [x0 + pitch * (i + 0.5) for i in range(4)]

    names = {f"{k + 1} {w}": k for k, w in enumerate(g.PRESETS)}
    codes = {" ".join(g.CODES[c] for c in w): k for k, w in enumerate(g.PRESETS)}
    texts = {}
    for d in b.GetDrawings():
        if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS:
            t = " ".join(d.GetText().split())
            if t in names:
                texts[("name", names[t])] = d
            elif t in codes:
                texts[("code", codes[t])] = d
    assert len(texts) == 16, sorted(texts)

    # widest code at width 1.0 -> scale so it fits one column minus GAP
    for k in range(8):
        texts[("code", k)].SetTextSize(pcbnew.VECTOR2I(F(1.0), F(1.0)))
    wmax = max(M(texts[("code", k)].GetBoundingBox().GetWidth()) for k in range(8))
    cw = round(min(2.0, (pitch - GAP) / wmax), 2)

    for k in range(8):
        f = b.FindFootprintByReference(f"SW{4 + k}")
        cx = cols[k % 4]
        cy = M(f.GetPosition().y) + BTN[1]
        f.SetPosition(pcbnew.VECTOR2I(F(cx - BTN[0]), F(cy - BTN[1])))
        for kind in ("name", "code"):
            t = texts[(kind, k)]
            t.SetPosition(pcbnew.VECTOR2I(F(cx), t.GetPosition().y))
        n, c = texts[("name", k)], texts[("code", k)]
        n.SetTextSize(pcbnew.VECTOR2I(F(NAME_H), F(NAME_H))); n.SetTextThickness(F(0.25))
        c.SetTextSize(pcbnew.VECTOR2I(F(cw), F(CODE_H))); c.SetTextThickness(F(CODE_T))
        c.SetPosition(pcbnew.VECTOR2I(F(cx), n.GetPosition().y + F(2.6)))
    b.Save(PCB)
    print(f"pitch {pitch:.2f} mm, columns {[round(c, 2) for c in cols]}, code width {cw} (was 1.2) height {CODE_H}")


if __name__ == "__main__":
    main()
