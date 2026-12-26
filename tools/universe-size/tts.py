# Kokoro narration (am_onyx, 0.95) for the universe-size long video -> voice.wav + timing.json
import json, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from script import LINES
M = sys.argv[1] if len(sys.argv) > 1 else "/root/kokoro"
k = Kokoro(f"{M}/kokoro.onnx", f"{M}/voices-v1.0.bin")
sr = 24000
LEAD, GAP, CH_GAP = 0.35, 0.55, 3.6
parts = [np.zeros(int(sr * LEAD), np.float32)]; t = LEAD; meta = []; chapters = []
prev_ch = 0
for i, (ch, scene, en, tr) in enumerate(LINES):
    if ch != prev_ch:
        g = CH_GAP; chapters.append({"ch": ch, "start": round(t, 3)})
        parts.append(np.zeros(int(sr * g), np.float32)); t += g; prev_ch = ch
    import hashlib, os
    cp = f"/tmp/claude-0/work/ttscache/{hashlib.md5(en.encode()).hexdigest()}.npy"
    if os.path.exists(cp): a = np.load(cp)
    else:
        a, sr = k.create(en, voice="am_onyx", speed=0.92, lang="en-us"); a = a.astype(np.float32)
        os.makedirs(os.path.dirname(cp), exist_ok=True); np.save(cp, a)
    idx = np.where(np.abs(a) > 0.008)[0]
    a = a[max(0, idx[0] - 240): idx[-1] + 2400]
    meta.append({"i": i, "ch": ch, "scene": scene, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "en": en, "tr": tr})
    parts.append(a); t += len(a) / sr
    pause = GAP + (0.25 if en.rstrip().endswith(("?", ".")) and len(en) > 70 else 0)
    parts.append(np.zeros(int(sr * pause), np.float32)); t += pause
parts.append(np.zeros(int(sr * 2.5), np.float32)); t += 2.5
audio = np.concatenate(parts)
audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "chapters": chapters, "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print("total", round(t, 1), "s;", [c["start"] for c in chapters])
