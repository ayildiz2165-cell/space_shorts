import json, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

LINES = [
    "On Venus, a single day lasts longer than an entire year.",
    "Venus takes two hundred forty-three Earth days to spin once on its axis.",
    "But it circles the Sun in just two hundred twenty-five.",
    "So a Venus birthday comes around before the day is even over.",
    "And it gets stranger. Venus spins backwards.",
    "Stand on its surface, and the Sun rises in the west, and sets in the east.",
    "Not that you'd last long. The ground is over four hundred sixty degrees Celsius. Hot enough to melt lead.",
    "Follow for a new space fact every day.",
]
# On-screen caption text (numbers as digits)
CAPS = [
    "On Venus, a single day lasts longer than an entire year.",
    "Venus takes 243 Earth days to spin once on its axis.",
    "But it circles the Sun in just 225.",
    "So a Venus birthday comes around before the day is even over.",
    "And it gets stranger. Venus spins backwards.",
    "Stand on its surface, and the Sun rises in the west, and sets in the east.",
    "Not that you'd last long. The ground is over 460°C. Hot enough to melt lead.",
    "Follow for a new space fact every day.",
]
k = Kokoro("/home/claude/models/kokoro.onnx", "/home/claude/models/voices.bin")
sr = 24000
parts, meta, t = [], [], 0.0
gap = np.zeros(int(sr * 0.28), dtype=np.float32)
lead = np.zeros(int(sr * 0.15), dtype=np.float32)
parts.append(lead); t += len(lead) / sr
for i, (line, cap) in enumerate(zip(LINES, CAPS)):
    a, sr = k.create(line, voice="am_michael", speed=1.08, lang="en-us")
    a = a.astype(np.float32)
    # trim silence
    idx = np.where(np.abs(a) > 0.01)[0]
    a = a[max(0, idx[0] - 400): idx[-1] + 1200]
    meta.append({"i": i, "start": t, "end": t + len(a) / sr, "cap": cap})
    parts.append(a); t += len(a) / sr
    parts.append(gap); t += len(gap) / sr
audio = np.concatenate(parts)
audio = audio / max(1e-6, np.abs(audio).max()) * 0.89
sf.write("voice.wav", audio, sr)
json.dump({"total": t, "lines": meta}, open("timing.json", "w"), indent=1)
print(round(t, 2))
