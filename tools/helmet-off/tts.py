# Narration for "Helmet off in space = 15 seconds" Short. Kokoro am_michael 1.15.
import json, numpy as np, soundfile as sf, sys
from kokoro_onnx import Kokoro
M = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/work"
LINES = [
    ("Take off your helmet in space, and you have fifteen seconds.",
     "Uzayda kaskını çıkarırsan, 15 saniyen var."),
    ("You won't explode. Your skin holds you together.",
     "Patlamazsın. Derin seni bir arada tutar."),
    ("You won't freeze instantly, either.",
     "Anında donmazsın da."),
    ("But don't hold your breath. That air would tear your lungs.",
     "Ama sakın nefesini tutma. O hava ciğerlerini yırtar."),
    ("In a NASA test in the sixties, a suit leaked in a vacuum. The man's last memory? The spit boiling on his tongue.",
     "1960'larda bir NASA testinde giysi vakumda sızdırdı. Son hatırladığı: dilindeki tükürüğün kaynaması."),
    ("Fifteen seconds is how long you stay awake. Get air back within about ninety, and you'd probably live.",
     "15 saniye, bilinçli kalabildiğin süre. Yaklaşık 90 saniye içinde havaya kavuşursan büyük ihtimalle yaşarsın."),
    ("Any longer, and, well, that's why astronauts never",
     "Daha uzun sürerse… işte bu yüzden astronotlar asla—"),
]
k = Kokoro(f"{M}/kokoro.onnx", f"{M}/voices-v1.0.bin")
parts, meta, t, sr = [], [], 0.0, 24000
gap = np.zeros(int(sr * 0.10), dtype=np.float32)
for i, (en, tr) in enumerate(LINES):
    a, sr = k.create(en, voice="am_michael", speed=1.15, lang="en-us")
    a = a.astype(np.float32)
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, idx[0] - 300): idx[-1] + (300 if i == len(LINES) - 1 else 700)]
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "en": en, "tr": tr})
    parts.append(a); t += len(a) / sr
    if i < len(LINES) - 1:
        parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts)
audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
