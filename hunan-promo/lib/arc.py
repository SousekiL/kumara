"""Find the natural arc in a plate and solve the transform that locks its crest.

Detection (written for this project, after the logic of zahT3/china lock.py and wish-motion align_shots.py):
  1. work at 960 px wide, blur, measure the vertical colour difference in Lab for every pixel
  2. normalise per column, and favour edges with *nothing above them* - the upper half of every
     shot is empty by design, so the outer contour beats any texture underneath it
  3. coarse search over circles  y(x) = c + R - sqrt(R^2 - (x - x0)^2)   (crest x0, crest y c, sagitta)
  4. refine: sub-pixel edge position in ~200 columns around the winner, robust least squares

Alignment is one uniform scale plus a translation. Never a rotation, never a non-uniform stretch.
"""
from __future__ import annotations
import numpy as np
import cv2
from scipy.optimize import least_squares
from .common import W, H, AX, AY, PROFILES, arc_circle, depth, smooth

DET_W = 960


def _edge_map(img_rgb):
    h, w = img_rgb.shape[:2]
    k = DET_W / w
    small = cv2.resize(img_rgb, (DET_W, int(round(h * k))), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 1.5)
    lab = cv2.cvtColor(small, cv2.COLOR_RGB2LAB).astype(np.float32)
    dlt = 1                                  # central difference: a step edge gives one clean peak, not a plateau
    diff = np.zeros(lab.shape[:2], np.float32)
    diff[dlt:-dlt] = np.linalg.norm(lab[2 * dlt:] - lab[:-2 * dlt], axis=2)
    col = np.percentile(diff, 99.5, axis=0, keepdims=True) + 1e-3
    e = np.clip(diff / np.maximum(col, 0.25 * col.mean()), 0, 1)
    # emptiness above: mean edge energy in the 36 rows over each pixel
    cs = np.cumsum(e, axis=0)
    win, gap = 36, 9
    above = np.zeros_like(e)
    c0 = np.vstack([np.zeros((1, e.shape[1]), np.float32), cs])          # c0[y] = sum of rows < y
    n = e.shape[0] - win - gap
    above[win + gap:] = (c0[win:win + n] - c0[:n]) / win                  # rows [y-win-gap, y-gap)
    return e, e * np.exp(-above / 0.25), k


def _circle_y(x, x0, c, sag, hw):
    """Arc through crest (x0, c) that has dropped by `sag` at x0 +- hw."""
    sag = np.maximum(sag, 1e-3)
    R = (hw * hw + sag * sag) / (2 * sag)
    return c + R - np.sqrt(np.maximum(R * R - (x - x0) ** 2, 1e-6))


def detect(img_rgb, hint: dict | None = None):
    """Return dict(x0, y0, R, sag_edge, score, coverage) in source pixels (sag_edge = drop at x0 +- 960/1920 of width)."""
    hint = hint or {}
    e_raw, e, k = _edge_map(img_rgb)                 # e = weighted map for the search, e_raw = unbiased map for the fit
    hh, ww = e.shape
    hw = ww / 2.0
    c_lo, c_hi = [v * hh for v in hint.get("crest_y", (0.22, 0.80))]
    s_lo, s_hi = [v * hh for v in hint.get("sag", (0.0, 0.42))]
    x_lo, x_hi = [v * ww for v in hint.get("crest_x", (0.30, 0.70))]
    xs = np.linspace(8, ww - 9, 120)
    cs = np.arange(c_lo, c_hi, 2.0); ss = np.arange(s_lo, s_hi + 1e-6, 4.0); x0s = np.arange(x_lo, x_hi + 1e-6, 12.0)
    best = (-1, None)
    xi = np.clip(xs.round().astype(int), 0, ww - 1)
    for x0 in x0s:
        for s in ss:
            base = _circle_y(xs, x0, 0.0, s, hw)                       # (X,)
            yy = cs[:, None] + base[None, :]                            # (C, X)
            ok = (yy > 2) & (yy < hh - 3)
            yi = np.clip(yy.round().astype(int), 0, hh - 1)
            val = e[yi, xi[None, :]] * ok
            sc = val.sum(1) / len(xs) - 0.02 * abs(x0 - hw) / hw
            j = int(sc.argmax())
            if sc[j] > best[0]:
                best = (float(sc[j]), (x0, cs[j], s))
    score, (x0, c, s) = best
    # refine on the raw edge map
    xr = np.linspace(6, ww - 7, 220)
    xri = xr.round().astype(int)

    def peaks(p, half=6):
        yc = _circle_y(xr, p[0], p[1], p[2], hw)
        pts_y, wts = [], []
        for x_, y_ in zip(xri, yc):
            a = int(round(y_)) - half; b = int(round(y_)) + half + 1
            if a < 1 or b > hh - 1:
                pts_y.append(np.nan); wts.append(0.0); continue
            seg = e_raw[a:b, x_]
            j = int(seg.argmax())
            if 0 < j < len(seg) - 1:
                den = seg[j - 1] - 2 * seg[j] + seg[j + 1]
                off = 0.5 * (seg[j - 1] - seg[j + 1]) / den if abs(den) > 1e-6 else 0.0
            else:
                off = 0.0
            pts_y.append(a + j + off); wts.append(float(seg[j]))
        return np.array(pts_y), np.array(wts)

    p = np.array([x0, c, max(s, 1.0)], np.float64); p_coarse = p.copy()
    for half in (7, 5, 4):
        py, wt = peaks(p, half)
        good = np.isfinite(py) & (wt > 0.15 * np.nanmax(wt))
        if good.sum() < 20:
            break
        fun = lambda q: (np.sqrt(wt[good]) * (_circle_y(xr[good], q[0], q[1], q[2], hw) - py[good]))
        lo = [p_coarse[0] - 40, p_coarse[1] - 12, max(0.5, p_coarse[2] - 24)]; hi = [p_coarse[0] + 40, p_coarse[1] + 12, p_coarse[2] + 24]
        r = least_squares(fun, np.clip(p, lo, hi), loss="soft_l1", f_scale=1.5, bounds=(lo, hi))
        p = r.x
    py, wt = peaks(p, 4)
    good = np.isfinite(py) & (wt > 0.15 * np.nanmax(wt)) if np.isfinite(py).any() else np.zeros(len(py), bool)
    resid = float(np.sqrt(np.mean((_circle_y(xr[good], *p, hw) - py[good]) ** 2))) / k if good.sum() else None
    sag = max(p[2], 1e-3)
    R = (hw * hw + sag * sag) / (2 * sag)
    full = lambda v: (v + 0.5) / k - 0.5                 # pixel-centre convention between the two resolutions
    return {"x0": float(full(p[0])), "y0": float(full(p[1])), "R": float(R / k), "sag_edge": float(sag / k),
            "score": round(score, 4), "coverage": round(float(good.mean()), 3), "rms_px": None if resid is None else round(resid, 2)}


def solve(det, src_w, src_h, arc_class, max_up=1.5):
    """Uniform scale + translation that puts the detected crest on (AX, AY) and still covers the frame."""
    x0, y0 = det["x0"], det["y0"]
    cover = max(AX / max(x0, 1e-6), (W - AX) / max(src_w - x0, 1e-6), AY / max(y0, 1e-6), (H - AY) / max(src_h - y0, 1e-6)) * 1.003
    _, _, Rt = arc_circle(PROFILES[arc_class])
    curv = Rt / max(det["R"], 1e-6)
    s = float(np.clip(curv, cover, cover * max_up))
    return {"scale": s, "dx": float(AX - s * x0), "dy": float(AY - s * y0), "scale_cover": float(cover), "scale_curvature": float(curv)}


def apply(img_rgb, tf):
    s = tf["scale"]
    if s < 0.999:
        src = cv2.resize(img_rgb, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        M = np.float32([[1, 0, tf["dx"]], [0, 1, tf["dy"]]])
        return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    M = np.float32([[s, 0, tf["dx"]], [0, s, tf["dy"]]])
    return cv2.warpAffine(img_rgb, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


def calm_upper(img_rgb, arc_class, gain=1.0, detail=0.35, sigma=6.0, keep=12.0, ramp=60.0):
    """A grade, not a geometry change: quiet the field above the arc so the type has an empty upper half.
    Its tone is scaled by `gain` and its texture finer than `sigma` px is cut to `detail`.
    A band `keep` px deep along the arc is left alone (the match-cut edge stays exactly as shot)."""
    f = img_rgb.astype(np.float32) / 255.0
    base = cv2.GaussianBlur(f, (0, 0), sigma)
    calm = gain * (base + detail * (f - base))
    m = smooth(-keep, -keep - ramp, depth(PROFILES[arc_class]))[..., None]   # 0 at the arc, 1 well above it
    return np.clip((f + m * (calm - f)) * 255.0 + 0.5, 0, 255).astype(np.uint8)


def measure(img_rgb, arc_class, window=0.07):
    """Where is the crest in a finished 1920x1080 frame, relative to the lock point?"""
    sag = PROFILES[arc_class]
    hint = {"crest_y": (AY / H - window, AY / H + window), "crest_x": (0.40, 0.60), "sag": (max(0.0, sag - 0.07), sag + 0.09)}
    d = detect(img_rgb, hint)
    _, _, Rt = arc_circle(sag)
    d.update(dx=round(d["x0"] - AX, 2), dy=round(d["y0"] - AY, 2), R_ratio=round(d["R"] / Rt, 3))
    return d
