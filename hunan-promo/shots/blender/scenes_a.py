"""Blender shots built on a sphere / ellipsoid facing the camera (archetype A: the silhouette is the arc)."""
from __future__ import annotations
import math, os
import numpy as np
import bpy
from mathutils import Vector, Quaternion
from bl_common import *        # noqa: F401,F403


def _paint_map(name, draw, size=(4096, 2304)):
    """A flat painting in frame coordinates, projected straight onto the cap from the camera (object X/Z)."""
    import cv2
    w, h = size
    img = draw(w, h)                       # float RGB (h, w, 3), frame-aligned: x right, y down
    return image_from_array(name, img)                  # file row 0 is the top of the frame, which is v = 1


def _front_projected(nt, img, r):
    """Texture lookup by object X,Z so the 2-D painting lands undistorted on the camera-facing cap."""
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); comb = nt.nodes.new("ShaderNodeCombineXYZ")
    mp = nt.nodes.new("ShaderNodeMapping"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.extension = "EXTEND"; t.interpolation = "Cubic"
    nt.links.new(tc.outputs["Object"], sep.inputs[0]); nt.links.new(sep.outputs["X"], comb.inputs["X"]); nt.links.new(sep.outputs["Z"], comb.inputs["Y"])
    nt.links.new(comb.outputs[0], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], t.inputs["Vector"])
    # frame spans x: +-10.24, z: +-5.76 around the world origin; the object origin sits r below the crest
    mp.inputs["Scale"].default_value = (1 / 20.48, 1 / 11.52, 1.0)
    mp.inputs["Location"].default_value = (0.5, 0.5 + (ZC - r) / 11.52, 0.0)
    return t


# ---------------------------------------------------------------- s17 橘子洲·橘 (light, steep)
def s17():
    reset(samples=64, bg="#DDE7E3", ambient=0.42, ambient_col="#FFF6EA")
    r = R_STEEP
    ob = cap_sphere("orange", r, math.radians(90), rings=220, segs=720); ob.location = (0, 0, ZC - r)
    m, nt, b = principled("peel", Roughness=0.40, Coat_Weight=0.28, Coat_Roughness=0.16, Subsurface_Weight=0.18, Subsurface_Scale=0.4)
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.08)
    big = noise(nt, 0.12, 3, 0.55)
    nt.links.new(ramp(nt, big.outputs["Fac"], [(0.30, "#D95E0C"), (0.55, "#E9761A"), (0.78, "#F29A2E")]), b.inputs["Base Color"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 4.6; vor.feature = "F1"
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    pit = nt.nodes.new("ShaderNodeMapRange"); pit.inputs[1].default_value = 0.0; pit.inputs[2].default_value = 0.11
    pit.interpolation_type = "SMOOTHSTEP"; nt.links.new(vor.outputs["Distance"], pit.inputs[0])
    n1 = bump(nt, pit.outputs[0], strength=1.0, distance=0.10)
    fine = noise(nt, 9.0, 3, 0.6)
    n2 = bump(nt, fine.outputs["Fac"], strength=0.35, distance=0.04, normal_in=n1)
    lump = noise(nt, 0.5, 2, 0.5)
    n3 = bump(nt, lump.outputs["Fac"], strength=0.5, distance=0.25, normal_in=n2)
    nt.links.new(n3, b.inputs["Normal"])
    ob.data.materials.append(m)
    area("key", (-26, -34, 30), (0, 0, ZC - 3), (20, 14), 19000, "#FFF4E2")
    area("rim", (30, 6, 22), (0, 0, ZC - 2), (8, 30), 5200, "#FFE2B8")
    area("fill", (8, -40, -18), (0, 0, ZC - 6), (40, 20), 1500, "#E6F0FF")
    return [render_to("s17", 0)]


# ---------------------------------------------------------------- s11 醴陵·釉下五彩 (light, steep)
def _camellia(w, h):
    """Original underglaze-style flower spray, painted in frame coordinates under the steep arc."""
    import cv2
    rng = np.random.default_rng(1111)
    img = np.ones((h, w, 3), np.float32)
    k = w / 2048.0

    def wash(pts, col, alpha, blur_px):
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 255, cv2.LINE_AA)
        mf = cv2.GaussianBlur(m, (0, 0), blur_px * k).astype(np.float32) / 255.0
        edge = np.clip(cv2.GaussianBlur(m, (0, 0), 1.5 * k).astype(np.float32) / 255.0 - mf, 0, 1)      # pigment pools at the rim of a wash
        a = np.clip(mf * alpha + edge * alpha * 0.9, 0, 1)[..., None]
        nonlocal img
        img = img * (1 - a) + np.asarray(col, np.float32) * a

    def petal(cx, cy, ang, L, Wd, col, alpha=0.6):
        t = np.linspace(0, 2 * np.pi, 60)
        px = L * 0.5 * (1 - np.cos(t)) * 0.5 * 2; py = Wd * np.sin(t) * (0.55 + 0.45 * np.sin(t / 2))
        ca, sa = np.cos(ang), np.sin(ang)
        pts = np.stack([cx + (px * ca - py * sa), cy + (px * sa + py * ca)], 1)
        wash(pts, col, alpha, 9)

    def leaf(cx, cy, ang, L, Wd, col):
        t = np.linspace(0, np.pi, 30)
        up = np.stack([L * t / np.pi, Wd * np.sin(t) ** 0.8], 1); dn = np.stack([L * t[::-1] / np.pi, -Wd * np.sin(t[::-1]) ** 0.8], 1)
        p = np.vstack([up, dn]); ca, sa = np.cos(ang), np.sin(ang)
        pts = np.stack([cx + p[:, 0] * ca - p[:, 1] * sa, cy + p[:, 0] * sa + p[:, 1] * ca], 1)
        wash(pts, col, 0.62, 5)
        cv2.line(img, (int(cx), int(cy)), (int(cx + L * ca), int(cy + L * sa)), tuple(float(v) * 0.75 for v in col), max(1, int(2 * k)), cv2.LINE_AA)

    pink, deep, rose = (0.93, 0.56, 0.62), (0.80, 0.33, 0.44), (0.97, 0.78, 0.80)
    g1, g2, g3 = (0.44, 0.62, 0.48), (0.30, 0.50, 0.40), (0.60, 0.74, 0.58)
    blue = (0.42, 0.52, 0.66)
    # branch sweeping up from lower left
    br = [(w * 0.02, h * 0.99), (w * 0.14, h * 0.90), (w * 0.27, h * 0.80), (w * 0.40, h * 0.735), (w * 0.52, h * 0.70), (w * 0.64, h * 0.705), (w * 0.76, h * 0.74)]
    for i in range(len(br) - 1):
        cv2.line(img, tuple(int(v) for v in br[i]), tuple(int(v) for v in br[i + 1]), (0.36, 0.33, 0.36), int((16 - 2 * i) * k), cv2.LINE_AA)
    img = cv2.GaussianBlur(img, (0, 0), 2.0 * k)
    for (fx, fy, sc_, n_pet) in [(0.36, 0.69, 1.25, 9), (0.60, 0.665, 1.0, 8), (0.80, 0.76, 0.85, 7), (0.17, 0.86, 0.9, 7)]:
        cx, cy = w * fx, h * fy
        for j in range(n_pet):
            ang = 2 * np.pi * j / n_pet + rng.uniform(-0.2, 0.2)
            petal(cx, cy, ang, 150 * k * sc_ * rng.uniform(0.9, 1.1), 62 * k * sc_, rose, 0.55)
        for j in range(n_pet - 2):
            ang = 2 * np.pi * (j + 0.5) / (n_pet - 2) + rng.uniform(-0.2, 0.2)
            petal(cx, cy, ang, 105 * k * sc_, 48 * k * sc_, pink, 0.6)
        for j in range(5):
            petal(cx, cy, 2 * np.pi * j / 5 + 0.3, 58 * k * sc_, 30 * k * sc_, deep, 0.62)
        for j in range(26):
            a = rng.uniform(0, 2 * np.pi); rr = rng.uniform(4, 24) * k * sc_
            cv2.circle(img, (int(cx + rr * np.cos(a)), int(cy + rr * np.sin(a))), max(1, int(3.2 * k)), (0.86, 0.70, 0.30), -1, cv2.LINE_AA)
    for (fx, fy, ang, L, Wd, col) in [(0.27, 0.80, -2.3, 210, 60, g1), (0.30, 0.79, 2.5, 190, 54, g2), (0.46, 0.725, -1.35, 180, 50, g3), (0.50, 0.705, 1.2, 230, 62, g2),
                                      (0.67, 0.715, -1.2, 170, 46, g1), (0.70, 0.725, 0.9, 210, 56, g2), (0.10, 0.93, -1.9, 170, 50, g3), (0.86, 0.80, 0.5, 200, 52, g1),
                                      (0.56, 0.70, 2.2, 150, 40, g3), (0.22, 0.84, 1.6, 150, 44, g1)]:
        leaf(w * fx, h * fy, ang, L * k, Wd * k, col)
    for (fx, fy, s_) in [(0.47, 0.62, 1.0), (0.72, 0.64, 0.8), (0.90, 0.70, 0.9)]:                     # buds
        petal(w * fx, h * fy, -1.4, 70 * k * s_, 30 * k * s_, deep, 0.6); leaf(w * fx - 6 * k, h * fy + 14 * k, -1.5, 46 * k, 16 * k, g2)
    # a thin cobalt band low on the shoulder
    img = cv2.GaussianBlur(img, (0, 0), 0.9 * k)
    return np.clip(img, 0, 1)


def s11():
    reset(samples=64, bg="#E4E7E2", ambient=0.30, ambient_col="#F4F6F4")
    r = R_STEEP
    ob = cap_sphere("vase", r, math.radians(90), rings=220, segs=720); ob.location = (0, 0, ZC - r)
    img = _paint_map("s11_underglaze", _camellia)
    m, nt, b = principled("porcelain", Roughness=0.06, Coat_Weight=1.0, Coat_Roughness=0.03, Subsurface_Weight=0.15, Subsurface_Scale=0.3)
    t = _front_projected(nt, img, r)
    mul = nt.nodes.new("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = 1.0
    mul.inputs[1].default_value = lin("#F6F5EF"); nt.links.new(t.outputs["Color"], mul.inputs[2]); nt.links.new(mul.outputs[0], b.inputs["Base Color"])
    ob.data.materials.append(m)
    card("softbox", (-20, -46, 30), (-3, 0, ZC - 2.5), (44, 30), 7.0, "#FFFFFF", 1.4)
    card("strip", (30, -30, 6), (4, 0, ZC - 4), (10, 50), 5.0, "#FFF8EE", 1.2)
    card("top", (0, -6, 44), (0, -10, ZC - 4), (70, 44), 4.0, "#F2F7FF", 1.5)
    area("front", (0, -60, 6), (0, 0, ZC - 3), (40, 24), 5000, "#FFFFFF").visible_glossy = False
    return [render_to("s11", 0)]


# ---------------------------------------------------------------- s15 株洲·高铁车头 (light, steep)
def _livery(w, h):
    """Windshield, stripe and lamp mask for the nose, in frame coordinates. R = red stripe, G = glass, B = lamps."""
    import cv2
    m = np.zeros((h, w, 3), np.uint8); k = w / 2048.0
    cx = w / 2; top = (1152 / 2 - ZC * 100) * k * 0  # unused
    crest_y = (576 + 5.4) * k
    # windshield: a wide visor under the crown
    t = np.linspace(-1, 1, 80)
    upper = np.stack([cx + 430 * k * t, crest_y + (118 + 54 * t ** 2) * k], 1)
    lower = np.stack([cx + 520 * k * t[::-1], crest_y + (268 + 96 * t[::-1] ** 2 - 22 * (1 - t[::-1] ** 2)) * k], 1)
    cv2.fillPoly(m, [np.vstack([upper, lower]).astype(np.int32)], (0, 255, 0), cv2.LINE_AA)
    # stripe: one long ribbon sweeping round the nose under the glass
    u = np.linspace(-1, 1, 160)
    c1 = np.stack([cx + 1040 * k * u, crest_y + (352 + 230 * u ** 2) * k], 1)
    c2 = np.stack([cx + 1040 * k * u[::-1], crest_y + (398 + 276 * u[::-1] ** 2) * k], 1)
    cv2.fillPoly(m, [np.vstack([c1, c2]).astype(np.int32)], (255, 0, 0), cv2.LINE_AA)
    for sgn in (-1, 1):                                                                              # lamp slits
        p = np.array([[cx + sgn * 520 * k, crest_y + 470 * k], [cx + sgn * 760 * k, crest_y + 548 * k], [cx + sgn * 750 * k, crest_y + 572 * k], [cx + sgn * 512 * k, crest_y + 500 * k]], np.int32)
        cv2.fillPoly(m, [p], (0, 0, 255), cv2.LINE_AA)
    # panel seam down the centre
    return cv2.GaussianBlur(m, (0, 0), 0.8 * k).astype(np.float32) / 255.0


def s15():
    reset(samples=64, bg="#E9EAE8", ambient=0.32, ambient_col="#F4F5F6")
    A, C = 13.0, 13.0 ** 2 / R_STEEP                                    # ellipse whose crown has the steep arc's curvature
    ob = cap_sphere("nose", 1.0, math.radians(90), rings=220, segs=720, x_scale=A, y_squash=30.0, z_scale=C); ob.location = (0, 0, ZC - C)
    img = image_from_array("s15_livery", _livery(4096, 2304), "Non-Color")
    m, nt, b = principled("paint", Roughness=0.16, Coat_Weight=1.0, Coat_Roughness=0.04, Metallic=0.0)
    t = _front_projected(nt, img, C)
    sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(t.outputs["Color"], sep.inputs[0])
    mix1 = nt.nodes.new("ShaderNodeMixRGB"); mix1.inputs[1].default_value = lin("#F7F8F8"); mix1.inputs[2].default_value = lin("#C8321E"); nt.links.new(sep.outputs[0], mix1.inputs[0])
    mix2 = nt.nodes.new("ShaderNodeMixRGB"); mix2.inputs[2].default_value = lin("#0B0E11"); nt.links.new(mix1.outputs[0], mix2.inputs[1]); nt.links.new(sep.outputs[1], mix2.inputs[0])
    nt.links.new(mix2.outputs[0], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = lin("#FFF6DC"); nt.links.new(sep.outputs[2], b.inputs["Emission Strength"])
    rg = nt.nodes.new("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.16; rg.inputs[4].default_value = 0.02; nt.links.new(sep.outputs[1], rg.inputs[0]); nt.links.new(rg.outputs[0], b.inputs["Roughness"])
    ob.data.materials.append(m)
    card("sweep", (-10, -50, 30), (-2, 0, ZC - 3), (70, 16), 6.0, "#FFFFFF", 1.3)      # one long soft reflection across the nose
    area("sky", (0, -30, 44), (0, 0, ZC - 2), (60, 30), 12000, "#FFFFFF")
    area("left", (-34, -36, 6), (-3, 0, ZC - 4), (6, 40), 7000, "#F2F8FF")
    area("right", (34, -30, 10), (3, 0, ZC - 4), (6, 40), 4000, "#FFF6EA")
    return [render_to("s15", 0)]


CHILI_R = 0.40


# ---------------------------------------------------------------- s06 辣椒·晒秋 (dark, steep)
def _chili_mesh(seed=0):
    """One dried chilli lying along X: it droops to hug the heap (-Z) and curls sideways (Y), so nothing spikes off the limb."""
    rng = np.random.default_rng(seed)
    segs, sides = 44, 20
    L = 4.6; curl = rng.uniform(-1.1, 1.1); droop = rng.uniform(0.16, 0.30)
    t = np.linspace(0, 1, segs); q = (t - 0.5) * 2
    cx = L * (t - 0.5); cy = curl * 0.45 * q ** 2 + 0.12 * curl * q ** 3; cz = -droop * q ** 2
    rad = CHILI_R * (1 - t ** 1.9) ** 0.62 * (0.80 + 0.20 * np.sin(np.pi * np.minimum(t * 2.2, 1.0)) ** 0.5) / 0.92 + 0.008
    rad[0] *= 0.6
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    verts = []
    for i in range(segs):
        for a in ang:
            verts.append((cx[i], cy[i] + rad[i] * np.cos(a), cz[i] + rad[i] * np.sin(a)))
    faces = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(segs - 1) for j in range(sides)]
    n0 = len(verts)
    # calyx + stem (second material): a small cap, then a thin dry stalk that keeps to the tangent plane
    st = np.linspace(0, 1, 9); dy = (cy[1] - cy[0]) / (cx[1] - cx[0])
    for i, s_ in enumerate(st):
        rr = 0.62 * CHILI_R * (1 - s_) ** 5 + 0.05
        for a in ang:
            verts.append((cx[0] - 0.05 - 0.80 * s_, cy[0] - dy * 0.80 * s_ + 0.12 * curl * s_ ** 2 + rr * np.cos(a), cz[0] - 0.06 * s_ + rr * np.sin(a)))
    faces2 = [(n0 + i * sides + j, n0 + i * sides + (j + 1) % sides, n0 + (i + 1) * sides + (j + 1) % sides, n0 + (i + 1) * sides + j) for i in range(len(st) - 1) for j in range(sides)]
    me = bpy.data.meshes.new(f"chili{seed}"); me.from_pydata(verts, [], faces + faces2); me.update()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return me, len(faces)


def s06(passes=("a", "b")):
    reset(samples=80, bg="#0D0A09", ambient=0.04, ambient_col="#FFB080")
    r = R_STEEP
    core = cap_sphere("core", r - 1.25, math.radians(90), rings=120, segs=360); core.location = (0, 0, ZC - r)
    mc, ntc, bc = principled("core", Base_Color="#3A0906", Roughness=0.7); core.data.materials.append(mc)
    skin, nt, b = principled("skin", Roughness=0.32, Coat_Weight=0.4, Coat_Roughness=0.16, Subsurface_Weight=0.2, Subsurface_Scale=0.08)
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.2, 0.1)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    nt.links.new(ramp(nt, oi.outputs["Random"], [(0.0, "#6E0C08"), (0.35, "#A8160E"), (0.7, "#C8321E"), (0.93, "#E0482A"), (1.0, "#F06A3A")]), b.inputs["Base Color"])
    wr = noise(nt, 1.6, 3, 0.5, distortion=1.5); nt.links.new(bump(nt, wr.outputs["Fac"], 0.35, 0.06), b.inputs["Normal"])
    stem, nts, bs = principled("stem", Base_Color="#4A4420", Roughness=0.7)
    meshes = []
    for sd in range(6):
        me, nf = _chili_mesh(sd); me.materials.append(skin); me.materials.append(stem)
        idx = [0] * nf + [1] * (len(me.polygons) - nf); me.polygons.foreach_set("material_index", idx)
        meshes.append(me)
    rng = np.random.default_rng(606)
    centre = Vector((0, 0, ZC - r))
    n = 0
    def put(nrm, rad, spin, s_):
        nonlocal n
        o = bpy.data.objects.new(f"c{n}", meshes[rng.integers(0, len(meshes))]); n += 1
        add(o)
        o.rotation_mode = "QUATERNION"
        o.rotation_quaternion = nrm.to_track_quat("Z", "Y") @ Quaternion((0, 0, 1), spin) @ Quaternion((0, 1, 0), rng.uniform(-0.04, 0.04))
        o.location = centre + nrm * rad; o.scale = (s_, s_, s_)

    def normal(az, el):
        return Vector((math.sin(az) * math.cos(el), -math.sin(el), math.cos(az) * math.cos(el)))

    for layer, (depth, count) in enumerate(((2.3 * CHILI_R, 520), (1.0 * CHILI_R, 420))):
        for _ in range(count):
            # only the part of the sphere the frame can see: near the top limb, facing the camera
            az = rng.uniform(-0.72, 0.72)                    # around the view axis, 0 = straight up
            el = math.asin(rng.uniform(math.sin(-0.10), math.sin(0.95)))   # from just behind the limb down to the frame bottom
            s_ = rng.uniform(0.85, 1.15)
            put(normal(az, el), r - depth * s_ - rng.uniform(0.0, 0.08), rng.uniform(0, 2 * math.pi), s_)
    for row, el in enumerate((-0.045, 0.0, 0.045)):           # the limb itself: chillies lying along the horizon keep it a clean arc
        for k in range(15):
            az = -0.76 + 1.52 * (k + 0.33 * row + rng.uniform(-0.15, 0.15)) / 15
            nrm = normal(az, el)
            east = Vector((math.cos(az), 0, -math.sin(az)))                      # along the limb
            x_axis = nrm.to_track_quat("Z", "Y") @ Vector((1, 0, 0))
            y_axis = nrm.to_track_quat("Z", "Y") @ Vector((0, 1, 0))
            spin = math.atan2(east.dot(y_axis), east.dot(x_axis)) + (math.pi if rng.random() < 0.5 else 0.0) + rng.uniform(-0.22, 0.22)
            put(nrm, r - CHILI_R - 0.02, spin, 1.0)
    key = area("key", (-28, -30, 26), (0, 0, ZC - 3), (24, 16), 0, "#FFE0B8")
    swp = area("sweep", (30, -26, 22), (0, 0, ZC - 3), (10, 26), 0, "#FFD0A0")
    area("fill", (0, -50, -10), (0, 0, ZC - 5), (40, 14), 900, "#FFB088")
    outs = []
    for i, tag in enumerate(passes):                          # two lighting passes; make_lightmix blends them into the sweep
        key.data.energy = 17000 if tag == "a" else 0.0
        swp.data.energy = 0.0 if tag == "a" else 17000
        out = (RAW / "s06_passes") if not os.environ.get("BL_DRAFT") else (ROOT / "qa" / "blender_draft" / "s06"); out.mkdir(parents=True, exist_ok=True)
        bpy.context.scene.render.filepath = str(out / f"{tag}.png"); bpy.ops.render.render(write_still=True); outs.append(out / f"{tag}.png")
    return outs
