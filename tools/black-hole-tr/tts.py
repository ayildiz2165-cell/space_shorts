# Piper tr_TR-dfki-medium narration, one call per sentence (cached) -> voice.wav + timing.json
import json, subprocess, sys, os, hashlib, numpy as np, soundfile as sf
from script import LINES
M = sys.argv[1]; LS = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
CACHE = "/tmp/claude-0/work/ttscache"; os.makedirs(CACHE, exist_ok=True)
sr = 22050; LEAD, GAP, CH_GAP = 0.3, 0.45, 3.6
parts = [np.zeros(int(sr * LEAD), np.float32)]; t = LEAD; meta = []; chapters = []; prev_ch = 0
for i, (ch, scene, tr, en) in enumerate(LINES):
    if ch != prev_ch:
        chapters.append({"ch": ch, "start": round(t, 3)})
        parts.append(np.zeros(int(sr * CH_GAP), np.float32)); t += CH_GAP; prev_ch = ch
    cp = f"{CACHE}/{hashlib.md5((tr + str(LS)).encode()).hexdigest()}.wav"
    if not os.path.exists(cp):
        subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", str(LS), "-f", cp], input=tr.encode(), check=True, capture_output=True)
    a, sr = sf.read(cp, dtype="float32")
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 200): idx[-1] + 900]
    meta.append({"i": i, "ch": ch, "scene": scene, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "en": en})
    parts.append(a); t += len(a) / sr
    pause = GAP + (0.2 if len(tr) > 70 else 0) + (0.8 if scene == "future" and i and LINES[i-1][1] != "future" else 0)
    parts.append(np.zeros(int(sr * pause), np.float32)); t += pause
parts.append(np.zeros(int(sr * 2.0), np.float32)); t += 2.0
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "chapters": chapters, "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print("total", round(t, 1), [c["start"] for c in chapters])
