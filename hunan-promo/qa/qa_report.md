# QA report - final.mp4

**Container** 1920x1080, 24 fps, 480 frames, SAR 1:1, h264/yuv420p, audio aac, 20.000 s

## Result

PASS

## Arc lock (crest target (960, 545.4), tolerance 3 px)

| shot | source | dy first / mid / last (px) | dx mid | R ratio | in-shot drift | ok |
|---|---|---|---|---|---|---|
| s01 | still | -0.1 / -0.1 / -0.1 | -11.7 | 3.86 | 0.0 | yes |
| s02 | still | +1.1 / +1.1 / +1.1 | -2.7 | 1.00 | 0.0 | yes |
| s03 | sequence | -0.8 / -0.4 / -0.2 | -3.4 | 0.82 | 0.6 | yes |
| s04 | still | +0.1 / +0.1 / +0.1 | +8.0 | 1.08 | 0.0 | yes |
| s05 | still | -0.0 / -0.0 / -0.0 | +1.5 | 1.01 | 0.0 | yes |
| s06 | sequence | -0.1 / -0.2 / -0.1 | -0.1 | 1.00 | 0.2 | yes |
| s07 | sequence | -1.1 / -0.6 / -0.7 | -0.3 | 1.00 | 0.5 | yes |
| s08 | sequence | +0.6 / +0.6 / +0.6 | -0.9 | 1.01 | 0.0 | yes |
| s09 | sequence | -0.1 / -0.0 / -0.0 | -0.0 | 1.00 | 0.0 | yes |
| s10 | still | -0.1 / -0.1 / -0.1 | +0.1 | 1.31 | 0.0 | yes |
| s11 | still | +0.1 / +0.1 / +0.1 | -0.1 | 1.00 | 0.0 | yes |
| s12 | still | +2.5 / +2.5 / +2.5 | +0.3 | 1.03 | 0.0 | yes |
| s13 | still | +1.9 / +1.9 / +1.9 | -3.2 | 0.99 | 0.0 | yes |
| s14 | sequence | +1.1 / +1.3 / +1.4 | -0.0 | 1.01 | 0.3 | yes |
| s15 | still | +1.3 / +1.3 / +1.3 | -0.1 | 1.02 | 0.0 | yes |
| s16 | sequence | -0.0 / +0.0 / -0.0 | +0.0 | 1.00 | 0.1 | yes |
| s17 | still | +0.1 / +0.1 / +0.1 | -0.0 | 1.00 | 0.0 | yes |
| s18 | sequence | +2.2 / +2.2 / +2.2 | -0.1 | 1.00 | 0.0 | yes |
| s19 | still | +0.6 / +0.6 / +0.6 | -0.0 | 1.02 | 0.0 | yes |
| s20 | still | +0.9 / +0.9 / +0.9 | +0.2 | 1.02 | 0.0 | yes |
| s21 | still | -0.4 / -0.4 / -0.4 | +1.0 | 0.99 | 0.0 | yes |
| s22 | still | +1.0 / +1.0 / +1.0 | +0.5 | 1.02 | 0.0 | yes |
| s23 | sequence | +1.0 / +1.0 / +0.9 | +0.3 | 0.99 | 0.1 | yes |
| s24 | sequence | -0.5 / -0.5 / -0.6 | -0.3 | 1.01 | 0.0 | yes |

Measured again in the decoded film (shots without type), dy / dx (edge shift): s01 -0.2 / +22.2 (0.9), s02 +1.1 / -2.5 (1.4), s03 -0.1 / -1.3 (0.5), s04 +0.0 / +6.5 (2.0), s05 -0.1 / -0.1 (0.1), s06 -0.3 / +0.0 (0.0), s07 -0.5 / -0.4 (0.1)

## Cuts

23 cuts, all on the half-beat grid: True, all single-frame hard cuts: True, stray cut-like changes: none

| frame | time | beat | change | x neighbours |
|---|---|---|---|---|
| 48 | 2.000 | 4.0 | 0.574 | 180.3 |
| 84 | 3.500 | 7.0 | 0.480 | 76.0 |
| 120 | 5.000 | 10.0 | 0.389 | 122.2 |
| 144 | 6.000 | 12.0 | 0.544 | 170.9 |
| 168 | 7.000 | 14.0 | 0.666 | 209.1 |
| 192 | 8.000 | 16.0 | 0.672 | 116.8 |
| 216 | 9.000 | 18.0 | 0.559 | 102.2 |
| 234 | 9.750 | 19.5 | 0.523 | 105.7 |
| 252 | 10.500 | 21.0 | 0.492 | 147.5 |
| 264 | 11.000 | 22.0 | 0.599 | 187.9 |
| 276 | 11.500 | 23.0 | 0.605 | 189.8 |
| 288 | 12.000 | 24.0 | 0.546 | 171.3 |
| 300 | 12.500 | 25.0 | 0.569 | 146.5 |
| 312 | 13.000 | 26.0 | 0.708 | 180.7 |
| 324 | 13.500 | 27.0 | 0.695 | 48.0 |
| 336 | 14.000 | 28.0 | 0.625 | 42.7 |
| 342 | 14.250 | 28.5 | 0.624 | 94.2 |
| 348 | 14.500 | 29.0 | 0.589 | 86.2 |
| 354 | 14.750 | 29.5 | 0.500 | 118.9 |
| 360 | 15.000 | 30.0 | 0.522 | 100.6 |
| 366 | 15.250 | 30.5 | 0.622 | 119.8 |
| 372 | 15.500 | 31.0 | 0.116 | 6.6 |
| 384 | 16.000 | 32.0 | 0.187 | 9.8 |

## Motion / judder

| shot | median change | moving | frozen | jumps |
|---|---|---|---|---|
| s01 | 0.0023 | True | 0 | 0 |
| s02 | 0.0013 | True | 0 | 0 |
| s03 | 0.0050 | True | 0 | 0 |
| s04 | 0.0012 | True | 0 | 0 |
| s05 | 0.0021 | True | 0 | 0 |
| s06 | 0.0024 | True | 0 | 0 |
| s07 | 0.0076 | True | 0 | 0 |
| s08 | 0.0030 | True | 0 | 0 |
| s09 | 0.0036 | True | 0 | 0 |
| s10 | 0.0012 | True | 0 | 0 |
| s11 | 0.0029 | True | 0 | 0 |
| s12 | 0.0016 | True | 0 | 0 |
| s13 | 0.0023 | True | 0 | 0 |
| s14 | 0.0039 | True | 0 | 0 |
| s15 | 0.0039 | True | 0 | 0 |
| s16 | 0.0145 | True | 0 | 0 |
| s17 | 0.0040 | True | 0 | 0 |
| s18 | 0.0064 | True | 0 | 0 |
| s19 | 0.0038 | True | 0 | 0 |
| s20 | 0.0032 | True | 0 | 0 |
| s21 | 0.0046 | True | 0 | 0 |
| s22 | 0.0015 | True | 0 | 0 |
| s23 | 0.0176 | True | 0 | 0 |
| s24 | 0.0033 | True | 0 | 0 |

## Light / dark and empty upper half

| shot | storyboard | upper luma | measured | edge energy above arc |
|---|---|---|---|---|
| s01 | L | 0.914 | L | 0.0035 |
| s02 | D | 0.026 | D | 0.0128 |
| s03 | L | 0.709 | L | 0.0141 |
| s04 | D | 0.16 | D | 0.0068 |
| s05 | L | 0.933 | L | 0.0028 |
| s06 | D | 0.042 | D | 0.0 |
| s07 | L | 0.898 | L | 0.0064 |
| s08 | D | 0.046 | D | 0.0 |
| s09 | L | 0.71 | L | 0.0088 |
| s10 | D | 0.025 | D | 0.0132 |
| s11 | L | 0.903 | L | 0.0003 |
| s12 | D | 0.044 | D | 0.0 |
| s13 | L | 0.93 | L | 0.0032 |
| s14 | D | 0.075 | D | 0.0071 |
| s15 | L | 0.919 | L | 0.0012 |
| s16 | D | 0.051 | D | 0.0 |
| s17 | L | 0.899 | L | 0.0 |
| s18 | D | 0.032 | D | 0.0053 |
| s19 | L | 0.91 | L | 0.0 |
| s20 | D | 0.042 | D | 0.0 |
| s21 | L | 0.866 | L | 0.0048 |
| s22 | D | 0.036 | D | 0.0 |
| s23 | D | 0.027 | D | 0.0061 |
| s24 | D | 0.049 | D | 0.006 |

## Type

Fonts: {'cjk': 'NotoSerifSC-subset.ttf', 'latin': 'CormorantGaramond-VF.ttf'}, CJK weight 600; sizes only grow: True

| word | px | baseline y | closest approach to the arc |
|---|---|---|---|
| 大湖 | 132 | 467.9 | 67.5 px |
| 以南 | 236 | 462.2 | 64.7 px |
| 万物生长 | 316 | 457.8 | 66.0 px |
| 湖南 | 400 | 453.2 | 58.8 px |

## Audio

20.011 s, -14.1 LUFS, peak -1.64 dBFS, cliff: -9.8 -> -25.0 dB (15.1 dB)

## Licence

- `assets/fonts/NotoSerifSC-subset.ttf`: Google Fonts (Noto Serif SC / Cormorant Garamond) (SIL Open Font License 1.1)
- `assets/fonts/CormorantGaramond-VF.ttf`: Google Fonts (Noto Serif SC / Cormorant Garamond) (SIL Open Font License 1.1)
- `assets/aligned/s01`: generated or rendered still (original work of this project)
- `assets/aligned/s02`: generated or rendered still (original work of this project)
- `assets/aligned/s03`: procedural, this repository (shots/*.py) (original work of this project)
- `assets/aligned/s04`: generated or rendered still (original work of this project)
- `assets/aligned/s05`: generated or rendered still (original work of this project)
- `assets/aligned/s06`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s07`: procedural, this repository (shots/*.py) (original work of this project)
- `assets/aligned/s08`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s09`: procedural, this repository (shots/*.py) (original work of this project)
- `assets/aligned/s10`: generated or rendered still (original work of this project)
- `assets/aligned/s11`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s12`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s13`: generated or rendered still (original work of this project)
- `assets/aligned/s14`: procedural, this repository (shots/*.py) (original work of this project)
- `assets/aligned/s15`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s16`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s17`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s18`: procedural, this repository (shots/*.py) (original work of this project)
- `assets/aligned/s19`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s20`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s21`: generated or rendered still (original work of this project)
- `assets/aligned/s22`: Blender Cycles render of scenes in shots/blender (original geometry and textures) (original work of this project)
- `assets/aligned/s23`: procedural, this repository (shots/*.py) (original work of this project)
- `assets/aligned/s24`: procedural, this repository (shots/*.py) (original work of this project)
- `audio/music_mix.wav`: ElevenLabs music generation (eleven_music) (per ElevenLabs terms of the generating account)
- reference only: assets/raw/web/* (public-domain / CC0 / CC BY scans, see assets/raw/web_manifest.json) - studied for brushwork and map style; none appears in the picture
- no footage, music, logo, copy or typeface of the reference launch film
