#!/usr/bin/env python3
"""Light-only life for generated stills whose shot is a process. Nothing moves: no pixel changes place,
the camera and the subject's geometry stay exactly as aligned; only how much ink / light is on the plate changes.

  s03  《潇湘图》·墨色洇开 - the painting soaks into the silk from the ridge down. The ridge itself is inked
       from the first frame, so the arc the cut matches on is there on frame 0.

Reads assets/aligned/<id>.png (written by align.py) and writes assets/aligned/<id>/NNNN.jpg, which render.py
prefers over the still. Run it after align.py:
  python3 shots/animate_stills.py          # every shot listed in EFFECTS that has an aligned still
"""
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import storyboard_data as D
from lib.common import ASSETS, PROFILES, depth, smooth, fbm, blur, load_rgb, save_rgb, W, H


def ink_bloom(img8, n, arc):
    f = img8.astype(np.float32) / 255.0
    d = depth(PROFILES[arc])
    # bare silk under the ink: the empty silk above the ridge, mirrored down (keeps the weave and the mottle)
    y_cut = int(np.percentile(np.argmax(d > 0, axis=0), 5))
    idx = np.clip(2 * y_cut - np.arange(H), 0, y_cut)
    idx = np.where(np.arange(H) < y_cut, np.arange(H), idx)
    silk = f[idx]
    silk = silk * (f[:y_cut].mean((0, 1)) / silk[y_cut:].mean((0, 1)))[None, None, :] if y_cut < H else silk
    q = fbm(W, H, 110, 303, octaves=5)
    wet = d + 170.0 * (q - 0.5)                                         # ragged, fibrous edge
    inner = np.sort(wet[d > 0].ravel())                                 # the painted area, ordered by when the ink reaches it
    frames = []
    for k in range(n):
        t = k / max(1, n - 1)
        # the middle of the soft edge (front - 40) advances so that the same area of ink appears every frame;
        # the extra 50 t px lets the edge clear the last pixel exactly on the last frame
        front = float(inner[min(len(inner) - 1, int(t * (len(inner) - 1)))]) + 40.0 + 50.0 * t
        m = 1.0 - smooth(front - 90.0, front + 10.0, wet)
        m = blur(m.astype(np.float32), 3.0)
        m = np.where(d < 0, 1.0, m)                                     # above the ridge the plate is bare silk anyway
        m = np.maximum(m, 1.0 - smooth(14.0, 44.0, d))                  # the ridge band is inked from frame 0: the cut matches on it
        rim = np.exp(-((wet - front + 40.0) / 55.0) ** 2) * (d > 0) * (1 - t) * 0.18   # the wet edge sits a little darker
        out = silk + m[..., None] * (f - silk)
        out = out * (1 - rim[..., None])
        frames.append(np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8))
    return frames


EFFECTS = {"s03": ink_bloom}


def main(ids):
    shots = {s["id"]: s for s in D.SHOTS}
    for sid in ids or sorted(EFFECTS):
        still = ASSETS / "aligned" / f"{sid}.png"
        if not still.exists():
            print(f"{sid}: no aligned still, skipped"); continue
        s = shots[sid]; n = int(round(s["beats"] * D.FRAMES_PER_BEAT))
        frames = EFFECTS[sid](load_rgb(still), n, s["arc"])
        out = ASSETS / "aligned" / sid
        out.mkdir(parents=True, exist_ok=True)
        for p in out.glob("*.jpg"):
            p.unlink()
        for i, fr in enumerate(frames):
            save_rgb(out / f"{i:04d}.jpg", fr, 95)
        print(f"{sid}: {n} frames, {EFFECTS[sid].__name__}")


if __name__ == "__main__":
    main(sys.argv[1:])
