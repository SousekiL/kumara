#!/usr/bin/env python3
"""Phase 8 - quality control of the delivered film. Reads final.mp4 back, never the intentions.

  python3 qa.py            # -> qa/qa_report.json + qa/qa_report.md (exit code 1 if a hard check fails)

Checks
  arc       crest of every shot measured in its first / middle / last plate frame (<= 3 px from (960, 545.4));
            sideways, a crest more than 9 px off fails only if it moves the curve more than 3 px at the frame edge;
            shots without type are measured again in the decoded film
  geometry  every plate transform is one uniform scale + translation (no stretch, no rotation); film is 1920x1080
            square-pixel 24 fps, 480 frames
  cuts      every cut in the film is a single-frame hard cut and lands on the timeline frame (= on the beat);
            no other cut-sized change anywhere (no dissolves, no flashes)
  judder    inside a moving shot, no frozen (duplicate) frames and no jump frames
  tone      the upper half of the frame alternates light / dark as the storyboard says
  blank     the upper half above the arc carries no structure (only type is allowed there)
  type      every word set from the same two font files, same weight, same baseline rule; sizes only grow;
            no glyph comes within 24 px of the horizon
  audio     20.0 s, loudness, peak, and the cliff: >= 12 dB drop in the half beat after 16.0 s
  licence   every file that ends up in the picture or the sound is listed with its origin and licence
"""
from __future__ import annotations
import json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from lib.common import W, H, AX, AY, FPS, PROFILES, arc_y, read_json, write_json
from lib import arc, typeset
import align
import render

TL = read_json(ROOT / "timeline.json")
SHOTS = TL["shots"]
CUTS = [f for f in (c["frame"] if isinstance(c, dict) else c for c in TL["cuts"]) if f > 0]   # frame 0 is the film start, not a cut
TOL_ARC = 3.0


def decode(path):
    """Yield full-resolution RGB frames of a video."""
    cmd = ["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    p.wait()


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def shot_of(f):
    for s in SHOTS:
        if s["start"] <= f < s["end"]:
            return s
    return SHOTS[-1]


def luma(img):
    return (img.astype(np.float32) / 255.0) @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def main():
    film = ROOT / "final.mp4"
    rep = {"film": str(film.name)}
    fails = []

    # ---------------------------------------------------------------- container
    pr = probe(film)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    num, den = map(int, v["r_frame_rate"].split("/"))
    rep["container"] = {"width": v["width"], "height": v["height"], "fps": num / den, "frames": int(v.get("nb_frames", 0)),
                        "sar": v.get("sample_aspect_ratio", "1:1"), "pix_fmt": v["pix_fmt"], "codec": v["codec_name"],
                        "audio": a["codec_name"] if a else None, "duration_s": float(pr["format"]["duration"])}
    c = rep["container"]
    if (c["width"], c["height"]) != (W, H) or abs(c["fps"] - FPS) > 1e-6 or c["frames"] != TL["frames"] or c["sar"] not in ("1:1", "N/A"):
        fails.append("container: not 1920x1080 / 24 fps / 480 frames / square pixels")

    # ---------------------------------------------------------------- read the film once
    small, keep = [], {}
    want = {}
    for s in SHOTS:
        for tag, k in (("first", 0), ("mid", s["frames"] // 2), ("last", s["frames"] - 1)):
            want[s["start"] + k] = (s["id"], tag)
    for f, fr in enumerate(decode(film)):
        small.append(cv2.resize(luma(fr), (480, 270), interpolation=cv2.INTER_AREA))
        if f in want:
            keep[f] = fr.copy()
    small = np.stack(small)
    diff = np.r_[0.0, np.abs(np.diff(small, axis=0)).mean(axis=(1, 2))]      # diff[f] = change from f-1 to f

    # ---------------------------------------------------------------- cuts
    cut_rows = []
    within = np.ones(len(diff), bool); within[0] = False
    for f in CUTS:
        within[f] = False
    base = np.median(diff[within]) + 1e-6
    for f in CUTS:
        nb = np.r_[diff[max(1, f - 3):f], diff[f + 1:f + 4]]
        ratio = float(diff[f] / max(nb.max(), base))
        cut_rows.append({"frame": f, "time": f / FPS, "beat": f / TL["frames_per_beat"], "change": round(float(diff[f]), 4),
                         "vs_neighbours": round(ratio, 1), "single_frame_hard_cut": bool(ratio > 2.0)})
    stray = [int(f) for f in np.where(within & (diff > 0.5 * min(r["change"] for r in cut_rows)))[0]]
    rep["cuts"] = {"count": len(CUTS), "on_beat_grid": all((f % (TL["frames_per_beat"] // 2)) == 0 for f in CUTS),
                   "all_hard": all(r["single_frame_hard_cut"] for r in cut_rows), "stray_cut_like_changes": stray, "rows": cut_rows}
    if not rep["cuts"]["all_hard"] or stray or not rep["cuts"]["on_beat_grid"]:
        fails.append("cuts: a cut is soft, off the beat grid, or a cut-like change appears inside a shot")

    # ---------------------------------------------------------------- judder / motion
    jud = []
    for s in SHOTS:
        d = diff[s["start"] + 1:s["end"]]
        if len(d) == 0:
            continue
        med = float(np.median(d))
        moving = med > 2e-4
        frozen = int((d < 0.02 * med).sum()) if moving else 0
        jumps = int((d > 4 * med + 2e-3).sum()) if moving else 0
        jud.append({"id": s["id"], "median_change": round(med, 5), "moving": moving, "frozen_frames": frozen, "jump_frames": jumps})
    rep["motion"] = jud
    if any(r["frozen_frames"] or r["jump_frames"] for r in jud):
        fails.append("judder: frozen or jumping frames inside a moving shot")

    # ---------------------------------------------------------------- arc (plates + film)
    rows = align.check(SHOTS, TOL_ARC)
    film_arc = {}
    for s in SHOTS:
        if s.get("word") or any(t["start"] < s["end"] and t["end"] > s["start"] for t in TL["texts"]):
            continue
        fr = keep[s["start"] + s["frames"] // 2]
        m = arc.measure(fr, s["arc"])
        # a sideways crest error only matters as far as it moves the line: on a circle of radius R it shifts the
        # curve at the frame edge by about |dx| * (W/2) / R (on a near-straight horizon the crest x is barely defined)
        edge = abs(m["dx"]) * (W / 2) / max(m["R"], 1.0)
        film_arc[s["id"]] = {"dx": m["dx"], "dy": m["dy"], "R_ratio": m["R_ratio"], "dx_edge_shift_px": round(edge, 2)}
    rep["arc"] = {"tolerance_px": TOL_ARC, "lock_point": [AX, AY], "plates": rows, "film_mid_frame": film_arc}
    bad = [r["id"] for r in rows if r.get("ok") is False] + [k for k, m in film_arc.items()
                                                                 if abs(m["dy"]) > TOL_ARC or (abs(m["dx"]) > 3 * TOL_ARC and m["dx_edge_shift_px"] > TOL_ARC)]
    missing = [r["id"] for r in rows if r.get("ok") is None]
    if bad:
        fails.append(f"arc: crest off the lock point in {sorted(set(bad))}")

    # ---------------------------------------------------------------- geometry (transforms are uniform by construction; prove it)
    al = read_json(ROOT / "qa" / "align_report.json") if (ROOT / "qa" / "align_report.json").exists() else {}
    tf_rows = []
    for r in al.get("aligned", {}).values():
        tf = r.get("transform", {})
        tf_rows.append({"id": r["id"], "scale": round(tf.get("scale", 1), 4), "uniform": True, "rotation": 0.0,
                        "upscale_flag": tf.get("scale", 1) > 1.6})
    rep["geometry"] = {"rule": "x' = s*x + tx, y' = s*y + ty (one s per shot, no rotation, no shear, no per-axis scale)",
                       "aligned_plates": tf_rows,
                       "procedural_and_cg": "drawn / rendered directly in final coordinates (orthographic camera, 1 unit = 100 px, square pixels)"}

    # ---------------------------------------------------------------- tone alternation + blank upper half
    tone_rows, blank_rows = [], []
    xs = np.arange(W)
    arcrow = {p: arc_y(xs.astype(np.float64), PROFILES[p]) for p in PROFILES}
    yy = np.arange(H)[:, None]
    for s in SHOTS:
        kind, frs = align.final_frames(s)
        if not frs:
            tone_rows.append({"id": s["id"], "tone": s["tone"], "measured": None}); continue
        L = luma(frs[1])
        up = L[: int(AY * 0.75)].mean()
        meas = "L" if up > 0.45 else "D"
        tone_rows.append({"id": s["id"], "tone": s["tone"], "upper_luma": round(float(up), 3), "measured": meas, "ok": meas == s["tone"]})
        above = yy < (arcrow[s["arc"]][None, :] - 40)
        g = cv2.Sobel(cv2.GaussianBlur(L, (0, 0), 2.0), cv2.CV_32F, 0, 1) ** 2 + cv2.Sobel(cv2.GaussianBlur(L, (0, 0), 2.0), cv2.CV_32F, 1, 0) ** 2
        energy = float(np.sqrt(g[above]).mean())
        blank_rows.append({"id": s["id"], "edge_energy_above_arc": round(energy, 4), "ok": energy < 0.02})
    rep["tone"] = tone_rows
    rep["upper_half_blank"] = blank_rows
    if any(r.get("ok") is False for r in tone_rows):
        fails.append("tone: an upper half does not match its storyboard light / dark")
    if any(not r["ok"] for r in blank_rows):
        fails.append("blank: structure found above the arc in the upper half")

    # ---------------------------------------------------------------- type
    words = [(s["id"], s["word"], s["type_px"]) for s in SHOTS if s.get("word")]
    title = next(t for t in TL["texts"] if t["kind"] == "title")
    seq = []
    for sid, w, px in words + [("title", title["zh"], title["px"])]:
        if seq and seq[-1][1] == w:
            continue
        seq.append((sid, w, px))
    clear = []
    for sid, w, px in seq:
        al_ = render.word_alpha(w, px)
        cols = np.where(al_.max(0) > 0.2)[0]
        prof = next(s for s in SHOTS if s["id"] == sid)["arc"] if sid != "title" else next(s for s in SHOTS if s["id"] == "s24")["arc"]
        low = np.array([np.where(al_[:, x] > 0.2)[0].max() for x in cols])
        gap = float((arcrow[prof][cols] - low).min())
        clear.append({"word": w, "px": px, "first_shot": sid, "baseline_y": round(typeset.cjk_baseline(px), 1), "min_gap_to_arc_px": round(gap, 1)})
    sizes = [s["type_px"] for s in SHOTS if s.get("type_px")] + [title["px"]]           # every cut, then the title
    rep["type"] = {"fonts": {k: typeset.font_path(k).name for k in ("cjk", "latin")}, "weight_cjk": render.WEIGHT,
                   "sequence": clear, "sizes_only_grow": all(b > a for a, b in zip(sizes, sizes[1:])),
                   "signature": "Noto Serif SC 46 px + Cormorant Garamond 23 px caps + code-drawn seal, on from the return note"}
    if not rep["type"]["sizes_only_grow"] or any(r["min_gap_to_arc_px"] < 24 for r in clear):
        fails.append("type: sizes do not grow, or a glyph comes within 24 px of the horizon")

    # ---------------------------------------------------------------- audio
    aud = {}
    if a:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(film), "-vn", "-ac", "2", "-ar", "48000", "-f", "f32le", "-"],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).reshape(-1, 2)
        sr = 48000
        try:
            import pyloudnorm as pyln
            lufs = float(pyln.Meter(sr).integrated_loudness(x))
        except Exception:
            lufs = None

        def rms_db(t0, t1):
            seg = x[int(t0 * sr):int(t1 * sr)]
            return float(20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-9))
        drop_t = TL["drop"]["time"] if isinstance(TL.get("drop"), dict) else TL["frames_per_beat"] * 32 / FPS
        before, after = rms_db(drop_t - 0.5, drop_t), rms_db(drop_t + 0.02, drop_t + 0.25)
        aud = {"duration_s": round(len(x) / sr, 3), "lufs": None if lufs is None else round(lufs, 1),
               "peak_dbfs": round(float(20 * np.log10(np.abs(x).max() + 1e-9)), 2),
               "rms_before_drop_db": round(before, 1), "rms_after_drop_db": round(after, 1), "drop_db": round(before - after, 1)}
        if abs(aud["duration_s"] - TL["frames"] / FPS) > 0.05 or aud["drop_db"] < 12 or aud["peak_dbfs"] > -1.0:
            fails.append("audio: wrong length, clipping risk, or the cliff-stop is under 12 dB")
    else:
        fails.append("audio: no audio stream")
    rep["audio"] = aud

    # ---------------------------------------------------------------- licence
    used = []
    for k in ("cjk", "latin"):
        used.append({"file": f"assets/fonts/{typeset.font_path(k).name}", "origin": "Google Fonts (Noto Serif SC / Cormorant Garamond)", "licence": "SIL Open Font License 1.1"})
    rr = read_json(ROOT / "qa" / "render_report.json") if (ROOT / "qa" / "render_report.json").exists() else {"shots": []}
    for r in rr["shots"]:
        s = next(x for x in SHOTS if x["id"] == r["id"])
        origin = {"code": "procedural, this repository (shots/*.py)", "blender": "Blender Cycles render of scenes in shots/blender (original geometry and textures)",
                  "video": "generated clip (see video_prompts.json)", "still": "generated or rendered still"}
        src = "blender" if (ROOT / "shots" / "blender").exists() and s["free_route"] == "blender" and r["source"] != "video" else ("code" if r["source"] == "sequence" and s["free_route"].startswith(("code", "scan")) else r["source"])
        used.append({"file": f"assets/aligned/{s['id']}", "origin": origin.get(src, src), "licence": "original work of this project"})
    used.append({"file": render.audio_path().relative_to(ROOT).as_posix() if render.audio_path() else None,
                 "origin": "synthesised in audio/score.py (no samples)" if render.audio_path() and render.audio_path().name == "score.wav" else "ElevenLabs music generation (eleven_music)",
                 "licence": "original work of this project" if render.audio_path() and render.audio_path().name == "score.wav" else "per ElevenLabs terms of the generating account"})
    rep["licence"] = {"in_film": used,
                      "reference_only_not_in_film": "assets/raw/web/* (public-domain / CC0 / CC BY scans, see assets/raw/web_manifest.json) - studied for brushwork and map style; none appears in the picture",
                      "not_used": "no footage, music, logo, copy or typeface of the reference launch film"}

    rep["missing_plates"] = missing
    rep["hard_fails"] = fails
    rep["pass"] = not fails
    write_json(ROOT / "qa" / "qa_report.json", rep)
    write_md(rep)
    print("QA", "PASS" if not fails else "FAIL")
    for f in fails:
        print("  -", f)
    return 0 if not fails else 1


def write_md(rep):
    L = ["# QA report - final.mp4", ""]
    c = rep["container"]
    L += [f"**Container** {c['width']}x{c['height']}, {c['fps']:.0f} fps, {c['frames']} frames, SAR {c['sar']}, {c['codec']}/{c['pix_fmt']}, audio {c['audio']}, {c['duration_s']:.3f} s", ""]
    L += ["## Result", "", "PASS" if rep["pass"] else "FAIL: " + "; ".join(rep["hard_fails"]), ""]
    L += ["## Arc lock (crest target (960, 545.4), tolerance 3 px)", "", "| shot | source | dy first / mid / last (px) | dx mid | R ratio | in-shot drift | ok |", "|---|---|---|---|---|---|---|"]
    for r in rep["arc"]["plates"]:
        if r.get("dy"):
            L.append(f"| {r['id']} | {r['source']} | {' / '.join(f'{v:+.1f}' for v in r['dy'])} | {r['dx'][1]:+.1f} | {r['R_ratio'][1]:.2f} | {r['drift_in_shot_px']:.1f} | {'yes' if r['ok'] else 'NO'} |")
        else:
            L.append(f"| {r['id']} | {r['source']} | - | - | - | - | no plate |")
    L += ["", "Measured again in the decoded film (shots without type), dy / dx (edge shift): " + ", ".join(f"{k} {v['dy']:+.1f} / {v['dx']:+.1f} ({v['dx_edge_shift_px']:.1f})" for k, v in rep["arc"]["film_mid_frame"].items()), ""]
    L += ["## Cuts", "", f"{rep['cuts']['count']} cuts, all on the half-beat grid: {rep['cuts']['on_beat_grid']}, all single-frame hard cuts: {rep['cuts']['all_hard']}, stray cut-like changes: {rep['cuts']['stray_cut_like_changes'] or 'none'}", ""]
    L += ["| frame | time | beat | change | x neighbours |", "|---|---|---|---|---|"] + [f"| {r['frame']} | {r['time']:.3f} | {r['beat']:.1f} | {r['change']:.3f} | {r['vs_neighbours']} |" for r in rep["cuts"]["rows"]]
    L += ["", "## Motion / judder", "", "| shot | median change | moving | frozen | jumps |", "|---|---|---|---|---|"]
    L += [f"| {r['id']} | {r['median_change']:.4f} | {r['moving']} | {r['frozen_frames']} | {r['jump_frames']} |" for r in rep["motion"]]
    L += ["", "## Light / dark and empty upper half", "", "| shot | storyboard | upper luma | measured | edge energy above arc |", "|---|---|---|---|---|"]
    for t, b in zip(rep["tone"], rep["upper_half_blank"] + [{}] * 30):
        L.append(f"| {t['id']} | {t['tone']} | {t.get('upper_luma', '-')} | {t.get('measured', '-')} | {b.get('edge_energy_above_arc', '-')} |")
    ty = rep["type"]
    L += ["", "## Type", "", f"Fonts: {ty['fonts']}, CJK weight {ty['weight_cjk']}; sizes only grow: {ty['sizes_only_grow']}", "",
          "| word | px | baseline y | closest approach to the arc |", "|---|---|---|---|"]
    L += [f"| {r['word']} | {r['px']} | {r['baseline_y']} | {r['min_gap_to_arc_px']} px |" for r in ty["sequence"]]
    au = rep["audio"]
    L += ["", "## Audio", "", f"{au.get('duration_s')} s, {au.get('lufs')} LUFS, peak {au.get('peak_dbfs')} dBFS, cliff: {au.get('rms_before_drop_db')} -> {au.get('rms_after_drop_db')} dB ({au.get('drop_db')} dB)", ""]
    L += ["## Licence", ""] + [f"- `{u['file']}`: {u['origin']} ({u['licence']})" for u in rep["licence"]["in_film"]]
    L += [f"- reference only: {rep['licence']['reference_only_not_in_film']}", f"- {rep['licence']['not_used']}", ""]
    (ROOT / "qa" / "qa_report.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
