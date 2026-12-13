# assets/raw: unaligned input (not versioned, except this note, web_manifest.json and the chosen generated plates `sNN.png`)

| What | Name | Next step |
|---|---|---|
| Generated / photographed still | `<id>.png` (the chosen plate; candidates live in `gen/<id>_{a,b}.png`, only `gen/<id>.prompt.txt` is versioned) | `python3 align.py <id>` → `assets/aligned/<id>.png` (then `python3 shots/animate_stills.py` for s03) |
| Blender render | `<id>/NNNN.png` (2048×1152 overscan, written by `shots/blender/render_all.py`) | `python3 align.py <id>` → `assets/aligned/<id>/NNNN.jpg` |
| s06 lighting passes | `s06_passes/{a,b}.png` | `python3 shots/blender/lightmix.py` → `s06/NNNN.png` |
| Clip not made from an aligned first frame | `<id>.mp4` | `python3 align.py <id>` |
| Reference scans (study only, never in the film) | `web/*` | listed with licences in `web_manifest.json` |

An image-to-video clip made from `assets/aligned/<id>.png` is already aligned: put it in `assets/video/<id>.mp4`.
This film uses none (no Seedance, as requested).
