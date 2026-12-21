"""Kokoro TTS -> voice.wav + timing.json. Usage: python3 tts.py kokoro.onnx voices-v1.0.bin"""
import json, sys, os, hashlib, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from script import CHAPTERS

k = Kokoro(sys.argv[1], sys.argv[2])
sr = 24000
parts, lines, chapters, t = [], [], [], 0.0
def sil(s):
    global t
    parts.append(np.zeros(int(sr * s), dtype=np.float32)); t += int(sr * s) / sr
sil(0.1)
gi = 0
for ci, (title, title_tr, L) in enumerate(CHAPTERS):
    if ci > 0:
        sil(0.35)
        chapters.append({"i": ci, "card": t, "title": title, "tr": title_tr})
        sil(1.9)                        # chapter card plays here (whoosh)
    else:
        chapters.append({"i": 0, "card": None, "title": "Intro", "tr": "Giriş"})
    chapters[-1]["start"] = t
    for li, (en, tr) in enumerate(L):
        cf = "cache/" + hashlib.md5(en.encode()).hexdigest() + ".npy"
        if os.path.exists(cf): a = np.load(cf)
        else:
            a, sr = k.create(en, voice="am_michael", speed=1.08, lang="en-us"); a = a.astype(np.float32)
            os.makedirs("cache", exist_ok=True); np.save(cf, a)
        idx = np.where(np.abs(a) > 0.01)[0]
        a = a[max(0, idx[0] - 400): idx[-1] + 1200]
        lines.append({"g": gi, "ch": ci, "li": li, "start": t, "end": t + len(a) / sr, "en": en, "tr": tr})
        parts.append(a); t += len(a) / sr; gi += 1
        sil(0.32 if li < len(L) - 1 else 0.2)
    chapters[-1]["end"] = t
sil(1.2)
audio = np.concatenate(parts)
audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": t, "lines": lines, "chapters": chapters}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print("total", round(t, 1), "s, words", sum(len(l["en"].split()) for l in lines))
