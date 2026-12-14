"""Markdown docs -> HTML with the project look: light grey page, sticky bar with logo + LEARN MORSE.
Run:  python tools/build_docs.py   (builds docs/atelier_fr.html, docs/teaser_fr.html and docs/ble_protocol.html)
      python tools/build_docs.py ble_protocol   (builds only the docs named)
"""
import os, re, sys, markdown

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs")
CSS = """body{font-family:system-ui,sans-serif;margin:0;line-height:1.55;color:#222;background:#eef0f2}
main{max-width:960px;margin:0 auto;padding:1em 1em 3em}
.brand{position:sticky;top:0;z-index:10;background:#eef0f2;border-bottom:2px solid #d3d8dd}
.brand div{max-width:960px;margin:0 auto;padding:8px 1em;display:flex;align-items:center;gap:12px}
.brand img{height:40px;width:auto}.brand b{font-size:24px;letter-spacing:.04em}
h1,h2,h3{line-height:1.25}h2{border-bottom:1px solid #d3d8dd;padding-bottom:.2em;margin-top:1.6em;scroll-margin-top:70px}
table{border-collapse:collapse;margin:.6em 0;background:#fff}td,th{border:1px solid #cdd2d7;padding:.3em .6em;vertical-align:top}th{background:#e4e7ea;text-align:left}
code{background:#e4e7ea;padding:0 .25em;border-radius:3px}blockquote{border-left:4px solid #ffe600;margin:1em 0;padding:.2em 1em;background:#fff}
a{color:#185fa5}img{max-width:100%}
@media print{.brand{position:static}}"""

# name: (page language, markdown extensions, extra CSS)
PAGES = {
    "atelier_fr": ("fr", ["tables"], ""),
    "teaser_fr": ("fr", ["tables"], ""),
    "ble_protocol": ("en", ["tables", "fenced_code"],
                     "pre{background:#fff;border:1px solid #cdd2d7;padding:.6em;overflow:auto}pre code{background:none;padding:0}"),
}
for name in sys.argv[1:] or PAGES:
    lang, exts, extra = PAGES[name]
    md = open(os.path.join(DOCS, name + ".md"), encoding="utf-8").read()
    title = re.search(r"^#\s+(.+)$", md, re.M).group(1).strip()
    body = markdown.markdown(md, extensions=exts)
    html = (f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><style>{CSS}{extra}</style></head><body>'
            f'<header class="brand"><div><img src="../simulator/logo.svg" alt="WORKSHOP DIY"><b>LEARN MORSE</b></div></header>'
            f'<main>{body}</main></body></html>\n')
    open(os.path.join(DOCS, name + ".html"), "w", encoding="utf-8").write(html)
    print(name + ".html")
