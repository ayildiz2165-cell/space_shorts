# Reel cut narration: Piper tr_TR-dfki-medium 0.85 -> voice.wav + timing.json
import json, subprocess, sys, os, numpy as np, soundfile as sf
M = sys.argv[1]; SP = sys.argv[2]
LINES = [
 ("Bir kara deliğe düşersen, ufku geçtikten sonra sadece on iki virgül sekiz saniyen kalır.", "12,8 SANİYE", "open", "Fall into a black hole, and after the horizon you have only 12.8 seconds left."),
 ("Küçük bir kara delik seni daha ufka varmadan spagetti gibi uzatır.", "SPAGETTİ", "spag", "A small black hole stretches you like spaghetti before you even reach the horizon."),
 ("Galaksimizin merkezindeki dev ise, Güneş'in dört milyon katı.", "4 MİLYON × GÜNEŞ", "sgra", "The giant at the centre of our galaxy is four million times the Sun's mass."),
 ("Onun ufkunu geçerken hiçbir şey hissetmezsin.", "HİÇBİR ŞEY HİSSETMEZSİN", "zoom", "Crossing its horizon, you feel nothing."),
 ("Dışarıdaki arkadaşın ise seni ufukta donmuş görür.", "UFUKTA DONARSIN", "frozen", "Your friend outside sees you frozen at the edge."),
 ("İçeride her yol merkeze çıkar. Yani bir kara deliğe düşersen,", "HER YOL MERKEZE", "inside", "Inside, every path leads to the centre. So if you fall into a black hole,"),
]
sr = 22050; parts = []; meta = []; t = 0.0
for i, (tr, cap, sc, en) in enumerate(LINES):
    out = f"{SP}/r{i}.wav"
    subprocess.run([sys.executable, "-m", "piper", "-m", f"{M}/tr.onnx", "--length-scale", "0.85", "-f", out], input=tr.encode(), check=True, capture_output=True)
    a, sr = sf.read(out, dtype="float32")
    idx = np.where(np.abs(a) > 0.01)[0]; a = a[max(0, idx[0] - 100): idx[-1] + (300 if i == 5 else 700)]
    meta.append({"i": i, "start": round(t, 3), "end": round(t + len(a) / sr, 3), "tr": tr, "cap": cap, "scene": sc, "en": en})
    parts.append(a); t += len(a) / sr
    if i < 5: g = np.zeros(int(sr * 0.12), np.float32); parts.append(g); t += len(g) / sr
audio = np.concatenate(parts); audio = audio / np.abs(audio).max() * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": round(t, 3), "lines": meta}, open("timing.json", "w"), indent=1, ensure_ascii=False)
print(round(t, 2), [round(m["end"] - m["start"], 2) for m in meta])
