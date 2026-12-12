"""Project name, version, date and 'Powered by WORKSHOP DIY' on the silkscreen (front line + back block).
Run again to update: texts it wrote earlier are replaced."""
import os, sys, datetime, pcbnew
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(H, "learn_morse.kicad_pcb")
VERSION = "v1"
DATE = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()
TAG = "brand:"                                   # marks our texts so a rerun replaces them
b = pcbnew.LoadBoard(P)
M = pcbnew.FromMM

old = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and
       (d.GetText() == "52 learn morse v1" or "LEARN MORSE" in d.GetText() or "WORKSHOP DIY" in d.GetText()
        or d.GetText().startswith(VERSION + " ·") or d.GetText().startswith("Version "))]
for d in old:
    b.Remove(d)


def text(s, x, y, h, layer, bold=False):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(M(h), M(h)))
    t.SetTextThickness(M(max(0.15, h * (0.2 if bold else 0.14))))
    t.SetBold(bold)
    t.SetPosition(pcbnew.VECTOR2I(M(x), M(y)))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    b.Add(t)


# front: one line under DOT / DASH, left half (centre of the Morse card)
cx = (23.3 + 92.0) / 2
text(f"LEARN MORSE {VERSION} · {DATE}", cx, 137.6, 1.6, pcbnew.F_SilkS, bold=True)
text("Powered by WORKSHOP DIY", cx, 140.6, 1.2, pcbnew.F_SilkS)
# back: a larger block, left half (no parts there)
text("LEARN MORSE", cx, 105.0, 4.5, pcbnew.B_SilkS, bold=True)
text(f"Version {VERSION} · {DATE}", cx, 111.0, 2.0, pcbnew.B_SilkS)
text("Powered by WORKSHOP DIY", cx, 115.5, 2.0, pcbnew.B_SilkS, bold=True)
b.Save(P)
print("brand texts", DATE, "removed old", len(old))
