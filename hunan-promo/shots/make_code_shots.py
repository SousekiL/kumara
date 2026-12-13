#!/usr/bin/env python3
"""Render the procedural shots into assets/aligned/<id>/NNNN.jpg (already in final coordinates).

  python3 shots/make_code_shots.py            # every shot whose free route is code
  python3 shots/make_code_shots.py s04 s23    # only these
  python3 shots/make_code_shots.py --still    # one middle frame each, to scratch/, for look development
"""
import sys, shutil, argparse, time
from pathlib import Path
from multiprocessing import Pool
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import storyboard_data as D
from lib.common import ASSETS, save_rgb
from shots import nature, craft

REG = {}
for mod in (nature, craft):
    for k in dir(mod):
        if len(k) == 3 and k[0] == "s" and k[1:].isdigit():
            REG[k] = getattr(mod, k)
FRAMES = {s["id"]: int(round(s["beats"] * D.FRAMES_PER_BEAT)) for s in D.SHOTS}


def render(job):
    sid, still, outdir = job
    t0 = time.time(); n = FRAMES[sid]
    if still:
        frames = list(REG[sid](n)) if n <= 12 else None
        if frames is None:
            gen = REG[sid](n); frames = [f for f in gen]
        for tag, f in (("a", frames[0]), ("m", frames[n // 2]), ("z", frames[-1])):
            save_rgb(Path(outdir) / f"{sid}_{tag}.jpg", f, 92)
    else:
        out = ASSETS / "aligned" / sid
        if out.exists(): shutil.rmtree(out)
        out.mkdir(parents=True)
        for i, f in enumerate(REG[sid](n)):
            save_rgb(out / f"{i:04d}.jpg", f, 95)
    return sid, n, time.time() - t0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ids", nargs="*"); ap.add_argument("--still", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "qa" / "lookdev")); ap.add_argument("-j", type=int, default=4)
    a = ap.parse_args()
    ids = a.ids or sorted(REG)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    with Pool(a.j) as p:
        for sid, n, dt in p.imap_unordered(render, [(i, a.still, a.out) for i in ids]):
            print(f"{sid}: {n} frames in {dt:.1f}s", flush=True)
