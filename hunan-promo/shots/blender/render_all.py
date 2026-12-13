#!/usr/bin/env python3
"""Render the Blender shots into assets/raw/<id>/ (2048x1152 overscan), one process per shot.

  python3 shots/blender/render_all.py            # all
  python3 shots/blender/render_all.py s17 s08    # some
  python3 shots/blender/render_all.py --one s17  # (internal) render a single shot in this process
Then:  python3 shots/blender/lightmix.py && python3 align.py
"""
import sys, subprocess, time, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
ALL = ["s17", "s11", "s15", "s06", "s08", "s12", "s19", "s20", "s22", "s16"]

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--one":
        sys.path.insert(0, str(HERE))
        import scenes_a, scenes_b
        sid = sys.argv[2]
        fn = getattr(scenes_a, sid, None) or getattr(scenes_b, sid)
        t0 = time.time(); outs = fn()
        print(f"[{sid}] {len(outs)} frame(s) in {time.time() - t0:.0f}s")
    else:
        ids = [a for a in sys.argv[1:] if not a.startswith("-")] or ALL
        for sid in ids:
            log = HERE.parents[1] / "qa" / "blender_logs"; log.mkdir(parents=True, exist_ok=True)
            t0 = time.time()
            with open(log / f"{sid}.log", "w") as fh:
                r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--one", sid], stdout=fh, stderr=subprocess.STDOUT)
            print(f"{sid}: {'ok' if r.returncode == 0 else 'FAILED'} in {time.time() - t0:.0f}s", flush=True)
