#!/usr/bin/env python3
"""Arc reference plates: flat / mid / steep. Crest locked at (50 %, 50.5 %).

Clean plates (two greys, nothing else) are what you hand to an image model as a layout guide.
Annotated plates carry the target line, the crest tick and the type-safe zone for human checks.
  python3 geometry_guides/make_guides.py
"""
import sys
from pathlib import Path
import numpy as np, cv2
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.common import PROFILES, APEX_X, APEX_Y, arc_circle, save_rgb

OUT = Path(__file__).resolve().parent
LIGHT, DARK = 216, 72
USE = {"flat": "远景：湖面、水平线、织锦", "mid": "中景：山丘、漆盘、器物远缘、窑拱", "steep": "微距：果皮、瓷肩、稻穗、烟花"}


def plate(w, h, sag, frame_h=None, y_off=0.0):
    """frame_h/y_off let a 3:2 canvas carry a centred 16:9 frame (the part outside is cropped later)."""
    fh = frame_h or h
    cx = w * APEX_X; s = sag * fh; R = ((w / 2) ** 2 + s * s) / (2 * s); cy = y_off + fh * APEX_Y + R
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    inside = np.clip(R - np.hypot(xx - cx, yy - cy) + 0.5, 0, 1)        # 1 px anti-aliased edge
    g = LIGHT * (1 - inside) + DARK * inside
    return np.repeat(g[..., None], 3, 2).astype(np.uint8), (cx, y_off + fh * APEX_Y, R)


def annotate(img, apex, name, sag, frame=None):
    im = img.copy(); h, w = im.shape[:2]; ax, ay = apex[:2]
    y0, fh = (frame if frame else (0, h))
    cv2.line(im, (0, int(round(ay))), (w, int(round(ay))), (0, 200, 220), 2, cv2.LINE_AA)            # target line 50.5 %
    cv2.line(im, (int(ax), int(ay - 26)), (int(ax), int(ay + 26)), (230, 0, 200), 3, cv2.LINE_AA)   # crest tick
    x0, x1, ty0, ty1 = int(.25 * w), int(.75 * w), int(y0 + .14 * fh), int(y0 + .44 * fh)
    cv2.rectangle(im, (x0, ty0), (x1, ty1), (255, 255, 255), 2, cv2.LINE_AA)                         # type-safe zone
    if frame:
        cv2.rectangle(im, (0, y0), (w - 1, y0 + fh), (250, 190, 0), 3)
    f = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(im, f"arc-{name}  crest (50%, 50.5%)  edge drop {sag * 100:.0f}% H", (28, y0 + 52), f, 1.0, (20, 20, 20), 2, cv2.LINE_AA)
    cv2.putText(im, "type-safe zone: keep empty", (x0 + 14, ty0 + 38), f, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
    return im


if __name__ == "__main__":
    for name, sag in PROFILES.items():
        img, apex = plate(2048, 1152, sag)
        save_rgb(OUT / f"arc-{name}-2048x1152.png", img)
        save_rgb(OUT / f"arc-{name}-2048x1152-annotated.jpg", annotate(img, apex, name, sag), 90)
        # 3:2 canvas for image models limited to 1536x1024: the centred 1536x864 band is the 16:9 frame
        img32, apex32 = plate(1536, 1024, sag, frame_h=864, y_off=80)
        save_rgb(OUT / f"arc-{name}-1536x1024.png", img32)
        save_rgb(OUT / f"arc-{name}-1536x1024-annotated.jpg", annotate(img32, apex32, name, sag, frame=(80, 864)), 90)
        cx, cy, R = arc_circle(sag)
        print(f"arc-{name:5s} R={R:7.1f}px @1920  D={2 * R / 1920:.2f}W  edges at {(APEX_Y + sag) * 100:.1f}% H   {USE[name]}")
