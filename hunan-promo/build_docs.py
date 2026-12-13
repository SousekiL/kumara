#!/usr/bin/env python3
"""Emit storyboard.csv, image_prompts.json, video_prompts.json and timeline.json from storyboard_data.py."""
import csv, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import storyboard_data as D
from lib.common import W, H, FPS, APEX_X, APEX_Y, PROFILES, write_json

FPB = D.FRAMES_PER_BEAT
ROUTE_ZH = {"ai_video": "GPT Image 底图 → 对齐 → Seedance 图生视频", "ai_still": "GPT Image 底图 → 对齐（静帧，可加代码微动）",
            "blender": "Blender Cycles 渲染", "code": "Python 程序化直出", "scan": "公版扫描件 → 对齐 → 代码洇色动画"}
# stepped type: grows at every cut, never shrinks (px = height of one CJK em box)
TYPE_PX = {"s08": 132, "s09": 150, "s10": 170, "s11": 190, "s12": 212, "s13": 236, "s14": 258, "s15": 280, "s16": 304,
           "s17": 316, "s18": 328, "s19": 340, "s20": 352, "s21": 364, "s22": 376, "s23": 392}
TITLE_PX = 400


def schedule():
    rows, f = [], 0
    for i, s in enumerate(D.SHOTS):
        n = int(round(s["beats"] * FPB))
        word = next((zh for a, b, zh, _ in D.COPY if a <= s["id"] <= b), None)
        rows.append(dict(s, index=i + 1, start=f, frames=n, end=f + n, word=word))
        f += n
    assert f == D.TOTAL_BEATS * FPB == 480, f
    assert rows[-1]["start"] == D.DROP_BEAT * FPB, "title shot must start on the drop"
    return rows


def main():
    rows = schedule()
    t = lambda fr: round(fr / FPS, 4)

    # ---- storyboard.csv
    cols = ["镜号", "起始帧", "帧数", "起(s)", "止(s)", "时长(s)", "拍数", "镜头", "主体", "景别", "明暗", "圆弧档", "弧的类别",
            "媒介", "色彩", "画内运动", "视线落点x", "压字", "推荐生成方式", "免费版当前做法", "底图文件", "视频文件",
            "图像提示词(EN, 垫底图版)", "视频提示词(ZH)"]
    with open(ROOT / "storyboard.csv", "w", newline="", encoding="utf-8-sig") as fh:
        wr = csv.writer(fh); wr.writerow(cols)
        for r in rows:
            wr.writerow([r["id"], r["start"], r["frames"], t(r["start"]), t(r["end"]), t(r["frames"]), r["beats"], r["name"],
                         r["subject"], r["scale"], "亮" if r["tone"] == "L" else "暗", r["arc"], r["arc_class"], r["media"],
                         " ".join(r["palette"]), r["motion"], f"{r['eye'][0]:.2f}→{r['eye'][1]:.2f}", r["word"] or "",
                         ROUTE_ZH[r["route"]], r["free_route"], f"assets/raw/{r['id']}.png",
                         f"assets/video/{r['id']}.mp4" if r["video"] else "",
                         D.image_prompt(r, True), D.video_prompt_zh(r) if r["video"] else ""])

    # ---- image_prompts.json
    write_json(ROOT / "image_prompts.json", {
        "model": "gpt-image (codex) / Seedream — 16:9, >= 2048x1152 preferred; 1536x1024 is cropped to 16:9 by align.py",
        "naming": {"still": "assets/raw/<id>.png (extra candidates: <id>_a.png, <id>_b.png - only <id>.png is used)",
                   "guide": "geometry_guides/arc-<flat|mid|steep>-2048x1152.png (upload as layout reference when the tool accepts one)",
                   "after": "python3 align.py  -> assets/aligned/<id>.png + contact_sheet.jpg"},
        "negative": D.NEG,
        "shots": [{"id": r["id"], "name": r["name"], "route": r["route"], "arc": r["arc"],
                   "guide": f"geometry_guides/arc-{r['arc']}-2048x1152.png",
                   "needed_for_paid_upgrade": r["route"] in ("ai_video", "ai_still"),
                   "prompt_with_guide": D.image_prompt(r, True), "prompt_text_only": D.image_prompt(r, False),
                   "out": f"assets/raw/{r['id']}.png"} for r in rows]})

    # ---- video_prompts.json
    write_json(ROOT / "video_prompts.json", {
        "model": "Seedance 2.x image-to-video, 16:9, shortest duration (4-5 s), first frame = assets/aligned/<id>.png",
        "naming": {"first_frame": "assets/aligned/<id>.png (1920x1080, crest already on the line)",
                   "clip": "assets/video/<id>.mp4 (any fps; render.py conforms to 24 fps and picks the in-point from timeline.json)"},
        "rule": "Only shots whose subject really moves on its own (mist, fire, wind, water) go to Seedance.",
        "shots": [{"id": r["id"], "name": r["name"], "first_frame": f"assets/aligned/{r['id']}.png",
                   "slot_frames": r["frames"], "slot_seconds": t(r["frames"]), "generate_seconds": 4,
                   "prompt_zh": D.video_prompt_zh(r), "prompt_en": D.video_prompt_en(r),
                   "out": f"assets/video/{r['id']}.mp4"} for r in rows if r["video"]]})

    # ---- timeline.json
    beats = [{"beat": b, "time": round(b * 60 / D.BPM, 4), "frame": b * FPB,
              "bar": b // 4 + 1, "beat_in_bar": b % 4 + 1} for b in range(D.TOTAL_BEATS + 1)]
    texts = []
    for a, b, zh, en in D.COPY:
        fa = next(r for r in rows if r["id"] == a)["start"]; fb = next(r for r in rows if r["id"] == b)["end"]
        texts.append({"kind": "phrase", "zh": zh, "en": en, "start": fa, "end": fb, "start_s": t(fa), "end_s": t(fb)})
    drop, ret = D.DROP_BEAT * FPB, D.RETURN_BEAT * FPB
    texts.append({"kind": "title", "zh": D.TITLE_ZH, "en": D.TITLE_EN, "start": drop, "end": 480, "px": TITLE_PX})
    texts.append({"kind": "signature", "zh": D.TAGLINE_ZH, "en": D.TAGLINE_EN, "seal": D.SEAL, "start": ret, "end": 480,
                  "fade_in_frames": 0})
    write_json(ROOT / "timeline.json", {
        "title": D.TITLE, "width": W, "height": H, "fps": FPS, "frames": 480, "duration": 20.0,
        "apex": {"x": APEX_X, "y": APEX_Y, "px": [W * APEX_X, H * APEX_Y]}, "profiles_sagitta": PROFILES,
        "bpm": D.BPM, "frames_per_beat": FPB, "drop": {"beat": D.DROP_BEAT, "frame": drop, "time": t(drop)},
        "return": {"beat": D.RETURN_BEAT, "frame": ret, "time": t(ret)},
        "audio": "audio/score.wav",
        "type": {"font_cjk": "assets/fonts/NotoSerifSC-subset.ttf", "font_latin": "assets/fonts/CormorantGaramond-VF.ttf",
                 "weight_cjk": 600, "weight_latin": 500, "baseline_y": 0.44, "ink_light": "#F4EEDF", "ink_dark": "#181512"},
        "source_order": ["assets/video/<id>.mp4", "assets/aligned/<id>/ (frame sequence)", "assets/aligned/<id>.png",
                         "placeholder card"],
        "beats": beats,
        "cuts": [{"frame": r["start"], "time": t(r["start"]), "beat": r["start"] / FPB, "into": r["id"]} for r in rows],
        "shots": [{"id": r["id"], "index": r["index"], "name": r["name"], "start": r["start"], "frames": r["frames"], "end": r["end"],
                   "start_s": t(r["start"]), "end_s": t(r["end"]), "beats": r["beats"], "tone": r["tone"], "arc": r["arc"],
                   "route": r["route"], "free_route": r["free_route"], "word": r["word"], "type_px": TYPE_PX.get(r["id"]),
                   "in_point": 0, "eye": list(r["eye"])} for r in rows],
        "texts": texts})
    print(f"storyboard.csv ({len(rows)} shots) · image_prompts.json · video_prompts.json · timeline.json")
    for r in rows:
        print(f"  {r['id']} {r['start']:3d}+{r['frames']:<3d} {t(r['start']):6.2f}s {r['tone']} {r['arc']:5s} {r['route']:8s} {r['name']}  {r['word'] or ''}")


if __name__ == "__main__":
    main()
