"""Blender shots built on a round object seen from a low angle (archetype B: the far rim is the arc),
plus the cutterhead, a disc seen face-on."""
from __future__ import annotations
import math
import numpy as np
import bpy
from mathutils import Vector, Quaternion
from bl_common import *        # noqa: F401,F403

ELEV = math.degrees(math.asin(15.0 / R_MID))          # 30.85 deg: a radius-15 rim then has the mid arc's curvature
SE, CE = math.sin(math.radians(ELEV)), math.cos(math.radians(ELEV))


def crest_centre(profile):
    """World z for the object's centre so that the highest point of its far rim lands on the crest."""
    return ZC - max(r * SE + z * CE for r, z in profile)


def mirror_light(name, centre_z, size, energy, colour="#FFFFFF", offset=(0, 0), dist=52.0, local_y=10.0):
    """A softbox placed where a flat, tilted, glossy top reflects it into the orthographic camera."""
    n = Vector((0, -SE, CE)); d = Vector((0, 1, 0)); refl = d - 2 * d.dot(n) * n
    foot = Vector((0, local_y * CE, centre_z + local_y * SE))
    loc = foot + refl * dist + Vector((offset[0], 0, offset[1]))
    return area(name, tuple(loc), tuple(foot + Vector((offset[0] * 0.2, 0, 0))), size, energy, colour)


# ---------------------------------------------------------------- s08 马王堆·云纹漆盘 (dark, mid)
def _lacquer_texture(n=4096):
    import cv2
    rng = np.random.default_rng(808)
    img = np.zeros((n, n, 3), np.uint8); img[:] = (16, 12, 11)
    red, grey = (200, 50, 30), (142, 154, 130)
    c = n / 2; u = n / 2 / 15.05                                  # px per dish unit

    def ring(r, wdt, col):
        cv2.circle(img, (int(c), int(c)), int(r * u), col, max(1, int(wdt * u)), cv2.LINE_AA)

    def stroke(pts, w0, w1, col):
        pts = np.asarray(pts)
        for i in range(len(pts) - 1):
            w_ = w0 + (w1 - w0) * i / (len(pts) - 1)
            cv2.line(img, (int(pts[i][0]), int(pts[i][1])), (int(pts[i + 1][0]), int(pts[i + 1][1])), col, max(1, int(w_ * u)), cv2.LINE_AA)

    def scroll(rad, ang, s, col, flip=1):
        """One cloud scroll: a curling head, a long swept tail, two barbs and three seeds."""
        ox, oy = c + rad * u * math.sin(ang), c - rad * u * math.cos(ang)
        ca, sa = math.cos(ang), math.sin(ang)

        def T(x, y):                                               # local (tangent, radial) -> texture px
            x *= flip
            return (ox + (x * ca - y * sa) * s * u, oy + (x * sa + y * ca) * s * u)
        th = np.linspace(0, 3.6 * np.pi, 90)
        rr = 0.07 * np.exp(0.235 * th)
        stroke([T(-0.55 + rr[i] * math.cos(th[i]), rr[i] * math.sin(th[i])) for i in range(len(th))], 0.035 * s, 0.13 * s, col)
        t2 = np.linspace(0, 1, 50)
        stroke([T(0.42 + 1.9 * t, 0.50 - 1.35 * t ** 0.8 + 0.55 * math.sin(t * 3.3)) for t in t2], 0.13 * s, 0.02 * s, col)
        stroke([T(0.9 + 0.8 * t, -0.15 - 0.75 * t ** 1.4) for t in t2[:26]], 0.07 * s, 0.015 * s, col)
        stroke([T(1.5 + 0.5 * t, 0.42 + 0.55 * t ** 1.3) for t in t2[:22]], 0.06 * s, 0.015 * s, col)
        for dx, dy in ((0.05, -0.95), (0.40, -1.10), (-0.30, -0.88)):
            p = T(dx, dy); cv2.circle(img, (int(p[0]), int(p[1])), max(1, int(0.055 * s * u)), col, -1, cv2.LINE_AA)
        for k in range(5):                                         # hair lines combed off the tail
            stroke([T(1.0 + 0.22 * k + 0.5 * t, 0.9 - 0.12 * k + 0.5 * t) for t in t2[:14]], 0.018 * s, 0.006 * s, col)

    for r_, w_ in ((11.75, 0.10), (11.35, 0.045), (4.0, 0.08), (3.6, 0.04), (7.45, 0.035)):
        ring(r_, w_, red)
    for i in range(12):
        scroll(9.45, 2 * np.pi * i / 12, 1.02, red if i % 2 == 0 else grey, 1 if i % 2 == 0 else -1)
    for i in range(10):
        scroll(5.65, 2 * np.pi * (i + 0.5) / 10, 0.78, grey if i % 2 == 0 else red, -1)
    for i in range(4):
        scroll(1.6, 2 * np.pi * i / 4, 0.8, red)
    # cavetto: a red ground with a running black wave
    ring(13.25, 2.3, red)
    for i in range(96):
        a = 2 * np.pi * i / 96
        p0 = (c + 12.45 * u * math.sin(a), c - 12.45 * u * math.cos(a)); p1 = (c + 14.0 * u * math.sin(a + 0.045), c - 14.0 * u * math.cos(a + 0.045))
        cv2.line(img, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), (16, 12, 11), max(1, int(0.07 * u)), cv2.LINE_AA)
        q = (c + 13.3 * u * math.sin(a + 0.033), c - 13.3 * u * math.cos(a + 0.033))
        cv2.circle(img, (int(q[0]), int(q[1])), max(1, int(0.09 * u)), (16, 12, 11), -1, cv2.LINE_AA)
    ring(14.72, 0.5, (16, 12, 11)); ring(14.95, 0.16, red)
    return img


def s08(frames=18, spin_total=4.6):
    reset(samples=56, bg="#0E0B0A", ambient=0.05, ambient_col="#FFE8D0")
    prof = [(0, 0), (11.8, 0), (12.6, 0.08), (13.6, 0.45), (14.5, 0.95), (14.9, 1.05), (15.0, 1.0), (14.95, 0.85), (14.2, 0.1), (13.0, -0.35), (0, -0.35)]
    dish = revolve("dish", prof, segs=512); uv_from_xy(dish, 15.05)
    cz = crest_centre(prof)
    img = image_from_array("s08_lacquer", _lacquer_texture())
    m, nt, b = principled("lacquer", Roughness=0.13, Coat_Weight=1.0, Coat_Roughness=0.04)
    t = tex_node(nt, img); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    wear = noise(nt, 2.2, 5, 0.6)
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.09; rr.inputs[4].default_value = 0.22
    nt.links.new(wear.outputs["Fac"], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    dish.data.materials.append(m)
    n = Vector((0, -SE, CE)); d = Vector((0, 1, 0)); refl = d - 2 * d.dot(n) * n; foot = Vector((0, 9.5 * CE, cz + 9.5 * SE))
    card("sheen", tuple(foot + refl * 60 + Vector((-7.0, 0, 0))), tuple(foot), (26, 46), 3.2, "#FFF0DC", 1.8)   # mirrored softly in the well
    area("rim", (-30, -20, 16), (0, 0, ZC - 1), (8, 30), 4200, "#FFE9D2")
    area("kick", (28, -34, 2), (4, 0, ZC - 3), (10, 20), 1300, "#FFD2B0")
    area("top", (0, 10, 50), (0, 6, ZC - 2), (30, 30), 2600, "#FFF4E6")
    outs = []
    for i in range(n_frames(frames)):
        tilt_flat(dish, ELEV, spin_deg=-spin_total * i / max(frames - 1, 1), centre_z=cz)
        outs.append(render_to("s08", i))
    return outs


# ---------------------------------------------------------------- s12 苗银·项圈 (dark, mid)
def _ring(name, rho, a, twist=0.0, lobes=0, depth=0.0, segs=720, sides=40):
    al = np.linspace(0, 2 * np.pi, segs, endpoint=False)[:, None]; ps = np.linspace(0, 2 * np.pi, sides, endpoint=False)[None, :]
    rad = a * (1 + depth * np.cos(lobes * (ps - twist * al))) if lobes else a * np.ones_like(al * ps)
    rr = rho + rad * np.cos(ps)
    verts = np.stack([rr * np.sin(al), rr * np.cos(al), rad * np.sin(ps) * np.ones_like(al)], -1).reshape(-1, 3)
    faces = [(i * sides + j, i * sides + (j + 1) % sides, ((i + 1) % segs) * sides + (j + 1) % sides, ((i + 1) % segs) * sides + j) for i in range(segs) for j in range(sides)]
    return mesh_obj(name, verts, faces)


def s12():
    reset(samples=64, bg="#0B0B0D", ambient=0.10, ambient_col="#C8D4E6")
    specs = [(14.35, 0.62, 0, 0, 0.0), (12.78, 0.50, 34, 3, 0.20), (11.42, 0.46, 0, 0, 0.0), (10.10, 0.40, -40, 3, 0.22), (8.92, 0.34, 0, 0, 0.0), (7.9, 0.28, 46, 2, 0.25), (7.05, 0.24, 0, 0, 0.0)]
    cz = ZC - (specs[0][0] * SE + specs[0][1])
    m, nt, b = principled("silver", Base_Color=(0.92, 0.92, 0.94, 1), Metallic=1.0, Roughness=0.17)
    ham = noise(nt, 3.0, 3, 0.55); fine = noise(nt, 60.0, 2, 0.5)
    n1 = bump(nt, ham.outputs["Fac"], 0.10, 0.05); nt.links.new(bump(nt, fine.outputs["Fac"], 0.05, 0.01, n1), b.inputs["Normal"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.10; rr.inputs[4].default_value = 0.30
    tar = noise(nt, 1.1, 4, 0.6); nt.links.new(tar.outputs["Fac"], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    for i, (rho, a, tw, lobes, dep) in enumerate(specs):
        o = _ring(f"ring{i}", rho, a, tw, lobes, dep); o.data.materials.append(m)
        tilt_flat(o, ELEV, 0.0, cz); o.location.y = 0.0
        # each inner ring sits a little lower, the way a set of torques stacks on the collarbone
        drop = 0.16 * i
        o.location = (0, drop * SE * 0, cz - drop * CE * 0.0)
    n = Vector((0, -SE, CE)); d = Vector((0, 1, 0)); refl = d - 2 * d.dot(n) * n; foot = Vector((0, 11.5 * CE, cz + 11.5 * SE))
    card("top", tuple(foot + refl * 55 + Vector((-5, 0, 0))), tuple(foot), (60, 30), 2.2, "#FFFFFF", 1.2)
    area("left", (-34, -26, 14), (-2, 0, ZC - 2), (5, 34), 6500, "#DDE8FF")
    area("right", (32, -8, 20), (2, 0, ZC - 2), (6, 30), 4200, "#FFF0DC")
    area("under", (0, -46, -16), (0, 0, ZC - 4), (40, 6), 1400, "#BFD0E8")
    return [render_to("s12", 0)]


# ---------------------------------------------------------------- s19 湘莲·荷叶露珠 (light, mid)
def _leaf_texture(n=4096):
    import cv2
    rng = np.random.default_rng(1919)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); c = n / 2
    rad = np.hypot(xx - c, yy - c) / c
    base = np.zeros((n, n, 3), np.float32)
    g1, g2 = np.array([0.13, 0.36, 0.21], np.float32), np.array([0.36, 0.60, 0.36], np.float32)
    mott = cv2.resize(rng.random((14, 14)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)
    base[:] = g1 + (g2 - g1) * np.clip(0.30 + 0.22 * mott + 0.40 * rad, 0, 1)[..., None]
    veins = np.zeros((n, n), np.uint8)

    def vein(a, r0, r1, w, depth=0):
        pts = []
        for t in np.linspace(0, 1, 40):
            r = r0 + (r1 - r0) * t; aa = a + 0.008 * math.sin(t * 4 + a * 7)
            pts.append((c + r * c * math.sin(aa), c - r * c * math.cos(aa)))
        for i in range(len(pts) - 1):
            ww = max(1, int(w * (1 - 0.7 * i / len(pts))))
            cv2.line(veins, (int(pts[i][0]), int(pts[i][1])), (int(pts[i + 1][0]), int(pts[i + 1][1])), 255, ww, cv2.LINE_AA)
        if depth < 2 and r1 - r0 > 0.12:
            split = r0 + (r1 - r0) * rng.uniform(0.52, 0.70); da = rng.uniform(0.040, 0.065) / (depth + 1)
            for sgn in (-1, 1):
                vein(a + sgn * da, split, 0.985, w * 0.55, depth + 1)

    nv = 21
    for k in range(nv):
        vein(2 * np.pi * k / nv + rng.uniform(-0.03, 0.03), 0.02, 0.985, 24)
    vf = cv2.GaussianBlur(veins, (0, 0), 2.4).astype(np.float32) / 255.0
    halo = cv2.GaussianBlur(veins, (0, 0), 9).astype(np.float32) / 255.0
    col = base * (1 + 0.20 * halo[..., None]) + (np.array([0.60, 0.80, 0.56], np.float32) - base) * (0.60 * vf[..., None])
    hub = np.exp(-(rad / 0.035) ** 2)[..., None]
    col = col + (np.array([0.80, 0.90, 0.72], np.float32) - col) * hub
    height = np.clip(0.5 - 0.5 * vf + 0.25 * halo, 0, 1)
    return np.clip(col, 0, 1), height


def s19():
    reset(samples=72, bg="#E3E9E2", ambient=0.55, ambient_col="#F2F6F2")
    prof = [(0, -1.0), (2, -0.82), (8, -0.34), (13, -0.02), (14.6, 0.12), (15.0, 0.06), (15.02, 0.0), (14, -0.16), (0, -1.15)]
    leaf = revolve("leaf", prof, segs=512); uv_from_xy(leaf, 15.02)
    co = np.empty(len(leaf.data.vertices) * 3); leaf.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    ang = np.arctan2(co[:, 0], co[:, 1]); rad = np.hypot(co[:, 0], co[:, 1]) / 15.0
    co[:, 2] += 0.012 * np.sin(9 * ang + 0.7) * rad ** 5 + 0.010 * np.sin(4 * ang) * rad ** 3    # barely alive: the far rim has to stay a true arc
    leaf.data.vertices.foreach_set("co", co.ravel()); leaf.data.update()
    cz = crest_centre(prof)
    col, height = _leaf_texture()
    ic = image_from_array("s19_leaf", col); ih = image_from_array("s19_leaf_height", height, "Non-Color")
    m, nt, b = principled("leaf", Roughness=0.58, Sheen_Weight=0.6, Sheen_Roughness=0.4, Subsurface_Weight=0.12, Subsurface_Scale=0.2)
    t = tex_node(nt, ic); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    th = tex_node(nt, ih); fuzz = noise(nt, 40.0, 2, 0.5)
    n1 = bump(nt, th.outputs["Color"], 0.55, 0.06); nt.links.new(bump(nt, fuzz.outputs["Fac"], 0.06, 0.01, n1), b.inputs["Normal"])
    leaf.data.materials.append(m); tilt_flat(leaf, ELEV, 0, cz)
    # dew
    g = bpy.data.materials.new("water"); g.use_nodes = True; ntg = g.node_tree; ntg.nodes.clear()
    gl = ntg.nodes.new("ShaderNodeBsdfGlass"); gl.inputs["IOR"].default_value = 1.333; gl.inputs["Roughness"].default_value = 0.0
    tr = ntg.nodes.new("ShaderNodeBsdfTransparent"); lp = ntg.nodes.new("ShaderNodeLightPath"); mx = ntg.nodes.new("ShaderNodeMixShader")
    tr.inputs[0].default_value = (0.92, 0.97, 0.93, 1)
    out = ntg.nodes.new("ShaderNodeOutputMaterial")
    ntg.links.new(lp.outputs["Is Shadow Ray"], mx.inputs[0]); ntg.links.new(gl.outputs[0], mx.inputs[1]); ntg.links.new(tr.outputs[0], mx.inputs[2]); ntg.links.new(mx.outputs[0], out.inputs[0])
    pr = np.array(prof[:5])
    drops = [(-2.4, 9.3, 0.95), (3.9, 8.1, 0.62), (-6.6, 10.6, 0.46), (0.9, 12.0, 0.36), (6.9, 11.0, 0.40), (-4.6, 12.6, 0.26), (2.6, 10.4, 0.22), (-0.6, 7.0, 0.5),
             (8.4, 8.6, 0.3), (-8.6, 8.0, 0.34), (5.2, 13.0, 0.2), (-1.8, 13.4, 0.17), (-7.9, 12.5, 0.2), (7.6, 6.6, 0.42)]
    for i, (x, y, r) in enumerate(drops):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r); o = bpy.context.object
        bpy.ops.object.shade_smooth()
        o.data.materials.append(g)
        h = float(np.interp(math.hypot(x, y), pr[:, 0], pr[:, 1]))
        o.scale = (1.0, 1.0, 0.70)
        local = Vector((x, y, h + r * 0.62))
        rot = Quaternion((1, 0, 0), math.radians(ELEV))
        o.location = Vector((0, 0, cz)) + rot @ local
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = rot
    area("key", (-24, -30, 34), (0, 4, ZC - 2), (30, 20), 9000, "#FFFDF4")
    area("strip", (22, -20, 30), (2, 4, ZC - 3), (5, 30), 6000, "#FFFFFF")
    area("fill", (0, -50, 0), (0, 0, ZC - 4), (40, 20), 1600, "#EAF4FF")
    return [render_to("s19", 0)]


# ---------------------------------------------------------------- s20 湘西苗鼓 (dark, mid)
def _skin_texture(n=4096):
    import cv2
    rng = np.random.default_rng(2020)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); c = n / 2
    rad = np.hypot(xx - c, yy - c) / c * 15.0
    mott = cv2.resize(rng.random((24, 24)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)
    fine = cv2.resize(rng.random((400, 400)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)
    base = np.array([0.84, 0.77, 0.62], np.float32) * (0.86 + 0.2 * mott + 0.06 * fine)[..., None]
    wear = np.exp(-((rad - 0.0) / 6.0) ** 2)                              # years of sticks darken the middle
    base = base * (1 - 0.35 * wear)[..., None]
    vein = np.zeros((n, n), np.uint8)
    for _ in range(40):                                                    # hide veining
        x, y = rng.uniform(0, n, 2); a = rng.uniform(0, 6.28); pts = []
        for _k in range(60):
            pts.append((int(x), int(y))); a += rng.normal(0, 0.18); x += 22 * math.cos(a); y += 22 * math.sin(a)
        cv2.polylines(vein, [np.array(pts, np.int32)], False, 255, 2, cv2.LINE_AA)
    vf = cv2.GaussianBlur(vein, (0, 0), 3).astype(np.float32) / 255.0
    base = base * (1 - 0.10 * vf)[..., None]
    red = np.array([0.72, 0.13, 0.08], np.float32)
    band = ((rad > 12.55) & (rad < 12.85)) | ((rad > 14.0) & (rad < 14.2))
    ang = np.arctan2(xx - c, c - yy)
    saw = np.abs(((ang * 48 / np.pi) % 2.0) - 1.0)                         # dog-tooth border, as on the brocade
    teeth = (rad > 12.85) & (rad < 12.85 + 1.05 * saw)
    a = cv2.GaussianBlur((band | teeth).astype(np.float32), (0, 0), 1.2)[..., None] * (0.82 + 0.3 * fine)[..., None]
    base = base * (1 - np.clip(a, 0, 1)) + red * np.clip(a, 0, 1)
    edge = (rad > 14.45)[..., None]
    base = np.where(edge, base * 0.8, base)
    return np.clip(base, 0, 1), np.clip(0.5 + 0.5 * (fine - 0.5) - 0.3 * vf, 0, 1)


def _stick(p0, p1, z, cz, wood, redm):
    rot = Quaternion((1, 0, 0), math.radians(ELEV))
    a = Vector((p0[0], p0[1], z)); b_ = Vector((p1[0], p1[1], z)); d = b_ - a
    for frac0, frac1, rad, mat in ((0.0, 0.26, 0.19, redm), (0.26, 1.0, 0.16, wood)):
        s0 = a + d * frac0; s1 = a + d * frac1; mid = (s0 + s1) / 2; L = (s1 - s0).length
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=rad, depth=L); o = bpy.context.object; bpy.ops.object.shade_smooth()
        o.data.materials.append(mat)
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = rot @ d.to_track_quat("Z", "Y"); o.location = Vector((0, 0, cz)) + rot @ mid
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.27); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(redm)
    o.location = Vector((0, 0, cz)) + rot @ a
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(wood)
    o.location = Vector((0, 0, cz)) + rot @ b_


def s20():
    reset(samples=64, bg="#0E0A09", ambient=0.03, ambient_col="#FFD8B0")
    prof = [(0, 0), (13.6, 0), (14.4, -0.06), (14.85, -0.3), (15.0, -0.8), (15.0, -7.0)]
    drum = revolve("drum", prof, segs=512); uv_from_xy(drum, 15.0)
    cz = crest_centre(prof)
    col, height = _skin_texture()
    ic = image_from_array("s20_skin", col); ih = image_from_array("s20_skin_height", height, "Non-Color")
    m, nt, b = principled("hide", Roughness=0.62, Subsurface_Weight=0.08, Subsurface_Scale=0.1)
    t = tex_node(nt, ic); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    th = tex_node(nt, ih); nt.links.new(bump(nt, th.outputs["Color"], 0.25, 0.03), b.inputs["Normal"])
    drum.data.materials.append(m); tilt_flat(drum, ELEV, 0, cz)
    wood, _, _ = principled("wood", Base_Color="#7A5A36", Roughness=0.45)
    redm, _, _ = principled("redlac", Base_Color="#8E1710", Roughness=0.25, Coat_Weight=0.6)
    _stick((-7.4, 7.2), (1.8, 12.1), 0.17, cz, wood, redm)
    _stick((6.6, 6.6), (-1.6, 12.9), 0.52, cz, wood, redm)
    area("rake", (-34, -10, 6), (0, 6, ZC - 1), (10, 16), 9000, "#FFD9A8", spread=math.radians(110))
    area("top", (6, 8, 40), (0, 6, ZC - 3), (22, 22), 1800, "#FFE8CC")
    area("edge", (26, 24, 14), (0, 8, ZC - 1), (6, 30), 2600, "#FFC890")
    return [render_to("s20", 0)]


# ---------------------------------------------------------------- s22 安化黑茶·千两茶切片 (dark, mid)
def _tea_texture(n=4096):
    import cv2
    rng = np.random.default_rng(2222)
    col = np.zeros((n, n, 3), np.uint8); col[:] = (36, 24, 16)
    hgt = np.full((n, n), 90, np.uint8)
    cols = [(20, 14, 10), (34, 23, 15), (46, 31, 19), (60, 40, 23), (28, 19, 13), (40, 27, 17)]
    for i in range(30000):
        x, y = rng.uniform(0, n, 2); a = rng.uniform(0, np.pi); L = rng.uniform(6, 30); w_ = rng.uniform(7, 22)
        k = rng.integers(0, len(cols)); lum = rng.integers(60, 230)
        if rng.random() < 0.035:                                             # stems: long, pale, thin
            L, w_, c_ = rng.uniform(40, 110), rng.uniform(4, 7), (96, 70, 38)
        else:
            c_ = cols[k]
        p0 = (int(x - L * math.cos(a)), int(y - L * math.sin(a))); p1 = (int(x + L * math.cos(a)), int(y + L * math.sin(a)))
        cv2.line(col, p0, p1, c_, int(w_), cv2.LINE_AA); cv2.line(hgt, p0, p1, int(lum), int(w_), cv2.LINE_AA)
    for i in range(5200):                                                     # 'golden flowers'
        x, y = rng.uniform(0, n, 2); cv2.circle(col, (int(x), int(y)), int(rng.uniform(1.5, 4.6)), (214, 170, 78), -1, cv2.LINE_AA)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); rad = np.hypot(xx - n / 2, yy - n / 2) / (n / 2) * 15.0
    colf = col.astype(np.float32) / 255.0
    fibre = cv2.resize(rng.random((n // 2, 16)).astype(np.float32), (n, n), interpolation=cv2.INTER_LINEAR)
    wrap = (np.array([0.50, 0.38, 0.22], np.float32) * (0.7 + 0.5 * fibre)[..., None])
    colf = np.where((rad > 14.1)[..., None], wrap, colf)
    return colf, cv2.GaussianBlur(hgt, (0, 0), 1.5).astype(np.float32) / 255.0


def s22():
    reset(samples=56, bg="#0B0908", ambient=0.03, ambient_col="#FFD8B0")
    prof = [(0, 0), (14.3, 0), (14.8, -0.1), (15.0, -0.4), (15.0, -6.0)]
    cake = revolve("cake", prof, segs=512); uv_from_xy(cake, 15.0)
    cz = crest_centre(prof)
    col, height = _tea_texture()
    ic = image_from_array("s22_tea", col); ih = image_from_array("s22_tea_height", height, "Non-Color")
    m, nt, b = principled("tea", Roughness=0.78)
    t = tex_node(nt, ic); nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    th = tex_node(nt, ih); nt.links.new(bump(nt, th.outputs["Color"], 1.0, 0.14), b.inputs["Normal"])
    cake.data.materials.append(m); tilt_flat(cake, ELEV, 0, cz)
    area("rake", (-36, -6, 8), (0, 6, ZC - 1), (8, 18), 12000, "#FFD4A0", spread=math.radians(100))
    area("top", (10, 10, 40), (0, 6, ZC - 3), (20, 20), 3200, "#FFEAD0")
    area("edge", (28, 26, 12), (0, 8, ZC - 1), (6, 30), 3000, "#FFC080")
    return [render_to("s22", 0)]


# ---------------------------------------------------------------- s16 长沙·盾构刀盘 (dark, mid; face-on disc)
def _box(name, size, loc, rot_z, mat, parent):
    bpy.ops.mesh.primitive_cube_add(size=1.0); o = bpy.context.object; o.name = name
    o.scale = size; o.location = loc; o.rotation_euler = (0, 0, rot_z); o.data.materials.append(mat); o.parent = parent
    return o


def _cyl(name, radius, depth, loc, rot, mat, parent, verts=40):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth); o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth(); o.location = loc; o.rotation_euler = rot; o.data.materials.append(mat); o.parent = parent
    return o


def s16(frames=12, spin_total=2.6):
    reset(samples=56, bg="#0C0D0F", ambient=0.04, ambient_col="#B8C8E0")
    R = R_MID
    root = add(bpy.data.objects.new("head", None))
    steel, nt, b = principled("steel", Base_Color="#6E747C", Metallic=0.6, Roughness=0.46)
    sc = noise(nt, 1.2, 6, 0.65); rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.28; rr.inputs[4].default_value = 0.62
    nt.links.new(sc.outputs["Fac"], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    pit = noise(nt, 9.0, 4, 0.6); nt.links.new(bump(nt, pit.outputs["Fac"], 0.25, 0.04), b.inputs["Normal"])
    bright, _, _ = principled("cutter", Base_Color="#A9B0B8", Metallic=1.0, Roughness=0.22)
    dark, _, _ = principled("void", Base_Color="#020203", Roughness=0.9)
    paint, ntp, bp = principled("paint", Roughness=0.5)
    chip = noise(ntp, 3.5, 6, 0.7)
    ntp.links.new(ramp(ntp, chip.outputs["Fac"], [(0.40, "#3E4348"), (0.47, "#C85A18"), (1.0, "#E8742A")]), bp.inputs["Base Color"])
    mr = ntp.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.40; mr.inputs[2].default_value = 0.47; mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0
    ntp.links.new(chip.outputs["Fac"], mr.inputs[0]); ntp.links.new(mr.outputs[0], bp.inputs["Metallic"])
    plate = revolve("plate", [(0, 0.0), (28.3, 0.0), (28.3, 0.4), (29.0, 0.4), (29.25, 0.12), (29.25, -3.0)], segs=720)
    plate.data.materials.append(steel); plate.parent = root
    d2r = math.radians

    def pol(rho, a_deg, z):
        return (rho * math.sin(d2r(a_deg)), rho * math.cos(d2r(a_deg)), z)

    for a in np.arange(-36.0, 36.01, 2.4):                           # gauge cutters round the rim
        _box("pocket", (1.02, 0.46, 0.5), pol(28.66, a, 0.42), -d2r(a), dark, root)
        _cyl("gauge", 0.40, 0.15, pol(28.66, a, 0.56), (d2r(90), 0, -d2r(a)), bright, root)
    for a0 in (-45.0, -22.5, 0.0, 22.5, 45.0):                        # arms
        main = a0 % 45.0 == 0
        wd = 2.5 if main else 1.5
        _box("arm", (wd, 9.2, 0.9 if main else 0.6), pol(23.6, a0, 0.45 if main else 0.3), -d2r(a0), paint if main else steel, root)
        for rho in np.arange(19.6, 27.9, 0.92 if main else 1.3):
            _box("housing", (0.95, 0.5, 0.4), pol(rho, a0, 0.86 if main else 0.56), -d2r(a0), dark, root)
            _cyl("disc", 0.40, 0.15, pol(rho, a0, 1.0 if main else 0.72), (d2r(90), 0, -d2r(a0)), bright, root)
        for side in (-1, 1):                                          # scraper bits along each arm
            for rho in np.arange(19.8, 27.9, 0.62):
                off = side * (wd / 2 + 0.16) / rho * 57.3
                _box("bit", (0.22, 0.44, 0.5), pol(rho, a0 + off, 0.3), -d2r(a0), bright, root)
    for a0 in (-33.75, -11.25, 11.25, 33.75):                         # muck openings between the arms
        for rho, wdeg in ((26.2, 5.2), (23.9, 4.6), (21.6, 4.0)):
            _box("opening", (rho * d2r(wdeg), 1.75, 0.08), pol(rho, a0, 0.04), -d2r(a0), dark, root)
            for k in (-1, 0, 1):
                _box("grill", (0.16, 1.75, 0.2), pol(rho, a0 + k * wdeg / 3.2, 0.12), -d2r(a0), steel, root)
    for a in np.arange(-36.0, 36.01, 1.2):                            # bolt circle
        _cyl("bolt", 0.11, 0.12, pol(27.85, a, 0.06), (0, 0, 0), bright, root, verts=12)
    area("rake", (-40, -22, 10), (0, 0, ZC - 2), (10, 24), 15000, "#DCE8FF", spread=math.radians(120))
    area("top", (0, -30, 40), (0, 0, ZC - 2), (40, 8), 6500, "#FFFFFF")
    card("sky", (0, -42, 26), (0, 0, ZC - 4), (64, 30), 2.2, "#DCE5F0", 1.3)            # something for the steel to mirror
    area("warm", (30, -26, -8), (4, 0, ZC - 4), (8, 20), 3000, "#FFB070")
    outs = []
    root.rotation_mode = "ZXY"; root.location = (0, 0, ZC - R)
    for i in range(n_frames(frames)):
        root.rotation_euler = (math.pi / 2, 0.0, d2r(-spin_total * i / max(frames - 1, 1)))
        outs.append(render_to("s16", i))
    return outs
