"""Tense F#-minor drone + heartbeat + a 1-per-second countdown tick (story clock), all cut at the BLACKOUT
and swelling back with the "~90 s" recovery. Whooshes on cuts, pops on key numbers, sub-drop at blackout.
Writes music.wav and sfx.wav (44.1 kHz); mix.sh ducks the bed under the voice. No fades: seamless loop."""
import json, numpy as np, soundfile as sf
sr = 44100
T = json.load(open("timing.json")); L = T["lines"]; total = T["total"]
n = int(sr * total); t = np.arange(n) / sr
def hz(m): return 440 * 2 ** ((m - 69) / 12)
T_HK = 1.8; T_BLACK = L[5]["start"] + 0.95; T_REBUILD = L[6]["start"] + 0.66 * (L[6]["end"] - L[6]["start"])
bed = np.zeros(n)
for m, g in [(42, 1.0), (49, 0.7), (54, 0.5), (57, 0.35), (61, 0.18)]:     # F#m(add9-ish) cluster
    f = hz(m)
    bed += g * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 2.003 * t + m)) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.13 * t + m))
bed /= np.abs(bed).max()
# tension rises toward the blackout, silence, then recovery swell
ten = np.clip((t - T_HK) / (T_BLACK - T_HK), 0, 1)
gate = np.where(t < T_BLACK, 1.0, np.clip((t - T_BLACK - 1.4) / 1.6, 0, 1))
bed *= (0.6 + 0.4 * ten) * gate
# heartbeat (lub-dub), speeding up from 70 to 130 bpm, stops at blackout, slow return
hb = np.zeros(n); pos = 0.15
def thump(f, d=0.16):
    m = int(sr * d); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * f * tt * (1 + 0.3 * np.exp(-tt * 30))) * np.exp(-tt * 28)
while pos < total:
    if T_BLACK <= pos < T_BLACK + 1.6: pos += 0.1; continue
    for off, f, g in [(0, 55, 1.0), (0.17, 48, 0.7)]:
        s0 = int((pos + off) * sr); sig = thump(f) * g; m = min(len(sig), n - s0)
        if m > 0: hb[s0:s0 + m] += sig[:m]
    bpm = 70 + 60 * np.clip((pos - T_HK) / (T_BLACK - T_HK), 0, 1) if pos < T_BLACK else 62
    pos += 60 / bpm
# countdown ticks, one per story second
tick = np.zeros(n)
for k in range(15):
    at = T_HK + (T_BLACK - T_HK) * k / 15
    s0 = int(at * sr); m = int(sr * 0.04); tt = np.arange(m) / sr
    tick[s0:s0 + m] += np.sin(2 * np.pi * (1320 if k < 10 else 1760) * tt) * np.exp(-tt * 120)
out = bed * 0.45 + hb * 0.5 + tick * 0.16
out *= np.minimum(1, np.minimum(t / 0.03, (total - t) / 0.03))
sf.write("music.wav", np.stack([out, out], 1).astype(np.float32), sr)

sfx = np.zeros(n); rng = np.random.default_rng(5)
def add(at, sig):
    s0 = int(at * sr)
    if s0 < 0: sig = sig[-s0:]; s0 = 0
    m = min(len(sig), n - s0)
    if m > 0: sfx[s0:s0 + m] += sig[:m]
def whoosh(d=0.4):
    m = int(sr * d); x = rng.standard_normal(m); y = np.zeros(m)
    a = np.concatenate([np.linspace(0.02, 0.5, m // 2), np.linspace(0.5, 0.02, m - m // 2)])
    for j in range(1, m): y[j] = y[j - 1] + a[j] * (x[j] - y[j - 1])
    return y * np.sin(np.pi * np.arange(m) / m) ** 2
def pop(f):
    m = int(sr * 0.12); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * f * tt * (1 + 0.6 * np.exp(-tt * 40))) * np.exp(-tt * 38)
def hiss(d):   # air escaping
    m = int(sr * d); x = rng.standard_normal(m); x = np.diff(np.concatenate([[0], x]))
    return x * np.exp(-np.arange(m) / sr * 3) * 0.6
def drop():
    m = int(sr * 1.4); tt = np.arange(m) / sr
    return np.sin(2 * np.pi * (90 * np.exp(-tt * 2.5) + 28) * tt) * np.exp(-tt * 2.5)
Wh = whoosh(); Wh /= np.abs(Wh).max()
T4 = L[4]["start"] - 0.06; T_CH = T4 + 0.45 * (L[5]["start"] - 0.06 - T4)
cuts = [T_HK] + [L[i]["start"] - 0.06 for i in range(1, 7)] + [T_CH]
for c in cuts: add(c - 0.22, Wh * 0.6)
add(0.0, pop(990) * 0.6)
add(T4 + 0.1, hiss(1.2) * 0.5)                    # suit leak
add(T_BLACK, drop())                              # blackout
add(T_BLACK + 1.7, pop(880) * 0.7)                # ~90 s
add(T_REBUILD, pop(990) * 0.6)                    # hook rebuild (loop)
sfx /= np.abs(sfx).max(); sfx *= 0.5
sf.write("sfx.wav", np.stack([sfx, sfx], 1).astype(np.float32), sr)
print("ok", round(total, 2))
