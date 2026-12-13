#!/usr/bin/env python3
"""Assemble the film from timeline.json. Hard cuts only - a shot is simply replaced by the next one.

Per shot the first source that exists wins:
  1. assets/video/<id>.mp4            (AI video generated from the aligned first frame)
  2. assets/aligned/<id>/NNNN.jpg|png (frame sequence: procedural / Blender / aligned video frames)
  3. assets/aligned/<id>.png|jpg      (one aligned still, held)
  4. a grey placeholder card with the right arc and tone (so the cut always renders)
All type and the seal are drawn here, on top, by lib/typeset.py.

  python3 render.py                 # preview.mp4 (QA overlays) + final.mp4 (clean)
  python3 render.py --final         # only final.mp4
  python3 render.py --preview       # only preview.mp4
  python3 render.py --sheet         # qa/review_sheet.jpg: one frame per shot, with type
  python3 render.py --remux         # after re-synthesising the score: swap the audio, keep the encoded picture
"""
from __future__ import annotations
import argparse, subprocess, sys
from pathlib import Path
import numpy as np
import cv2
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from lib.common import (W, H, FPS, AX, AY, ASSETS, PROFILES, rgb, arc_y, below, depth, smooth, read_json, write_json, load_rgb, save_rgb)
from lib import typeset

TL = read_json(ROOT / "timeline.json")
INK_LIGHT, INK_DARK = rgb(TL["type"]["ink_light"]), rgb(TL["type"]["ink_dark"])
WEIGHT = TL["type"]["weight_cjk"]
AUDIO_ORDER = ["audio/music_mix.wav", "audio/score.wav"]


# ------------------------------------------------------------------ sources
def cover(img):
    """Fit any frame to 1920x1080 by uniform scale + centre crop (never a non-uniform stretch)."""
    h, w = img.shape[:2]
    if (w, h) == (W, H):
        return img
    s = max(W / w, H / h)
    r = cv2.resize(img, (int(round(w * s)), int(round(h * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LANCZOS4)
    y0 = (r.shape[0] - H) // 2; x0 = (r.shape[1] - W) // 2
    return r[y0:y0 + H, x0:x0 + W]


def placeholder(shot):
    light = shot["tone"] == "L"
    top, bot = (0.86, 0.60) if light else (0.10, 0.30)
    m = below(PROFILES[shot["arc"]], 1.2)[..., None]
    img = np.full((H, W, 3), top, np.float32) * (1 - m) + np.full((H, W, 3), bot, np.float32) * m
    a = np.zeros((H, W), np.float32)
    typeset.place(a, f"{shot['id'].upper()}  {shot['name']}", 44, AX, 800, "cjk", 500, 0.08)
    typeset.place(a, f"PLACEHOLDER - {shot['route']}", 26, AX, 860, "latin", 500, 0.2)
    ink = INK_DARK if light else INK_LIGHT
    img = img * (1 - a[..., None] * 0.8) + ink * a[..., None] * 0.8
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


class Source:
    def __init__(self, shot):
        self.shot = shot; sid = shot["id"]; self.kind = "placeholder"; self.cap = None; self.files = []; self.still = None
        vid = ASSETS / "video" / f"{sid}.mp4"
        seq = ASSETS / "aligned" / sid
        if vid.exists():
            self.kind = "video"; self.cap = cv2.VideoCapture(str(vid))
            self.src_fps = self.cap.get(cv2.CAP_PROP_FPS) or FPS
            self.n_src = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)); self._cache = {}
        elif seq.is_dir() and any(seq.iterdir()):
            self.files = sorted(p for p in seq.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png"))
            self.kind = "sequence" if len(self.files) > 1 else "still"
        else:
            for ext in (".png", ".jpg", ".jpeg"):
                p = ASSETS / "aligned" / f"{sid}{ext}"
                if p.exists():
                    self.kind = "still"; self.files = [p]; break
        if self.kind == "placeholder":
            self.still = placeholder(shot)

    def frame(self, k):
        k += int(self.shot.get("in_point", 0))
        if self.kind == "video":
            idx = min(int(round(k / FPS * self.src_fps)), self.n_src - 1)       # nearest source frame: no blending, no judder smear
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, bgr = self.cap.read()
            if not ok:
                return self._last
            self._last = cover(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
            return self._last
        if self.files:
            return cover(load_rgb(self.files[min(k, len(self.files) - 1)]))
        return self.still


# ------------------------------------------------------------------ life in a still plate (light only - the camera never moves)
_mask_cache = {}
GRAIN = 0.006


def living(img8, f, shot, kind):
    """A still plate gets one soft sheen drifting left to right across the subject (+-4.5 %, below the arc only);
    every frame of the film gets the same fine grain, so CG, code and photography share one texture."""
    out = img8.astype(np.float32) / 255.0
    if kind == "still":
        key = shot["arc"]
        if key not in _mask_cache:
            _mask_cache[key] = smooth(12.0, 140.0, depth(PROFILES[key])).astype(np.float32)   # leaves the arc edge itself untouched
        t = (f - shot["start"] + 0.5) / shot["frames"]
        xc = -0.15 + 1.30 * t
        band = np.exp(-((np.arange(W, dtype=np.float32) / W - xc) / 0.22) ** 2)
        out = out * (1.0 + 0.045 * band[None, :, None] * _mask_cache[key][..., None])
    rng = np.random.default_rng(10_000 + f)
    g = rng.standard_normal((H // 2, W // 2), dtype=np.float32)
    g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    out = out + GRAIN * g[..., None] * (0.35 + 0.65 * np.sqrt(np.clip(out, 0, 1)))
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


# ------------------------------------------------------------------ type
_text_cache = {}


def word_alpha(word, px):
    key = (word, px)
    if key not in _text_cache:
        a = np.zeros((H, W), np.float32)
        typeset.place(a, word, px, AX, typeset.cjk_baseline(px), "cjk", WEIGHT, 0.04 if len(word) > 2 else 0.10)
        _text_cache[key] = a
    return _text_cache[key]


def signature_layer():
    if "sig" not in _text_cache:
        sig = next(t for t in TL["texts"] if t["kind"] == "signature")
        a = np.zeros((H, W), np.float32)
        typeset.place(a, sig["zh"], 46, AX, 842, "cjk", 500, 0.42)
        typeset.place(a, ("HUNAN  ·  " + sig["en"]).upper(), 23, AX, 902, "latin", 500, 0.34)
        s = typeset.seal(84, sig["seal"])
        _text_cache["sig"] = (a, s)
    return _text_cache["sig"]


def ink_for(frame_f, alpha):
    """Warm white on dark plates, deep ink on light ones - measured under the letters, not assumed."""
    w = alpha > 0.2
    if not w.any():
        return INK_LIGHT
    lum = (frame_f[w] @ np.array([0.2126, 0.7152, 0.0722], np.float32)).mean()
    return INK_DARK if lum > 0.5 else INK_LIGHT


def typeset_frame(img8, f, shot):
    out = img8.astype(np.float32) / 255.0
    if shot.get("word"):
        a = word_alpha(shot["word"], shot["type_px"])
        out = out * (1 - a[..., None]) + ink_for(out, a) * a[..., None]
    for t in TL["texts"]:
        if t["kind"] == "title" and t["start"] <= f < t["end"]:
            a = word_alpha(t["zh"], t["px"])
            out = out * (1 - a[..., None]) + ink_for(out, a) * a[..., None]
        if t["kind"] == "signature" and t["start"] <= f < t["end"]:
            k = 1.0 if not t.get("fade_in_frames") else min(1.0, (f - t["start"] + 1) / t["fade_in_frames"])
            a, s = signature_layer()
            out = out * (1 - a[..., None] * 0.92 * k) + INK_LIGHT * a[..., None] * 0.92 * k
            sz = s.shape[0]; x0 = int(AX - sz / 2); y0 = 690
            sa = s[..., 3:4] * k
            out[y0:y0 + sz, x0:x0 + sz] = out[y0:y0 + sz, x0:x0 + sz] * (1 - sa) + s[..., :3] * sa
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


# ------------------------------------------------------------------ QA overlay (preview only)
def qa_overlay(img8, f, shot, src_kind):
    out = img8.copy()
    xs = np.arange(0, W, 4); ys = arc_y(xs, PROFILES[shot["arc"]])
    pts = np.stack([xs, ys], 1).astype(np.int32).reshape(-1, 1, 2)
    cv2.polylines(out, [pts], False, (0, 230, 255), 1, cv2.LINE_AA)
    cv2.line(out, (int(AX) - 22, int(round(AY))), (int(AX) + 22, int(round(AY))), (255, 0, 200), 1, cv2.LINE_AA)
    cv2.line(out, (int(AX), int(AY) - 22), (int(AX), int(AY) + 22), (255, 0, 200), 1, cv2.LINE_AA)
    beat = f / TL["frames_per_beat"]
    bar = np.zeros((54, W, 3), np.uint8)
    lab = (f"{shot['id']}  f{f:03d}  {f / FPS:5.2f}s  beat {beat:5.2f}  {shot['arc']}/{shot['tone']}  "
           f"src={src_kind}  route={shot['route']}")
    cv2.putText(bar, lab, (16, 36), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (235, 235, 235), 2, cv2.LINE_AA)
    if f % TL["frames_per_beat"] < 2:                                         # flashes on every beat
        cv2.rectangle(bar, (W - 150, 10), (W - 20, 44), (255, 210, 60), -1)
    if f - shot["start"] < 2:                                                 # and on every cut
        cv2.rectangle(bar, (W - 300, 10), (W - 170, 44), (255, 70, 60), -1)
    for b in range(TL["frames"] // TL["frames_per_beat"] + 1):
        x = int(b * TL["frames_per_beat"] / TL["frames"] * W); cv2.line(bar, (x, 48), (x, 53), (140, 140, 140), 1)
    for c in TL["cuts"]:
        x = int((c["frame"] if isinstance(c, dict) else c) / TL["frames"] * W); cv2.line(bar, (x, 44), (x, 53), (255, 70, 60), 2)
    cv2.line(bar, (int(f / TL["frames"] * W), 44), (int(f / TL["frames"] * W), 53), (255, 255, 255), 3)
    out[H - 54:] = (out[H - 54:].astype(np.float32) * 0.25 + bar.astype(np.float32) * 0.75).astype(np.uint8)
    return out


# ------------------------------------------------------------------ encode
def audio_path():
    for p in AUDIO_ORDER:
        if (ROOT / p).exists():
            return ROOT / p
    return None


def open_encoder(path, crf):
    aud = audio_path()
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if aud:
        cmd += ["-i", str(aud)]
    cmd += ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart"]
    if aud:
        cmd += ["-c:a", "aac", "-b:a", "256k", "-t", f"{TL['frames'] / FPS:.3f}"]
    cmd += ["-frames:v", str(TL["frames"]), str(path)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def remux():
    aud = audio_path()
    for name in ("final.mp4", "preview.mp4"):
        src = ROOT / name
        if not (src.exists() and aud):
            continue
        tmp = src.with_suffix(".remux.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-i", str(aud), "-map", "0:v:0", "-map", "1:a:0",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", f"{TL['frames'] / FPS:.3f}",
                        "-movflags", "+faststart", str(tmp)], check=True)
        tmp.replace(src)
        print("remuxed", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", action="store_true"); ap.add_argument("--preview", action="store_true"); ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--remux", action="store_true", help="only swap in the current score; the picture is copied, not re-encoded")
    a = ap.parse_args()
    if a.remux:
        remux(); return
    do_final = a.final or not (a.preview or a.sheet); do_prev = a.preview or not (a.final or a.sheet)
    shots = TL["shots"]
    report = []
    if a.sheet:
        tiles = []
        for s in shots:
            src = Source(s); k = min(s["frames"] // 2, s["frames"] - 1)
            fr = typeset_frame(src.frame(k), s["start"] + k, s)
            t = cv2.resize(fr, (480, 270), interpolation=cv2.INTER_AREA)
            cv2.putText(t, f"{s['id']} {src.kind}", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 60, 60), 2, cv2.LINE_AA)
            tiles.append(t)
        rows = [np.hstack(tiles[i:i + 6]) for i in range(0, 24, 6)]
        save_rgb(ROOT / "qa" / "review_sheet.jpg", np.vstack(rows), 90)
        print("qa/review_sheet.jpg"); return
    enc_f = open_encoder(ROOT / "final.mp4", 15) if do_final else None
    enc_p = open_encoder(ROOT / "preview.mp4", 21) if do_prev else None
    for s in shots:
        src = Source(s)
        report.append({"id": s["id"], "name": s["name"], "source": src.kind, "route": s["route"], "frames": s["frames"],
                       "files": len(src.files)})
        for k in range(s["frames"]):
            f = s["start"] + k
            fr = typeset_frame(living(src.frame(k), f, s, src.kind), f, s)
            if enc_f: enc_f.stdin.write(fr.tobytes())
            if enc_p: enc_p.stdin.write(qa_overlay(fr, f, s, src.kind).tobytes())
        print(f"{s['id']} {src.kind:11s} {s['frames']:3d} f", flush=True)
    for e in (enc_f, enc_p):
        if e:
            e.stdin.close(); e.wait()
    aud = audio_path()
    write_json(ROOT / "qa" / "render_report.json", {"audio": str(aud.relative_to(ROOT)) if aud else None, "shots": report})
    print("done:", "final.mp4" if do_final else "", "preview.mp4" if do_prev else "")


if __name__ == "__main__":
    main()
