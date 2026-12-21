import json, sys, subprocess
from render import frame, LINES
from PIL import Image
import numpy as np
ts = [float(x) for x in sys.argv[2:]] if len(sys.argv) > 2 else [l["start"] + 0.75 * (l["end"] - l["start"]) for l in LINES]
out = sys.argv[1]
ims = []
for t in ts:
    s = frame(t); s.flush()
    a = np.frombuffer(s.get_data(), np.uint8).reshape(1080, 1920, 4)[..., [2, 1, 0]]
    ims.append(Image.fromarray(a.copy()).resize((640, 360)))
cols = 3; rows = (len(ims) + cols - 1) // cols
for p in range(0, rows, 4):
    sheet = Image.new("RGB", (640 * cols, 360 * 4))
    for i, im in enumerate(ims[p * cols:(p + 4) * cols]):
        sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
    sheet.save(f"{out}_{p // 4}.png")
print(len(ims))
