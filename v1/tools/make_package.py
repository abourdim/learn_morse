"""Build the downloadable workshop package: dist/learn_morse_workshop_v1.zip.

Contents: the landing page, README and licences, the simulator, the workshop pages and booklets
(HTML + PDF), the teacher's guide and the videos page with its videos. Everything opens offline
from index.html. The KiCad sources stay on GitHub.
Run from anywhere:  python tools/make_package.py [--no-videos]
"""
import os, sys, zipfile

V1 = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ROOT = os.path.dirname(V1)
OUT = os.path.join(ROOT, "dist", "learn_morse_workshop_v1.zip")
TOP = "learn_morse_workshop_v1"

FILES = ["index.html", "README.md", "LICENSE", "LICENSE.md"]
DIRS = [("v1/simulator", None, ()), ("v1/docs", (".html", ".pdf", ".svg", ".md"), ("teaser_",)),
        ("v1/media", (".html", ".jpg") + (() if "--no-videos" in sys.argv else (".mp4",)), ())]


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n = 0
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f in FILES:
            z.write(os.path.join(ROOT, f), f"{TOP}/{f}"); n += 1
        for d, ext, skip in DIRS:
            for base, _, names in os.walk(os.path.join(ROOT, d)):
                for name in sorted(names):
                    if name.startswith(("_",) + skip) or (ext and not name.lower().endswith(ext)):
                        continue
                    full = os.path.join(base, name)
                    rel = os.path.relpath(full, ROOT).replace("\\", "/")
                    method = zipfile.ZIP_STORED if name.endswith((".mp4", ".jpg", ".pdf")) else zipfile.ZIP_DEFLATED
                    z.write(full, f"{TOP}/{rel}", compress_type=method); n += 1
    print(OUT, n, "files", os.path.getsize(OUT) // 1024, "KB")


if __name__ == "__main__":
    main()
