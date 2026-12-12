"""Move only the recently added support parts to spots that keep their traces short and straight.
Positions in the generator frame (board top-left = 100,100); offset measured from the outline."""
import os
import pcbnew

PCB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "learn_morse.kicad_pcb")
PLACE = {
    # OLED decoupling right above its GND / VCC pins (pad1 +3V3 over pin 2, pad2 GND over pin 1)
    "C9": (211.95, 101.6, 180),
    # I2C pull-ups standing in the channel between the OLED and the LED ring: +3V3 end up,
    # SDA / SCL end down, straight on towards U1 pins 8 / 9
    "R29": (230.5, 105.0, 90),     # SCL
    "R28": (233.0, 105.0, 90),     # SDA
    # GPIO2 strapping pull-up next to R25 / U1 pin 2 (was in the resistor row)
    "R15": (240.0, 204.6, 0),
}
REF_AT = {"C9": (208.3, 101.6, 0), "R29": (230.5, 108.7, 0), "R28": (233.0, 110.3, 0),
          "R15": (240.0, 206.5, 0), "R25": (240.0, 200.2, 0)}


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
    for ref, (x, y, rot) in REF_AT.items():
        t = b.FindFootprintByReference(ref).Reference()
        t.SetVisible(True)
        t.SetTextAngleDegrees(rot)
        t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + ox), pcbnew.FromMM(y + oy)))
    b.Save(PCB)
    print("placed", ", ".join(PLACE))


if __name__ == "__main__":
    main()
