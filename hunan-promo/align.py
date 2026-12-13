#!/usr/bin/env python3
"""Lock every plate's natural arc to the shared crest (50 %, 50.5 %) and write the contact sheet.

Input  (first that exists):  assets/raw/<id>.png|jpg|webp   one still (GPT Image / Seedream / photo / scan crop)
                             assets/raw/<id>/NNNN.*         a frame sequence (Blender overscan render)
                             assets/raw/<id>.mp4            a clip that was NOT made from an aligned first frame
Output:                      assets/aligned/<id>.png  or  assets/aligned/<id>/NNNN.jpg   (1920x1080)

One transform per shot (the camera is locked): uniform scale + translation, solved on the first frame.
Shots that already live in assets/aligned (procedural shots are drawn in final coordinates) are measured, not moved.
Optional per-shot search windows / overrides: align_hints.json  {"s06": {"crest_y": [0.4, 0.6], "sag": [0.2, 0.4]}}
  "max_up": cap the upscale; "calm_upper": {gain, detail, sigma} grades the field above the arc (see lib/arc.calm_upper)

  python3 align.py            # align whatever is in assets/raw, then measure everything and build contact_sheet.jpg
  python3 align.py s06 s11    # only these shots
  python3 align.py --check    # measure + contact sheet only
"""
from __future__ import annotations
import argparse, shutil, sys
from pathlib import Path
import numpy as np
import cv2
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from lib.common import W, H, AX, AY, ASSETS, PROFILES, arc_y, read_json, write_json, load_rgb, save_rgb
from lib import arc

RAW, ALIGNED = ASSETS / "raw", ASSETS / "aligned"
IMG = (".png", ".jpg", ".jpeg", ".webp")
TL = read_json(ROOT / "timeline.json")
HINTS = read_json(ROOT / "align_hints.json") if (ROOT / "align_hints.json").exists() else {}


def raw_source(sid):
    d = RAW / sid
    if d.is_dir():
        fs = sorted(p for p in d.iterdir() if p.suffix.lower() in IMG)
        if fs:
            return "sequence", fs
    for ext in IMG:
        if (RAW / f"{sid}{ext}").exists():
            return "still", [RAW / f"{sid}{ext}"]
    if (RAW / f"{sid}.mp4").exists():
        return "video", [RAW / f"{sid}.mp4"]
    return None, []


def video_frames(path, n):
    cap = cv2.VideoCapture(str(path)); fps = cap.get(cv2.CAP_PROP_FPS) or 24; tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    for k in range(n):
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(int(round(k / 24 * fps)), tot - 1))
        ok, bgr = cap.read()
        if not ok:
            break
        yield cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def align_shot(shot):
    sid = shot["id"]; kind, files = raw_source(sid)
    if kind is None:
        return None
    first = load_rgb(files[0]) if kind != "video" else next(video_frames(files[0], 1))
    h, w = first.shape[:2]
    hint = HINTS.get(sid, {})
    det = hint["manual"] if "manual" in hint else arc.detect(first, hint)
    tf = arc.solve(det, w, h, shot["arc"], hint.get("max_up", 1.5))   # max_up: cap the upscale, accept a tighter arc
    # the same uniform scale on both axes: aspect of every object is preserved by construction
    rec = {"id": sid, "raw": kind, "raw_size": [w, h], "detected": det, "transform": tf, "flags": []}
    if tf["scale"] > 1.6: rec["flags"].append("upscaled>1.6x: plate too small or crest too far from centre")
    if tf["scale_curvature"] < tf["scale_cover"] * 0.75: rec["flags"].append("arc flatter than its class (kept: curvature is never forced)")
    if det.get("coverage", 1) < 0.5: rec["flags"].append("weak arc: under half the columns found an edge - add a hint or regenerate")
    if kind == "still":
        out = ALIGNED / f"{sid}.png"
        if (ALIGNED / sid).exists(): shutil.rmtree(ALIGNED / sid)
        img = arc.apply(first, tf)
        if "calm_upper" in hint:                                     # grade only: tone and fine texture above the arc
            img = arc.calm_upper(img, shot["arc"], **hint["calm_upper"]); rec["graded"] = hint["calm_upper"]
        save_rgb(out, img)
    else:
        out = ALIGNED / sid
        if out.exists(): shutil.rmtree(out)
        out.mkdir(parents=True)
        frames = (load_rgb(f) for f in files) if kind == "sequence" else video_frames(files[0], shot["frames"])
        for i, fr in enumerate(frames):
            save_rgb(out / f"{i:04d}.jpg", arc.apply(fr, tf), 95)
        if (ALIGNED / f"{sid}.png").exists(): (ALIGNED / f"{sid}.png").unlink()
    return rec


def final_frames(shot):
    """The frames the renderer will actually use: first / middle / last."""
    sid = shot["id"]; n = shot["frames"]
    vid = ASSETS / "video" / f"{sid}.mp4"
    if vid.exists():
        fr = list(video_frames(vid, n))
        return "video", [fr[0], fr[len(fr) // 2], fr[-1]]
    d = ALIGNED / sid
    if d.is_dir():
        fs = sorted(p for p in d.iterdir() if p.suffix.lower() in IMG)
        if fs:
            pick = [fs[0], fs[min(n // 2, len(fs) - 1)], fs[min(n - 1, len(fs) - 1)]]
            return ("sequence" if len(fs) > 1 else "still"), [load_rgb(p) for p in pick]
    for ext in IMG:
        if (ALIGNED / f"{sid}{ext}").exists():
            im = load_rgb(ALIGNED / f"{sid}{ext}")
            return "still", [im, im, im]
    return "placeholder", []


def check(shots, tol=3.0):
    rows, tiles = [], []
    for s in shots:
        kind, frs = final_frames(s)
        row = {"id": s["id"], "name": s["name"], "arc": s["arc"], "tone": s["tone"], "source": kind}
        if frs:
            ms = [arc.measure(f, s["arc"]) for f in frs]
            row.update(dx=[m["dx"] for m in ms], dy=[m["dy"] for m in ms], R_ratio=[m["R_ratio"] for m in ms],
                       coverage=[m["coverage"] for m in ms], rms_px=[m["rms_px"] for m in ms])
            row["drift_px"] = round(float(max(abs(v) for v in row["dy"])), 2)
            row["drift_in_shot_px"] = round(float(max(row["dy"]) - min(row["dy"])), 2)
            row["ok"] = bool(row["drift_px"] <= tol)
            tile = frs[1].copy()
        else:
            from render import placeholder
            row.update(ok=None, drift_px=None); tile = placeholder(s)
        xs = np.arange(0, W, 4); ys = arc_y(xs, PROFILES[s["arc"]])
        cv2.polylines(tile, [np.stack([xs, ys], 1).astype(np.int32).reshape(-1, 1, 2)], False, (0, 230, 255), 2, cv2.LINE_AA)
        cv2.line(tile, (0, int(round(AY))), (W, int(round(AY))), (255, 0, 200), 1, cv2.LINE_AA)
        cv2.line(tile, (int(AX), int(AY) - 40), (int(AX), int(AY) + 40), (255, 0, 200), 2, cv2.LINE_AA)
        if frs:
            cv2.circle(tile, (int(round(AX + row["dx"][1])), int(round(AY + row["dy"][1]))), 9, (255, 255, 0), 2, cv2.LINE_AA)
        t = cv2.resize(tile, (640, 360), interpolation=cv2.INTER_AREA)
        lab = f"{s['id']} {s['arc']}/{s['tone']} {kind}" + (f"  dy {row['dy'][1]:+.1f}px" if frs else "")
        cv2.rectangle(t, (0, 0), (640, 30), (0, 0, 0), -1)
        col = (120, 255, 140) if row["ok"] else ((255, 200, 60) if row["ok"] is None else (255, 90, 80))
        cv2.putText(t, lab, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.62, col, 2, cv2.LINE_AA)
        tiles.append(t); rows.append(row)
    while len(tiles) % 6: tiles.append(np.zeros_like(tiles[0]))
    sheet = np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)])
    save_rgb(ROOT / "contact_sheet.jpg", sheet, 90)
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ids", nargs="*"); ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    shots = [s for s in TL["shots"] if not a.ids or s["id"] in a.ids]
    rep_path = ROOT / "qa" / "align_report.json"
    rep = read_json(rep_path) if rep_path.exists() else {"aligned": {}, "check": []}
    if not a.check:
        for s in shots:
            r = align_shot(s)
            if r:
                rep["aligned"][s["id"]] = r
                t = r["transform"]
                print(f"{s['id']} aligned  scale {t['scale']:.4f}  dx {t['dx']:+.1f}  dy {t['dy']:+.1f}  {'; '.join(r['flags'])}")
    rep["check"] = check(TL["shots"])
    write_json(rep_path, rep)
    for r in rep["check"]:
        if r["ok"] is None:
            print(f"{r['id']} {r['source']:11s} (no plate yet)")
        else:
            print(f"{r['id']} {r['source']:11s} dx {r['dx'][1]:+6.1f}  dy {r['dy'][1]:+5.1f}  R x{r['R_ratio'][1]:.2f}  in-shot {r['drift_in_shot_px']:.1f}px  cov {r['coverage'][1]:.2f}  {'OK' if r['ok'] else 'DRIFT'}")
    print("contact_sheet.jpg, qa/align_report.json")


if __name__ == "__main__":
    main()
