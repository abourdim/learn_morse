"""French teaser and explainer video for the Learn Morse board, drawn from the real board render.

Frames are composed with PIL from simulator/board.jpg + simulator/board.js (LED, key, OLED positions
exported from KiCad by tools/export_sim.py), so the lit paths are the board's own. The sound is the
Morse code itself, in sync with the LEDs, over a quiet pad.

usage:  python tools/make_video.py teaser|video  [9x16|4x5|all]
output: media/<name>_fr_<format>.mp4
"""
import json
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

PRJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIM = os.path.join(PRJ, "simulator")
OUT = os.path.join(PRJ, "media")
FPS, SR = 30, 44100
TONE_HZ = 700

B = json.loads(open(os.path.join(SIM, "board.js"), encoding="utf-8").read().split("=", 1)[1].strip().rstrip(";"))
CODES = B["codes"]
BY_CODE = {v: k for k, v in CODES.items()}
BOARD = Image.open(os.path.join(SIM, "board.jpg")).convert("RGB")
K = BOARD.width / B["board"][0]                     # board px per mm

BG = (238, 240, 242)                                # light grey, like the pages
INK = (22, 26, 30)                                  # text and drawings on the grey
HL = (214, 96, 0)                                   # highlight on the grey (current letter, values)
MUTE = (96, 100, 106)
OFF = (206, 210, 214)
YEL = (255, 230, 0)
WHITE = (240, 240, 236)
GREEN = (125, 255, 106)
RED = (255, 59, 46)
FONT = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_R = r"C:\Windows\Fonts\segoeui.ttf"
_fc = {}


def font(size, bold=True):
    k = (size, bold)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONT if bold else FONT_R, size)
    return _fc[k]


PIX = ImageFont.load_default_imagefont()              # bitmap font for the OLED

# ------------------------------------------------------------------ languages
LANG = "fr"
TX = {
 "fr": dict(
  hook="Tu sais lire ça ?", title_t="La carte qui t'apprend le code Morse",
  title_v="Apprendre le code Morse avec une carte électronique", tag="Rendu du circuit KiCad, prototype",
  tree="Chaque lettre suit son chemin : LED verte pour un point, LED rouge pour un trait.",
  keys_t="8 touches jouent des mots : GO, STOP, LEFT, RIGHT, SOS…",
  feats=["Cerveau ESP32-C3", "27 LED dans l'arbre", "Écran OLED 128 × 64", "Buzzer", "NeoPixels", "USB-C ou 3 piles AAA"],
  end1="Joue avec la carte dans son simulateur.", end2="Bientôt à l'atelier WORKSHOP DIY",
  et=["Le Morse : des points et des traits.", "E = un point : la LED est verte.", "T = un trait : la LED est rouge.", "Deux lettres, deux chemins depuis le départ."],
  r=["R = point, trait, point.", "Point : on va sur E (vert).", "Trait : on descend sur A (rouge).", "Point : on arrive sur R (vert) !"],
  keying="Tape avec les touches POINT et TRAIT : la lettre s'affiche sur l'écran.",
  keys_v="Les 8 touches jouent un mot : GO, BACK, LEFT, RIGHT, STOP, FAST, SLOW, SOS.",
  quiz1="Quiz : la carte joue une lettre cachée. À toi de la retrouver !", quiz2="Bravo : la bonne lettre s'allume dans l'arbre.",
  menu="Deux boutons : le gauche choisit le réglage, le droit change la vitesse, le son, la lumière.",
  cp_t="Charlieplexing", cp_s="6 fils pilotent 27 LED",
  cp_c="Une seule LED à la fois : H sur l'anode, L sur la cathode, les autres fils en l'air (Z). Le programme balaie si vite que l'œil voit tout le chemin allumé.",
  ld_t="10 touches, 1 seule broche", ld_s="un diviseur de 13 résistances de 1 kΩ", dot="POINT", dash="TRAIT",
  ld_c="Chaque touche donne une tension différente sur GPIO0. Le programme mesure la tension et sait quelle touche est appuyée.",
  ws_t="L'atelier", ws=["1. Découvrir le Morse sur le simulateur", "2. Comprendre le charlieplexing et le diviseur",
                        "3. Jouer avec la carte dans le simulateur", "4. Défis : quiz, messages, vitesse"],
  oled=dict(word="MOT", learn="APPRENDRE", menu=["MODE", "VITESSE", "TON", "LUMIERE", "NEO"], colour="COULEUR")),
 "en": dict(
  hook="Can you read this?", title_t="The board that teaches you Morse code",
  title_v="Learn Morse code with an electronic board", tag="KiCad board render, prototype",
  tree="Each letter follows its path: green LED for a dot, red LED for a dash.",
  keys_t="8 keys play words: GO, STOP, LEFT, RIGHT, SOS…",
  feats=["ESP32-C3 brain", "27 LEDs in the tree", "OLED screen 128 × 64", "Buzzer", "NeoPixels", "USB-C or 3 AAA batteries"],
  end1="Play with the board in its simulator.", end2="Coming soon to WORKSHOP DIY",
  et=["Morse: dots and dashes.", "E = one dot: the LED is green.", "T = one dash: the LED is red.", "Two letters, two paths from the start."],
  r=["R = dot, dash, dot.", "Dot: go to E (green).", "Dash: down to A (red).", "Dot: we reach R (green)!"],
  keying="Key with DOT and DASH: the letter shows on the screen.",
  keys_v="The 8 keys each play a word: GO, BACK, LEFT, RIGHT, STOP, FAST, SLOW, SOS.",
  quiz1="Quiz: the board plays a hidden letter. Your turn to find it!", quiz2="Well done: the right letter lights up in the tree.",
  menu="Two knobs: the left one picks a setting, the right one changes speed, sound, light.",
  cp_t="Charlieplexing", cp_s="6 wires drive 27 LEDs",
  cp_c="One LED at a time: H on the anode, L on the cathode, the other wires float (Z). The program scans so fast that your eye sees the whole path lit.",
  ld_t="10 keys, 1 single pin", ld_s="a divider of 13 resistors of 1 kΩ", dot="DOT", dash="DASH",
  ld_c="Each key gives a different voltage on GPIO0. The program measures the voltage and knows which key is pressed.",
  ws_t="The workshop", ws=["1. Discover Morse in the simulator", "2. Understand charlieplexing and the divider",
                           "3. Play with the board in the simulator", "4. Challenges: quiz, messages, speed"],
  oled=dict(word="WORD", learn="LEARN", menu=["MODE", "SPEED", "TONE", "LIGHT", "NEO"], colour="COLOUR")),
 "ar": dict(
  hook="هل تستطيع قراءة هذا؟", title_t="اللوحة التي تعلمك شفرة مورس",
  title_v="تعلم شفرة مورس بلوحة إلكترونية", tag="صورة اللوحة من KiCad - نموذج أولي",
  tree="كل حرف يتبع مساره: مصباح أخضر للنقطة، ومصباح أحمر للشرطة.",
  keys_t="8 أزرار تشغل كلمات مثل GO و STOP و SOS",
  feats=["العقل: ESP32-C3", "27 مصباحا في الشجرة", "شاشة OLED بدقة 128 × 64", "طنان", "مصابيح NeoPixel", "USB-C أو 3 بطاريات AAA"],
  end1="العب باللوحة في المحاكي.", end2="قريبا في ورشة WORKSHOP DIY",
  et=["شفرة مورس: نقاط وشرطات.", "E = نقطة واحدة: المصباح أخضر.", "T = شرطة واحدة: المصباح أحمر.", "حرفان، ومساران من البداية."],
  r=["R = نقطة، شرطة، نقطة.", "نقطة: نذهب إلى E (أخضر).", "شرطة: ننزل إلى A (أحمر).", "نقطة: نصل إلى R (أخضر)!"],
  keying="اضغط على زري النقطة والشرطة: يظهر الحرف على الشاشة.",
  keys_v="كل زر من الأزرار الثمانية يشغل كلمة، مثل GO و STOP و SOS",
  quiz1="اختبار: اللوحة تشغل حرفا مخفيا. حاول أن تجده!", quiz2="أحسنت: الحرف الصحيح يضيء في الشجرة.",
  menu="زران دواران: الأيسر يختار الإعداد، والأيمن يغير السرعة والصوت والضوء.",
  cp_t="Charlieplexing", cp_s="6 أسلاك تتحكم في 27 مصباحا",
  cp_c="مصباح واحد في كل مرة: H على المصعد، و L على المهبط، والأسلاك الأخرى تطفو (Z). يمسح البرنامج بسرعة كبيرة فترى العين المسار كله مضاء.",
  ld_t="10 أزرار على منفذ واحد", ld_s="مقسم جهد من 13 مقاومة 1 kΩ", dot="نقطة", dash="شرطة",
  ld_c="كل زر يعطي جهدا مختلفا على GPIO0. يقيس البرنامج الجهد فيعرف أي زر مضغوط.",
  ws_t="الورشة", ws=["١- اكتشف شفرة مورس في المحاكي", "٢- افهم الشارلي بليكسينغ ومقسم الجهد",
                     "٣- العب باللوحة في المحاكي", "٤- تحديات: اختبار، رسائل، سرعة"],
  oled=dict(word="WORD", learn="LEARN", menu=["MODE", "SPEED", "TONE", "LIGHT", "NEO"], colour="COLOUR")),
}


def T(key):
    return TX[LANG][key]


def sh(s):
    """Arabic: join the letters and put them in right-to-left order (Pillow here has no raqm)."""
    if LANG != "ar" or not s:
        return s
    import arabic_reshaper
    from bidi.algorithm import get_display
    return get_display(arabic_reshaper.reshape(s))


# ------------------------------------------------------------------ logo (svg paths: M L C z, even-odd)
def logo_image(height, colour=INK):
    import re
    s = open(os.path.join(SIM, "logo.svg"), encoding="utf-8").read()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', s).group(1).split()]
    sc = height / vb[3]
    w = int(vb[2] * sc) + 2
    mask = Image.new("1", (w, height + 2), 0)
    for d in re.findall(r'\sd="([^"]+)"', s):
        toks = re.findall(r"[MLCz]|-?\d*\.?\d+(?:e-?\d+)?", d)
        i, cur, polys, pts = 0, (0, 0), [], []
        while i < len(toks):
            t = toks[i]
            if t == "M":
                if pts: polys.append(pts)
                cur = (float(toks[i + 1]), float(toks[i + 2])); pts = [cur]; i += 3
            elif t == "L":
                cur = (float(toks[i + 1]), float(toks[i + 2])); pts.append(cur); i += 3
            elif t == "C":
                p = [float(v) for v in toks[i + 1:i + 7]]
                x0, y0 = cur
                for k in range(1, 9):
                    u = k / 8; a, b, c, e = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
                    pts.append((a * x0 + b * p[0] + c * p[2] + e * p[4], a * y0 + b * p[1] + c * p[3] + e * p[5]))
                cur = (p[4], p[5]); i += 7
            elif t == "z":
                if pts: polys.append(pts)
                pts = []; i += 1
            else:
                i += 1
        if pts: polys.append(pts)
        for poly in polys:
            m = Image.new("1", mask.size, 0)
            ImageDraw.Draw(m).polygon([((x - vb[0]) * sc, (y - vb[1]) * sc) for x, y in poly], fill=1)
            mask = ImageChops.logical_xor(mask, m)
    img = Image.new("RGBA", mask.size, colour + (0,))
    img.putalpha(mask.convert("L"))
    return img


# ------------------------------------------------------------------ glows
_glow = {}


def glow(colour, size):
    size = max(4, int(size))
    k = (colour, size)
    if k not in _glow:
        y, x = np.mgrid[0:size, 0:size]
        r = np.hypot(x - size / 2, y - size / 2) / (size / 2)
        a = np.clip(1 - r, 0, 1) ** 1.8
        core = np.clip(1 - r * 4, 0, 1)
        rgb = np.zeros((size, size, 4), np.uint8)
        for c in range(3):
            rgb[..., c] = np.clip(colour[c] * (1 - core) + 255 * core, 0, 255)
        rgb[..., 3] = (a * 255).astype(np.uint8)
        _glow[k] = Image.fromarray(rgb, "RGBA")
    return _glow[k]


def led_colour(n):
    return (255, 225, 74) if n == "START" else (RED if CODES[n].endswith("-") else GREEN)


# ------------------------------------------------------------------ Morse timeline
class Morse:
    """one word keyed from t0 at a given speed: what is lit and what sounds at time t."""

    def __init__(self, word, t0, wpm=10, hold=1.5):
        self.word, self.t0, self.u = word, t0, 1.2 / wpm
        self.ev, t = [], t0
        for li, ch in enumerate(word):
            if ch == " ":
                t += self.u * 4; continue
            for el in CODES[ch]:
                d = self.u * (1 if el == "." else 3)
                self.ev.append((li, el, t, t + d)); t += d + self.u
            t += self.u * 2
        self.end = t
        self.hold = hold

    def tones(self):
        return [(s, e) for _, _, s, e in self.ev]

    def state(self, t):
        """lit nodes, (child, progress) of the element being sent, index of current letter"""
        if t < self.t0:
            return [], None, -1
        cur, prefix, anim = -1, "", None
        for li, el, s, e in self.ev:
            if s > t:
                break
            if li != cur:
                cur, prefix = li, ""
            if t < e:
                anim = (BY_CODE.get(prefix + el), (t - s) / (e - s))
                break
            prefix += el
        if t > self.end + self.hold:
            return [], None, -1
        lit = ["START"] + [BY_CODE[prefix[:i]] for i in range(1, len(prefix) + 1) if prefix[:i] in BY_CODE]
        return lit, anim, cur


# ------------------------------------------------------------------ board view
_base = {}


def board_view(view, box):
    """view = (x0, y0, x1, y1) in mm; box = (x, y, w, h) on the frame -> (image, scale, origin)"""
    x0, y0, x1, y1 = view
    bx, by, bw, bh = box
    s = min(bw / (x1 - x0), bh / (y1 - y0))
    w, h = int((x1 - x0) * s), int((y1 - y0) * s)
    key = (view, w, h)
    if key not in _base:
        _base[key] = BOARD.crop((int(x0 * K), int(y0 * K), int(x1 * K), int(y1 * K))).resize((w, h), Image.LANCZOS).convert("RGBA")
    ox, oy = bx + (bw - w) // 2, by + (bh - h) // 2
    return _base[key], s, (ox, oy)


def to_px(p, view, s, o):
    return (o[0] + (p[0] - view[0]) * s, o[1] + (p[1] - view[1]) * s)


def draw_board(frame, view, box, lit=(), anim=None, keys=(), oled=None, neo=None, buzz=False, ring=None, t=0.0):
    img, s, o = board_view(view, box)
    layer = img.copy()
    d = ImageDraw.Draw(layer)
    P = lambda p: to_px(p, view, s, o)
    Q = lambda p: (p[0] - o[0], p[1] - o[1])                   # frame px -> layer px
    # links of the path, then the one being sent
    w = max(2, int(0.6 * s))

    def line(n, prog=1.0):
        pts = [Q(P(p)) for p in B["links"][n]]
        col = RED if CODES[n].endswith("-") else GREEN
        segs = list(zip(pts, pts[1:]))
        total = sum(math.dist(a, b) for a, b in segs)
        left = total * prog
        for a, b in segs:
            L = math.dist(a, b)
            if left <= 0: break
            f = min(1, left / L) if L else 1
            d.line([a, (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)], fill=col, width=w)
            left -= L
    for n in lit:
        if n != "START" and n in B["links"]:
            line(n)
    if anim and anim[0] and anim[0] in B["links"]:
        line(anim[0], anim[1])
    for n in lit:
        x, y = Q(P(B["leds"][n]["at"]))
        g = glow(led_colour(n), 9 * s)
        layer.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    for k in keys:
        x, y = Q(P(B["keys"][k]))
        r = 7.2 * s
        d.ellipse((x - r, y - r, x + r, y + r), outline=YEL, width=max(3, int(0.7 * s)))
    if neo:
        for i, dn in enumerate(("D4", "D5", "D6")):
            x, y = Q(P(B["neo"][dn]))
            g = glow(neo, 11 * s)
            layer.alpha_composite(g, (int(x - g.width / 2), int(y - g.height / 2)))
    if buzz:
        x, y = Q(P(B["buzzer"]))
        for i in range(3):
            ph = (t * 2.5 + i / 3) % 1
            r = (6 + ph * 6) * s
            d.ellipse((x - r, y - r, x + r, y + r), outline=YEL + (int(255 * (1 - ph)),), width=max(2, int(0.35 * s)))
    if oled is not None:
        gx, gy, gw, gh = B["glass"]
        a, b = Q(P((gx, gy))), Q(P((gx + gw, gy + gh)))
        im = oled.resize((int(b[0] - a[0]), int(b[1] - a[1])), Image.NEAREST)
        layer.paste(im, (int(a[0]), int(a[1])))
    if ring:
        x, y = Q(P(ring[0]))
        r = ring[1] * s
        d.ellipse((x - r, y - r, x + r, y + r), outline=YEL, width=max(4, int(0.8 * s)))
    frame.alpha_composite(layer, (int(o[0]), int(o[1])))


# ------------------------------------------------------------------ OLED 128x64
def oled_img(lines=(), big=None, code=None):
    im = Image.new("L", (128, 64), 0)
    d = ImageDraw.Draw(im)
    for y, txt, align in lines:
        x = {"l": 1, "c": 64 - d.textlength(txt, font=PIX) / 2, "r": 127 - d.textlength(txt, font=PIX)}[align]
        d.text((x, y), txt, fill=255, font=PIX)
    if lines:
        d.line((0, 12, 127, 12), fill=255)
    if big:
        t = Image.new("L", (40, 14), 0)
        ImageDraw.Draw(t).text((0, 0), big, fill=255, font=PIX)
        t = t.resize((120, 42), Image.NEAREST)
        im.paste(t, (90, 16), t)
    if code:
        x = 4
        for e in code:
            ww = 4 if e == "." else 12
            d.rectangle((x, 30, x + ww - 1, 33), fill=255); x += ww + 4
    out = Image.new("RGB", im.size, (4, 6, 10))
    out.paste((190, 232, 255), (0, 0), im.point(lambda v: 255 if v > 100 else 0))
    return out


# ------------------------------------------------------------------ text
def text(frame, s, xy, size, colour=INK, anchor="mm", bold=True, alpha=1.0, maxw=None):
    d = ImageDraw.Draw(frame)
    f = font(size, bold)
    if maxw:
        words, rows, cur = s.split(), [], ""
        for wd in words:
            if d.textlength(sh((cur + " " + wd).strip()), font=f) <= maxw:
                cur = (cur + " " + wd).strip()
            else:
                rows.append(cur); cur = wd
        rows.append(cur)
        s = "\n".join(sh(r) for r in rows)
    else:
        s = sh(s)
    col = colour + (int(255 * alpha),)
    d.multiline_text(xy, s, fill=col, font=f, anchor=anchor, align="center", spacing=int(size * 0.18))


def caption(frame, s, y, size, alpha=1.0):
    W = frame.width
    d = ImageDraw.Draw(frame)
    f = font(size)
    words, rows, cur = s.split(), [], ""
    for wd in words:
        if d.textlength(sh((cur + " " + wd).strip()), font=f) <= W - 160:
            cur = (cur + " " + wd).strip()
        else:
            rows.append(cur); cur = wd
    rows.append(cur)
    lh = int(size * 1.25)
    h = lh * len(rows) + 40
    box = Image.new("RGBA", (W - 80, h), (0, 0, 0, int(170 * alpha)))
    frame.alpha_composite(box, (40, int(y - h / 2)))
    for i, r in enumerate(rows):
        d.text((W / 2, y - h / 2 + 20 + lh * i + lh / 2), sh(r), fill=WHITE + (int(255 * alpha),), font=f, anchor="mm")


def robot_head(frame, cx, cy, size, colour=INK):
    d = ImageDraw.Draw(frame)
    s = size
    d.rounded_rectangle((cx - s, cy - s * 0.75, cx + s, cy + s * 0.75), radius=s * 0.22, outline=colour, width=max(3, int(s * 0.09)))
    for ex in (-0.45, 0.45):
        d.ellipse((cx + ex * s - s * 0.17, cy - s * 0.3, cx + ex * s + s * 0.17, cy + s * 0.04), fill=colour)
    d.rectangle((cx - s * 0.4, cy + s * 0.3, cx + s * 0.4, cy + s * 0.4), fill=colour)
    d.line((cx, cy - s * 0.75, cx, cy - s * 1.1), fill=colour, width=max(3, int(s * 0.09)))
    d.ellipse((cx - s * 0.12, cy - s * 1.3, cx + s * 0.12, cy - s * 1.06), fill=colour)
    for side in (-1, 1):
        d.rectangle((cx + side * s - (s * 0.15 if side > 0 else -s * 0.0) - (0 if side > 0 else s * 0.15), cy - s * 0.2,
                     cx + side * s + (s * 0.15 if side > 0 else 0), cy + s * 0.2), fill=colour)


def fade(t, d, a=0.35):
    return max(0.0, min(1.0, t / a, (d - t) / a))


FULL = (0, 0, 160, 121)
TREE = (0, 2, 70.5, 110)
RIGHT = (70.5, 0, 160, 62)


# ------------------------------------------------------------------ scenes
class Scene:
    def __init__(self, dur, fn, morse=None, tones=()):
        self.dur, self.fn, self.morse, self.extra = dur, fn, morse, list(tones)


def hook(word="SOS"):
    m = Morse(word, 0.3, wpm=16, hold=9)

    def fn(fr, t, d, L):
        W, H = fr.size
        x = 0
        # dots and dashes appear with the sound
        marks = [(s, e, el) for _, el, s, e in m.ev if s <= t]
        total_w = sum((28 if el == "." else 84) + 28 for _, _, el in [(0, 0, el) for _, el, _, _ in m.ev]) - 28
        x = W / 2 - total_w / 2
        dd = ImageDraw.Draw(fr)
        for li, el, s, e in m.ev:
            ww = 28 if el == "." else 84
            if s <= t:
                dd.rounded_rectangle((x, H * 0.42 - 14, x + ww, H * 0.42 + 14), radius=14, fill=INK)
            x += ww + 28
        if t > m.end:
            text(fr, T("hook"), (W / 2, H * 0.55), 72, alpha=min(1, (t - m.end) / 0.3))
    return Scene(3.4, fn, tones=m.tones())


def title(sub=None):
    def fn(fr, t, d, L):
        W, H = fr.size
        a = fade(t, d)
        lg = L["logo"]
        lg2 = lg.copy(); lg2.putalpha(lg.getchannel("A").point(lambda v: int(v * a)))
        fr.alpha_composite(lg2, (int(W / 2 - lg.width / 2), int(H * 0.30 - lg.height / 2)))
        text(fr, "LEARN MORSE", (W / 2, H * 0.50), 120, INK, alpha=a)
        text(fr, sub or T("title_t"), (W / 2, H * 0.60), 48, alpha=a, maxw=W - 160)
    return Scene(3.2, fn)


def tree_word(word, cap, dur, wpm=9, keys_for=None):
    m = Morse(word, 0.6, wpm=wpm, hold=dur)

    def fn(fr, t, d, L):
        W, H = fr.size
        lit, anim, li = m.state(t)
        top = 140 if H > 1500 else 90
        bh = H - top - (420 if H > 1500 else 330)
        draw_board(fr, TREE, (40, top, W - 80, bh), lit, anim, t=t)
        # the word, current letter in yellow
        x0 = W / 2 - len(word) * 45
        for i, ch in enumerate(word):
            text(fr, ch, (x0 + 45 + i * 90, top + bh + 70), 86, HL if i == li else INK)
        if anim:
            el = "point" if anim and m.ev and any(s <= t < e and el_ == "." for _, el_, s, e in m.ev) else "trait"
        caption(fr, cap, H - (150 if H > 1500 else 110), 44, fade(t, d))
        text(fr, T("tag"), (W / 2, top - 40), 26, MUTE, bold=False)
    return Scene(dur, fn, morse=m)


def full_keys(word, cap, dur, key):
    m = Morse(word, 0.9, wpm=10, hold=dur)

    def fn(fr, t, d, L):
        W, H = fr.size
        lit, anim, li = m.state(t)
        top = 200 if H > 1500 else 120
        bh = int((W - 40) * 121 / 160)
        keys = [key] if 0.2 < t < 0.9 else []
        on = any(s <= t < e for s, e in m.tones())
        oled = oled_img([(1, T("oled")["word"], "l"), (1, "10W", "r")], big=word[li] if li >= 0 else word[0], code=CODES[word[li]] if li >= 0 else None)
        neo = (GREEN if anim and CODES.get(anim[0] or "", "").endswith(".") else RED) if on else None
        draw_board(fr, FULL, (20, top, W - 40, bh), lit, anim, keys=keys, oled=oled, neo=neo, buzz=on, t=t)
        caption(fr, cap, top + bh + (260 if H > 1500 else 150), 44, fade(t, d))
    return Scene(dur, fn, morse=m)


def features(items, dur_each=1.1):
    def fn(fr, t, d, L):
        W, H = fr.size
        i = min(len(items) - 1, int(t / dur_each))
        name, pos, r = items[i]
        top = 200 if H > 1500 else 120
        bh = int((W - 40) * 121 / 160)
        draw_board(fr, FULL, (20, top, W - 40, bh), lit=["START"], ring=(pos, r), t=t)
        tt = t - i * dur_each
        text(fr, name, (W / 2, top + bh + (260 if H > 1500 else 150)), 66, INK, alpha=min(1, tt / 0.2))
    return Scene(dur_each * len(items), fn)


def endcard(line1, line2):
    def fn(fr, t, d, L):
        W, H = fr.size
        a = min(1, t / 0.4)
        lg = L["logo_big"]
        lg2 = lg.copy(); lg2.putalpha(lg.getchannel("A").point(lambda v: int(v * a)))
        fr.alpha_composite(lg2, (int(W / 2 - lg.width / 2), int(H * 0.16)))
        robot_head(fr, W / 2, H * 0.42, 90)
        text(fr, "LEARN MORSE", (W / 2, H * 0.56), 110, INK, alpha=a)
        text(fr, line1, (W / 2, H * 0.66), 48, alpha=a, maxw=W - 140)
        text(fr, line2, (W / 2, H * 0.80), 40, MUTE, alpha=a, bold=False, maxw=W - 140)
    return Scene(3.8, fn)


def feats():
    pos = [(B["supermini"], 13), (B["leds"]["S"]["at"], 7), (B["oled"], 15), (B["buzzer"], 8), (B["neo"]["D4"], 9), (B["usb"], 9)]
    return [(n, p, r) for n, (p, r) in zip(T("feats"), pos)]


def teaser():
    return [hook("SOS"),
            title(),
            tree_word("SOS", T("tree"), 6.4),
            full_keys("GO", T("keys_t"), 4.6, "P1"),
            features(feats(), 0.9),
            endcard(T("end1"), T("end2"))]


def explainer():
    def step(word, caps, dur, wpm=6):
        m = Morse(word, 0.8, wpm=wpm, hold=dur)

        def fn(fr, t, d, L):
            W, H = fr.size
            lit, anim, li = m.state(t)
            top = 140 if H > 1500 else 90
            bh = H - top - (420 if H > 1500 else 330)
            draw_board(fr, TREE, (40, top, W - 80, bh), lit, anim, t=t)
            # caption follows the element being sent
            k = sum(1 for _, _, s, _ in m.ev if s <= t)
            cap = caps[min(k, len(caps) - 1)]
            caption(fr, cap, H - (230 if H > 1500 else 150), 46)
            text(fr, word, (W / 2, top + bh + 70), 86, HL)
            text(fr, T("tag"), (W / 2, top - 40), 26, MUTE, bold=False)
        return Scene(dur, fn, morse=m)

    def keying(cap, dur):
        m = Morse("K", 1.0, wpm=8, hold=dur)

        def fn(fr, t, d, L):
            W, H = fr.size
            lit, anim, li = m.state(t)
            top = 200 if H > 1500 else 120
            bh = int((W - 40) * 121 / 160)
            keys = [("DOT" if el == "." else "DASH") for _, el, s, e in m.ev if s <= t < e]
            on = bool(keys)
            code = "".join(el for _, el, s, e in m.ev if s <= t)
            oled = oled_img([(1, T("oled")["learn"], "l"), (1, "8W", "r")], big=(BY_CODE.get(code) if code else None), code=code)
            draw_board(fr, FULL, (20, top, W - 40, bh), lit, anim, keys=keys, oled=oled, buzz=on, t=t,
                       neo=(GREEN if keys == ["DOT"] else RED) if on else None)
            caption(fr, cap, top + bh + (260 if H > 1500 else 150), 44)
        return Scene(dur, fn, morse=m)

    def quiz(dur):
        m = Morse("A", 0.6, wpm=8, hold=0)
        ans = Morse("A", 2.4, wpm=8, hold=dur)

        def fn(fr, t, d, L):
            W, H = fr.size
            top = 200 if H > 1500 else 120
            bh = int((W - 40) * 121 / 160)
            lit, anim, _ = ans.state(t)
            done = t > ans.end
            keys = [("DOT" if el == "." else "DASH") for _, el, s, e in ans.ev if s <= t < e]
            code = "".join(el for _, el, s, e in ans.ev if s <= t)
            if done:
                oled = oled_img([(1, "QUIZ", "l"), (1, "1/1", "r"), (50, "BRAVO", "c")], big="A", code=".-")
            else:
                oled = oled_img([(1, "QUIZ", "l"), (1, "0/0", "r")], big="?", code=code)
            on = any(s <= t < e for s, e in m.tones() + ans.tones())
            draw_board(fr, FULL, (20, top, W - 40, bh), lit if done else ["START"], None, keys=keys, oled=oled,
                       buzz=on, t=t, neo=GREEN if done and t < ans.end + 0.8 else None)
            caption(fr, T("quiz1") if not done else T("quiz2"),
                    top + bh + (260 if H > 1500 else 150), 44)
        return Scene(dur, fn, tones=m.tones() + ans.tones())

    def menu(dur):
        def fn(fr, t, d, L):
            W, H = fr.size
            top = 200 if H > 1500 else 120
            bh = int((W - 40) * 121 / 160)
            item = 1 if t < dur / 2 else 2
            val = ("%d WPM" % (8 + int(t * 3))) if item == 1 else ("%d HZ" % (500 + int((t - dur / 2) * 80) // 50 * 50))
            rows = [(1, "MENU", "l")]
            names = T("oled")["menu"]
            vals = [T("oled")["learn"], None, None, "####", T("oled")["colour"]]
            im = Image.new("L", (128, 64), 0); dd = ImageDraw.Draw(im)
            dd.text((1, 1), "MENU", fill=255, font=PIX); dd.line((0, 12, 127, 12), fill=255)
            for i, n in enumerate(names):
                y = 15 + i * 10
                v = val if i == item else (vals[i] or ("12 WPM" if i == 1 else "700 HZ"))
                if i == item:
                    dd.rectangle((0, y - 1, 127, y + 9), fill=255)
                c = 0 if i == item else 255
                dd.text((2, y), n, fill=c, font=PIX); dd.text((126 - dd.textlength(v, font=PIX), y), v, fill=c, font=PIX)
            oled = Image.new("RGB", im.size, (4, 6, 10)); oled.paste((190, 232, 255), (0, 0), im)
            knob = B["knobs"][1] if item == 1 else B["knobs"][0]
            draw_board(fr, RIGHT, (20, top, W - 40, int(bh * 1.3)), oled=oled, ring=(knob, 8), t=t)
            caption(fr, T("menu"),
                    top + int(bh * 1.3) + (230 if H > 1500 else 120), 44)
        return Scene(dur, fn)

    def charlie(dur):
        """6 GPIO lines, an LED between each pair: H on the anode, L on the cathode, the others float."""
        seq = ["S", "O", "S"]

        def fn(fr, t, d, L):
            W, H = fr.size
            dd = ImageDraw.Draw(fr)
            text(fr, T("cp_t"), (W / 2, H * 0.09), 80, INK)
            text(fr, T("cp_s"), (W / 2, H * 0.16), 50)
            n = B["leds"][seq[int(t / (d / 3)) % 3]] if False else None
            k = int(t * 2.5) % 27
            names = list(B["led_pair"].keys())
            led = names[k]
            a, c = B["led_pair"][led]
            cx, top = W / 2, H * 0.24
            gap = (H * 0.40) / 5
            for i in range(6):
                y = top + i * gap
                st = "H" if i == a else ("L" if i == c else "Z")
                col = (232, 50, 43) if st == "H" else ((31, 111, 209) if st == "L" else (140, 144, 150))
                dd.rounded_rectangle((80, y - 34, 330, y + 34), radius=12, fill=col)
                dd.text((205, y), f"CP{i}  {st}", fill=WHITE, font=font(40), anchor="mm")
                dd.line((330, y, W - 120, y), fill=col, width=6 if st != "Z" else 3)
            ya, yc = top + a * gap, top + c * gap
            x = W - 260
            dd.line((x, ya, x, yc), fill=HL, width=6)
            g = glow(led_colour(led), 170)
            fr.alpha_composite(g, (int(x - 85), int((ya + yc) / 2 - 85)))
            dd.text((x + 70, (ya + yc) / 2), "LED " + led, fill=HL, font=font(64), anchor="lm")
            caption(fr, T("cp_c"), H * 0.80, 40)
        return Scene(dur, fn)

    def ladder(dur):
        """13 x 1k from GND to 3.3 V: each key picks a tap, one ADC pin reads which."""
        keys = ["1 GO", "2 BACK", "3 LEFT", "4 RIGHT", "5 STOP", "6 FAST", "7 SLOW", "8 SOS", T("dot"), T("dash")]

        def fn(fr, t, d, L):
            W, H = fr.size
            dd = ImageDraw.Draw(fr)
            text(fr, T("ld_t"), (W / 2, H * 0.09), 64, INK, maxw=W - 100)
            text(fr, T("ld_s"), (W / 2, H * 0.155), 44, maxw=W - 100)
            k = int(t / (d / 10)) % 10
            top, gap = H * 0.22, (H * 0.50) / 10
            mv = B["chain"]["tap_mv"]
            for i, name in enumerate(keys):
                y = top + i * gap
                on = i == k
                dd.rounded_rectangle((80, y - gap * 0.38, 470, y + gap * 0.38), radius=10,
                                     fill=YEL if on else OFF)
                dd.text((275, y), sh(name), fill=INK, font=font(36), anchor="mm")
                w = (W - 760) * mv[i] / 2500
                dd.rectangle((520, y - gap * 0.2, 520 + max(4, w), y + gap * 0.2), fill=HL if on else (170, 174, 180))
                dd.text((W - 60, y), f"{mv[i] / 1000:.2f} V", fill=HL if on else MUTE, font=font(34), anchor="rm")
            caption(fr, T("ld_c"),
                    H * 0.82, 40)
        return Scene(dur, fn)

    def workshop(dur):
        steps = T("ws")

        def fn(fr, t, d, L):
            W, H = fr.size
            text(fr, T("ws_t"), (W / 2, H * 0.16), 96, INK)
            for i, s in enumerate(steps):
                a = max(0, min(1, (t - 0.4 - i * 0.9) / 0.3))
                text(fr, s, (W / 2, H * 0.30 + i * (H * 0.12)), 50, alpha=a, maxw=W - 140)
            robot_head(fr, W / 2, H * 0.84, 70)
        return Scene(dur, fn)

    return [hook("SOS"),
            title(T("title_v")),
            step("ET", T("et"), 6.5),
            step("R", T("r"), 6.5),
            keying(T("keying"), 5.0),
            full_keys("SOS", T("keys_v"), 6.5, "P8"),
            quiz(6.0),
            menu(5.0),
            charlie(7.0),
            ladder(7.0),
            features(feats(), 1.0),
            workshop(5.6),
            endcard(T("end1"), T("end2"))]


# ------------------------------------------------------------------ render
def audio(scenes, path):
    total = sum(s.dur for s in scenes)
    n = int(total * SR)
    sig = np.zeros(n, np.float32)
    tt = np.arange(n) / SR
    # quiet pad: two sines, slow swell
    pad = 0.045 * (np.sin(2 * np.pi * 110 * tt) + 0.6 * np.sin(2 * np.pi * 164.8 * tt)) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / 7))
    env = np.clip(np.minimum(tt / 1.5, (total - tt) / 1.5), 0, 1)
    sig += pad * env
    t0 = 0.0
    for sc in scenes:
        tones = list(sc.extra) + (sc.morse.tones() if sc.morse else [])
        for s, e in tones:
            a, b = int((t0 + s) * SR), int((t0 + e) * SR)
            k = np.arange(b - a) / SR
            ramp = np.clip(np.minimum(k / 0.005, (k[-1] - k) / 0.005 if len(k) else 1), 0, 1)
            tone = 0.32 * (np.sin(2 * np.pi * TONE_HZ * k) + 0.25 * np.sin(2 * np.pi * TONE_HZ * 3 * k)) * ramp
            sig[a:b] += tone[:max(0, min(b, n) - a)]
        t0 += sc.dur
    pcm = (np.clip(sig, -1, 1) * 32000).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


BAR = 100                                            # height of the brand strip at the top of every frame


def brand_strip(W, mark):
    """Logo + LEARN MORSE, always visible at the top of the video."""
    st = Image.new("RGBA", (W, BAR), BG + (255,))
    st.alpha_composite(mark, (36, (BAR - mark.height) // 2))
    d = ImageDraw.Draw(st)
    d.text((36 + mark.width + 22, BAR // 2), "LEARN MORSE", fill=INK, font=font(50), anchor="lm")
    d.line((36, BAR - 3, W - 36, BAR - 3), fill=OFF, width=3)
    return st


def render(name, scenes, fmt):
    W, H = (1080, 1920) if fmt == "9x16" else (1080, 1350)
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, f"_{name}.wav")
    audio(scenes, wav)
    out = os.path.join(OUT, f"{name}_{LANG}_{fmt}.mp4")
    L = {"logo": logo_image(150), "logo_big": logo_image(200), "mark": logo_image(60)}
    L["strip"] = brand_strip(W, L["mark"])
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    for i, sc in enumerate(scenes):
        nf = int(round(sc.dur * FPS))
        for f in range(nf):
            t = f / FPS
            fr = Image.new("RGBA", (W, H), BG + (255,))
            sc_fr = Image.new("RGBA", (W, H - BAR), BG + (255,))   # scenes draw below the brand strip
            sc.fn(sc_fr, t, sc.dur, L)
            fr.alpha_composite(sc_fr, (0, BAR))
            fr.alpha_composite(L["strip"], (0, 0))      # logo + project name on every frame
            ff.stdin.write(fr.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    os.remove(wav)
    print("wrote", out, round(sum(s.dur for s in scenes), 1), "s")


if __name__ == "__main__":
    # python tools/make_video.py teaser|video|all  9x16|4x5|all  fr|en|ar|all
    which = sys.argv[1] if len(sys.argv) > 1 else "teaser"
    fmts = ["9x16", "4x5"] if len(sys.argv) < 3 or sys.argv[2] == "all" else [sys.argv[2]]
    langs = ["fr", "en", "ar"] if len(sys.argv) > 3 and sys.argv[3] == "all" else [sys.argv[3] if len(sys.argv) > 3 else "fr"]
    for LANG in langs:
        for fmt in fmts:
            if which in ("teaser", "all"):
                render("teaser", teaser(), fmt)
            if which in ("video", "all"):
                render("video", explainer(), fmt)
