"""Export the board to Specctra DSN for Freerouting (net classes from the project file)."""
import os, pcbnew
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
b = pcbnew.LoadBoard(os.path.join(H, "learn_morse.kicad_pcb"))
out = os.path.join(H, "checks", "learn_morse.dsn")
print("export", pcbnew.ExportSpecctraDSN(b, out), out)
