"""REAL space-sound background (Ayhan 2026-12-30: "vuuu pat vuzzz pat çok saçma — gerçek gökyüzü/uzay sesi kullan").
No synth hits, no whooshes, no booms: a continuous ambient bed built only from real NASA recordings, slowed and
reverberated so they sit under the voice:
  1) Chandra X-ray Observatory sonification of the Milky Way centre (NASA images-assets: sonify_galactic_all)
  2) Van Allen Probes EMFISIS "whistler" plasma waves in Earth's magnetosphere (science.nasa.gov/wp-content/uploads/2018/12/whistler.mp3)
  3) Perseverance rover microphone: wind on Mars, Feb 2021 (NASA images-assets: JPL-20210222-M2020f-0003b-M2020_Audio_B_002)
usage: python3 ambience.py SNDDIR OUT.wav TOTAL_SECONDS [swell_t1 swell_t2 ...]   (swells = soft volume rises, e.g. chapter starts)
Credit in the description: "Space sounds: NASA/CXC/SAO (Chandra sonification), NASA/Univ. of Iowa (Van Allen Probes EMFISIS), NASA/JPL-Caltech (Perseverance)"."""
import sys, subprocess, numpy as np, soundfile as sf
SND, OUT, TOTAL = sys.argv[1], sys.argv[2], float(sys.argv[3]); SW = [float(x) for x in sys.argv[4:]]
sr = 48000; n = int(sr * (TOTAL + 1)); t = np.arange(n) / sr
def fx(src, flt, name):
    out = f"/tmp/claude-0/work/amb_{name}.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{SND}/{src}", "-af", flt, "-ac", "2", "-ar", str(sr), out], check=True)
    a, _ = sf.read(out, dtype="float32"); return a
REV = "anull"  # no echo on the bed (Ayhan 2027-01-02: "aşırı yankı")
gal = fx("sonify_galactic_all.wav", f"atrim=0:61,rubberband=tempo=0.5:pitch=0.75,lowpass=f=2600,highpass=f=45,{REV},loudnorm=I=-20", "gal")
wh = fx("whistler.wav", f"rubberband=tempo=0.8:pitch=0.85,highpass=f=180,lowpass=f=5000,{REV},loudnorm=I=-24", "wh")
mw = fx("JPL-20210222-M2020f-0003b-M202.wav", "atrim=2.3:15.3,rubberband=tempo=0.6,lowpass=f=900,aecho=0.8:0.8:90|180:0.4|0.25,loudnorm=I=-26", "mw")
def loop(a, length, xf=4.0):
    """seamless loop with equal-power crossfades"""
    out = np.zeros((length, 2), np.float32); L = len(a); x = int(xf * sr); pos = 0
    fade_in = np.sin(np.linspace(0, np.pi / 2, x))[:, None]; fade_out = np.cos(np.linspace(0, np.pi / 2, x))[:, None]
    while pos < length:
        seg = a.copy()
        if pos > 0: seg[:x] *= fade_in
        seg[-x:] *= fade_out
        m = min(L, length - pos); out[pos:pos + m] += seg[:m]; pos += L - x
    return out
bed = loop(gal, n) * 0.9 + loop(wh, n) * 0.55 + loop(mw, n) * 0.6
# slow stereo drift so it breathes, soft swells at chapter starts, long fades
pan = 0.15 * np.sin(2 * np.pi * t / 23.0)
bed[:, 0] *= 1 - pan; bed[:, 1] *= 1 + pan
g = 0.8 + 0.2 * np.sin(2 * np.pi * t / 37.0)
for s in SW: g += 0.45 * np.exp(-((t - s) / 2.2) ** 2)
g *= np.clip(t / 4.0, 0, 1) * np.clip((TOTAL + 1 - t) / 4.0, 0, 1)
bed *= g[:, None]; bed /= np.abs(bed).max() + 1e-9; bed *= 0.8
sf.write(OUT, bed, sr); print("ok", OUT, round(TOTAL, 1))
