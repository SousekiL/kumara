#!/usr/bin/env python3
"""Final music: the ElevenLabs take (audio/eleven/take1.wav) mixed with the synthesised score's structure.

The take is in D and its strong hits land on whole seconds (= every second beat at 120 BPM), but it does not
follow the brief's shape: it barely builds and puts its biggest hit AT 16.0 s instead of stopping there.
So the take is used for what it does well - the timbre - and the cue's shape comes from audio/score.py:

  0 - 16.0 s  the take leads; the synthesised pulse fades in under it (-10 dB -> 0 dB by 13 s) and drives the build
  16.0 s      everything is cut in 15 ms, including the take; only the high-passed hall tail is left
  17.5 s      return: the take's own climax chord, 10 dB down, under the synthesised low D and three-note cell

Output: audio/music_mix.wav (render.py prefers it over score.wav), stats in audio/music_mix.json.
  python3 audio/mix_eleven.py
"""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score as S

TAKE = HERE / "eleven" / "take1.wav"
SHIFT = 0.010        # the take's onsets sit 10 ms early against the grid (0.99, 1.99, ...): delay it


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


def main():
    if not TAKE.exists():                       # only the mp3 the service returned is versioned
        import subprocess
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(TAKE.with_suffix(".mp3")), "-ar", str(S.SR), str(TAKE)], check=True)
    take, sr = sf.read(TAKE, always_2d=True)
    assert sr == S.SR, f"take must be {S.SR} Hz (ffmpeg -i take1.mp3 -ar {S.SR} take1.wav)"
    take = np.vstack([np.zeros((int(SHIFT * sr), 2)), take])
    N = S.N; t = np.arange(N) / sr
    take = np.vstack([take, np.zeros((max(0, 2 * N - len(take)), 2))])

    # level-match the take to the synthesised voices over the intro, before any gain shaping
    m, _ = S.build()
    a, b = 0, int(8.0 * sr)
    g_take = 10 ** ((rms_db(m.dry[a:b]) - rms_db(take[a:b])) / 20)

    # before the drop: the take, faded out over the last 5 ms so its 16.0 s hit never leaks into the cut or the hall
    fade = 1 - smoothstep(S.T_DROP - 0.005, S.T_DROP, t)
    layer = take[:N] * g_take * fade[:, None]
    synth_gain = 10 ** ((-10.0 + 10.0 * smoothstep(5.0, 13.0, t)) / 20)

    # return: the take's climax chord (from 16.0 s in the take) moved to the return, 10 dB down
    i_drop, i_ret = int(S.T_DROP * sr), int(S.T_RET * sr)
    chord = take[i_drop:i_drop + (N - i_ret)] * g_take * 10 ** (-10 / 20)
    chord *= np.minimum(1, np.arange(len(chord)) / (0.03 * sr))[:, None]
    ret = np.zeros((N, 2)); ret[i_ret:i_ret + len(chord)] = chord

    out, _, _ = S.render(layer=layer, synth_gain=synth_gain, ret_layer=ret)
    sf.write(HERE / "music_mix.wav", out, sr, subtype="PCM_24")

    import pyloudnorm as pyln
    seg = lambda x0, x1: out[int(x0 * sr):int(x1 * sr)]
    stats = {"source": "ElevenLabs Music (eleven_music_v2_5), 1 take, 20 s, instrumental + audio/score.py",
             "take_gain_db": round(float(20 * np.log10(g_take)), 2), "take_shift_s": SHIFT,
             "lufs": round(float(pyln.Meter(sr).integrated_loudness(out)), 2),
             "peak_dbfs": round(float(20 * np.log10(np.abs(out).max())), 2),
             "pre_drop_rms_db": round(rms_db(seg(S.T_DROP - 0.5, S.T_DROP)), 2),
             "first_quarter_second_after_drop_rms_db": round(rms_db(seg(S.T_DROP + 0.02, S.T_DROP + 0.25)), 2),
             "air_rms_db": round(rms_db(seg(S.T_DROP + 0.3, S.T_RET - 0.2)), 2),
             "section_rms_db": {f"{x0:g}-{x1:g}": round(rms_db(seg(x0, x1)), 1) for x0, x1 in
                                ((0, 4), (4, 8), (8, 11), (11, 14), (14, 16), (16, 17.5), (17.5, 20))}}
    stats["drop_db"] = round(stats["pre_drop_rms_db"] - stats["first_quarter_second_after_drop_rms_db"], 2)
    json.dump(stats, open(HERE / "music_mix.json", "w"), indent=1)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
