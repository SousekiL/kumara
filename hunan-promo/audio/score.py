#!/usr/bin/env python3
"""Temp score, synthesised in code (no samples, no paid model): 120 BPM, D pentatonic.

Skeleton
  0.0  zero intro - a plucked three-note cell (A D B) cycling against 4/4, one note per beat
  8.0  eighth notes, low drum on the cuts
 11.0  sixteenths, drum on every beat, pad opens
 14.0  drum on every half beat, roll into the last beat, noise riser
 16.0  DROP - every dry voice is cut in 15 ms; only the high-passed reverb tail hangs in the air
 17.5  RETURN - one low D, then the three-note cell once, slowly
Outputs audio/score.wav, audio/beats.json (beat grid + cut table), audio/score_events.json (every onset).
  python3 audio/score.py
"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.signal import lfilter, butter, sosfilt, fftconvolve
import soundfile as sf
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import storyboard_data as D

SR = 48000
BEAT = 60.0 / D.BPM
DUR = D.TOTAL_BEATS * BEAT
T_DROP, T_RET = D.DROP_BEAT * BEAT, D.RETURN_BEAT * BEAT
N = int(DUR * SR)
rng = np.random.default_rng(7)
NOTE = {"D2": 73.42, "A2": 110.0, "D3": 146.83, "A3": 220.0, "B3": 246.94, "D4": 293.66, "E4": 329.63, "G4": 392.0,
        "A4": 440.0, "B4": 493.88, "D5": 587.33, "E5": 659.25, "G5": 783.99, "A5": 880.0, "B5": 987.77, "D6": 1174.66}


def env_exp(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def pluck(freq, dur=1.6, bright=0.5, bend=0.012):
    """Karplus-Strong string with a short downward pitch bend at the attack (zheng / pipa family)."""
    n = int(dur * SR); period = SR / freq; P = int(period)
    burst = rng.uniform(-1, 1, P)
    burst = lfilter([1 - bright * 0.9], [1, -bright * 0.9], burst[::-1])[::-1] if bright < 1 else burst
    x = np.zeros(n + P); x[:P] = burst
    g = 0.9965 if freq > 200 else 0.9985
    a = np.zeros(P + 2); a[0] = 1; a[P] = -g * 0.5; a[P + 1] = -g * 0.5
    y = lfilter([1], a, x)[:n]
    # retune (integer delay is flat/sharp) and bend: resample with a time-varying rate
    ratio = (P + 0.5) / period
    t = np.arange(n) / SR
    rate = ratio * (1 + bend * np.exp(-t / 0.05))
    idx = np.cumsum(rate) - rate[0]
    y = np.interp(idx, np.arange(n), y, right=0.0)
    y *= np.minimum(1, np.arange(n) / (0.002 * SR))
    return y / (np.abs(y).max() + 1e-9)


def bell(freq, dur=3.0):
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for ratio, amp, tau in ((1, 1.0, 1.1), (2.0, .55, .8), (2.76, .35, .5), (4.07, .18, .3), (5.4, .12, .2), (8.9, .05, .1)):
        y += amp * np.sin(2 * np.pi * freq * ratio * t + rng.uniform(0, 6.28)) * np.exp(-t / tau)
    y *= np.minimum(1, t / 0.004)
    return y / np.abs(y).max()


def drum(f0=92.0, dur=0.7, hard=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f0 * (1 + 0.9 * np.exp(-t / 0.018))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.16)
    skin = np.sin(2 * np.pi * np.cumsum(f * 1.59) / SR) * np.exp(-t / 0.07) * 0.35
    stick = sosfilt(butter(2, [900, 4200], "band", fs=SR, output="sos"), rng.standard_normal(n)) * np.exp(-t / 0.006) * hard
    y = body + skin + stick
    return y / np.abs(y).max()


def tick(freq=1900.0):
    n = int(0.06 * SR); t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * freq * 1.47 * t)) * np.exp(-t / 0.008)
    return y / np.abs(y).max()


def cymbal(dur=2.4):
    n = int(dur * SR); t = np.arange(n) / SR
    y = sosfilt(butter(2, [3500, 12000], "band", fs=SR, output="sos"), rng.standard_normal(n))
    return y * np.exp(-t / 0.5) / 4


def pad(freqs, dur, attack):
    n = int(dur * SR); t = np.arange(n) / SR; y = np.zeros(n)
    for f in freqs:
        for det in (-0.004, 0.0, 0.004):
            for h, a in ((1, 1.0), (2, 0.28), (3, 0.10)):
                y += a * np.sin(2 * np.pi * f * (1 + det) * h * t + rng.uniform(0, 6.28))
    y *= np.minimum(1, t / attack) ** 1.6
    return y / np.abs(y).max()


class Mix:
    def __init__(self):
        self.dry = np.zeros((N, 2)); self.send = np.zeros((N, 2)); self.events = []

    def add(self, name, t, sig, gain=1.0, pan=0.0, send=0.25, log=True):
        i = int(round(t * SR))
        if i >= N: return
        sig = sig[: N - i] * gain
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        st = np.stack([sig * l, sig * r], 1)
        self.dry[i:i + len(sig)] += st; self.send[i:i + len(sig)] += st * send
        if log: self.events.append({"t": round(t, 4), "frame": round(t * D.FPS, 2), "voice": name})


def build():
    m = Mix()
    cell = ["A4", "D5", "B4"]                       # 3 notes against 4 beats: the accent keeps moving
    cuts = []
    f = 0
    for s in D.SHOTS:
        cuts.append(f / D.FRAMES_PER_BEAT); f += int(round(s["beats"] * D.FRAMES_PER_BEAT))
    cutset = set(cuts)
    # ---- A: 0-8 s, one pluck per beat, bell on the cuts
    k = 0
    for b in range(0, 16):
        acc = 1.0 if b in cutset else 0.72
        m.add("pluck", b * BEAT, pluck(NOTE[cell[k % 3]], 1.8, 0.45), 0.34 * acc + 0.012 * b, pan=(-0.35, 0.0, 0.35)[k % 3], send=0.5); k += 1
        if b in cutset:
            m.add("bell", b * BEAT, bell(NOTE["D5"] if b % 8 == 0 else NOTE["A4"], 3.0), 0.16, send=0.8)
        if b >= 8:
            m.add("tick", (b + 0.5) * BEAT, tick(), 0.05, pan=0.5, send=0.2)
    # ---- B: 8-11 s, eighths; drum on cuts and downbeats
    for h in range(32, 44):
        b = h / 2
        acc = 1.0 if b in cutset else 0.7
        m.add("pluck", b * BEAT, pluck(NOTE[cell[k % 3]], 1.3, 0.55), (0.36 + 0.01 * (h - 32)) * acc, pan=(-0.4, 0.0, 0.4)[k % 3], send=0.45); k += 1
        if b in cutset or b % 2 == 0:
            m.add("drum", b * BEAT, drum(92, 0.7, 0.4), 0.50 if b in cutset else 0.3, send=0.15)
        if h % 2 == 1:
            m.add("tick", b * BEAT, tick(), 0.07, pan=-0.5, send=0.2)
    # ---- C: 11-14 s, sixteenths, drum on every beat (= every cut), bass pluck, pad
    cell2 = ["A4", "D5", "B4", "D5", "E5", "D5"]
    for q in range(88, 112):
        b = q / 4
        m.add("pluck", b * BEAT, pluck(NOTE[cell2[q % 6]], 0.9, 0.62), 0.30 + 0.006 * (q - 88) + (0.10 if q % 4 == 0 else 0), pan=0.5 * np.sin(q * 1.1), send=0.4)
        if q % 4 == 0:
            m.add("drum", b * BEAT, drum(92, 0.7, 0.55), 0.62, send=0.15)
            m.add("bass", b * BEAT, pluck(NOTE["D2"], 1.2, 0.3, 0.0), 0.42, send=0.1)
        if q % 4 == 2:
            m.add("tick", b * BEAT, tick(2300), 0.08, pan=0.4, send=0.2)
    # ---- D: 14-16 s, octave up, drum on every half beat (= every cut), roll and riser into the drop
    cell3 = ["A5", "D6", "B5", "D6", "E5", "D6"]
    for q in range(112, 128):
        b = q / 4
        m.add("pluck", b * BEAT, pluck(NOTE[cell3[q % 6]], 0.7, 0.75), 0.36 + 0.008 * (q - 112), pan=0.6 * np.sin(q * 1.7), send=0.4)
        m.add("pluck", b * BEAT, pluck(NOTE[cell2[q % 6]], 0.7, 0.6), 0.26, pan=-0.6 * np.sin(q * 1.7), send=0.3, log=False)
        if q % 2 == 0:
            m.add("drum", b * BEAT, drum(98, 0.6, 0.7), 0.70 + 0.012 * (q - 112), send=0.15)
            m.add("bass", b * BEAT, pluck(NOTE["D2"], 0.9, 0.35, 0.0), 0.46, send=0.1, log=False)
    for i, tt in enumerate(np.linspace(15.5, 16.0, 13)[:-1]):          # roll across the last beat
        m.add("roll", tt, drum(120, 0.25, 0.9), 0.28 + 0.035 * i, pan=0.3 * (-1) ** i, send=0.2, log=False)
    # pads / sub / riser (not logged as onsets)
    m.add("sub", 0.0, pad([NOTE["D2"] / 2, NOTE["D2"]], 16.0, 14.0), 0.36, send=0.0, log=False)
    m.add("pad", 8.0, pad([NOTE["D3"], NOTE["A3"], NOTE["E4"]], 8.0, 6.5), 0.22, send=0.6, log=False)
    m.add("pad", 12.0, pad([NOTE["D4"], NOTE["A4"], NOTE["E5"]], 4.0, 3.6), 0.14, send=0.7, log=False)
    n = int(3.0 * SR); t = np.arange(n) / SR
    ris = rng.standard_normal(n); out = np.zeros(n)
    for j in range(0, n, 2048):                                        # crude swept band-pass
        fc = 400 * (16 ** (j / n)); seg = ris[j:j + 2048]
        out[j:j + 2048] = sosfilt(butter(2, [fc, min(fc * 1.8, 20000)], "band", fs=SR, output="sos"), seg)
    m.add("riser", 13.0, out * (t / 3.0) ** 2.5, 0.16, send=0.5, log=False)
    m.add("cymbal", 15.0, cymbal()[::-1][-int(1.0 * SR):], 0.5, send=0.4, log=False)   # reversed swell ending on the drop
    return m, cuts


def render(layer=None, synth_gain=None, ret_layer=None):
    """layer: extra stereo audio (N samples) played before the drop - it goes through the same crescendo, cut and hall.
    synth_gain: per-sample gain on the synthesised voices (lets a recorded layer lead early on).
    ret_layer: extra stereo audio added from the return on."""
    m, cuts = build()
    if synth_gain is not None:
        m.dry *= synth_gain[:, None]; m.send *= synth_gain[:, None]
    if layer is not None:
        m.dry += layer; m.send += layer * 0.35
    # reverb impulse: 2.6 s of decaying noise, stereo-decorrelated
    n_ir = int(2.6 * SR); t = np.arange(n_ir) / SR
    ir = np.stack([rng.standard_normal(n_ir), rng.standard_normal(n_ir)], 1) * np.exp(-t / 0.55)[:, None]
    ir = sosfilt(butter(2, [180, 7500], "band", fs=SR, output="sos"), ir, axis=0)
    wet = np.stack([fftconvolve(m.send[:, c], ir[:, c])[:N + n_ir] for c in (0, 1)], 1) * 0.02

    # crescendo: the whole pre-drop mix rises ~9 dB
    tt = np.arange(N) / SR
    rise = 10 ** ((-9.0 + 9.0 * np.clip(tt / T_DROP, 0, 1) ** 1.3) / 20)
    pre = (m.dry + wet[:N]) * rise[:, None]
    # THE CUT: dry and low end stop in 15 ms; the tail that was already in the hall keeps ringing, high-passed
    cut = np.clip(1 - (tt - T_DROP) / 0.015, 0, 1)
    air = sosfilt(butter(4, 520, "high", fs=SR, output="sos"), wet[:N], axis=0)
    air_gate = np.clip((tt - T_DROP) / 0.015, 0, 1)
    mid, side = air.mean(1), (air[:, 0] - air[:, 1]) / 2
    air = np.stack([mid + 1.8 * side, mid - 1.8 * side], 1)            # widen the tail
    out = pre * cut[:, None] + air * air_gate[:, None] * 0.45                 # tail 6 dB under the old mix: the stop has to read as a cliff

    # ---- return: one low D, then the cell once, slowly
    r = Mix()
    r.add("return_low", T_RET, drum(62, 1.4, 0.1), 0.42, send=0.2)
    r.add("return_low", T_RET, pluck(NOTE["D2"], 2.4, 0.25, 0.0), 0.55, send=0.3, log=False)
    for i, nme in enumerate(["A4", "D5", "B4"]):
        r.add("return_cell", T_RET + i * BEAT, pluck(NOTE[nme], 2.2, 0.4), 0.30 - 0.03 * i, pan=(-0.3, 0, 0.3)[i], send=0.9)
    r.add("return_bell", T_RET + 2 * BEAT, bell(NOTE["D5"], 2.0), 0.06, send=1.0, log=False)
    rwet = np.stack([fftconvolve(r.send[:, c], ir[:, c])[:N] for c in (0, 1)], 1) * 0.02
    out += (r.dry + rwet) * 0.55
    if ret_layer is not None:
        out += ret_layer
    out *= np.clip((DUR - tt) / 0.35, 0, 1)[:, None]                    # last 0.35 s to silence
    m.events += r.events

    out = np.tanh(out * 1.5) / 1.5                                      # soft limiter
    try:
        import pyloudnorm as pyln
        lufs = pyln.Meter(SR).integrated_loudness(out)
        out *= 10 ** ((-14.0 - lufs) / 20)
    except Exception:
        lufs = None
    pk = np.abs(out).max()
    if pk > 0.89: out *= 0.89 / pk
    return out, sorted(m.events, key=lambda e: e["t"]), cuts


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


if __name__ == "__main__":
    out, events, cuts = render()
    here = Path(__file__).resolve().parent
    sf.write(here / "score.wav", out, SR, subtype="PCM_24")
    import pyloudnorm as pyln
    stats = {"lufs": round(float(pyln.Meter(SR).integrated_loudness(out)), 2),
             "peak_dbfs": round(float(20 * np.log10(np.abs(out).max())), 2),
             "pre_drop_rms_db": round(float(rms_db(out[int((T_DROP - 1.5) * SR):int(T_DROP * SR)])), 2),
             "air_rms_db": round(float(rms_db(out[int((T_DROP + 0.3) * SR):int((T_RET - 0.2) * SR)])), 2)}
    stats["drop_contrast_db"] = round(stats["pre_drop_rms_db"] - stats["air_rms_db"], 2)
    fpb = D.FRAMES_PER_BEAT
    beats = [{"beat": b, "time": round(b * BEAT, 4), "frame": b * fpb, "bar": b // 4 + 1, "beat_in_bar": b % 4 + 1,
              "cut": b in cuts} for b in range(D.TOTAL_BEATS + 1)]
    sections = [{"name": "A 水·远", "beats": [0, 16], "density": "一拍一音"}, {"name": "B 器", "beats": [16, 22], "density": "八分音符"},
                {"name": "C 大湖/以南", "beats": [22, 28], "density": "十六分音符 + 每拍一鼓"},
                {"name": "D 万物生长", "beats": [28, 32], "density": "高八度 + 每半拍一鼓 + 滚奏"},
                {"name": "骤停留白", "beats": [32, 35], "density": "只剩高通混响尾"}, {"name": "回归", "beats": [35, 40], "density": "低音 D + 三音动机一遍"}]
    json.dump({"bpm": D.BPM, "fps": D.FPS, "frames_per_beat": fpb, "duration": DUR, "drop_time": T_DROP, "return_time": T_RET,
               "cut_beats": cuts, "cut_times": [round(c * BEAT, 4) for c in cuts], "cut_frames": [int(round(c * fpb)) for c in cuts],
               "sections": sections, "stats": stats, "beats": beats}, open(here / "beats.json", "w"), ensure_ascii=False, indent=2)
    json.dump(events, open(here / "score_events.json", "w"), indent=1)
    print(json.dumps(stats), f"| {len(events)} onsets | {len(cuts)} cuts")
