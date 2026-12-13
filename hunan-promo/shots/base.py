"""Helpers shared by the procedural shots. Every shot is drawn directly in final frame
coordinates, with its arc built from lib.common.arc_circle - so the crest is on (50 %, 50.5 %) by construction."""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import cv2
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.common import *      # noqa: F401,F403
from lib import typeset

SS = 2                         # supersampling factor for vector drawing


def polar(sag):
    """depth below the arc (px), arc length from the crest (px, + right), angle (rad)."""
    cx, cy, R = arc_circle(sag); xx, yy = grid()
    dx, dy = xx - cx, cy - yy
    rho = np.hypot(dx, dy); ang = np.arctan2(dx, dy)
    return (R - rho).astype(np.float32), (ang * R).astype(np.float32), ang.astype(np.float32)


def hash01(*ints):
    """Deterministic pseudo-random 0..1 from integer arrays."""
    h = np.zeros(np.broadcast(*ints).shape, np.uint32) + np.uint32(2166136261)
    for k, a in enumerate(ints):
        h = (h ^ (np.asarray(a).astype(np.int64) & 0xFFFFFFFF).astype(np.uint32)) * np.uint32(16777619 + 2 * k)
        h ^= h >> np.uint32(13)
    h *= np.uint32(0x5BD1E995); h ^= h >> np.uint32(15)
    return (h & np.uint32(0xFFFFFF)).astype(np.float32) / float(0xFFFFFF)


def ramp(x, stops):
    """Colour LUT: stops = [(pos, '#hex'), ...]; x any shape -> (..., 3)."""
    pos = [p for p, _ in stops]; cols = np.stack([rgb(c) for _, c in stops])
    return np.stack([np.interp(x, pos, cols[:, k]) for k in range(3)], -1).astype(np.float32)


def flat(colour):
    return np.broadcast_to(rgb(colour) if isinstance(colour, str) else np.asarray(colour, np.float32), (H, W, 3)).copy()


def canvas8(channels=3, fill=0):
    return np.full((H * SS, W * SS, channels) if channels > 1 else (H * SS, W * SS), fill, np.uint8)


def down(img8):
    return cv2.resize(img8, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0


def P(x, y):
    """Point in supersampled integer coords with 4 fractional bits (use shift=4)."""
    return (int(round(x * SS * 16)), int(round(y * SS * 16)))


def pline(img, pts, colour, width=1.0, closed=False):
    arr = np.array([[P(x, y)] for x, y in pts], np.int32)
    cv2.polylines(img, [arr], closed, colour, max(1, int(round(width * SS))), cv2.LINE_AA, shift=4)


def poly(img, pts, colour):
    arr = np.array([[P(x, y)] for x, y in pts], np.int32)
    cv2.fillPoly(img, [arr], colour, cv2.LINE_AA, shift=4)


def ell(img, x, y, a, b, angle_deg, colour, thickness=-1):
    cv2.ellipse(img, P(x, y), (int(round(a * SS * 16)), int(round(b * SS * 16))), angle_deg, 0, 360, colour,
                thickness if thickness < 0 else max(1, int(round(thickness * SS))), cv2.LINE_AA, shift=4)


def water_maps(d, k_x=5.0, d0=90.0, v_scale=260.0, v0=14.0, tex_w=4096):
    """Perspective look-up into a ripple texture: features shrink towards the horizon."""
    xx, _ = grid(); dd = np.maximum(d, 0)
    u = (xx - AX) * (d0 / (dd + d0)) * k_x + tex_w / 2
    v = v_scale * np.log1p(dd / v0)
    return u.astype(np.float32), v.astype(np.float32)


def sample(tex, u, v):
    return cv2.remap(tex, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def paper(base_hex, seed, mottle=0.05, weave=0.014):
    """Aged silk / paper ground with a faint weave."""
    xx, yy = grid()
    m = fbm(W, H, 420, seed, 4) - 0.5
    f = fbm(W, H, 9, seed + 5, 2, stretch=(7, 1)) - 0.5
    wv = (np.sin(xx * 2.1) + np.sin(yy * 2.1)) * 0.5
    return flat(base_hex) * (1 + mottle * 2 * m + 0.02 * f + weave * wv)[..., None]


def finish(img, seed, grain_amt=0.012, vig=0.10):
    return to8(grain(vignette(img, vig), grain_amt, seed))


def rot_about(img, cx, cy, deg, border=cv2.BORDER_REPLICATE):
    M = cv2.getRotationMatrix2D((float(cx), float(cy)), float(deg), 1.0)
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR, borderMode=border)


def ease(t):
    return t * t * (3 - 2 * t)
