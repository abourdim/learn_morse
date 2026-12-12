"""Rename the preset keys on the saved board: silkscreen name + Morse code of each key, matched by
the old list (key k keeps its place). Run with KiCad's python:  relabel_presets.py OLD1,..,OLD8"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_learn_morse as g      # noqa: E402

PCB = os.path.join(g.PRJ, g.NAME + ".kicad_pcb")


def main(old):
    b = pcbnew.LoadBoard(PCB)
    code = lambda w: " ".join(g.CODES[c] for c in w)
    want = {}
    for k, (o, n) in enumerate(zip(old, g.PRESETS)):
        want[f"{k + 1} {o}"] = f"{k + 1} {n}"
        want[code(o)] = code(n)
    done = 0
    for d in b.GetDrawings():
        if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS:
            t = " ".join(d.GetText().split())
            if t in want:
                d.SetText(want.pop(t)); done += 1
    assert not want, f"not found on the board: {sorted(want)}"
    b.Save(PCB)
    print("relabelled", done, "texts")


if __name__ == "__main__":
    main(sys.argv[1].split(","))
