"""Bespoke thumbnail (1280x720) for "How Long Would It Take to Reach the Nearest Star?".
Concept: (a) claim: our fastest escaping probe needs 73,000 years; (b) metaphor: tiny Voyager on the left,
a long dotted path to a huge glowing red star on the right; (c) wonder: "how can anything get there in 20?"
Usage: python3 cover.py OUT.png VARIANT   (A = "73,000 YEARS", B = "ONLY 20 YEARS?")"""
import math, sys
import numpy as np, cv2, cairocffi as cairo

W, H = 1280, 720
OUT, VAR = sys.argv[1], sys.argv[2]
src = cv2.imread("/home/claude/work/nasa/PIA17462.jpg").astype(np.float32) / 255
# crop the probe region (left part of the concept art), probe ends up bottom-left-centre
h, w = src.shape[:2]
crop = src[int(h * 0.05):int(h * 0.80), int(w * 0.30):int(w * 0.30 + (h * 0.75) * 16 / 9)]
img = cv2.resize(crop, (W, H), interpolation=cv2.INTER_AREA) * 0.55
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
def glow(x, y, r, bgr, a):
    img[:] += np.exp(-((XX - x) ** 2 + (YY - y) ** 2) / (r * r))[..., None] * np.array(bgr, np.float32) * a
sx, sy = (1030, 330) if VAR == "A" else (1040, 300)
glow(sx, sy, 330, (0.12, 0.25, 1.0), 0.75); glow(sx, sy, 140, (0.35, 0.55, 1.0), 0.9); glow(sx, sy, 55, (0.8, 0.9, 1.0), 1.4)
# star spikes
for ang in (0.2, 0.2 + math.pi / 2):
    for sgn in (1, -1):
        for k in range(1, 60):
            x = sx + sgn * math.cos(ang) * k * 8; y = sy + sgn * math.sin(ang) * k * 8
            if 0 <= x < W and 0 <= y < H: cv2.circle(img, (int(x), int(y)), 3, (0.6, 0.75, 1.0), -1)
img = cv2.GaussianBlur(img, (0, 0), 0.6)
vig = 1 - 0.5 * np.clip(((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2 - 0.3, 0, 1)
img = np.clip(img * vig[..., None], 0, 1)
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
arr = np.ndarray((H, W, 4), np.uint8, s.get_data()); arr[..., :3] = (img * 255).astype(np.uint8); arr[..., 3] = 255; s.mark_dirty()
def text(t, x, y, size, rgb, stroke=14, align="l"):
    c.select_font_face("Montserrat", 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    tw = c.text_extents(t)[4]; xx = x if align == "l" else x - tw / 2
    c.move_to(xx, y); c.text_path(t); c.set_source_rgb(0, 0, 0); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgb(*rgb); c.fill()
# dotted path from probe area (lower left) to the star
px, py = (470, 560) if VAR == "A" else (430, 600)
c.set_source_rgba(1, 1, 1, 0.85); c.set_line_width(5); c.set_dash([4, 16]); c.set_line_cap(cairo.LINE_CAP_ROUND)
c.move_to(760, 430); c.curve_to(850, 420, 930, 390, sx - 95, sy + 30); c.stroke(); c.set_dash([])
# red circle on the tiny probe
c.set_source_rgb(1, 0.15, 0.15); c.set_line_width(10); c.arc(sx, sy, 92, 0, 2 * math.pi); c.stroke()
c.select_font_face('Montserrat', 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(34); tw = c.text_extents('NEAREST STAR')[4]
c.move_to(sx - tw / 2, sy + 150); c.text_path('NEAREST STAR'); c.set_source_rgb(0,0,0); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgb(1,1,1); c.fill()
if VAR == "A":
    text("73,000", 48, 205, 168, (1, 0.8, 0.2))
    text("YEARS", 54, 345, 140, (1, 1, 1))
else:
    text("ONLY", 48, 180, 120, (1, 1, 1))
    text("20 YEARS?", 48, 330, 150, (1, 0.8, 0.2))
# series tag
c.select_font_face("Montserrat", 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(26)
c.new_sub_path(); c.arc(70, 40, 20, math.pi / 2, 1.5 * math.pi); c.arc(270, 40, 20, -math.pi / 2, math.pi / 2); c.close_path()
c.set_source_rgba(0.02, 0.04, 0.1, 0.8); c.fill(); c.move_to(62, 49); c.set_source_rgb(1, 0.78, 0.22); c.show_text("SPACE · COSMOS TV")
s.write_to_png(OUT)
print("ok", OUT)
