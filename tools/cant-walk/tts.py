# Narration for "Why astronauts can't walk after landing" Short. Kokoro am_michael 1.15.
import json, numpy as np, soundfile as sf, sys
from kokoro_onnx import Kokoro
M = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/work"
LINES = [
    ("Six months in space, and you can't even stand up.",
     "Uzayda altı ay kal, ayağa bile kalkamazsın."),
    ("Your bones lose up to one and a half percent every month.",
     "Kemiklerin her ay yüzde 1,5'e kadar yoğunluk kaybeder."),
    ("Six months up there is almost twenty years of bone loss on Earth.",
     "Orada altı ay, Dünya'da neredeyse 20 yıllık kemik kaybı demek."),
    ("Your blood volume shrinks about fifteen percent. Stand up, and it sinks into your legs. You could faint.",
     "Kan hacmin yaklaşık yüzde 15 azalır. Ayağa kalkınca kan bacaklarına çöker; bayılabilirsin."),
    ("But the real reason is inside your ear.",
     "Ama asıl sebep kulağının içinde."),
    ("Your inner ear stopped feeling gravity. Your brain forgot which way is down.",
     "İç kulağın yerçekimini hissetmeyi bıraktı. Beynin aşağının neresi olduğunu unuttu."),
    ("That's why astronauts get carried to a chair, because",
     "İşte bu yüzden astronotlar sandalyeye taşınır, çünkü…"),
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
