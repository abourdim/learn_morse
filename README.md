# Learn Morse

An open-source electronics workshop by **WORKSHOP DIY**: a board that teaches Morse code
(27 lamps in a Morse tree, 10 keys, an OLED screen, a buzzer and 6 NeoPixels on an ESP32-C3 SuperMini),
its browser simulator, and workshop material in French, English and Arabic.

**Website:** https://abourdim.github.io/learn_morse/
**Simulator:** https://abourdim.github.io/learn_morse/v1/simulator/
**Full package (.zip):** https://github.com/abourdim/learn_morse/releases/latest

## What is inside

| Folder | Content |
|---|---|
| `v1/learn_morse.kicad_*` | KiCad 9 project: schematic and routed 2-layer board |
| `v1/lib/` | Project footprints, symbols and 3D models |
| `v1/simulator/` | Browser simulator drawn from the board file (`index.html?lang=fr\|en\|ar`) |
| `v1/docs/atelier_enfants_*.html` | Interactive workshop pages for ages 11–18 (FR, EN, AR) |
| `v1/docs/livret_*.html`, `v1/docs/pdf/` | Printable workshop booklet, HTML and PDF (A4, 8 pages) |
| `v1/docs/atelier_fr.md` | Teacher's guide (French) |
| `v1/media/` | Teaser and explainer videos (FR, EN, AR) and their page |
| `v1/firmware/` | Pin map and key thresholds for the firmware |
| `v1/tools/` | Scripts that build the simulator data, pages, booklets and videos |

## The workshop

Two sessions of 1 h 30, on the simulator only: no board and no soldering, one computer or tablet
for two pupils. Topics: the Morse tree, charlieplexing (27 lamps on 6 wires), 10 keys read on one
ADC pin with a resistor ladder, a diode power path, a MOSFET buzzer driver, the I2C bus and NeoPixels.

## Rebuild the generated files

```
python tools/make_atelier_i18n.py        # EN and AR workshop pages from the French page
python tools/make_booklet.py all         # booklet HTML + PDF (needs segno and Chrome or Edge)
python tools/make_video.py all all all   # videos (needs ffmpeg)
python tools/make_package.py             # dist/learn_morse_workshop_v1.zip
"C:/Program Files/KiCad/9.0/bin/python.exe" tools/export_sim.py   # simulator data from the board
```

Run them from `v1/`. Other scripts in `tools/` move parts on the board and were written for an
earlier annotation: do not run them on the current board.

## Licences

| Part | Licence |
|---|---|
| Hardware: KiCad schematic, board and libraries | [CERN-OHL-P-2.0](https://ohwr.org/cern_ohl_p_v2.txt) |
| Software: simulator, scripts, firmware | [MIT](LICENSE) |
| Documents, workshop pages, booklets, videos and images | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |

See [LICENSE.md](LICENSE.md). © 2026 WORKSHOP DIY — contact@workshop-diy.org
