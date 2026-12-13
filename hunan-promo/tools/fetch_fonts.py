#!/usr/bin/env python3
"""Fetch the two type families (SIL OFL 1.1) and cut the Chinese one down to the characters the film sets.

  python3 tools/fetch_fonts.py            # download what is missing, then (re)build NotoSerifSC-subset.ttf
  python3 tools/fetch_fonts.py --subset   # only rebuild the subset (after changing any on-screen text)

Sources: github.com/google/fonts (ofl/notoserifsc, ofl/cormorantgaramond).
The full Noto Serif SC variable font is 25 MB and is not committed; the subset keeps the weight axis.
"""
from __future__ import annotations
import argparse, re, sys, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl"
FILES = {
    "NotoSerifSC-VF.ttf": f"{BASE}/notoserifsc/NotoSerifSC%5Bwght%5D.ttf",
    "CormorantGaramond-VF.ttf": f"{BASE}/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf",
    "CormorantGaramond-Italic-VF.ttf": f"{BASE}/cormorantgaramond/CormorantGaramond-Italic%5Bwght%5D.ttf",
    "OFL-NotoSerifSC.txt": f"{BASE}/notoserifsc/OFL.txt",
    "OFL-CormorantGaramond.txt": f"{BASE}/cormorantgaramond/OFL.txt",
}
# every file whose strings can reach the screen
TEXT_SOURCES = ["storyboard_data.py", "render.py", "lib/typeset.py", "shots/craft.py", "shots/nature.py", "shots/base.py"]
CJK = re.compile(r"[　-〿㐀-䶿一-鿿＀-￯]")


def fetch():
    FONTS.mkdir(parents=True, exist_ok=True)
    req_headers = {"User-Agent": "font-fetch/1.0"}
    for name, url in FILES.items():
        p = FONTS / name
        if p.exists() and p.stat().st_size > 0:
            continue
        print("fetch", name)
        with urllib.request.urlopen(urllib.request.Request(url, headers=req_headers), timeout=300) as r:
            p.write_bytes(r.read())


def subset():
    from fontTools import subset as fs
    chars = set()
    for rel in TEXT_SOURCES:
        chars |= set(CJK.findall((ROOT / rel).read_text(encoding="utf-8")))
    chars |= set("·，。、：；！？「」《》（）—") | {chr(c) for c in range(0x20, 0x7F)}     # + printable ASCII (labels, placeholders)
    text = "".join(sorted(chars))
    opts = fs.Options()
    opts.layout_features = ["*"]; opts.name_IDs = ["*"]; opts.name_languages = ["*"]; opts.notdef_outline = True
    opts.glyph_names = False; opts.hinting = False
    font = fs.load_font(str(FONTS / "NotoSerifSC-VF.ttf"), opts)
    sub = fs.Subsetter(opts); sub.populate(text=text); sub.subset(font)
    out = FONTS / "NotoSerifSC-subset.ttf"
    fs.save_font(font, str(out), opts)
    print(f"{out.relative_to(ROOT)}: {len(chars)} characters, {out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--subset", action="store_true")
    a = ap.parse_args()
    if not a.subset:
        fetch()
    subset()
