"""Shared constants and helpers for the Hunan arc film.

Geometry: every shot carries one natural arc. Its crest is locked to
(50 % width, 50.5 % height). Different shots keep their own curvature
(flat / mid / steep) - only the crest position and its horizontal tangent
are shared, so a hard cut reads as one continuous line.
"""
from __future__ import annotations
import json, math, subprocess
from pathlib import Path
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
W, H, FPS = 1920, 1080, 24
APEX_X, APEX_Y = 0.5, 0.505           # crest position, fraction of frame
AX, AY = W * APEX_X, H * APEX_Y        # 960.0, 545.4 px
# sagitta = how far the arc has dropped at the left/right frame edge (fraction of H)
PROFILES = {"flat": 0.06, "mid": 0.15, "steep": 0.28}

# colour system (see creative_direction.md)
PAL = {
    "silk": "#EFE7D6", "mist": "#D5DDD6", "celadon": "#9DB8B2", "teal": "#2F6F73",
    "dai": "#17323A", "lacquer": "#110E0D", "cinnabar": "#C8321E", "ember": "#E8742A",
    "gold": "#C9A04A", "ink": "#181512", "warmwhite": "#F4EEDF", "paper": "#D9C8A2",
}

def rgb(hexstr: str) -> np.ndarray:
    h = hexstr.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255.0

def arc_circle(sag: float | str, w: int = W, h: int = H, apex=(APEX_X, APEX_Y)):
    """Circle (cx, cy, R) whose top touches the crest and which has dropped by sag*h at the frame edge."""
    if isinstance(sag, str):
        sag = PROFILES[sag]
    s = sag * h
    half = w / 2.0
    R = (half * half + s * s) / (2.0 * s)
    return w * apex[0], h * apex[1] + R, R

def arc_y(x, sag, w: int = W, h: int = H):
    cx, cy, R = arc_circle(sag, w, h)
    return cy - np.sqrt(np.maximum(R * R - (np.asarray(x, np.float64) - cx) ** 2, 0.0))

_GRID = {}
def grid(w: int = W, h: int = H):
    if (w, h) not in _GRID:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        _GRID[(w, h)] = (xx, yy)
    return _GRID[(w, h)]

def depth(sag, w: int = W, h: int = H):
    """Signed distance in px below the arc (positive = inside / below, negative = above)."""
    cx, cy, R = arc_circle(sag, w, h)
    xx, yy = grid(w, h)
    return (R - np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)).astype(np.float32)

def below(sag, feather: float = 1.0, w: int = W, h: int = H):
    return np.clip(depth(sag, w, h) / feather + 0.5, 0, 1)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

def vgrad(top, bottom, y0=0.0, y1=1.0, w: int = W, h: int = H, gamma=1.0):
    """Vertical gradient between two colours (hex or rgb arrays) from y0..y1 (fractions of H)."""
    top = rgb(top) if isinstance(top, str) else np.asarray(top, np.float32)
    bottom = rgb(bottom) if isinstance(bottom, str) else np.asarray(bottom, np.float32)
    t = np.clip((np.arange(h, dtype=np.float32) / h - y0) / (y1 - y0 + 1e-9), 0, 1) ** gamma
    col = top[None, :] * (1 - t[:, None]) + bottom[None, :] * t[:, None]
    return np.repeat(col[:, None, :], w, axis=1)

def noise(w, h, cell, seed, stretch=(1.0, 1.0)):
    """Smooth value noise in 0..1 with feature size ~cell px (optionally anisotropic)."""
    rng = np.random.default_rng(seed)
    gw = max(2, int(math.ceil(w / (cell * stretch[0]))) + 3)
    gh = max(2, int(math.ceil(h / (cell * stretch[1]))) + 3)
    g = rng.random((gh, gw), dtype=np.float32)
    big = cv2.resize(g, (int(gw * cell * stretch[0]), int(gh * cell * stretch[1])), interpolation=cv2.INTER_CUBIC)
    return np.clip(big[:h, :w], 0, 1)

def fbm(w, h, cell, seed, octaves=4, gain=0.5, stretch=(1.0, 1.0)):
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        out += amp * noise(w, h, max(1.5, cell / (2 ** o)), seed * 131 + o * 17, stretch)
        tot += amp; amp *= gain
    return out / tot

def shift(img, dx, dy, border=cv2.BORDER_REFLECT):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR, borderMode=border)

def blur(img, sigma):
    return cv2.GaussianBlur(img, (0, 0), sigma) if sigma > 0 else img

def over(dst, colour, alpha):
    """Composite a flat colour (or image) over dst with a float alpha mask."""
    colour = rgb(colour) if isinstance(colour, str) else colour
    a = alpha[..., None] if alpha.ndim == 2 else alpha
    return dst * (1 - a) + colour * a

def grain(img, amount=0.012, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.standard_normal(img.shape[:2]).astype(np.float32)
    return img + (blur(n, 0.6) * amount)[..., None]

def vignette(img, strength=0.18):
    xx, yy = grid(img.shape[1], img.shape[0])
    r2 = ((xx / img.shape[1] - 0.5) ** 2 + (yy / img.shape[0] - 0.5) ** 2) * 2.0
    return img * (1 - strength * smooth(0.25, 1.0, r2))[..., None]

def to8(img):
    return (np.clip(img, 0, 1) * 255.0 + 0.5).astype(np.uint8)

def save_rgb(path, img8, quality=96):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    bgr = cv2.cvtColor(img8, cv2.COLOR_RGB2BGR)
    if path.suffix.lower() in (".jpg", ".jpeg"):
        cv2.imwrite(str(path), bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    else:
        cv2.imwrite(str(path), bgr, [cv2.IMWRITE_PNG_COMPRESSION, 4])

def load_rgb(path):
    im = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if im is None:
        raise FileNotFoundError(path)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB)

def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))

def write_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r.stdout
