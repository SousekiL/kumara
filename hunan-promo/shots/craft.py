"""Procedural macro / craft / graphic shots. Each generator yields float RGB frames in final coordinates."""
from __future__ import annotations
import numpy as np
import cv2
from .base import *            # noqa: F401,F403
from lib import typeset


# ---------------------------------------------------------------- s05 稻穗·微距 (light, steep)
def _grains(sag, seed=51):
    rng = np.random.default_rng(seed)
    cx, cy, R = arc_circle(sag)
    col = canvas8(3, 0); alpha = canvas8(1, 0)
    a_len, a_wid = 31.0, 13.0
    rows = 17
    for r in range(rows - 1, -1, -1):                       # far (deep) rows first, the contour row last
        dep = a_wid + r * 27.0 if r else a_wid
        rad = R - dep
        span = np.arcsin(min(0.999, (W / 2 + 80) / rad))
        step = (2 * a_len - 7) / rad
        na = int(span / step) + 1
        offs = 0.0 if r % 2 == 0 else 0.5
        for j in range(-na, na + 1):
            a = (j + offs) * step + (rng.uniform(-0.12, 0.12) * step if r else 0.0)
            x = cx + rad * np.sin(a); y = cy - rad * np.cos(a)
            tilt = np.degrees(a) + (rng.uniform(-26, 26) if r else 0.0)
            L = a_len * rng.uniform(0.92, 1.08); Wd = a_wid * rng.uniform(0.9, 1.08) if r else a_wid
            ripe = rng.uniform(0, 1)
            base = (1 - ripe) * np.array([201, 160, 74.0]) + ripe * np.array([222, 186, 96.0])
            base *= (1 - 0.018 * r)
            ell(alpha, x, y, L, Wd, tilt, 255)
            ell(col, x + 1.5, y + 2.5, L, Wd, tilt, tuple(int(v) for v in base * 0.52))                # under-edge
            ell(col, x, y, L - 1.2, Wd - 1.2, tilt, tuple(int(v) for v in base))
            ca, sa = np.cos(np.radians(tilt)), np.sin(np.radians(tilt))
            hx, hy = x + sa * Wd * 0.30, y - ca * Wd * 0.30
            ell(col, hx, hy, L * 0.74, Wd * 0.42, tilt, tuple(int(v) for v in np.minimum(base * 1.16 + 14, 255)))
            ell(col, hx + sa * 1.5, hy - ca * 1.5, L * 0.46, Wd * 0.16, tilt, tuple(int(v) for v in np.minimum(base * 1.3 + 30, 255)))
            pline(col, [(x - ca * L * 0.93, y - sa * L * 0.93), (x + ca * L * 0.93, y + sa * L * 0.93)], tuple(int(v) for v in base * 0.70), 0.8)
            for kk in (-1, 1):                                                                         # husk ribs
                ox, oy = sa * Wd * 0.45 * kk, -ca * Wd * 0.45 * kk
                pline(col, [(x - ca * L * 0.8 + ox, y - sa * L * 0.8 + oy), (x + ca * L * 0.8 + ox, y + sa * L * 0.8 + oy)],
                      tuple(int(v) for v in base * 0.84), 0.6)
    return down(col), down(alpha)


def s05(n):
    sag = PROFILES["steep"]; cx, cy, R = arc_circle(sag); d = depth(sag); xx, yy = grid()
    col, alpha = _grains(sag)
    bg = vgrad("#EFE9D8", "#ECE8D8", 0.0, 0.6)
    bok = fbm(W, H, 520, 53, 2)
    bg = bg + (rgb("#DDE4D4") - bg) * (0.5 * smooth(0.5, 0.8, bok))[..., None]
    fibre = fbm(W, H, 3, 54, 1)
    col = col * (0.95 + 0.10 * fibre)[..., None]
    glint_seed = fbm(W, H, 5, 55, 1)
    for i in range(n):
        t = i / max(n - 1, 1)
        deg = 0.20 * (1 - 2 * ease(t))                               # sway along its own arc: the contour does not move
        c = rot_about(col, cx, cy, deg); a = rot_about(alpha, cx, cy, deg, cv2.BORDER_CONSTANT)
        soft = smooth(150, 520, d)[..., None]
        c = c * (1 - soft) + blur(c, 7.0) * soft
        light = 1.0 + 0.10 * np.exp(-((d - 30) / 60.0) ** 2) - 0.22 * smooth(200, 560, d)
        c = c * light[..., None]
        gl = smooth(0.93, 0.985, rot_about(glint_seed, cx, cy, deg * 3)) * np.exp(-((xx - (700 + 500 * t)) / 380.0) ** 2) * smooth(4, 20, d) * (1 - smooth(120, 300, d))
        c = c + rgb("#FFF8E0") * (0.9 * gl)[..., None]
        under = flat("#7B5C1F") * (0.72 + 0.5 * bok - 0.30 * smooth(120, 560, d))[..., None]      # shadowed grains deeper in the ear
        img = over(bg, under, smooth(9, 17, d)[..., None])
        img = img * (1 - a[..., None]) + c * a[..., None]
        yield finish(img, 500 + i, 0.010, 0.07)


# ---------------------------------------------------------------- s07 湘绣·丝线 (light, mid)
def s07(n):
    sag = PROFILES["mid"]; d, s, ang = polar(sag); xx, yy = grid()
    fx, fy = AX, 1650.0
    rho = np.hypot(xx - fx, fy - yy); phi = np.arctan2(xx - fx, fy - yy)
    dphi = 3.1 / (fy - AY)
    tid0 = np.floor(phi / dphi).astype(np.int64)
    jit = hash01(tid0, np.int64(71))
    layer = np.floor((np.maximum(d, 0) + jit * 44.0) / 84.0).astype(np.int64)                   # long-and-short stitch: staggered rows
    shiftp = hash01(layer, np.int64(72))
    ph = phi / dphi + shiftp
    tid = np.floor(ph).astype(np.int64); fr = ph - tid
    thread = 0.70 + 0.30 * np.sin(np.pi * fr) ** 0.8                                             # each thread is a little cylinder
    tjit = hash01(tid, layer, np.int64(73))
    depthn = np.clip((np.maximum(d, 0) + jit * 44.0) / 520.0, 0, 1)
    base = ramp(depthn, [(0.0, "#E3B95A"), (0.14, "#EBA03C"), (0.32, "#E8742A"), (0.55, "#C8321E"), (0.8, "#9A1F15"), (1.0, "#6E120E")])
    base = base * (0.86 + 0.22 * tjit)[..., None] * thread[..., None]
    ground = paper("#EFE7D6", 74, 0.03, 0.02)
    sheen_g = 0.03 * np.sin((xx + yy) / 240.0)
    ground = ground * (1 + sheen_g)[..., None]
    m = below(sag, 1.0)
    phi_edge = float(np.arctan2(W - fx, fy - float(arc_y(W, sag))))
    needle = canvas8(1)
    for i in range(n):
        t = i / max(n - 1, 1)
        p = 0.10 + (phi_edge + 0.06 - 0.10) * ease(t)                                            # the stitched front sweeps left to right
        done = (phi < p).astype(np.float32) * m
        hl = np.exp(-((np.maximum(d, 0) - (150 + 55 * np.sin(phi * 3.0 + 0.6) + 70 * t)) / 46.0) ** 2)
        hl2 = np.exp(-((np.maximum(d, 0) - (360 + 40 * np.cos(phi * 2.2) - 50 * t)) / 60.0) ** 2) * 0.5
        silk = base * (1 + 0.55 * (hl + hl2) * (0.5 + tjit))[..., None] + rgb("#FFF1D0") * (0.16 * hl * thread)[..., None]
        silk = silk * (1 - 0.35 * np.exp(-((phi - p) / 0.004) ** 2 / 1.0) * 0)[..., None]
        img = ground.copy()
        img = over(img, "#B9AA8E", 0.50 * np.exp(-((d - 1.0) / 1.2) ** 2) * (phi >= p))           # the drawn pattern line still to be sewn
        img = img * (1 - 0.22 * np.exp(-((d + 2.5) / 2.5) ** 2) * (phi < p))[..., None]           # raised silk casts a hair of shadow
        img = img * (1 - done[..., None]) + silk * done[..., None]
        img = over(img, "#F3D27C", 0.9 * np.exp(-((d - 1.8) / 1.5) ** 2) * (phi < p))             # couched gold outline
        # needle + trailing thread at the working edge
        needle[:] = 0
        nx = fx + (fy - AY - 6) * np.tan(min(p, phi_edge * 0.985)); ny = float(arc_y(min(nx, W - 2), sag)) + 26
        tip = (nx - 10, ny + 62); eye = (nx + 34, ny - 118)
        pline(needle, [tip, eye], 255, 2.2)
        nd = down(needle)
        th = canvas8(1)
        pts = [(eye[0] + 6 * np.sin(q * 3.1) + q * 150, eye[1] - 230 * q + 150 * q * q) for q in np.linspace(0, 1, 24)]
        pline(th, pts, 255, 1.4)
        img = over(img, "#C8321E", down(th) * 0.9)
        img = over(img, "#8E949A", nd)
        img = over(img, "#F2F4F5", np.clip(shift(nd, -0.8, -0.4) - 0.35, 0, 1))
        yield finish(img, 700 + i, 0.009, 0.06)


# ---------------------------------------------------------------- s09 帛书地形图·九嶷山 (light, mid)
def _map_layers(sag, seed=91):
    """Ink layers of an original map in the manner of the Mawangdui silk topographic map.
    Returns list of (density map, order 0..1) so the film can draw them on in sequence."""
    rng = np.random.default_rng(seed)
    cx, cy, R = arc_circle(sag)
    out = []

    def on_arc(a, dep):
        r = R - dep
        return cx + r * np.sin(a), cy - r * np.cos(a)

    amax = np.arcsin((W / 2 + 30) / R)
    # the range: one heavy brushed line on the arc itself
    c = canvas8(1)
    aa = np.linspace(-amax, amax, 260)
    for w, dep in ((6.5, 4.5),):
        pline(c, [on_arc(a, dep + 1.2 * np.sin(a * 60)) for a in aa], 255, w)
    out.append((down(c), 0.0))
    # fish-scale ranges nested under the summit
    c = canvas8(1)
    for row, dep in enumerate((34, 64, 96, 130, 166)):
        half = 0.150 - row * 0.020
        pts = []
        for a in np.linspace(-half, half, 400):
            sc = abs(np.sin((a * R) / (40.0 + 5 * row) * np.pi / 2 + row * 0.9))
            pts.append(on_arc(a, dep + 15 * sc * (1 - 0.25 * row / 5)))
        pline(c, pts, 255, 2.2)
    out.append((down(c), 0.15))
    # nine pillars of Jiuyi
    c = canvas8(1)
    for k in range(9):
        a = (k - 4) * 0.0105
        x0, y0 = on_arc(a, 205); x1, y1 = on_arc(a, 262)
        pline(c, [(x0, y0), (x1, y1)], 255, 5.0)
    out.append((down(c), 0.3))
    # rivers: thin at the spring, swelling as they run south
    c = canvas8(1)
    springs = [(-0.26, 60, -0.10), (-0.17, 110, -0.04), (-0.07, 290, -0.02), (0.06, 300, 0.03), (0.16, 100, 0.05), (0.25, 50, 0.12), (-0.02, 420, 0.0)]
    rivers = []
    for a0, dep0, drift in springs:
        a, dep = a0, float(dep0); pts = [on_arc(a, dep)]
        while dep < 640:
            dep += 14; a += drift * 0.012 + rng.normal(0, 0.0028)
            pts.append(on_arc(a, dep))
        rivers.append(pts)
        for q in range(len(pts) - 1):
            wdt = 1.2 + 7.5 * (q / len(pts)) ** 1.3
            pline(c, [pts[q], pts[q + 1]], 255, wdt)
    out.append((down(c), 0.38))
    # county seats (squares) and villages (rings) with their names
    c = canvas8(1)
    labels = [("营浦", -0.215, 250), ("舂陵", 0.205, 215), ("泠道", 0.085, 395), ("南平", -0.105, 415), ("龁道", -0.29, 330), ("桂阳", 0.29, 360)]
    txt = np.zeros((H, W), np.float32)
    for name, a, dep in labels:
        x, y = on_arc(a, dep)
        pline(c, [(x - 31, y - 23), (x + 31, y - 23), (x + 31, y + 23), (x - 31, y + 23)], 255, 2.0, closed=True)
        typeset.place(txt, name, 23, x, y + 8.5, "cjk", 600, 0.02)
    for a, dep in [(-0.24, 150), (-0.13, 200), (0.12, 170), (0.22, 120), (0.02, 470), (-0.19, 470), (0.17, 480), (0.30, 250), (-0.33, 200)]:
        x, y = on_arc(a, dep)
        ell(c, x, y, 9.5, 9.5, 0, 255, 1.6)
    typeset.place(txt, "九疑山", 26, cx + 2, cy - R + 318, "cjk", 700, 0.25)
    out.append((np.maximum(down(c), txt), 0.55))
    return out, rivers


def s09(n):
    sag = PROFILES["mid"]; d, s, ang = polar(sag); xx, yy = grid()
    silk = paper("#CDB98C", 93, 0.06, 0.02)
    crease = np.zeros((H, W), np.float32)
    for x0 in (318, 642, 962, 1284, 1604):                                                       # the silk was folded for two thousand years
        crease += np.exp(-((xx - x0 - 4 * np.sin(yy / 90.0)) / 2.2) ** 2)
    for y0 in (268, 812):
        crease += np.exp(-((yy - y0 - 3 * np.sin(xx / 120.0)) / 2.2) ** 2)
    silk = silk * (1 - 0.10 * np.clip(crease, 0, 1))[..., None]
    loss = smooth(0.80, 0.86, fbm(W, H, 120, 94, 3)) * smooth(0.3, 0.9, fbm(W, H, 600, 95, 2))
    silk = over(silk, "#DCCDA6", 0.6 * loss)
    layers, rivers = _map_layers(sag)
    dry = 0.72 + 0.5 * fbm(W, H, 5, 96, 2)
    ink = rgb("#2A211B")
    m = (d > -9)
    for i in range(n):
        t = i / max(n - 1, 1)
        img = silk.copy()
        for den, start in layers:
            k = np.clip((t * 1.15 + 0.22 - start) / 0.30, 0, 1)
            if k <= 0:
                continue
            # each layer is brushed on from the left
            wipe = smooth(0.0, 0.10, k * 1.12 - (xx / W) * 1.0) if start > 0 else 1.0
            a = np.clip(blur(den, 0.5) * dry * wipe * m, 0, 0.95) * (1 - 0.75 * loss)
            img = img * (1 - a[..., None]) + ink * a[..., None]
        # cinnabar: the tomb-mound mark of Emperor Shun beside the pillars
        cx, cy, R = arc_circle(sag)
        k = np.clip((t - 0.45) / 0.2, 0, 1)
        dot = np.exp(-(((xx - (AX + 86)) / 9.0) ** 2 + ((yy - (cy - R + 236)) / 9.0) ** 2) ** 2)
        img = over(img, "#C8321E", 0.92 * dot * k * dry)
        yield finish(img, 900 + i, 0.012, 0.10)


# ---------------------------------------------------------------- s10 铜官窑·窑火 (dark, mid)
def s10(n):
    sag = PROFILES["mid"]; d, s, ang = polar(sag); xx, yy = grid()
    wall = flat("#120C0A")
    course = np.exp(-(((yy % 46) - 3) / 1.6) ** 2); stag = ((yy // 46) % 2) * 60
    joint = np.exp(-((((xx + stag) % 120) - 3) / 1.6) ** 2)
    wn = fbm(W, H, 80, 101, 4)
    wall = wall * (0.8 + 0.5 * wn)[..., None] * (1 - 0.35 * np.clip(course + joint, 0, 1))[..., None]
    # the arch: a ring of voussoirs
    ring_h = 104.0
    in_ring = smooth(-ring_h - 1, -ring_h + 1, d) * (1 - smooth(-1.0, 1.0, d))
    bi = np.floor((s + 26) / 52.0).astype(np.int64); bf = (s + 26) / 52.0 - bi
    mortar = np.exp(-((bf - 0.0) / 0.035) ** 2) + np.exp(-((bf - 1.0) / 0.035) ** 2)
    bt = hash01(bi, np.int64(102))
    brick = ramp(np.clip(0.25 + 0.5 * bt + 0.4 * (wn - 0.5), 0, 1), [(0, "#1B0F0A"), (0.5, "#2B160D"), (1, "#3D1E10")])
    heat = np.exp(np.minimum(d, 0) / 46.0)                                                        # fire spill on the brick faces: dim, so the mouth stays a silhouette
    brick = brick + (rgb("#9A3A12") - brick) * (0.30 * heat * (0.6 + 0.6 * bt))[..., None]
    brick = brick * (1 - 0.6 * np.clip(mortar, 0, 1) * (1 - 0.5 * heat))[..., None]
    out_glow = np.exp(np.minimum(d + ring_h, 0) / 90.0) * (d < -ring_h)
    wall = wall + rgb("#7A2A0C") * (0.10 * out_glow)[..., None]
    f1 = fbm(4096, 4096, 190, 103, 5, stretch=(0.7, 1.6)); f2 = fbm(4096, 4096, 46, 104, 4, stretch=(0.6, 1.8))
    dd = np.maximum(d, 0)
    inside = np.clip(d / 1.4 + 0.5, 0, 1)[..., None]
    rng = np.random.default_rng(105)
    sp = rng.uniform(0, 1, (90, 4))
    for i in range(n):
        tsec = i / FPS
        wob = 46 * (sample(f1, (xx * 0.7 + 900).astype(np.float32), (yy * 0.7 + 700 * tsec).astype(np.float32)) - 0.5)
        a = sample(f1, (xx + wob + 300).astype(np.float32), (yy + 1150 * tsec).astype(np.float32))
        b = sample(f2, (xx * 1.2 + wob).astype(np.float32), (yy * 1.2 + 1900 * tsec + 500).astype(np.float32))
        heatf = 0.66 + 0.38 * smooth(0, 560, dd) + 0.58 * (a - 0.5) + 0.28 * (b - 0.5)
        fire = ramp(np.clip(heatf, 0, 1.15), [(0.0, "#2A0E06"), (0.30, "#7C230A"), (0.52, "#C84B10"), (0.70, "#EE8427"), (0.88, "#FFD27A"), (1.05, "#FFF3C8")])
        img = wall * (1 - in_ring[..., None]) + brick * in_ring[..., None]
        img = img * (1 - inside) + fire * inside
        for x0, y0, v0, ph in sp:                                                                 # sparks riding the draught
            y = (y0 * 600 + 1080 - (300 + 500 * v0) * (tsec + ph)) % 560 + 560
            x = 200 + x0 * 1520 + 30 * np.sin(ph * 20 + tsec * 6)
            xi, yi = int(x), int(y)
            if 2 < xi < W - 3 and 2 < yi < H - 3 and d[yi, xi] > 6:
                img[yi - 1:yi + 2, xi - 1:xi + 2] += rgb("#FFE3A0") * 0.55
                img[yi - 4:yi + 1, xi] += rgb("#FFB45A") * 0.35
        bloom = blur(np.clip(img - 0.55, 0, 1), 18)
        yield finish(img + 0.55 * bloom, 1000 + i, 0.014, 0.16)


# ---------------------------------------------------------------- s18 土家织锦·西兰卡普 (dark, flat)
_HOOK = [  # one quadrant of a hooked-diamond motif (四十八勾 family), mirrored four ways. 1 red 2 gold 3 teal 4 white
    "000000000001",
    "000000000012",
    "000000000123",
    "000111100230",
    "000100102300",
    "000101123000",
    "000101230000",
    "011112301110",
    "010023001010",
    "000230011010",
    "002300000010",
    "123001111110",
]


def s18(n):
    sag = PROFILES["flat"]; d, s, ang = polar(sag); xx, yy = grid()
    cell = 11.0
    q = np.array([[int(ch) for ch in row] for row in _HOOK], np.int64)
    tile = np.block([[q, q[:, ::-1]], [q[::-1], q[::-1, ::-1]]])                                  # 24 x 24
    field_d = np.maximum(d - 62.0, 0)
    gi = np.floor(s / cell).astype(np.int64); gj = np.floor(field_d / cell).astype(np.int64)
    code = tile[gj % 24, gi % 24]
    big = ((gi // 24) + (gj // 24)) % 2                                                           # alternate the colourway per repeat
    pal_a = np.stack([rgb("#0F0C0B"), rgb("#C8321E"), rgb("#C9A04A"), rgb("#2F6F73"), rgb("#EFE7D6")])
    pal_b = np.stack([rgb("#0F0C0B"), rgb("#C9A04A"), rgb("#C8321E"), rgb("#EFE7D6"), rgb("#2F6F73")])
    colr = np.where(big[..., None] == 0, pal_a[code], pal_b[code])
    # border bands that follow the arc: selvedge, dog-tooth, rule
    saw = (np.abs(((s / 22.0) % 2.0) - 1.0) * 22.0)
    border = flat("#0F0C0B")
    border = over(border, "#C9A04A", ((d > 3) & (d < 11)).astype(np.float32))
    border = over(border, "#C8321E", ((d > 18) & (d < 18 + saw) & (d < 40)).astype(np.float32))
    border = over(border, "#2F6F73", ((d > 44) & (d < 49)).astype(np.float32))
    border = over(border, "#C9A04A", ((d > 53) & (d < 58)).astype(np.float32))
    cloth = np.where((d < 62)[..., None], border, colr)
    fx = (s / cell) % 1.0; fy = (np.maximum(d, 0) / cell) % 1.0
    weave = 0.80 + 0.20 * np.sin(np.pi * fx) ** 0.6 * (0.75 + 0.25 * np.sin(np.pi * fy))
    nz = hash01(gi, gj, np.int64(181))
    cloth = cloth * (weave * (0.92 + 0.16 * nz))[..., None]
    sky = flat("#0A0808")
    m = below(sag, 1.0)[..., None]
    for i in range(n):
        t = i / max(n - 1, 1)
        sheen = 1 + 0.22 * np.exp(-((xx + 0.6 * yy - (500 + 1100 * t)) / 260.0) ** 2)
        img = sky * (1 - m) + cloth * sheen[..., None] * m
        yield finish(img, 1800 + i, 0.012, 0.14)


# ---------------------------------------------------------------- s23 浏阳烟花 (dark, steep)
def s23(n):
    sag = PROFILES["steep"]; cx, cy, R = arc_circle(sag); d = depth(sag); xx, yy = grid()
    rng = np.random.default_rng(231)
    nr = 300
    ang = np.sort(rng.uniform(-0.66, 0.66, nr)); ang[nr // 2] = 0.0
    head = np.where(rng.random(nr) < 0.6, 0.0, rng.uniform(0, 26, nr)); head[nr // 2] = 0.0     # most stars sit exactly on the shell
    tail = rng.uniform(190, 560, nr); tw = rng.uniform(0, 6.283, nr); hot = rng.uniform(0.6, 1.0, nr)
    ni = 130
    ang2 = rng.uniform(-0.75, 0.75, ni); r2 = R - rng.uniform(250, 330, ni); tail2 = rng.uniform(80, 200, ni)
    sky = flat("#06070B")
    smoke = fbm(W, H, 320, 232, 4)
    segs = 14
    for i in range(n):
        t = i / max(n - 1, 1)
        gold = canvas8(1); red = canvas8(1); core = canvas8(1)
        for j in range(nr):
            fl = 0.72 + 0.28 * np.sin(tw[j] + i * 2.4)
            ca, sa = np.sin(ang[j]), np.cos(ang[j])
            r0 = R - 4.0 - head[j]; L = tail[j] * (0.9 + 0.2 * t)                                   # glow included, the visible top of each star is on the arc
            for q in range(segs):
                ra, rb = r0 - L * q / segs, r0 - L * (q + 1) / segs
                k = (1 - q / segs) ** 1.7 * hot[j] * fl
                p0 = (cx + ra * ca, cy - ra * sa); p1 = (cx + rb * ca, cy - rb * sa)
                pline(gold, [p0, p1], int(255 * min(1, k * 1.05)), 1.5 if q < 3 else 1.1)
                if q > 3:
                    pline(red, [p0, p1], int(255 * min(1, (q / segs) * 0.9 * hot[j])), 1.2)
            if fl > 0.55:
                ell(core, cx + r0 * ca, cy - r0 * sa + 1.5, 2.6 * fl, 2.6 * fl, 0, 255)
        for j in range(ni):                                                                       # the pistil: a smaller red heart
            ca, sa = np.sin(ang2[j]), np.cos(ang2[j])
            pline(red, [(cx + r2[j] * ca, cy - r2[j] * sa), (cx + (r2[j] - tail2[j]) * ca, cy - (r2[j] - tail2[j]) * sa)], 200, 1.3)
        g, r_, c = down(gold), down(red), down(core)
        glit = (rng.random((H, W)) > 0.9975).astype(np.float32) * smooth(20, 500, d) * (d > 0) * blur(g, 9) * 9
        img = sky + rgb("#2A1410") * (0.30 * smooth(0, 500, d) * (0.5 + smoke))[..., None]
        img = img + rgb("#C8321E") * (0.75 * r_)[..., None] + rgb("#F2B36B") * (1.0 * g)[..., None] + rgb("#FFF2CF") * (1.2 * c + glit)[..., None]
        lay = rgb("#F2B36B") * g[..., None] + rgb("#FFF2CF") * c[..., None] + rgb("#C8321E") * (0.6 * r_)[..., None]
        img = img + 1.5 * blur(lay, 5) + 1.3 * blur(lay, 26)
        yield finish(img, 2300 + i, 0.014, 0.16)
