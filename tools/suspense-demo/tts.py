# Suspense narration test: Piper 0.9 + expressive noise, per-line dramatic pauses, deeper voice FX
import json, subprocess, sys, os, numpy as np, soundfile as sf
from script import LINES
M = "/tmp/w"; LS, NS, NW = 0.9, 0.75, 0.9
sr = 22050; parts = [np.zeros(int(sr * 0.2), np.float32)]; t = 0.2; meta = []; chapters = []; prev = 0
for i, (ch, sc, tr, en, pause) in enumerate(LINES):
    if ch != prev:
        chapters.append({"ch": ch, "start": round(t, 3)}); parts.append(np.zeros(int(sr * 3.6), np.float32)); t += 3.6; prev = ch
    out = f"l{i}.wav"
    subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", str(LS), "--noise-scale", str(NS), "--noise-w", str(NW), "-f", out], input=tr.encode(), check=True, capture_output=True)
    a, sr = sf.read(out, dtype="float32"); idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 150): idx[-1] + 500]
    meta.append({"i": i, "ch": ch, "scene": sc, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "en": en})
    parts.append(a); t += len(a) / sr; parts.append(np.zeros(int(sr * pause), np.float32)); t += pause
parts.append(np.zeros(int(sr * 1.0), np.float32)); t += 1.0
au = np.concatenate(parts); sf.write("voice_raw.wav", au / np.abs(au).max() * 0.89, sr)
# deeper, closer, more cinematic: slight pitch down (tempo kept), warmth, presence, compression, small dark room
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "voice_raw.wav", "-af",
  "aresample=48000,rubberband=pitch=0.95:formant=preserved,highpass=f=70,equalizer=f=130:t=q:w=1:g=4,equalizer=f=3200:t=q:w=1.2:g=2.5,"
  "acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=2,aecho=0.8:0.5:45|90:0.12|0.06,alimiter=limit=0.89",
  "voice.wav"], check=True)
json.dump({"total": round(t, 3), "chapters": chapters, "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
