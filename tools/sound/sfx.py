"""Motion-locked sound design (Ayhan 2026-12-30: "gezegenin çemberi dönüyorsa dönüş sesi, kara delik dönüyorsa uğultulu gerçek ses —
görselin gerektirdiği hareketlerin sesleri"). Driven by per-frame control curves exported from the shot script
(e.g. tools/anim/cine_demo2.py controls): scene, close (camera proximity 0..1), pan (-1..1), storm, cut (cutaway opening), silence.
  python3 sfx.py controls.json SNDDIR OUT.wav
Layers per scene (all gains follow the camera: closer = louder, panned to where the object is on screen):
  bh    : deep rumble (brown noise <90 Hz + beating sub sines 31/37/44 Hz) + REAL Van Allen whistlers pitched 2 octaves down (eerie
          plasma moan) + hiss of the infalling gas stream (left, where the torn star is); hard cut to silence at the horizon
  sat   : ring rotation "whirl" — airy band-noise whose filter and pan sweep with the ring rotation period, + icy shimmer grains
          (billions of ice particles) whose density grows as the camera nears the rings
  jup   : planetary hum (55/82 Hz) + REAL Mars wind (Perseverance) slowed & darkened as the Great Red Spot storm, + a deep
          grinding groan while the cutaway opens
  earth : REAL Van Allen whistlers/chorus (Earth's magnetosphere) + soft atmospheric air + low magma rumble while the cutaway opens
  camera: gentle air movement proportional to camera speed (no whooshes, no hits)"""
import sys, json, math, subprocess, numpy as np, soundfile as sf
C = json.load(open(sys.argv[1])); SND = sys.argv[2]; OUT = sys.argv[3]
fps = C["fps"]; F = C["frames"]; T = C["total"]; sr = 48000; n = int(T * sr); t = np.arange(n) / sr
rng = np.random.default_rng(3)
def movavg(x, k):
    if k <= 1: return x
    c = np.cumsum(np.pad(x, (k // 2, k - k // 2), mode='edge'), dtype=np.float64)
    return ((c[k:] - c[:-k]) / k)[:len(x)].astype(np.float32)
def curve(key, default=0.0, smooth=0.25):
    v = np.array([f.get(key, default) if f.get(key) is not None else default for f in F], np.float32)
    v = np.interp(t, np.arange(len(v)) / fps, v)
    k = int(smooth * sr)
    return movavg(v, k)
def mask(scene):
    m = np.array([1.0 if f["scene"] == scene else 0.0 for f in F], np.float32)
    m = np.interp(t, np.arange(len(m)) / fps, m); k = int(0.6 * sr)
    return movavg(m, k)
def lp(x, fc):           # time-varying low-pass approximated by crossfading two fixed filters (fast)
    fc = np.broadcast_to(fc, x.shape); lo, hi = float(fc.min()), float(fc.max())
    if hi - lo < 1: return lp_fast(x, lo)
    w = (fc - lo) / (hi - lo); return lp_fast(x, lo) * (1 - w) + lp_fast(x, hi) * w
def lp_fast(x, fc):      # constant-cutoff low-pass via FFT (fast)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); X *= 1 / np.sqrt(1 + (f / fc) ** 4); return np.fft.irfft(X, len(x)).astype(np.float32)
def bp_fast(x, lo, hi):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / sr); X *= (1 / np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)) / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(X, len(x)).astype(np.float32)
def real(src, flt):
    out = f"/tmp/claude-0/work/sfx_{abs(hash(src + flt)) % 99999}.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{SND}/{src}", "-af", flt, "-ac", "1", "-ar", str(sr), out], check=True)
    a, _ = sf.read(out, dtype="float32"); reps = int(np.ceil(n / len(a))) + 1
    return np.tile(a, reps)[:n]
def norm(x): return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)
close = curve("close"); pan = curve("pan"); storm = curve("storm"); cut = curve("cut", smooth=0.1); sil = curve("silence", smooth=0.03)
L = np.zeros(n, np.float32); R = np.zeros(n, np.float32)
def add(x, g, p=0.0):
    p = np.clip(np.broadcast_to(p, x.shape), -1, 1); L[:] += x * g * np.cos((p + 1) * np.pi / 4); R[:] += x * g * np.sin((p + 1) * np.pi / 4)
# ---- black hole
mb = mask("bh") * (1 - np.clip(sil, 0, 1))
brown = lp_fast(np.cumsum(rng.standard_normal(n)).astype(np.float32) - movavg(np.cumsum(rng.standard_normal(n)).astype(np.float32), 4800), 90)
sub = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * a for f, a in ((31, 1.0), (37, 0.7), (44, 0.5)))
rot = 1 + 0.25 * np.sin(2 * np.pi * 0.42 * t)
moan = norm(real("whistler.wav", "rubberband=tempo=0.6:pitch=0.25,lowpass=f=700,aecho=0.8:0.85:120|260:0.4|0.25"))
hiss = bp_fast(rng.standard_normal(n).astype(np.float32), 2500, 8000) * (0.6 + 0.4 * (rng.random(n) < 0.002).astype(np.float32) * 0 + 0.4 * np.abs(np.sin(2 * np.pi * 3.1 * t)))
g_bh = mb * (0.2 + 0.8 * close ** 0.7)
add(norm(brown) * rot, 0.22 * g_bh, pan * 0.3); add(norm(sub) * rot, 0.18 * g_bh); add(moan, 0.10 * g_bh, -pan * 0.4)
add(norm(hiss), 0.035 * mb * np.clip(1.2 - close * 1.5, 0, 1), -0.6)
# ---- Saturn rings
ms = mask("sat"); per = 4.0
whirl_src = rng.standard_normal(n).astype(np.float32)
fc = 500 + 350 * np.sin(2 * np.pi * t / per)
whirl = lp(bp_fast(whirl_src, 180, 3000), fc) * (0.7 + 0.3 * np.sin(2 * np.pi * t / per + 1.0))
grains = np.zeros(n, np.float32)
dens = ms * (0.15 + 0.85 * close)
idx = np.where(rng.random(n) < 0.0009 * dens)[0]
for i in idx:
    m = int(sr * 0.012); f0 = rng.uniform(3500, 9000)
    if i + m < n: grains[i:i + m] += np.sin(2 * np.pi * f0 * np.arange(m) / sr) * np.exp(-np.arange(m) / (sr * 0.003)) * rng.uniform(0.3, 1)
add(norm(whirl), 0.16 * ms * (0.3 + 0.7 * close), 0.6 * np.sin(2 * np.pi * t / per))
add(grains / (np.abs(grains).max() + 1e-9), 0.12 * ms, rng.uniform(-0.7, 0.7) * 0 + 0.5 * np.sin(2 * np.pi * t / (per * 0.5)))
# ---- Jupiter
mj = mask("jup")
hum = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((55, 1.0), (82.4, 0.5), (110, 0.25))) * (1 + 0.15 * np.sin(2 * np.pi * 0.3 * t))
wind = norm(real("JPL-20210222-M2020f-0003b-M202.wav", "atrim=2.3:15.3,rubberband=tempo=0.5:pitch=0.7,lowpass=f=1400,aecho=0.8:0.7:80:0.3"))
dcut = np.clip(np.gradient(cut) * sr * 2.0, 0, 1)
groan = np.sin(2 * np.pi * np.cumsum(40 + 30 * cut) / sr) + 0.5 * lp_fast(rng.standard_normal(n).astype(np.float32), 150) * 8
add(norm(hum), 0.08 * mj * (0.3 + 0.7 * close), pan * 0.4); add(wind, 0.30 * mj * storm, 0.0)
add(norm(groan), 0.22 * mj * dcut)
# ---- Earth
me = mask("earth")
chorus = norm(real("whistler.wav", "rubberband=tempo=0.85,highpass=f=200,aecho=0.8:0.8:90|200:0.35|0.2"))
air = norm(bp_fast(rng.standard_normal(n).astype(np.float32), 150, 1800)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.17 * t))
magma = norm(lp_fast(rng.standard_normal(n).astype(np.float32), 120) + 0.4 * np.sin(2 * np.pi * 36 * t))
add(chorus, 0.07 * me, 0.3); add(air, 0.05 * me * (0.4 + 0.6 * close), pan * 0.3); add(magma, 0.25 * me * dcut)
# ---- camera air movement (speed of zoom/pan), very soft
sp = np.abs(np.gradient(close)) * sr + np.abs(np.gradient(pan)) * sr * 0.5
sp = np.clip(movavg(sp.astype(np.float32), 9600) * 3, 0, 1)
add(norm(lp(bp_fast(rng.standard_normal(n).astype(np.float32), 100, 2500), 300 + 1500 * sp)), 0.08 * sp, pan * 0.5)
out = np.stack([L, R], 1); out /= np.abs(out).max() + 1e-9; out *= 0.85
sf.write(OUT, out, sr); print("sfx ok", round(T, 1))
