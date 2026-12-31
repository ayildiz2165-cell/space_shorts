# Narration: Piper tr_TR-dfki-medium (GERİLİM: length 0.85, noise 0.75, noise-w 0.9) + voice FX -> voice.wav + timing.json
import json, subprocess, sys, numpy as np, soundfile as sf
M = sys.argv[1]; SP = sys.argv[2]
LINES = [  # (turkish, caption, scene, english subtitle, pause_after)
 ("Uzay istasyonunda yeni yıl, bir günde tam on altı kez gelir. Peki onlar hangi saatte kutlar?", "16 KEZ YILBAŞI", "open",
  "On the space station, the new year arrives 16 times in a single day. So when do they celebrate?", 0.25),
 ("Saatte yirmi sekiz bin kilometre hızla, Dünya'nın çevresini doksan dakikada döner.", "90 DAKİKADA 1 TUR", "orbit",
  "At about 28,000 km/h, it circles Earth every 90 minutes.", 0.2),
 ("Yani günde on altı gün doğumu, on altı gün batımı.", "16 GÜN DOĞUMU", "sunrise", "That's 16 sunrises and 16 sunsets every day.", 0.3),
 ("Her turda, gece yarısının yeni vurduğu bir yerin üstünden geçer.", "HER TURDA GECE YARISI", "midnight",
  "On every lap, it flies over a place where midnight has just struck.", 0.25),
 ("Ve bir günde, Ay'a gidip dönecek kadar yol yapar.", "AY'A GİDİŞ-DÖNÜŞ", "moon", "And in one day, it travels about as far as the Moon and back.", 0.7),
 ("Cevap: Greenwich saatiyle gece yarısı. Türkiye'de sabahın üçü. Ama o saate kadar,", "TÜRKİYE'DE 03:00", "answer",
  "The answer: midnight Greenwich time. 3 a.m. in Türkiye. But until then,", 0.0),
]
FX = "rubberband=pitch=0.95:formant=preserved,highpass=f=70,equalizer=f=130:t=q:w=1:g=4,equalizer=f=3200:t=q:w=1.2:g=2.5,acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=2,aecho=0.8:0.5:45|90:0.12|0.06"
parts = []; meta = []; t = 0.0; sr = 22050
for i, (tr, cap, sc, en, pa) in enumerate(LINES):
    raw = f"{SP}/v{i}.wav"; fx = f"{SP}/v{i}fx.wav"
    subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", "0.85", "--noise-scale", "0.75", "--noise-w", "0.9", "-f", raw],
                   input=tr.encode(), check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", FX, "-ar", "22050", "-ac", "1", fx], check=True)
    a, sr = sf.read(fx, dtype="float32")
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 100): idx[-1] + (200 if i == 5 else 900)]
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "cap": cap, "scene": sc, "en": en})
    parts.append(a); t += len(a) / sr
    if pa: g = np.zeros(int(sr * pa), np.float32); parts.append(g); t += len(g) / sr
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
