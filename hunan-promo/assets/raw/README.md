# assets/raw: unaligned input (not versioned, except this note and web_manifest.json)

| What | Name | Next step |
|---|---|---|
| Generated / photographed still | `<id>.png` (`<id>_a.png`, `<id>_b.png` = spare candidates, ignored) | `python3 align.py <id>` → `assets/aligned/<id>.png` |
| Blender render | `<id>/NNNN.png` (2048×1152 overscan, written by `shots/blender/render_all.py`) | `python3 align.py <id>` → `assets/aligned/<id>/NNNN.jpg` |
| s06 lighting passes | `s06_passes/{a,b}.png` | `python3 shots/blender/lightmix.py` → `s06/NNNN.png` |
| Clip not made from an aligned first frame | `<id>.mp4` | `python3 align.py <id>` |
| Reference scans (study only, never in the film) | `web/*` | listed with licences in `web_manifest.json` |

Seedance clips made from `assets/aligned/<id>.png` are already aligned: put them in `assets/video/<id>.mp4`.
