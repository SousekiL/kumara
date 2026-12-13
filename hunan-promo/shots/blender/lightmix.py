#!/usr/bin/env python3
"""s06: blend the two lighting passes of the chilli heap into the 24-frame light sweep.

Light adds linearly, so two renders - key light only (a) and sweep light only (b) - mixed in linear light give the
exact image of both lights at any intensities. Render 2 frames, deliver 24: the camera and the heap never move,
only the light travels across the skins.

  python3 shots/blender/lightmix.py        # assets/raw/s06_passes/{a,b}.png -> assets/raw/s06/NNNN.png
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
import cv2
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import storyboard_data as D

PASSES = ROOT / "assets" / "raw" / "s06_passes"
OUT = ROOT / "assets" / "raw" / "s06"


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def load(p):
    im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(p)
    scale = 65535.0 if im.dtype == np.uint16 else 255.0
    return to_linear(im[..., :3].astype(np.float32) / scale)


def main():
    n = int(round(next(s for s in D.SHOTS if s["id"] == "s06")["beats"] * D.FRAMES_PER_BEAT))
    a, b = load(PASSES / "a.png"), load(PASSES / "b.png")
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    rng = np.random.default_rng(6)
    for i in range(n):
        t = i / max(n - 1, 1)
        e = t * t * (3 - 2 * t)                                   # smoothstep: the sweep starts and lands softly
        wa, wb = np.cos(0.5 * np.pi * e) ** 2, np.sin(0.5 * np.pi * e) ** 2   # constant total light
        lin = wa * a + wb * b
        img = to_srgb(lin) * 255.0 + rng.uniform(-0.5, 0.5, lin.shape)       # dither before quantising: no banding in the dark
        cv2.imwrite(str(OUT / f"{i:04d}.png"), np.clip(img + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 3])
    print(f"s06: {n} frames -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
