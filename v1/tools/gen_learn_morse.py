"""
learn_morse v1 - one-shot generator (KiCad 9).

Writes, from ONE parts/nets/presets list:
  ../learn_morse.kicad_sch   schematic (labels on pin stubs, no hand wiring)
  ../learn_morse.kicad_pcb   card outline, Morse tree LEDs + silkscreen, preset table,
                                 battery holder / SuperMini / OLED / keys placed,
                                 every other part staged to the right of the board
  ../firmware/learn_morse/pins_presets.h   LED charlieplex map + presets for the sketch

Run with KiCad's python:  "C:/Program Files/KiCad/9.0/bin/python.exe" gen_learn_morse.py
It REFUSES to overwrite an existing .kicad_pcb / .kicad_sch (hand placement lives there)
unless you pass --force.
"""
import os, re, sys, uuid, json, math

HERE = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.dirname(HERE)
NAME = "learn_morse"
KSYM = "C:/Program Files/KiCad/9.0/share/kicad/symbols"
KFP = "C:/Program Files/KiCad/9.0/share/kicad/footprints"
LIB = os.path.join(PRJ, "lib")

FORCE = "--force" in sys.argv
SCH_ONLY = "--sch-only" in sys.argv

def U():
    return str(uuid.uuid4())

# ---------------------------------------------------------------- Morse data
CODES = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.",
    "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.",
    "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-",
    "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--", "Z": "--..",
}
PRESETS = ["GO", "BACK", "LEFT", "RIGHT", "STOP", "FAST", "SLOW", "SOS"]   # the 8 preset keys (robot commands)
# tree node positions in pixels of the reference photo (snapped to rows/columns)
TREE_PX = {
    "START": (208, 60),
    "T": (172, 98), "M": (118, 98), "O": (65, 98), "E": (240, 98), "I": (280, 98),
    "S": (319, 98), "H": (358, 98),
    "G": (118, 155), "Q": (65, 155), "Z": (118, 210),
    "N": (172, 264), "K": (118, 264), "Y": (65, 264), "C": (118, 320),
    "D": (172, 378), "X": (118, 378), "B": (172, 435),
    "A": (240, 270), "R": (282, 270), "L": (320, 270),
    "W": (240, 378), "P": (284, 378), "J": (240, 432),
    "U": (280, 158), "F": (280, 210), "V": (319, 158),
}
X0, Y0, W, H = 100.0, 100.0, 140.0, 112.0          # board origin and size (mm)
def tree_mm(p):
    px, py = TREE_PX[p]
    return (round(109.5 + (px - 65) * 0.175, 2), round(116.0 + (py - 98) * 0.175, 2))

def parent_of(n):
    return "START" if len(CODES[n]) == 1 else next(p for p, c in CODES.items() if c == CODES[n][:-1])

def vertical_dash(n):
    """dash rectangles follow the line that reaches them (like the reference card): A U V W J stand up."""
    if n == "START" or not CODES[n].endswith("-") or len(CODES[n]) == 1:
        return False
    return abs(TREE_PX[n][0] - TREE_PX[parent_of(n)][0]) < 1

LETTERS = [chr(ord("A") + i) for i in range(26)]
LED_ORDER = LETTERS + ["START"]                       # LED index 0..26
CP_GPIO = [1, 5, 6, 7, 21, 20]                         # charlieplex lines CP0..CP5
PAIRS = [(a, c) for a in range(6) for c in range(6) if a != c]   # 30 slots
LED_MAP = {name: PAIRS[i] for i, name in enumerate(LED_ORDER)}  # (anode line, cathode line)

# preset keys: divider of CHAIN_N identical 1k resistors from GND to +3V3; key k connects tap k
# (tap 0 = GND) to the ADC. 100k pull-up on the ADC line: no key = 3.3V.
# TAP_MV = exact level with the pull-up loading the tap (Thevenin of the chain), max shift ~40 mV.
CHAIN_N, CHAIN_R, KEYS_PULLUP = 13, 1000, 100000   # taps 0..7 presets, 8 DOT, 9 DASH
def _tap_mv(k):
    vk = 3300 * k / CHAIN_N
    rth = CHAIN_R * k * (CHAIN_N - k) / CHAIN_N
    return round(vk + (3300 - vk) * rth / (rth + KEYS_PULLUP))
TAP_MV = [_tap_mv(k) for k in range(10)]
ROW_PITCH = 23.5 / 3      # preset rows: 3 pitches = AAA holder hole spacing

# ---------------------------------------------------------------- parts
LED_FP = "LED_THT:LED_D3.0mm"
SW_FP = "Button_Switch_THT:SW_PUSH-12mm"   # 12x12 mm tact switch, THT
R_FP = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"
C_FP = "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder"

parts = []
def part(ref, lib_id, value, fp, pins, lcsc="", pcb=None, desc=""):
    parts.append(dict(ref=ref, lib_id=lib_id, value=value, fp=fp, pins=pins,
                      lcsc=lcsc, pcb=pcb, desc=desc, uuid=U()))

NC = None
# brain + power
part("U1", "ESP32-C3_SUPERMINI:ESP32-C3_SUPERMINI", "ESP32-C3 SuperMini",
     "ESP32-C3_SUPERMINI:MODULE_ESP32-C3_SUPERMINI",
     {"5V": "+5V", "G": "GND", "3.3": "+3V3",
      "0": "KEYS_ADC", "1": "CP0", "2": "NEO", "3": "POT1", "4": "POT2",
      "5": "CP1", "6": "CP2", "7": "CP3", "8": "SDA", "9": "SCL", "10": "BUZ",
      "20": "CP5", "21": "CP4"},
     pcb=dict(pos=(227.1, 115.0), rot=270, back=False),
     desc="USB-C of the module is the USB-C of the card (power + programming)")
part("BT1", "BAT_AAA:BatteryHolder_3xAAA", "3xAAA", "BAT_AAA:BatteryHolder_3xAAA_THT",
     {"1": "VBAT", "2": "GND"}, pcb=dict(pos=(181.3, 179.0), rot=0, back=False))  # right half, under the preset keys
part("SW1", "SK12D07VG4:SK12D07VG4", "ON/OFF", "SK12D07VG4:SK12D07VG4",
     {"COM": "VBAT", "1": "VBAT_SW", "2": NC}, lcsc="C393937")
part("D1", "Device:D_Schottky", "SS14", "Diode_SMD:D_SMA_Handsoldering",
     {"1": "+5V", "2": "VBAT_SW"}, lcsc="C2480",
     desc="blocks USB 5V from pushing current into the AAA cells")
part("C1", "Device:C", "10uF", C_FP, {"1": "+5V", "2": "GND"}, lcsc="C15850")
# external battery input, same pair as the 2WD / 4WD robots (final board refs: J2 JST-PH, J3 screw terminal).
# In parallel with the AAA holder, so it also goes through SW1 and D1 (D1 blocks a reversed plug). 3.6-5.5 V.
BATIN_DESC = "external battery 3.6-5.5 V (+ on pin 1), fit instead of the AAA cells; goes through SW1 and D1"
part("J3", "Connector:Conn_01x02_Pin", "JST-PH BAT IN", "Connector_JST:JST_PH_S2B-PH-K_1x02_P2.00mm_Horizontal",
     {"1": "VBAT", "2": "GND"}, lcsc="C173752", pcb=dict(pos=(165.6, 214.55), rot=0, back=False), desc=BATIN_DESC)
part("J4", "Connector:Screw_Terminal_01x02", "Screw_Terminal_01x02",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MPT-0,5-2-2.54_1x02_P2.54mm_Horizontal",
     {"1": "VBAT", "2": "GND"}, lcsc="C5188442", pcb=dict(pos=(157.98, 216.4), rot=0, back=False), desc=BATIN_DESC)
# socket for the wired 3xAAA holder MYOUNG BH-AA-B1AJ017 (LCSC C5290185, 2.5 mm plug); J4 on the board
part("J5", "Connector:Conn_01x02_Pin", "XH 3xAAA", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
     {"1": "VBAT", "2": "GND"}, lcsc="C158012", pcb=dict(pos=(143.2, 207.7), rot=0, back=False),
     desc="wired 3xAAA holder MYOUNG BH-AA-B1AJ017 (LCSC C5290185) plugs in here; instead of BT1, never both")
part("C2", "Device:C", "100nF", C_FP, {"1": "+3V3", "2": "GND"}, lcsc="C314285")
# second power input: 6-pin USB-C (power only), CC pull-downs so a USB-C charger gives 5V
part("J2", "TYPE-C-31-M-17:TYPE-C-31-M-17", "USB-C 6P TYPE-C-31-M-17", "haksys:USB_C_Receptacle_HRO_TYPE-C-31-M-17_HandSolder",
     {"A5": "CC1", "A9": "VUSB", "A12": "GND", "B5": "CC2", "B9": "VUSB", "B12": "GND",
      "MH1": "GND", "MH2": "GND", "MH3": "GND", "MH4": "GND"},
     desc="power-only USB-C input on the board edge")
part("R23", "Device:R", "5.1k", R_FP, {"1": "CC1", "2": "GND"}, lcsc="C27834", desc="USB-C CC1 sink pull-down")
part("R24", "Device:R", "5.1k", R_FP, {"1": "CC2", "2": "GND"}, lcsc="C27834", desc="USB-C CC2 sink pull-down")
part("D3", "Device:D_Schottky", "SS14", "Diode_SMD:D_SMA_Handsoldering", {"1": "+5V", "2": "VUSB"}, lcsc="C2480",
     desc="keeps J2, the SuperMini USB and the cells from feeding each other")
# OLED 128x64 I2C (module pin order GND VCC SCL SDA)
part("U2", "OLED:SSD1306_0.96in_I2C", "OLED 128x64 SSD1306 I2C", "OLED:OLED_SSD1306_0.96in_I2C",
     {"1": "GND", "2": "+3V3", "3": "SCL", "4": "SDA"},
     pcb=dict(pos=(185.5, 118.0), rot=0, back=False))
# I2C pull-ups + OLED decoupling (stock parts)
part("R28", "Device:R", "4.7k", R_FP, {"1": "+3V3", "2": "SDA"}, lcsc="C17673", desc="I2C SDA pull-up")
part("R29", "Device:R", "4.7k", R_FP, {"1": "+3V3", "2": "SCL"}, lcsc="C17673", desc="I2C SCL pull-up")
part("C9", "Device:C", "100nF", C_FP, {"1": "+3V3", "2": "GND"}, lcsc="C314285", desc="OLED VCC decoupling")
part("C10", "Device:C", "100nF", C_FP, {"1": "+5V", "2": "GND"}, lcsc="C314285", desc="SuperMini 5V pin decoupling")
# ADC filter caps: steady readings for the key ladder and the knobs
for ref, n in (("C11", "KEYS_ADC"), ("C12", "POT1"), ("C13", "POT2")):
    part(ref, "Device:C", "100nF", C_FP, {"1": n, "2": "GND"}, lcsc="C314285", desc=f"ADC filter on {n}")

# morse keys
# DOT / DASH share the preset ADC ladder (taps 8 and 9): GPIO2 is free for the NeoPixels
part("SW2", "Switch:SW_Push", "DOT", SW_FP, {"1": "KEYS_ADC", "2": "TAP8"}, lcsc="",
     pcb=dict(pos=(111.0, 190.0), rot=0, back=False))
part("SW3", "Switch:SW_Push", "DASH", SW_FP, {"1": "KEYS_ADC", "2": "TAP9"}, lcsc="",
     pcb=dict(pos=(159.0, 190.0), rot=0, back=False))
part("R15", "Device:R", "10k", R_FP, {"1": "+3V3", "2": "NEO"}, lcsc="C17414",
     desc="pull-up; GPIO2 is a boot strapping pin: keep it high")
# 6 NeoPixels XL-5050RGBC-2812B (as on the v5.1 robot) in one chain: D4-D6 tight ring on top, D7-D9 on the bottom side
part("R25", "Device:R", "330", R_FP, {"1": "NEO", "2": "NEO_DIN"}, lcsc="C17630",
     desc="series resistor on the NeoPixel data line")
NEO_FP = "haksys:led_tx1812cxa_5050_hand_soldering"
for i in range(6):
    din = "NEO_DIN" if i == 0 else f"NEO{i}"
    dout = f"NEO{i+1}" if i < 5 else None
    side = "top ring" if i < 3 else "bottom side"
    part(f"D{4+i}", "LED:WS2812B", "XL-5050RGBC-2812B", NEO_FP,
         {"4": din, "2": dout, "1": "+5V", "3": "GND"}, lcsc="C2843785", desc=f"NeoPixel {i+1} ({side})")
    part(f"C{3+i}", "Device:C", "100nF", C_FP, {"1": "+5V", "2": "GND"}, lcsc="C314285",
         desc=f"decoupling for D{4+i}")
# buzzer: passive magnetic 12x9.5mm, 5V, N-MOSFET low-side driver (AO3400A from stock) + flyback diode
part("BZ1", "Device:Buzzer", "Passive buzzer 5V 12x9.5", "Buzzer_Beeper:Buzzer_12x9.5RM7.6",
     {"1": "+5V", "2": "BUZ_N"}, pcb=dict(pos=(131.2, 204.0), rot=0, back=False),
     desc="passive (driven by PWM tone) - top side, next to the battery holder")
part("Q1", "Transistor_FET:Q_NMOS_GSD", "AO3400A", "Package_TO_SOT_SMD:SOT-23_Handsoldering",
     {"1": "BUZ_B", "2": "GND", "3": "BUZ_N"}, lcsc="C347475",
     desc="N-MOSFET 30V 5.8A, Vgs(th) ~1V: fully on from 3.3V (in stock)")
part("R19", "Device:R", "1k", R_FP, {"1": "BUZ", "2": "BUZ_B"}, lcsc="C17513", desc="gate resistor")
part("R30", "Device:R", "100k", R_FP, {"1": "BUZ_B", "2": "GND"}, lcsc="C17407",
     desc="gate pull-down: keeps Q1 off while GPIO10 floats (reset, flashing)")
part("D2", "Device:D", "1N4148W", "haksys:D_SOD-123_HandSolder", {"1": "+5V", "2": "BUZ_N"}, lcsc="C81598",
     desc="flyback diode across the buzzer coil")
# two menu knobs ALPS RK09K1130A6S 10k (LCSC C209770); 3.3k on top keeps the wiper <= 2.5V (C3 ADC range)
for i, py in enumerate((106.0, 120.5)):
    part(f"RV{i+1}", "Device:R_Potentiometer", "10k RK09K1130A6S",
         "Potentiometer_THT:Potentiometer_Alps_RK09K_Single_Vertical",
         {"1": "GND", "2": f"POT{i+1}", "3": f"POT{i+1}_TOP"}, lcsc="C209770",
         pcb=dict(pos=(201.5, py), rot=0, back=False), desc=f"menu knob {i+1}")
    part(f"R{16+i}", "Device:R", "3.3k", R_FP, {"1": "+3V3", "2": f"POT{i+1}_TOP"}, lcsc="C26010")
# preset keys on one ADC: divider chain of identical 1k (see CHAIN_N above) + pull-up
part("R22", "Device:R", "100k", R_FP, {"1": "+3V3", "2": "KEYS_ADC"}, lcsc="C17407",
     desc="KEYS_ADC pull-up: no key = 3.3V")
for k, word in enumerate(PRESETS):
    col, row = divmod(k, 4)
    sw_pos = (176.0 + 31.0 * col, 141.0 + ROW_PITCH * row)
    part(f"SW{4+k}", "Switch:SW_Push", word, SW_FP,
         {"1": "KEYS_ADC", "2": "GND" if k == 0 else f"TAP{k}"},
         lcsc="", pcb=dict(pos=sw_pos, rot=0, back=False))
CHAIN_REFS = [f"R{1+k}" for k in range(8)] + ["R20", "R21", "R18", "R26", "R27"]
for k, ref in enumerate(CHAIN_REFS):      # tap k -> tap k+1, tap 0 = GND, tap 13 = +3V3
    part(ref, "Device:R", "1k", R_FP,
         {"1": "GND" if k == 0 else f"TAP{k}", "2": "+3V3" if k == CHAIN_N - 1 else f"TAP{k+1}"},
         lcsc="C17513", desc="preset-key divider chain (all resistors identical)")
rn = 9
# charlieplex line resistors
for i in range(6):
    part(f"R{rn}", "Device:R", "100", R_FP, {"1": f"GP_CP{i}" if False else f"CP{i}", "2": f"LX{i}"},
         lcsc="C17408")
    rn += 1
# 27 tree LEDs, LED pin 1 = K, pin 2 = A
for idx, name in enumerate(LED_ORDER):
    a, c = LED_MAP[name]
    if name == "START":
        val, colr = "Yellow 3mm", "yellow"
    else:
        dash = CODES[name].endswith("-")
        val = "Red 3mm" if dash else "Green 3mm GaP yellow-green (Vf~2.1V)"   # like the reference card
    cx, cy = tree_mm(name)
    vert = vertical_dash(name)
    part(f"LED{idx+1}", "Device:LED", val, LED_FP, {"1": f"LX{c}", "2": f"LX{a}"},
         pcb=dict(pos=(cx, round(cy + 1.27, 3)) if vert else (round(cx - 1.27, 3), cy),
                  rot=90 if vert else 0, back=False, letter=name),
         desc=f"letter {name}")
# power flags
for n in ("+5V", "+3V3", "GND"):
    part(f"#FLG_{n}", "power:PWR_FLAG", "PWR_FLAG", "", {"1": n})

# ---------------------------------------------------------------- symbol libs
LIBFILES = {
    "Device": f"{KSYM}/Device.kicad_sym",
    "Transistor_BJT": f"{KSYM}/Transistor_BJT.kicad_sym", "Transistor_FET": f"{KSYM}/Transistor_FET.kicad_sym", "Switch": f"{KSYM}/Switch.kicad_sym",
    "power": f"{KSYM}/power.kicad_sym",
    "ESP32-C3_SUPERMINI": f"{LIB}/ESP32-C3_SUPERMINI.kicad_sym",
    "BAT_AAA": f"{LIB}/BAT_AAA.kicad_sym", "SK12D07VG4": f"{LIB}/SK12D07VG4.kicad_sym",
    "OLED": f"{LIB}/OLED.kicad_sym",
    "LED": f"{KSYM}/LED.kicad_sym", "Connector": f"{KSYM}/Connector.kicad_sym",
    "TYPE-C-31-M-17": f"{LIB}/TYPE-C-31-M-17.kicad_sym",
}
_libtext = {}
def block_at(text, start):
    depth, i, n = 0, start, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            i += 1
            while text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1
    raise ValueError("unbalanced")

def get_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib not in _libtext:
        _libtext[lib] = open(LIBFILES[lib], encoding="utf-8").read()
    t = _libtext[lib]
    m = re.search(r'\n\t?\s*\(symbol "' + re.escape(name) + r'"', t)
    if not m:
        raise KeyError(lib_id)
    blk = block_at(t, t.index("(symbol", m.start()))
    if "(extends" in blk:
        raise ValueError(f"{lib_id} uses extends - not handled")
    pins = {}
    for pm in re.finditer(r'\(pin\s+\w+\s+\w+\s*\(at\s+([-\d.]+)\s+([-\d.]+)\s*([-\d.]*)\)', blk):
        sub = blk[pm.start():pm.start() + 600]
        num = re.search(r'\(number\s+"([^"]*)"', sub).group(1)
        pins[num] = (float(pm.group(1)), float(pm.group(2)), float(pm.group(3) or 0))
    blk = blk.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
    return blk, pins

# ---------------------------------------------------------------- schematic
def write_sch(path):
    sch_uuid = U()
    libs, pinmap = {}, {}
    for p in parts:
        if p["lib_id"] not in libs:
            libs[p["lib_id"]], pinmap[p["lib_id"]] = get_symbol(p["lib_id"])
    out = []
    A = out.append
    A(f'(kicad_sch\n\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")\n'
      f'\t(uuid "{sch_uuid}")\n\t(paper "A3")\n'
      f'\t(title_block\n\t\t(title "52 learn morse - Morse tree card")\n\t\t(rev "v1")\n'
      f'\t\t(comment 1 "ESP32-C3 SuperMini, 27 charlieplexed 3mm LEDs, OLED 128x64, 8 preset keys on one ADC")\n\t)\n')
    A("\t(lib_symbols\n" + "\n".join(libs.values()) + "\n\t)\n")

    # placement grid on the sheet (mm, multiples of 2.54)
    def g(v):
        return round(round(v / 2.54) * 2.54, 2)
    slots = {}
    leds = [p for p in parts if p["ref"].startswith("LED")]
    for i, p in enumerate(leds):
        slots[p["ref"]] = (g(215 + 33 * (i % 6)), g(40 + 22 * (i // 6)))
    misc = [p for p in parts if not p["ref"].startswith("LED") and p["ref"] not in ("U1", "U2", "BT1")]
    slots["U1"] = (g(60), g(70)); slots["U2"] = (g(60), g(140)); slots["BT1"] = (g(30), g(200))
    for i, p in enumerate(misc):
        slots[p["ref"]] = (g(25 + 28 * (i % 6)), g(185 + 26 * (i // 6)) if i // 6 else g(30 + 0))
    # first misc row would collide with U1 area -> move all misc rows below U2
    for i, p in enumerate(misc):
        slots[p["ref"]] = (g(22 + 24 * (i % 8)), g(160 + 24 * (i // 8)))
    slots["BT1"] = (g(120), g(70))

    for p in parts:
        sx, sy = slots[p["ref"]]
        pins = pinmap[p["lib_id"]]
        is_pwr = p["lib_id"].startswith("power:")
        ref = p["ref"]
        A(f'\t(symbol\n\t\t(lib_id "{p["lib_id"]}")\n\t\t(at {sx} {sy} 0)\n\t\t(unit 1)\n'
          f'\t\t(exclude_from_sim no)\n\t\t(in_bom {"no" if is_pwr else "yes"})\n'
          f'\t\t(on_board {"no" if is_pwr else "yes"})\n\t\t(dnp no)\n\t\t(uuid "{p["uuid"]}")\n')
        def prop(k, v, dx, dy, hide=False):
            h = "\n\t\t\t\t(hide yes)" if hide else ""
            A(f'\t\t(property "{k}" "{v}"\n\t\t\t(at {round(sx+dx,2)} {round(sy+dy,2)} 0)\n'
              f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t){h}\n\t\t\t)\n\t\t)\n')
        sref = ("#FLG0" + str(["+5V", "+3V3", "GND"].index(ref.split("_", 1)[1]) + 1)) if is_pwr else ref
        prop("Reference", sref, 0, -5.08, hide=is_pwr)
        prop("Value", p["value"], 0, 5.08, hide=is_pwr)
        prop("Footprint", p["fp"], 0, 0, hide=True)
        prop("Datasheet", "", 0, 0, hide=True)
        prop("Description", p["desc"], 0, 0, hide=True)
        if p["lcsc"]:
            prop("LCSC", p["lcsc"], 0, 0, hide=True)
        for num in pins:
            A(f'\t\t(pin "{num}"\n\t\t\t(uuid "{U()}")\n\t\t)\n')
        A(f'\t\t(instances\n\t\t\t(project "{NAME}"\n\t\t\t\t(path "/{sch_uuid}"\n'
          f'\t\t\t\t\t(reference "{sref}")\n\t\t\t\t\t(unit 1)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n\t)\n')
        p["sch_ref"] = sref
        # nets: wire stub outward + local label, or no_connect
        for num, (px, py, ang) in pins.items():
            if num not in p["pins"]:
                raise KeyError(f"{ref} pin {num} has no net entry")
            net = p["pins"][num]
            ex, ey = round(sx + px, 2), round(sy - py, 2)
            if net is None:
                A(f'\t(no_connect\n\t\t(at {ex} {ey})\n\t\t(uuid "{U()}")\n\t)\n')
                continue
            dx, dy = -math.cos(math.radians(ang)), math.sin(math.radians(ang))
            dx, dy = round(dx), round(dy)
            lx, ly = round(ex + 2.54 * dx, 2), round(ey + 2.54 * dy, 2)
            A(f'\t(wire\n\t\t(pts\n\t\t\t(xy {ex} {ey}) (xy {lx} {ly})\n\t\t)\n'
              f'\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type default)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
            la = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[(dx, dy)]
            just = "left" if la in (0, 90) else "right"
            A(f'\t(label "{net}"\n\t\t(at {lx} {ly} {la})\n\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1.27 1.27)\n'
              f'\t\t\t)\n\t\t\t(justify {just} bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
    # notes on the sheet
    notes = [
        "Power: 3xAAA -> SW1 -> D1 (SS14) -> SuperMini 5V pin.  USB-C on the SuperMini powers it too; D1 stops USB charging the alkaline cells.",
        "LEDs: 27 x 3mm, charlieplexed on CP0..CP5 = GPIO1,5,6,7,21,20 via 100R each. Green (GaP yellow-green, Vf~2.1V) = ends in dash, red = ends in dot, yellow = START.",
        "Preset keys: 10k pull-up on GPIO0 (ADC); key k pulls to GND through 0/1k/2.2k/3.6k/5.6k/8.2k/12k/18k -> ~0/300/600/870/1190/1490/1800/2120 mV.",
        "OLED 128x64 SSD1306 I2C on GPIO8 SDA / GPIO9 SCL (module pull-ups). DOT + DASH share GPIO2 (ADC): 10k pull-up, DOT -> 0V, DASH -> 1.65V via 10k.",
        "Buzzer BZ1 (passive, 5V) on GPIO10 through Q1 AO3400A + D2 flyback. Dash LEDs green, dot LEDs red.",
        "Menu knobs RV1/RV2 (ALPS RK09K 10k, C209770) on GPIO3/GPIO4 ADC; 3.3k on top keeps wiper <= 2.48V.",
    ]
    for i, n in enumerate(notes):
        A(f'\t(text "{n}"\n\t\t(exclude_from_sim no)\n\t\t(at 215 {165 + 7 * i} 0)\n\t\t(effects\n\t\t\t(font\n'
          f'\t\t\t\t(size 1.5 1.5)\n\t\t\t)\n\t\t\t(justify left bottom)\n\t\t)\n\t\t(uuid "{U()}")\n\t)\n')
    A('\t(sheet_instances\n\t\t(path "/"\n\t\t\t(page "1")\n\t\t)\n\t)\n\t(embedded_fonts no)\n)\n')
    open(path, "w", encoding="utf-8", newline="\n").write("".join(out))
    return sch_uuid

# ---------------------------------------------------------------- logo (workshop logo.svg -> silkscreen)
LOGO_SVG = os.path.normpath(os.path.join(PRJ, "..", "..", "2_esp32_cam_plugin", "logo.svg"))
def logo_polys():
    t = open(LOGO_SVG, encoding="utf-8").read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', t).group(1).split()]
    polys = []
    for d in re.findall(r' d="([^"]+)"', t):
        toks = re.findall(r"[MLCZmlcz]|-?\d*\.?\d+(?:e-?\d+)?", d)
        i, cur, sub, cmd = 0, (0, 0), [], None
        while i < len(toks):
            tk = toks[i]
            if tk in "MLCZmlcz":
                cmd = tk; i += 1
                if cmd in "Zz":
                    if sub: polys.append(sub); sub = []
                continue
            if cmd == "M":
                if sub: polys.append(sub)
                cur = (float(toks[i]), float(toks[i+1])); sub = [cur]; i += 2; cmd = "L"
            elif cmd == "L":
                cur = (float(toks[i]), float(toks[i+1])); sub.append(cur); i += 2
            elif cmd == "C":
                c = [float(v) for v in toks[i:i+6]]; i += 6
                p0 = cur
                for k in range(1, 9):
                    u = k / 8.0; a = (1-u)**3; bq = 3*(1-u)**2*u; cq = 3*(1-u)*u*u; dq = u**3
                    sub.append((a*p0[0]+bq*c[0]+cq*c[2]+dq*c[4], a*p0[1]+bq*c[1]+cq*c[3]+dq*c[5]))
                cur = (c[4], c[5])
            else:
                raise ValueError("svg cmd " + str(cmd))
        if sub: polys.append(sub)
    return vb, polys

def add_logo(b, cx, cy, layer=None):
    import pcbnew
    layer = pcbnew.F_SilkS if layer is None else layer
    vb, polys = logo_polys()
    ox, oy = cx - vb[2] / 2 - vb[0], cy - vb[3] / 2 - vb[1]
    acc = None
    for poly in polys:   # even-odd fill = XOR of all sub-paths
        ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
        for x, y in poly:
            ps.Append(pcbnew.FromMM(x + ox), pcbnew.FromMM(y + oy))
        if acc is None:
            acc = ps
        else:
            acc.BooleanXor(ps)
    acc.Fracture()
    for k in range(acc.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET(); one.AddOutline(acc.Outline(k))
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_POLY); s.SetPolyShape(one)
        s.SetFilled(True); s.SetWidth(0); s.SetLayer(layer); b.Add(s)

# ---------------------------------------------------------------- PCB
def write_pcb(path, netmap):
    import pcbnew
    mm = pcbnew.FromMM
    V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
    b = pcbnew.BOARD()
    nets = {}
    for n in sorted(set(netmap.values())):
        if n.startswith("unconnected-"):
            continue
        ni = pcbnew.NETINFO_ITEM(b, n)
        b.Add(ni)
        nets[n] = ni

    def libdir(nick):
        local = os.path.join(LIB, nick + ".pretty")
        return local if os.path.isdir(local) else f"{KFP}/{nick}.pretty"

    stage_i = 0
    for p in parts:
        if not p["fp"]:
            continue
        nick, fpname = p["fp"].split(":")
        fp = pcbnew.FootprintLoad(libdir(nick), fpname)
        fp.SetFPID(pcbnew.LIB_ID(nick, fpname))
        fp.SetReference(p["ref"])
        fp.SetValue(p["value"])
        fp.SetPath(pcbnew.KIID_PATH("/" + p["uuid"]))
        try:
            fp.SetSheetname("/"); fp.SetSheetfile(NAME + ".kicad_sch")
        except Exception:
            pass
        b.Add(fp)
        for pad in fp.Pads():
            n = netmap.get((p["ref"], pad.GetNumber()))
            if n in nets:
                pad.SetNet(nets[n])
        if p["pcb"]:
            x, y = p["pcb"]["pos"]
            fp.SetPosition(V(x, y))
            fp.SetOrientationDegrees(p["pcb"]["rot"])
            if p["pcb"]["back"]:
                try:
                    fp.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
                except Exception:
                    fp.Flip(V(x, y), False)
            if p["ref"].startswith("RV"):
                fp.Reference().SetVisible(False)      # MENU label marks the knobs
            if p["ref"].startswith("LED"):
                col = "Green" if p["value"].startswith("Green") else "Yellow" if p["value"].startswith("Yellow") else None
                if col:   # stock LED_D3.0mm model is red: use coloured copies (lib/LED_3D.3dshapes)
                    fp.Models()[0].m_Filename = "${KIPRJMOD}/lib/LED_3D.3dshapes/LED_D3.0mm_%s.step" % col
                fp.Reference().SetVisible(False)
                fp.Value().SetVisible(False)
        else:   # staged beside the board for hand placement
            fp.SetPosition(V(X0 + W + 15 + 9 * (stage_i % 6), Y0 + 10 + 8 * (stage_i // 6)))
            stage_i += 1
        if p["fp"] != LED_FP:
            fp.Value().SetVisible(False)

    def seg(x1, y1, x2, y2, layer=pcbnew.F_SilkS, w=0.2):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2)); s.SetLayer(layer); s.SetWidth(mm(w)); b.Add(s)
    def arc(sx, sy, mx, my, ex, ey, layer, w=0.1):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(V(sx, sy), V(mx, my), V(ex, ey)); s.SetLayer(layer); s.SetWidth(mm(w)); b.Add(s)
    def circ(cx, cy, r, layer=pcbnew.F_SilkS, w=0.2):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_CIRCLE)
        s.SetStart(V(cx, cy)); s.SetEnd(V(cx + r, cy)); s.SetLayer(layer); s.SetWidth(mm(w)); b.Add(s)
    def rect(x1, y1, x2, y2, layer=pcbnew.F_SilkS, w=0.2):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(V(x1, y1)); s.SetEnd(V(x2, y2)); s.SetLayer(layer); s.SetWidth(mm(w)); b.Add(s)
    def text(t, x, y, size=1.5, th=0.22, just="c", layer=pcbnew.F_SilkS):
        o = pcbnew.PCB_TEXT(b); o.SetText(t); o.SetPosition(V(x, y)); o.SetLayer(layer)
        o.SetTextSize(V(size, size)); o.SetTextThickness(mm(th))
        o.SetHorizJustify({"c": pcbnew.GR_TEXT_H_ALIGN_CENTER, "l": pcbnew.GR_TEXT_H_ALIGN_LEFT,
                           "r": pcbnew.GR_TEXT_H_ALIGN_RIGHT}[just])
        if layer == pcbnew.B_SilkS:
            o.SetMirrored(True)
        b.Add(o)

    # outline: rounded rectangle r=3 + key-ring hole
    E, r = pcbnew.Edge_Cuts, 3.0
    x1, y1, x2, y2 = X0, Y0, X0 + W, Y0 + H
    k = r * (1 - math.cos(math.radians(45)))
    seg(x1 + r, y1, x2 - r, y1, E, 0.1); seg(x2, y1 + r, x2, y2 - r, E, 0.1)
    seg(x2 - r, y2, x1 + r, y2, E, 0.1); seg(x1, y2 - r, x1, y1 + r, E, 0.1)
    arc(x2 - r, y1, x2 - k, y1 + k, x2, y1 + r, E); arc(x2, y2 - r, x2 - k, y2 - k, x2 - r, y2, E)
    arc(x1 + r, y2, x1 + k, y2 - k, x1, y2 - r, E); arc(x1, y1 + r, x1 + k, y1 + k, x1 + r, y1, E)
    circ(165.0, 105.0, 2.0, E, 0.1)
    circ(165.0, 105.0, 3.2, pcbnew.F_SilkS, 0.2)

    # title
    text("MORSE", 116.0, 105.0, 2.4, 0.35)
    text("CODE", 151.5, 105.0, 2.4, 0.35)

    # tree: lines between nodes, circle = ends in dot, rectangle = ends in dash
    pos = {n: tree_mm(n) for n in TREE_PX}
    RC, RW, RH = 2.6, 3.2, 2.3      # circle radius, rect half sizes (clear of the LED pads)
    def half(n, axis):           # half size of the node shape along 'h' or 'v'
        if n == "START" or not CODES[n].endswith("-"):
            return RC
        along = "v" if vertical_dash(n) else "h"
        return RW if axis == along else RH
    def edge_gap(n):
        return half(n, "h") + 0.3
    def link(a, bn):
        (ax, ay), (bx, by) = pos[a], pos[bn]
        if abs(ax - bx) < 0.01:      # vertical
            sgn = 1 if by > ay else -1
            seg(ax, ay + sgn * (half(a, "v") + 0.3), bx, by - sgn * (half(bn, "v") + 0.3))
        else:
            sgn = 1 if bx > ax else -1
            seg(ax + sgn * edge_gap(a), ay, bx - sgn * edge_gap(bn), by)
    # root: START feeds E (dot, right) and T (dash, left)
    sx, sy = pos["START"]; ty = pos["T"][1]
    seg(sx, sy + RC + 0.3, sx, ty)
    seg(pos["T"][0] + RW + 0.3, ty, pos["E"][0] - RC - 0.3, ty)
    for n, code in CODES.items():
        if len(code) > 1:
            parent = [p for p, c in CODES.items() if c == code[:-1]][0]
            link(parent, n)
    for n in TREE_PX:
        cx, cy = pos[n]
        if n == "START":
            # antenna mark above the start LED
            seg(cx - 1.6, cy - 4.4, cx, cy - 2.4); seg(cx + 1.6, cy - 4.4, cx, cy - 2.4)
            seg(cx - 1.6, cy - 4.4, cx + 1.6, cy - 4.4); seg(cx, cy - 4.4, cx, cy - 2.4)
            continue
        if CODES[n].endswith("-"):
            if vertical_dash(n):
                rect(cx - RH, cy - RW, cx + RH, cy + RW)
            else:
                rect(cx - RW, cy - RH, cx + RW, cy + RH)
        else:
            circ(cx, cy, RC)
        if pos[n][1] < 118:          # top row: letter above
            text(n, cx, cy - 4.4, 1.7, 0.25)
        else:
            ox, oy = {"U": (-4.3, -3.2)}.get(n, (4.1, -3.2))
            text(n, cx + ox, cy + oy, 1.7, 0.25)

    # keys and preset table
    text("DOT  .", 111.0, 194.6, 1.4, 0.22)
    text("DASH  -", 159.0, 194.6, 1.4, 0.22)
    text("MENU", 185.39, 134.3, 1.6, 0.25)       # under the left knob (RV2): picks the setting
    text("VALUE", 244.64, 134.3, 1.6, 0.25)      # under the right knob (RV1): changes it
    add_logo(b, 135.0, 190.0)
    for k, word in enumerate(PRESETS):
        col, row = divmod(k, 4)
        x, y = 176.0 + 31.0 * col, 141.0 + ROW_PITCH * row
        text(f"{k+1} {word}", x + 4.2, y - 1.3, 1.5, 0.25, "l")
        text("  ".join(CODES[ch] for ch in word), x + 4.2, y + 1.6, 1.3, 0.25, "l")
    text("52 learn morse v1", 170.0, 160.0, 1.0, 0.15, "c", pcbnew.B_SilkS)

    pcbnew.SaveBoard(path, b)

# ---------------------------------------------------------------- firmware header
def write_header(path):
    L = ["// GENERATED by tools/gen_learn_morse.py - same list as the PCB silkscreen. Do not edit by hand.",
         "#pragma once", "#include <Arduino.h>", "",
         f"static const uint8_t CP_PINS[6] = {{{', '.join(map(str, CP_GPIO))}}};  // CP0..CP5",
         "static const uint8_t PIN_NEOPIXEL = 2, PIN_BUZZER = 10, PIN_KEYS_ADC = 0, PIN_POT1 = 3, PIN_POT2 = 4, PIN_SDA = 8, PIN_SCL = 9;",
         "static const uint8_t NEOPIXEL_COUNT = 6;   // XL-5050RGBC-2812B, GRB; 0..2 top ring, 3..5 bottom side",
         f"static const uint16_t DOT_MV = {TAP_MV[8]}, DASH_MV = {TAP_MV[9]};   // on KEYS_ADC (GPIO0), taps 8 / 9",
         "", "// LED index: 0..25 = A..Z, 26 = START. {anode line, cathode line}",
         "static const uint8_t LED_PAIR[27][2] = {"]
    for n in LED_ORDER:
        a, c = LED_MAP[n]
        L.append(f"  {{{a}, {c}}},  // {n}")
    L += ["};", "", "static const char* const MORSE[26] = {",
          "  " + ", ".join(f'"{CODES[ch]}"' for ch in LETTERS), "};", "",
          "// preset keys 1..8: taps 0..7 of a 13 x 1k divider on one ADC, 100k pull-up (no key = 3.3V).",
          "// levels below include the pull-up loading.",
          f"static const char* const PRESETS[8] = {{{', '.join(chr(34)+w+chr(34) for w in PRESETS)}}};",
          "static const uint16_t PRESET_MV[8] = {" +
          ", ".join(str(v) for v in TAP_MV[:8]) + "};", ""]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(L))

# ---------------------------------------------------------------- project files
def write_project():
    pro = os.path.join(PRJ, NAME + ".kicad_pro")
    if not os.path.exists(pro):
        json.dump({"meta": {"filename": NAME + ".kicad_pro", "version": 3},
                   "board": {}, "schematic": {}, "libraries": {}}, open(pro, "w"), indent=2)
    libs = [("ESP32-C3_SUPERMINI", "ESP32-C3 SuperMini"), ("BAT_AAA", "AAA holders"),
            ("SK12D07VG4", "slide switch"), ("OLED", "SSD1306 OLED modules"),
            ("TYPE-C-31-M-17", "USB-C 6-pin power")]
    open(os.path.join(PRJ, "sym-lib-table"), "w").write(
        "(sym_lib_table\n  (version 7)\n" + "".join(
            f'  (lib (name "{n}")(type "KiCad")(uri "${{KIPRJMOD}}/lib/{n}.kicad_sym")(options "")(descr "{d}"))\n'
            for n, d in libs) + ")\n")
    libs = libs + [("haksys", "5050 NeoPixel footprint from the v5.1 robot")]
    open(os.path.join(PRJ, "fp-lib-table"), "w").write(
        "(fp_lib_table\n  (version 7)\n" + "".join(
            f'  (lib (name "{n}")(type "KiCad")(uri "${{KIPRJMOD}}/lib/{n}.pretty")(options "")(descr "{d}"))\n'
            for n, d in libs) + ")\n")

if __name__ == "__main__":
    sch = os.path.join(PRJ, NAME + ".kicad_sch")
    pcb = os.path.join(PRJ, NAME + ".kicad_pcb")
    for f in (sch, pcb):
        if os.path.exists(f) and not FORCE:
            sys.exit(f"{f} exists - hand edits live there. Use --force to overwrite.")
    write_project()
    import subprocess, sch_blocks
    sch_blocks.write_sch_blocks(sys.modules[__name__], sch)
    net = os.path.join(PRJ, "checks", NAME + ".net")
    os.makedirs(os.path.dirname(net), exist_ok=True)
    subprocess.run(["C:/Program Files/KiCad/9.0/bin/kicad-cli.exe", "sch", "export", "netlist",
                    "--format", "kicadsexpr", "-o", net, sch], check=True, capture_output=True)
    netmap = sch_blocks.read_netlist(net)
    # the drawing must give exactly the intended connections
    want, bad = {}, []
    for p in parts:
        if p["ref"].startswith("#"):
            continue
        for num, n in p["pins"].items():
            got = netmap.get((p["ref"], num))
            if got is None:
                bad.append(f"{p['ref']}.{num} missing from netlist")
            elif n is None:
                if not got.startswith("unconnected-"):
                    bad.append(f"{p['ref']}.{num} should be unconnected, is on {got}")
            else:
                want.setdefault(n, set()).add(got)
    seen = {}
    for n, gots in want.items():
        if len(gots) != 1:
            bad.append(f"net {n} split into {sorted(gots)}")
        for gn in gots:
            if gn in seen and seen[gn] != n:
                bad.append(f"nets {seen[gn]} and {n} shorted as {gn}")
            seen[gn] = n
    if bad:
        sys.exit("SCHEMATIC WIRING MISMATCH:\n  " + "\n  ".join(bad))
    print("schematic wiring matches the intended netlist:", len(want), "nets")
    write_header(os.path.join(PRJ, "firmware", "learn_morse", "pins_presets.h"))
    if not SCH_ONLY:
        write_pcb(pcb, netmap)
    print("ok:", len(parts), "parts")
