"""Procedural landscape shots. Each generator yields float RGB frames (H, W, 3) in final coordinates."""
from __future__ import annotations
import numpy as np
import cv2
from .base import *            # noqa: F401,F403


# ---------------------------------------------------------------- s01 洞庭晨雾·渔舟 (light, flat)
def _sampan():
    """Tiny sampan with a standing fisherman, drawn 8x then reduced. Returns alpha (h, w) and the hull-bottom row."""
    k = 8; w, h = 150 * k, 60 * k
    im = np.zeros((h, w), np.uint8)
    hull = [(12, 44), (30, 49), (112, 49), (140, 41), (118, 45.5), (30, 45.5)]
    cv2.fillPoly(im, [np.array([[int(x * k), int(y * k)] for x, y in hull], np.int32)], 255, cv2.LINE_AA)
    cv2.rectangle(im, (int(58 * k), int(38 * k)), (int(84 * k), int(45.5 * k)), 255, -1)            # low awning
    cv2.line(im, (int(104 * k), int(45 * k)), (int(105 * k), int(28 * k)), 255, int(2.2 * k), cv2.LINE_AA)   # body
    cv2.circle(im, (int(105 * k), int(25 * k)), int(2.0 * k), 255, -1, cv2.LINE_AA)                 # head
    cv2.fillPoly(im, [np.array([[int(98 * k), int(24.5 * k)], [int(112 * k), int(24.5 * k)], [int(105 * k), int(20.5 * k)]], np.int32)], 255, cv2.LINE_AA)  # hat
    cv2.line(im, (int(101 * k), int(31 * k)), (int(126 * k), int(52 * k)), 255, int(0.8 * k), cv2.LINE_AA)    # pole
    a = cv2.resize(im, (w // k, h // k), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    return a, 49.0


def s01(n):
    sag = PROFILES["flat"]; d = depth(sag); xx, yy = grid()
    sky = vgrad("#EEE6D5", "#F1E7D5", 0.0, 0.52)
    blush = np.exp(-(((xx - 1480) / 760) ** 2 + ((yy - 560) / 210) ** 2))
    sky = sky + (rgb("#F0D5BC") - sky) * (0.60 * blush)[..., None]
    tex = fbm(4096, 1500, 150, 11, 5, stretch=(7, 1))
    tex2 = fbm(4096, 1500, 40, 12, 3, stretch=(9, 1))
    u, v = water_maps(d)
    dd = np.maximum(d, 0)
    base = ramp(np.clip(dd / 520.0, 0, 1), [(0, "#C6D2CB"), (0.12, "#B4C6BF"), (0.5, "#9DB8B2"), (1.0, "#82A29D")])
    warm = (np.exp(-((xx - 1480) / 620) ** 2) * np.exp(-dd / 300.0))[..., None]
    base = base + (rgb("#EBD3BC") - base) * 0.42 * warm
    mist_tex = fbm(4096, 300, 260, 13, 4, stretch=(4, 1))
    boat, hull_row = _sampan()
    wm = below(sag, 1.2)[..., None]
    for i in range(n):
        t = i / max(n - 1, 1)
        r1 = sample(tex, u + 34 * t, v + 5 * t); r2 = sample(tex2, u - 60 * t, v + 9 * t)
        amp = 0.05 + 0.26 * smooth(0, 480, dd)
        rip = (r1 - 0.5) * 1.6 + (r2 - 0.5) * 0.8
        water = base * (1 + amp * rip)[..., None]
        glit = smooth(0.62, 0.9, r2) * smooth(0.5, 0.8, r1) * (0.10 + 0.25 * smooth(0, 400, dd))
        water = water + glit[..., None] * (rgb("#FFF6E4") - water) * 0.8
        img = sky * (1 - wm) + water * wm
        # mist lying on the water just under the horizon, drifting right
        mx = (xx + 4096 - 120 * t).astype(np.float32) % 4096
        mn = cv2.remap(mist_tex, mx, np.clip(dd * 2.2, 0, 299).astype(np.float32), cv2.INTER_LINEAR)
        m_alpha = 0.50 * np.exp(-((dd - 16) / 30.0) ** 2) * smooth(0.25, 0.75, mn) * (d > 0.5)
        img = over(img, "#E7E7DE", m_alpha)
        # the far shore: a hair-thin darker line that keeps the horizon crisp
        img = over(img, "#9FB1AB", 0.55 * np.exp(-((d - 1.6) / 1.4) ** 2))
        # sampan gliding one boat length to the right
        bx = 0.26 * W + 74.0 * t - 75.0; by = float(arc_y(bx + 75.0, sag)) - hull_row + 3.0
        M = np.float32([[1, 0, bx], [0, 1, by]])
        a = cv2.warpAffine(boat, M, (W, H), flags=cv2.INTER_LINEAR)
        refl = cv2.warpAffine(boat[::-1], np.float32([[1, 0, bx], [0, 1, by + 2 * hull_row - boat.shape[0] + 3]]), (W, H), flags=cv2.INTER_LINEAR)
        refl = cv2.GaussianBlur(refl, (0, 0), sigmaX=1.2, sigmaY=4.0) * (0.75 + 0.5 * (r2 - 0.5))
        img = over(img, "#58686A", np.clip(refl, 0, 1) * 0.42)
        img = over(img, "#2B3435", a)
        yield finish(img, 100 + i, 0.010, 0.06)


# ---------------------------------------------------------------- s02 天门洞·吐雾 (dark, steep)
def s02(n):
    sag = PROFILES["steep"]; d0, s, ang = polar(sag); xx, yy = grid()
    prof = fbm(W, 8, 180, 21, 3)[0]; prof2 = fbm(W, 8, 26, 22, 2)[0]
    away = smooth(40, 360, np.abs(np.arange(W) - AX))
    disp = ((prof - prof[int(AX)]) * 14.0 + (prof2 - prof2[int(AX)]) * 5.0) * away          # natural rock lip, zero at the crest
    d = d0 + disp[None, :]
    rock_t = fbm(W, H, 120, 23, 5, stretch=(0.35, 5.0)); rock_f = fbm(W, H, 14, 24, 2, stretch=(0.6, 3.0))
    rock = flat("#151A1C") * (0.86 + 0.30 * (rock_t - 0.5) + 0.10 * (rock_f - 0.5))[..., None]
    rim = np.exp(np.minimum(d, 0) / 20.0) * (d < 0)
    rock = rock + (rgb("#3B4648") - rock) * (0.55 * rim * (0.6 + 0.8 * rock_f))[..., None]
    # hanging tufts along the lip, away from the crest
    tuft = smooth(0.80, 0.92, fbm(W, 8, 7, 25, 2)[0]) * smooth(110, 300, np.abs(np.arange(W) - AX))
    tuft_len = (tuft * (6 + 16 * fbm(W, 8, 5, 26, 1)[0]))[None, :]
    mist_a = fbm(4096, 2048, 420, 27, 5); mist_b = fbm(4096, 2048, 110, 28, 4)
    ridge1 = 935 + 60 * (fbm(W, 8, 300, 29, 4)[0] - 0.5); ridge2 = 1000 + 46 * (fbm(W, 8, 170, 30, 4)[0] - 0.5)
    inside = np.clip(d / 1.6 + 0.5, 0, 1)
    glow = np.exp(-(((xx - AX) / 900) ** 2 + ((yy - 760) / 420) ** 2))
    for i in range(n):
        t = i / max(n - 1, 1)
        wx = (xx - 150 * t + 60 * (sample(mist_a, xx * 0.5, yy * 0.5 + 80 * t) - 0.5)).astype(np.float32)
        wy = (yy + 110 * t + 0.25 * xx * 0 + 40).astype(np.float32)
        a = sample(mist_a, wx + 600, wy + 300); b = sample(mist_b, wx * 1.3 + 100, wy * 1.3)
        lum = 0.80 + 0.16 * glow + 0.20 * (a - 0.5) + 0.07 * (b - 0.5)
        mist = ramp(np.clip(lum, 0, 1.05), [(0.55, "#A9BDBF"), (0.78, "#DCE6E4"), (0.92, "#F2F5F1"), (1.05, "#FBFBF6")])
        dens = np.clip(0.55 + 1.6 * (a - 0.5) + 0.4 * (b - 0.5), 0, 1)
        r1 = smooth(-3, 3, yy - ridge1[None, :]) * (1 - 0.75 * dens); r2 = smooth(-3, 3, yy - ridge2[None, :]) * (1 - 0.55 * dens)
        mist = over(mist, "#A9BFC2", 0.55 * r1); mist = over(mist, "#8FAAB0", 0.60 * r2)
        mist = mist * (1 - 0.10 * np.exp(-np.maximum(d, 0) / 46.0))[..., None]                # contact shadow under the roof
        img = rock * (1 - inside[..., None]) + mist * inside[..., None]
        img = over(img, "#0E1213", np.clip((tuft_len - d) / 2.0, 0, 1) * (d > -1) * (tuft[None, :] > 0.02))
        yield finish(img, 200 + i, 0.012, 0.14)


# ---------------------------------------------------------------- s03 《潇湘图》式水墨远山 (light, mid)
def _mi_dots(sag, seed=31):
    """Rows of horizontal ink dabs along the ridge. Returns (density map, onset-order map)."""
    rng = np.random.default_rng(seed)
    cx, cy, R = arc_circle(sag)
    den = canvas8(1); order = np.zeros((H, W), np.float32)
    rows = [(5, 1.0), (17, 0.95), (31, 0.85), (47, 0.7), (66, 0.55), (90, 0.4), (120, 0.28), (158, 0.18)]
    for dep, dens in rows:
        r = R - dep; span = np.arcsin(min(0.999, (W / 2 + 40) / r))
        step = 21.0 / r
        a = -span
        while a < span:
            a += step * rng.uniform(0.75, 1.5)
            if rng.random() > dens:
                continue
            x = cx + r * np.sin(a); y = cy - r * np.cos(a) + rng.uniform(-3, 3)
            ell(den, x, y, rng.uniform(6, 12), rng.uniform(2.2, 4.2), np.degrees(a) + rng.uniform(-6, 6), int(rng.uniform(120, 235)))
    return down(den), None


def s03(n, plate=None):
    sag = PROFILES["mid"]; d, s, ang = polar(sag); xx, yy = grid()
    silk = paper("#D9C8A2", 33, 0.045, 0.016)
    stain = fbm(W, H, 700, 34, 3)
    silk = silk * (1 - 0.06 * smooth(0.55, 0.9, stain))[..., None]
    dd = np.maximum(d, 0)
    wash_n = fbm(W, H, 260, 35, 5); wash_f = fbm(W, H, 30, 36, 3, stretch=(3, 1))
    wash = 0.62 * np.exp(-dd / 150.0) + 0.16 * np.exp(-dd / 420.0)
    wash *= 0.72 + 0.56 * wash_n
    bands = fbm(W, H, 240, 37, 4, stretch=(6, 0.6))
    wash *= 1 - 0.85 * smooth(0.52, 0.72, bands) * smooth(120, 300, dd)                    # mist bands across the foot
    # a second, lower hill showing through the mist
    hill2 = 800 + 70 * (fbm(W, 8, 500, 38, 3)[0] - 0.5) + 0.00012 * (np.arange(W) - 700.0) ** 2
    h2 = smooth(-2, 30, yy - hill2[None, :]) * np.exp(-np.maximum(yy - hill2[None, :], 0) / 170.0)
    wash = np.maximum(wash, 0.34 * h2 * (0.7 + 0.6 * wash_n))
    wash *= (d > -0.5)
    dots, _ = _mi_dots(sag)
    dots = blur(dots, 0.8) * (0.75 + 0.5 * wash_f)
    ridge = 0.50 * np.exp(-((d - 2.2) / 2.2) ** 2) * (0.6 + 0.8 * wash_f)                    # the brushed ridge line
    field = dd / 470.0 * 0.70 + 0.30 * (fbm(W, H, 150, 39, 4) - 0.5) + 0.22 * (np.abs(xx - AX) / (W / 2)) ** 1.5
    ink_wash = rgb("#3B4A4D") / rgb("#D9C8A2"); ink_dot = rgb("#1B2527") / rgb("#D9C8A2")
    for i in range(n):
        t = i / max(n - 1, 1)
        front = 0.20 + 0.95 * ease(t)
        rev = smooth(0.0, 0.16, front - field)
        wet = np.exp(-((front - field - 0.03) / 0.035) ** 2) * (front - field > -0.05)        # darker wet edge
        dw = np.clip(wash * rev * (1 + 0.55 * wet) + ridge * np.clip(rev * 1.4, 0, 1), 0, 0.92)
        rev_d = smooth(0.02, 0.10, front - field - 0.02)
        dk = np.clip(dots * rev_d, 0, 0.95)
        img = silk * (1 + (ink_wash - 1) * dw[..., None]) * (1 + (ink_dot - 1) * dk[..., None])
        yield finish(img, 300 + i, 0.012, 0.08)


# ---------------------------------------------------------------- s04 紫鹊界梯田·蓝调水镜 (dark, mid)
def _contours(sag, seed, w0, wk, warp_amp=46.0, warp_cell=260, Lmin=150.0, Lvar=420.0):
    """Stacked contour bands under the arc: returns (band index, fraction inside band, cell hash, along-arc fraction)."""
    d, s, ang = polar(sag)
    n1 = fbm(W, H, warp_cell, seed, 4); n2 = fbm(W, H, 60, seed + 1, 3)
    dw = np.maximum(d, 0) + (warp_amp * (n1 - 0.5) + 9 * (n2 - 0.5)) * smooth(0, 160, d)
    dw = np.maximum(dw, 0)
    B = np.log1p(wk * dw / w0) / wk
    k = np.floor(B); frac = B - k
    L = Lmin + Lvar * hash01(k.astype(np.int64), np.int64(seed))                             # paddy length per terrace
    off = 900 * hash01(k.astype(np.int64), np.int64(seed + 7))
    sc = (s * (1 + 0.0009 * dw) + off + 60 * (n1 - 0.5)) / L
    c = np.floor(sc)
    return d, dw, k.astype(np.int64), frac, c.astype(np.int64), sc - c, L


def s04(n):
    """Blue-hour terraces: long continuous water strips stacked like contour lines, thin dark bunds between them."""
    sag = PROFILES["mid"]; xx, yy = grid()
    d, dw, k, frac, c, cf, L = _contours(sag, 41, 8.0, 0.085, warp_amp=64.0, warp_cell=300, Lmin=1300.0, Lvar=2600.0)
    sky = vgrad("#0C1722", "#14232F", 0.0, 0.5)
    along = fbm(W, H, 420, 44, 3, stretch=(5, 1))                                           # slow change of reflection along a strip
    tone = np.clip(1.35 * (hash01(k, c, np.int64(3)) - 0.5) + 0.75 * (along - 0.5) + 0.5, 0, 1) ** 1.3
    ph = hash01(k, c, np.int64(5)) * 6.283
    glow = hash01(k, c, np.int64(9)) > 0.965
    bund_w = 0.10 + 0.05 * hash01(k, np.int64(11))                                             # bund = upper edge of each strip
    water_mask = smooth(bund_w, bund_w + 0.05, frac) * smooth(0.002, 0.008, cf) * (1 - smooth(0.992, 0.998, cf)) * (d > 0)
    far = 1 - frac                                                                             # 1 at the far edge of each paddy
    lip = np.exp(-((frac - bund_w - 0.02) / 0.02) ** 2) * (d > 2)                              # wet light line under each bund
    grass = fbm(W, H, 4, 45, 2, stretch=(3, 1))
    tex = fbm(W, H, 5, 43, 2, stretch=(6, 1))
    rim = np.exp(-((d - 2.0) / 2.2) ** 2)
    horizon = 1 - smooth(0, 520, d)                                                            # strips nearer the crest mirror brighter sky
    for i in range(n):
        t = i / max(n - 1, 1)
        fl = 0.92 + 0.08 * np.sin(ph + 6.283 * 0.8 * t)
        bright = np.clip((0.10 + 0.80 * tone + 0.22 * horizon) * (0.45 + 0.55 * far ** 1.6) * fl, 0, 1)
        water = ramp(bright, [(0.0, "#13222B"), (0.35, "#294553"), (0.7, "#5C8FA0"), (1.0, "#A6CDD6")])
        warm = ramp(bright, [(0.0, "#2E2620"), (0.5, "#8E7058"), (1.0, "#D8BC98")])
        water = np.where(glow[..., None], 0.5 * water + 0.5 * warm, water) * (1 + 0.05 * (tex - 0.5))[..., None]
        earth = flat("#0A1218") * (0.75 + 0.5 * grass)[..., None]
        land = earth * (1 - water_mask[..., None]) + water * water_mask[..., None]
        land = over(land, "#3C6272", 0.45 * lip * water_mask)
        land = over(land, "#B9DDE3", 0.85 * rim)                                              # the topmost mirror catches the sky
        land = land * (1 - 0.35 * smooth(380, 620, d))[..., None]
        m = below(sag, 1.2)[..., None]
        yield finish(sky * (1 - m) + land * m, 400 + i, 0.014, 0.16)


# ---------------------------------------------------------------- s13 茶山·晨雾 (light, mid)
def s13(n):
    sag = PROFILES["mid"]; xx, yy = grid()
    d, dw, k, frac, c, cf, L = _contours(sag, 131, 9.0, 0.09, warp_amp=34.0, warp_cell=340)
    sky = vgrad("#E7EAE2", "#E4E8E0", 0.0, 0.5)
    leaf = fbm(W, H, 4, 133, 2, stretch=(2.2, 1)); leaf2 = fbm(W, H, 22, 134, 3, stretch=(3, 1))
    shade = 0.5 + 0.5 * np.cos(6.283 * (frac - 0.34))                                          # lit crown, dark furrow
    tone = np.clip(0.12 + 0.80 * shade ** 1.25 + 0.20 * (leaf - 0.5) + 0.12 * (leaf2 - 0.5), 0, 1)
    hedge = ramp(tone, [(0.0, "#1F3F2A"), (0.3, "#2F5A3A"), (0.62, "#5E8C5A"), (0.86, "#9DBD8E"), (1.0, "#CFE0BE")])
    hedge = hedge * (1 - 0.10 * (hash01(k, np.int64(2)) - 0.5))[..., None]
    hedge = over(hedge, "#2B5236", 0.75 * np.exp(-((d - 1.8) / 2.0) ** 2))                      # crisp far edge of the top row
    mist_t = fbm(4096, 1200, 300, 135, 5, stretch=(5, 1))
    m = below(sag, 1.2)[..., None]
    for i in range(n):
        t = i / max(n - 1, 1)
        mt = sample(mist_t, (xx * 0.9 + 1000 - 70 * t).astype(np.float32), (yy * 0.9).astype(np.float32))
        alpha = smooth(0.46, 0.80, mt) * smooth(70, 260, d) * 0.92 + 0.75 * smooth(330, 560, d)
        land = over(hedge, "#EEF1EA", np.clip(alpha, 0, 0.97) * (d > 0))
        yield finish(sky * (1 - m) + land * m, 1300 + i, 0.011, 0.06)


# ---------------------------------------------------------------- s14 南岳衡山·祝融峰黎明 (dark, mid)
def s14(n):
    sag = PROFILES["mid"]; d, s, ang = polar(sag); xx, yy = grid()
    sky = vgrad("#090D17", "#17223A", 0.0, 0.52, gamma=1.4)
    lat = np.exp(-((xx - AX) / 760.0) ** 2)
    up = np.maximum(-d, 0)
    mount = flat("#05070C")
    layers = [(700, 90, 420, "#0B1120"), (800, 70, 300, "#111A2E"), (905, 60, 220, "#18243D")]
    profs = [base + amp * (fbm(W, 8, cell, 141 + j, 4)[0] - 0.5) for j, (base, amp, cell, _) in enumerate(layers)]
    for (base, amp, cell, col), p in zip(layers, profs):
        a = smooth(-1.5, 1.5, yy - p[None, :])
        hz = np.exp(-np.maximum(yy - p[None, :], 0) / 90.0)
        mount = over(mount, col, a * (0.55 + 0.45 * hz))
    seam = fbm(W, H, 200, 147, 4, stretch=(0.5, 2.5))
    mount = mount * (0.85 + 0.3 * seam)[..., None]
    m = below(sag, 1.1)[..., None]
    # the hall on the summit: a few pixels of roof, one lit window
    hall = canvas8(1)
    cy0 = AY
    poly(hall, [(AX - 17, cy0 + 1), (AX - 17, cy0 - 7), (AX - 22, cy0 - 7), (AX - 13, cy0 - 12), (AX, cy0 - 14.5), (AX + 13, cy0 - 12),
                (AX + 22, cy0 - 7), (AX + 17, cy0 - 7), (AX + 17, cy0 + 1)], 255)
    hall = down(hall)
    for i in range(n):
        t = i / max(n - 1, 1); g = 0.82 + 0.30 * ease(t)
        img = sky.copy()
        img = img + (rgb("#C8321E") - img) * (0.50 * g * np.exp(-up / 120.0) * lat)[..., None]
        img = img + (rgb("#F2B36B") - img) * np.clip(0.95 * g * np.exp(-up / 26.0) * lat ** 1.6, 0, 1)[..., None]
        img = img * (1 - m) + mount * m
        img = over(img, "#FFE2B0", 0.55 * g * np.exp(-((d - 1.2) / 1.6) ** 2) * lat ** 2)     # rim light on the ridge
        img = over(img, "#05070C", hall)
        win = np.exp(-(((xx - AX) / 2.2) ** 2 + ((yy - (cy0 - 4.0)) / 1.8) ** 2))
        img = over(img, "#FFD58A", np.clip(win * 1.2, 0, 1))
        img = img + rgb("#F2B36B") * (0.10 * np.exp(-(((xx - AX) / 26) ** 2 + ((yy - (cy0 - 4)) / 20) ** 2)))[..., None]
        yield finish(img, 1400 + i, 0.014, 0.14)


# ---------------------------------------------------------------- s21 洞庭江豚 (light, mid)
def s21(n):
    sag = PROFILES["mid"]; d, s, ang = polar(sag); xx, yy = grid()
    sky = vgrad("#E5E7E2", "#E1E4DF", 0.0, 0.5)
    dd = np.maximum(d, 0)
    skin = ramp(np.clip(dd / 420.0, 0, 1), [(0.0, "#7F8E95"), (0.10, "#6A7A83"), (0.45, "#4C5C66"), (1.0, "#2E3B43")])
    sm = fbm(W, H, 500, 211, 3); fine = fbm(W, H, 3, 212, 1)
    skin = skin * (0.94 + 0.12 * sm + 0.03 * (fine - 0.5))[..., None]
    spec = np.exp(-((dd - 20) / 15.0) ** 2) * np.exp(-((xx - 780) / 520.0) ** 2)                  # wet highlight under the rim
    spec2 = np.exp(-((dd - 64) / 30.0) ** 2) * np.exp(-((xx - 1250) / 300.0) ** 2) * 0.35
    streak = smooth(0.62, 0.9, fbm(W, H, 9, 213, 2, stretch=(0.35, 9.0))) * smooth(10, 60, dd) * np.exp(-dd / 260.0)
    skin = over(skin, "#EEF3F3", np.clip(0.85 * spec + spec2, 0, 1))
    skin = over(skin, "#B9C6CB", 0.35 * streak)
    drops = smooth(0.90, 0.97, fbm(W, H, 7, 214, 2)) * smooth(30, 120, dd)
    skin = over(skin, "#F4F7F6", 0.55 * drops)
    # the water it rises from
    wl = 905 + 16 * np.sin(xx / 170.0 + 1.0) + 9 * np.sin(xx / 61.0)
    tex = fbm(4096, 600, 90, 215, 4, stretch=(8, 1))
    wv = np.clip((yy - wl) / 2.0, 0, 1)
    wt = sample(tex, (xx + 500).astype(np.float32), ((yy - 880) * 2.4).astype(np.float32))
    water = ramp(np.clip(0.5 + 1.1 * (wt - 0.5) + (yy - wl) / 500.0, 0, 1), [(0.0, "#DDE2DF"), (0.5, "#B7C3C3"), (1.0, "#8FA0A4")])
    foam = np.exp(-((yy - wl) / 7.0) ** 2) * (0.6 + 0.8 * wt)
    m = below(sag, 1.1)[..., None]
    for i in range(n):
        t = i / max(n - 1, 1)
        img = sky * (1 - m) + skin * m
        img = over(img, "#DCE6E8", 0.30 * np.exp(-((dd - (26 + 10 * t)) / 9.0) ** 2) * np.exp(-((xx - 780 - 60 * t) / 420.0) ** 2) * (d > 0))
        img = img * (1 - wv[..., None]) + water * wv[..., None]
        img = over(img, "#F6F8F5", np.clip(foam, 0, 1) * 0.9)
        yield finish(img, 2100 + i, 0.011, 0.06)


# ---------------------------------------------------------------- s24 洞庭夜·回到湖上 (dark, flat)
def s24(n):
    sag = PROFILES["flat"]; d = depth(sag); xx, yy = grid()
    sky = vgrad("#06080C", "#161E29", 0.0, 0.53, gamma=1.8)
    up = np.maximum(-d, 0); dd = np.maximum(d, 0)
    lat = np.exp(-((xx - AX) / 980.0) ** 2)
    tex = fbm(4096, 1500, 150, 241, 5, stretch=(7, 1)); tex2 = fbm(4096, 1500, 40, 242, 3, stretch=(9, 1))
    u, v = water_maps(d)
    rng = np.random.default_rng(243)
    ne = 34
    ex = rng.uniform(120, W - 120, ne); ey = rng.uniform(-260, 470, ne); ev = rng.uniform(34, 96, ne)
    es = rng.uniform(0.9, 2.1, ne); eph = rng.uniform(0, 6.283, ne); ecol = rng.uniform(0, 1, ne)
    wm = below(sag, 1.2)[..., None]
    ret = 36                                                                                   # shot frame of the low return note
    for i in range(n):
        tsec = i / FPS
        img = sky.copy()
        img = img + (rgb("#3A1D14") - img) * (0.55 * np.exp(-up / 120.0) * lat)[..., None]
        img = img + (rgb("#F2B36B") - img) * (0.50 * np.exp(-up / 11.0) * lat ** 2)[..., None]
        r1 = sample(tex, u + 14 * tsec, v + 2.5 * tsec); r2 = sample(tex2, u - 26 * tsec, v + 4 * tsec)
        water = flat("#070A0F") * (1 + (0.04 + 0.56 * smooth(8, 480, dd)) * ((r1 - 0.5) * 1.6 + (r2 - 0.5) * 0.8))[..., None]
        refl = np.exp(-dd / 70.0) * smooth(3, 14, dd) * lat ** 2 * (0.45 + 1.1 * np.clip(r2 - 0.25, 0, 1))
        water = water + (rgb("#E9A460") - water) * np.clip(0.42 * refl, 0, 1)[..., None]
        water = water + (rgb("#3A1D14") - water) * np.clip(0.35 * np.exp(-dd / 240.0) * lat, 0, 1)[..., None]
        # one ring opening on the water when the low note returns
        if i >= ret:
            a = (i - ret) / FPS
            rad = 40 + 300 * a; ry = 26 + 8 * a
            q = np.hypot((xx - AX) / rad, (yy - (AY + 54)) / ry)
            ring = (np.exp(-((q - 1.0) / 0.07) ** 2) + 0.5 * np.exp(-((q - 0.62) / 0.07) ** 2) + 0.25 * np.exp(-((q - 0.3) / 0.08) ** 2))
            ring = ring * np.exp(-a / 1.0) * (d > 3) * (0.55 + 0.9 * r2)
            water = water + rgb("#F2C48A") * (0.17 * ring)[..., None]
        img = img * (1 - wm) + water * wm
        img = over(img, "#04060A", 0.90 * smooth(-0.7, 0.7, d) * (1 - smooth(4.0, 12.0, d)) * lat)   # the far shore: a dark hair-line under the afterglow
        # a lamp on the horizon where the sampan was at dawn
        lx = 0.26 * W + 30 + 9.0 * tsec; ly = float(arc_y(lx, sag)) - 2.0
        g = np.exp(-(((xx - lx) / 2.2) ** 2 + ((yy - ly) / 2.0) ** 2))
        img = img + rgb("#FFD79A") * g[..., None]
        img = img + rgb("#F2B36B") * (0.12 * np.exp(-(((xx - lx) / 16) ** 2 + ((yy - ly) / 12) ** 2)))[..., None]
        lr = np.exp(-((xx - lx) / 2.6) ** 2) * np.exp(-np.maximum(yy - ly, 0) / 26.0) * (yy > ly + 2) * (0.5 + r2)
        img = img + rgb("#F2B36B") * (0.5 * lr)[..., None]
        # embers from the firework before it, drifting down and going out before they reach the water
        em = np.zeros((H, W), np.float32); col = np.zeros((H, W, 3), np.float32)
        for j in range(ne):
            y = ey[j] + ev[j] * tsec; x = ex[j] + 14 * np.sin(eph[j] + tsec * 1.3)
            life = np.clip((500 - y) / 160.0, 0, 1) * np.clip((y + 20) / 60.0, 0, 1) * np.clip(1.6 - tsec / 2.2, 0, 1)
            if life <= 0 or y < -6 or y > H:
                continue
            x0, x1 = int(max(x - 14, 0)), int(min(x + 15, W)); y0, y1 = int(max(y - 14, 0)), int(min(y + 15, H))
            if x1 <= x0 or y1 <= y0:
                continue
            gx = np.exp(-(((xx[y0:y1, x0:x1] - x) / es[j]) ** 2 + ((yy[y0:y1, x0:x1] - y) / (es[j] * 1.5)) ** 2))
            tw = 0.7 + 0.3 * np.sin(eph[j] * 3 + tsec * 17)
            c = rgb("#FFC987") * (1 - ecol[j]) + rgb("#E8742A") * ecol[j]
            img[y0:y1, x0:x1] += c * (gx * life * tw)[..., None]
        yield finish(img, 2400 + i, 0.013, 0.16)
