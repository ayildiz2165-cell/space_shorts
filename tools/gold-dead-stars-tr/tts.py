# Narration: Piper tr_TR-dfki-medium (GERİLİM: length 0.85, noise 0.75, noise-w 0.9) + voice FX -> voice.wav + timing.json
import json, subprocess, sys, numpy as np, soundfile as sf
M = sys.argv[1]; SP = sys.argv[2]
LINES = [  # (turkish, caption, scene, english subtitle, pause_after)
 ("Parmağındaki altın, Dünya'da oluşmadı. Peki nerede doğdu?", "ALTIN DÜNYA'NIN DEĞİL", "open",
  "The gold on your finger was not made on Earth. So where was it born?", 0.25),
 ("Dünya doğmadan çok önce, iki ölü yıldız, iki nötron yıldızı çarpıştı.", "2 ÖLÜ YILDIZ", "spiral",
  "Long before Earth was born, two dead stars, two neutron stars, collided.", 0.2),
 ("Çarpışmanın ateşinde, altın ve platin doğdu.", "ALTIN DOĞDU", "merge",
  "In the fire of the collision, gold and platinum were born.", 0.25),
 ("Bunu ilk kez iki bin on yedide gördük, yüz otuz milyon ışık yılı ötede.", "130 MİLYON IŞIK YILI", "seen",
  "We first saw this in 2017, 130 million light-years away.", 0.2),
 ("O tek çarpışma, en az on Dünya kütlesi kadar altın üretti.", "10 DÜNYA KADAR ALTIN", "tenearths",
  "That single collision made at least ten Earth masses of gold.", 0.3),
 ("İnsanlığın çıkardığı bütün altın ise, kenarı yirmi iki virgül altı metre olan bir küpe sığar.", "22,6 METRELİK KÜP", "cube",
  "All the gold humanity has ever mined would fit in a cube about 22.6 metres wide.", 0.5),
 ("Yani yüzüğün, bir yıldız mezarından geldi. İşte bu yüzden,", "YILDIZ MEZARI", "ring",
  "So your ring came from a stellar graveyard. That's why", 0.0),
]
FX = "rubberband=pitch=0.95:formant=preserved,highpass=f=70,equalizer=f=130:t=q:w=1:g=4,equalizer=f=3200:t=q:w=1.2:g=2.5,acompressor=threshold=0.08:ratio=3:attack=8:release=120:makeup=2,aecho=0.8:0.5:45|90:0.12|0.06"
parts = []; meta = []; t = 0.0; sr = 22050
for i, (tr, cap, sc, en, pa) in enumerate(LINES):
    raw = f"{SP}/v{i}.wav"; fx = f"{SP}/v{i}fx.wav"
    subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", "0.85", "--noise-scale", "0.75", "--noise-w", "0.9", "-f", raw],
                   input=tr.encode(), check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", FX, "-ar", "22050", "-ac", "1", fx], check=True)
    a, sr = sf.read(fx, dtype="float32")
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 100): idx[-1] + (200 if i == len(LINES) - 1 else 900)]
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "cap": cap, "scene": sc, "en": en})
    parts.append(a); t += len(a) / sr
    if pa: g = np.zeros(int(sr * pa), np.float32); parts.append(g); t += len(g) / sr
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
