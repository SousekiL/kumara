"""Shared scaffolding for the Blender (Cycles) shots.

Geometry convention - the same picture plane as the rest of the film:
  orthographic camera looking along +Y; world X -> image right, world Z -> image up
  1 world unit = 100 px of the final 1920x1080 frame, frame centre = world origin
  so the crest (960, 545.4) is world (0, *, -0.054) and an arc of radius R px is a circle of radius R/100.
Renders are made with 6.7 % overscan (2048x1152) so align.py has room to slide the plate without borders.
Run with the `bpy` wheel:  python3 shots/blender/render_all.py [ids]
"""
from __future__ import annotations
import math, os, sys
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector, Euler, Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
PX = 100.0
OW, OH = 2048, 1152
ZC = (540.0 - 545.4) / PX                    # world z of the crest
R_MID, R_STEEP, R_FLAT = 29.2537, 16.7474, 71.4400
RAW = ROOT / "assets" / "raw"
TEX = ROOT / "assets" / "textures"


def lin(hexstr, a=1.0):
    h = hexstr.lstrip("#"); c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return (c[0], c[1], c[2], a)


def reset(samples=72, bg="#101010", ambient=0.0, ambient_col="#FFFFFF"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"; cy.samples = samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
    cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
    cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 4; cy.transmission_bounces = 6; cy.caustics_reflective = False
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = OW, OH, 100
    if os.environ.get("BL_DRAFT"):                      # look-dev: half size, few samples
        sc.render.resolution_percentage = 50; cy.samples = 20
    sc.render.threads_mode = "AUTO"
    try:
        sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
    except Exception:
        pass
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.color_depth = "16"
    cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = OW / PX; cam.clip_start = 0.1; cam.clip_end = 400
    co = bpy.data.objects.new("cam", cam); co.location = (0, -120, 0); co.rotation_euler = (math.pi / 2, 0, 0)
    sc.collection.objects.link(co); sc.camera = co
    # the camera sees a flat backdrop colour; the lighting sees a separate, dimmer ambient
    w = bpy.data.worlds.new("world"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); mix = nt.nodes.new("ShaderNodeMixShader"); lp = nt.nodes.new("ShaderNodeLightPath")
    b_cam = nt.nodes.new("ShaderNodeBackground"); b_cam.inputs[0].default_value = lin(bg); b_cam.inputs[1].default_value = 1.0
    b_amb = nt.nodes.new("ShaderNodeBackground"); b_amb.inputs[0].default_value = lin(ambient_col); b_amb.inputs[1].default_value = ambient
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs[0]); nt.links.new(b_amb.outputs[0], mix.inputs[1]); nt.links.new(b_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return sc


def add(obj):
    bpy.context.scene.collection.objects.link(obj); return obj


def mesh_obj(name, verts, faces, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces]); me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return add(bpy.data.objects.new(name, me))


def revolve(name, profile, segs=256, cap=True):
    """Surface of revolution about +Z from a profile [(r, z), ...]."""
    prof = np.asarray(profile, float); n = len(prof)
    ang = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    verts = np.stack([np.outer(prof[:, 0], np.cos(ang)), np.outer(prof[:, 0], np.sin(ang)), np.repeat(prof[:, 1:2], segs, 1)], -1).reshape(-1, 3)
    faces = []
    for i in range(n - 1):
        for j in range(segs):
            a = i * segs + j; b = i * segs + (j + 1) % segs; c = (i + 1) * segs + (j + 1) % segs; d = (i + 1) * segs + j
            faces.append((a, b, c, d))
    return mesh_obj(name, verts, faces)


def cap_sphere(name, r, half_angle, rings=160, segs=320, y_squash=1.0, x_scale=1.0, z_scale=1.0):
    """The camera-facing cap of a sphere (pole on -Y, towards the camera). Only what the frame can see is built."""
    th = np.linspace(0, half_angle, rings)[:, None]; ph = np.linspace(0, 2 * np.pi, segs, endpoint=False)[None, :]
    x = r * np.sin(th) * np.cos(ph); z = r * np.sin(th) * np.sin(ph); y = -r * np.cos(th) * np.ones_like(ph)
    verts = np.stack([x * x_scale, y * y_squash, z * z_scale], -1).reshape(-1, 3)
    faces = []
    for i in range(rings - 1):
        for j in range(segs):
            a = i * segs + j; b = i * segs + (j + 1) % segs; c = (i + 1) * segs + (j + 1) % segs; d = (i + 1) * segs + j
            faces.append((a, d, c, b))
    return mesh_obj(name, verts, faces)


def uv_from_xy(obj, half, axes=(0, 1)):
    """Planar UVs from two object-space axes: [-half, half] -> [0, 1]."""
    me = obj.data; uv = me.uv_layers.new(name="uv")
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li)
    u = (co[li][:, axes[0]] / half + 1) / 2; v = (co[li][:, axes[1]] / half + 1) / 2
    uv.data.foreach_set("uv", np.stack([u, v], 1).ravel())


def image_from_array(name, arr, colorspace="sRGB"):
    """float/uint8 (h, w, 3|4|1) numpy -> packed Blender image; also saved under assets/textures for the record."""
    a = np.asarray(arr)
    if a.dtype != np.uint8:
        a = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    TEX.mkdir(parents=True, exist_ok=True)
    import cv2
    p = TEX / f"{name}.png"; cv2.imwrite(str(p), cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2BGR))
    img = bpy.data.images.load(str(p)); img.colorspace_settings.name = colorspace
    return img


def principled(name, **kw):
    """Material with a Principled BSDF. kw maps socket names (spaces as underscores) to values or to node outputs."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    for k, v in kw.items():
        sock = b.inputs[k.replace("_", " ")]
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, sock)
        elif isinstance(v, str):
            sock.default_value = lin(v)
        else:
            sock.default_value = v
    return m, nt, b


def tex_node(nt, img, coord="UV", interpolation="Cubic", extension="EXTEND"):
    tc = nt.nodes.new("ShaderNodeTexCoord"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    t.interpolation = interpolation; t.extension = extension
    nt.links.new(tc.outputs[coord], t.inputs["Vector"])
    return t


def bump(nt, height_socket, strength=0.3, distance=0.05, normal_in=None):
    n = nt.nodes.new("ShaderNodeBump"); n.inputs["Strength"].default_value = strength; n.inputs["Distance"].default_value = distance
    nt.links.new(height_socket, n.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, n.inputs["Normal"])
    return n.outputs["Normal"]


def noise(nt, scale=5.0, detail=4.0, rough=0.5, coord="Object", distortion=0.0):
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail; n.inputs["Roughness"].default_value = rough
    n.inputs["Distortion"].default_value = distortion
    nt.links.new(tc.outputs[coord], n.inputs["Vector"])
    return n


def ramp(nt, fac_socket, stops):
    r = nt.nodes.new("ShaderNodeValToRGB"); el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], lin(stops[0][1]) if isinstance(stops[0][1], str) else stops[0][1]
    el[1].position, el[1].color = stops[-1][0], lin(stops[-1][1]) if isinstance(stops[-1][1], str) else stops[-1][1]
    for p, c in stops[1:-1]:
        e = el.new(p); e.color = lin(c) if isinstance(c, str) else c
    nt.links.new(fac_socket, r.inputs["Fac"])
    return r.outputs["Color"]


def area(name, loc, target=(0, 0, 0), size=(20, 20), energy=1000.0, colour="#FFFFFF", spread=None):
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = energy; l.color = lin(colour)[:3]
    if spread is not None:
        l.spread = spread
    o = add(bpy.data.objects.new(name, l)); o.location = loc; o.visible_camera = False
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


def card(name, loc, target, size, strength, colour="#FFFFFF", falloff=1.0):
    """An emissive card that fades to nothing at its edge - a softbox with no hard outline in glossy reflections."""
    me = bpy.data.meshes.new(name); h = 0.5
    me.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(name="uv"); uv.data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])
    o = add(bpy.data.objects.new(name, me)); o.location = loc; o.scale = (size[0], size[1], 1)
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    o.visible_camera = False
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); g = nt.nodes.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"
    mp.inputs["Location"].default_value = (-1, -1, 0); mp.inputs["Scale"].default_value = (2, 2, 1)
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = falloff
    ml = nt.nodes.new("ShaderNodeMath"); ml.operation = "MULTIPLY"; ml.inputs[1].default_value = strength
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = lin(colour); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], g.inputs["Vector"]); nt.links.new(g.outputs["Fac"], pw.inputs[0])
    nt.links.new(pw.outputs[0], ml.inputs[0]); nt.links.new(ml.outputs[0], em.inputs["Strength"]); nt.links.new(em.outputs[0], out.inputs["Surface"])
    me.materials.append(m)
    return o


def tilt_flat(obj, elev_deg, spin_deg=0.0, centre_z=None, y=0.0):
    """Lay a +Z-up object flat and look at it from `elev_deg` above its plane; optional spin about its own axis."""
    obj.rotation_mode = "ZXY"
    obj.rotation_euler = (math.radians(elev_deg), 0.0, math.radians(spin_deg))
    if centre_z is not None:
        obj.location = (0.0, y, centre_z)


def n_frames(n):
    """Draft mode renders only the first frame of an animated shot."""
    return 1 if os.environ.get("BL_DRAFT") else n


def render_to(sid, index=0):
    out = (RAW / sid) if not os.environ.get("BL_DRAFT") else (ROOT / "qa" / "blender_draft" / sid)
    out.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(out / f"{index:04d}.png")
    bpy.ops.render.render(write_still=True)
    return out / f"{index:04d}.png"
