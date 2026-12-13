"""All type in the film is set here, in code - never baked into a generated plate.

Two families only: Noto Serif SC (Chinese) and Cormorant Garamond (Latin), both SIL OFL.
"""
from __future__ import annotations
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from .common import ASSETS, W, H

FONT_DIR = ASSETS / "fonts"
FONTS = {
    "cjk": ["NotoSerifSC-subset.ttf", "NotoSerifSC-VF.ttf"],
    "latin": ["CormorantGaramond-VF.ttf"],
    "italic": ["CormorantGaramond-Italic-VF.ttf"],
}
BASELINE_Y = 0.44          # visual bottom of the Chinese characters, fraction of H - it never moves


def font_path(kind: str):
    for name in FONTS[kind]:
        p = FONT_DIR / name
        if p.exists():
            return p
    raise FileNotFoundError(f"no font for {kind}: run tools/fetch_fonts.py")


@lru_cache(maxsize=256)
def font(kind: str, px: int, weight: int):
    f = ImageFont.truetype(str(font_path(kind)), px)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def line(txt: str, px: int, kind: str = "cjk", weight: int = 600, tracking: float = 0.0):
    """Rasterise one line. Returns (alpha HxW float32, baseline_row, advance_px).
    The alpha canvas has px of padding on every side; baseline_row is measured inside it."""
    f = font(kind, int(px), int(weight))
    adv = [f.getlength(c) for c in txt]
    total = sum(adv) + tracking * px * (len(txt) - 1)
    pad = int(px * 0.6) + 4
    im = Image.new("L", (int(total) + 2 * pad, int(px * 1.6) + 2 * pad), 0)
    dr = ImageDraw.Draw(im)
    base = pad + int(px * 1.15)
    x = float(pad)
    for c, a in zip(txt, adv):
        dr.text((x, base), c, font=f, fill=255, anchor="ls")
        x += a + tracking * px
    return np.asarray(im, np.float32) / 255.0, base, total, pad


def place(canvas_alpha: np.ndarray, txt: str, px: int, cx: float, baseline: float, kind="cjk", weight=600,
          tracking=0.0, opacity=1.0):
    """Composite a centred line into an HxW alpha canvas (max blend). cx / baseline in pixels."""
    a, base, total, pad = line(txt, px, kind, weight, tracking)
    x0 = int(round(cx - total / 2.0 - pad)); y0 = int(round(baseline - base))
    h, w = a.shape
    X0, Y0 = max(x0, 0), max(y0, 0); X1, Y1 = min(x0 + w, canvas_alpha.shape[1]), min(y0 + h, canvas_alpha.shape[0])
    if X1 > X0 and Y1 > Y0:
        sub = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * opacity
        canvas_alpha[Y0:Y1, X0:X1] = np.maximum(canvas_alpha[Y0:Y1, X0:X1], sub)
    return canvas_alpha


def cjk_baseline(px: int, h: int = H) -> float:
    """Baseline row that puts the visual bottom of Noto Serif SC ideographs on BASELINE_Y."""
    return BASELINE_Y * h - 0.055 * px


def seal(size: int, char: str = "湘", colour=(200, 50, 30), weight: int = 700):
    """The brand mark: a cinnabar seal, drawn in code. Returns RGBA float (size x size)."""
    s = size * 4
    im = Image.new("L", (s, s), 0); dr = ImageDraw.Draw(im)
    r = int(s * 0.14)
    dr.rounded_rectangle((s * 0.04, s * 0.04, s * 0.96, s * 0.96), radius=r, fill=255)
    f = font("cjk", int(s * 0.70), weight)
    cut = Image.new("L", (s, s), 0)
    ImageDraw.Draw(cut).text((s / 2, s * 0.505), char, font=f, fill=255, anchor="mm")
    a = np.asarray(im, np.float32) / 255.0 * (1 - np.asarray(cut, np.float32) / 255.0)   # intaglio: character left as ground
    # a little wear so it reads as a pressed seal, deterministic
    rng = np.random.default_rng(42)
    n = rng.random((s // 8 + 2, s // 8 + 2)).astype(np.float32)
    import cv2
    n = cv2.resize(n, (s, s), interpolation=cv2.INTER_CUBIC)
    a = a * np.clip(1.25 - 0.55 * (n > 0.82), 0, 1)
    a = cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA)
    out = np.zeros((size, size, 4), np.float32)
    out[..., :3] = np.asarray(colour, np.float32) / 255.0
    out[..., 3] = np.clip(a, 0, 1)
    return out
