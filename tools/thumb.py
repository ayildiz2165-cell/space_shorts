"""Cosmos & Code thumbnail engine (1280x720 PNG).

Usage:
  python3 tools/thumb.py OUT.png --series space|ai --l1 "7 PLANETS" --l2 "TOO WEIRD" \
      [--badge "EP 1"] [--visual planet|blackhole|sun|brain|chip] [--hue 0..1]

Rules baked in: max ~4 words over 2 lines, huge text on the left with thick
outline, one bold visual on the right, high contrast, red attention arrow,
series color tag top-left, nothing important in the bottom-right corner
(YouTube puts the duration stamp there).
"""
import argparse, colorsys, math, random
import cairocffi as cairo

W, H = 1280, 720
FONT = "Montserrat"
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("--series", default="space"); ap.add_argument("--l1", required=True)
ap.add_argument("--l2", default=""); ap.add_argument("--badge", default=""); ap.add_argument("--visual", default="")
ap.add_argument("--hue", type=float, default=None); ap.add_argument("--seed", type=int, default=1)
A = ap.parse_args()
rnd = random.Random(A.seed)
space = A.series == "space"
visual = A.visual or ("planet" if space else "brain")
hue = A.hue if A.hue is not None else (0.75 if space else 0.55)
ACC = colorsys.hsv_to_rgb(hue, 0.75, 1.0)
ACC2 = colorsys.hsv_to_rgb((hue + 0.12) % 1, 0.8, 1.0)
GOLD = (1.0, 0.80, 0.18)
HL = GOLD if space else (0.3, 1.0, 0.75)

s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)


def glow(x, y, r, rgb, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *rgb, a); g.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(g); c.arc(x, y, r, 0, 2 * math.pi); c.fill()


# background
g = cairo.LinearGradient(0, 0, W, H)
g.add_color_stop_rgb(0, 0.02, 0.02, 0.07); g.add_color_stop_rgb(1, *[v * 0.25 for v in ACC])
c.set_source(g); c.paint()
for _ in range(260 if space else 0):
    c.set_source_rgba(1, 1, 1, rnd.uniform(0.3, 0.9)); c.arc(rnd.uniform(0, W), rnd.uniform(0, H), rnd.choice([0.8, 1.2, 1.8]), 0, 2 * math.pi); c.fill()
if not space:  # circuit grid
    c.set_line_width(2)
    for _ in range(40):
        x, y = rnd.randrange(0, W, 40), rnd.randrange(0, H, 40)
        c.set_source_rgba(*ACC, 0.18); c.move_to(x, y)
        for _ in range(3):
            x += rnd.choice([-80, 0, 80]); y += rnd.choice([-80, 0, 80]); c.line_to(x, y)
        c.stroke(); c.arc(x, y, 4, 0, 2 * math.pi); c.fill()

# visual (right side)
cx, cy = 980, 370
glow(cx, cy, 420, ACC, 0.55)
if visual == "planet":
    R = 225
    c.save(); c.arc(cx, cy, R, 0, 2 * math.pi); c.clip()
    pg = cairo.LinearGradient(cx - R, cy - R, cx + R, cy + R); pg.add_color_stop_rgb(0, *ACC2); pg.add_color_stop_rgb(0.6, *ACC); pg.add_color_stop_rgb(1, 0.05, 0.02, 0.12)
    c.set_source(pg); c.paint()
    for i in range(10):
        c.set_source_rgba(1, 1, 1, 0.07 if i % 2 else 0.0); c.rectangle(cx - R, cy - R + i * 2 * R / 10, 2 * R, R / 10); c.fill()
    sh = cairo.RadialGradient(cx - 80, cy - 80, 30, cx, cy, R * 1.05); sh.add_color_stop_rgba(0, 1, 1, 1, 0.25); sh.add_color_stop_rgba(0.6, 0, 0, 0, 0); sh.add_color_stop_rgba(1, 0, 0, 0, 0.7)
    c.set_source(sh); c.paint(); c.restore()
elif visual == "blackhole":
    for k in range(30, 0, -1):
        c.set_source_rgba(*(GOLD if k % 2 else ACC2), 0.05 + 0.02 * (30 - k) / 30)
        c.save(); c.translate(cx, cy); c.scale(1, 0.32); c.arc(0, 0, 120 + k * 9, 0, 2 * math.pi); c.restore(); c.set_line_width(10); c.stroke()
    c.set_source_rgb(0, 0, 0); c.arc(cx, cy, 130, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(*GOLD, 0.9); c.set_line_width(6); c.arc(cx, cy, 134, 0, 2 * math.pi); c.stroke()
elif visual == "sun":
    glow(cx, cy, 380, GOLD, 0.9); c.set_source_rgb(1, 0.97, 0.8); c.arc(cx, cy, 190, 0, 2 * math.pi); c.fill()
elif visual in ("brain", "chip"):
    if visual == "chip":
        c.set_source_rgb(0.08, 0.1, 0.16); c.rectangle(cx - 170, cy - 170, 340, 340); c.fill()
        c.set_source_rgba(*ACC, 1); c.set_line_width(6); c.rectangle(cx - 170, cy - 170, 340, 340); c.stroke()
        for i in range(8):
            o = -150 + i * 43
            for (x1, y1, x2, y2) in ((cx + o, cy - 170, cx + o, cy - 230), (cx + o, cy + 170, cx + o, cy + 230), (cx - 170, cy + o, cx - 230, cy + o), (cx + 170, cy + o, cx + 230, cy + o)):
                c.move_to(x1, y1); c.line_to(x2, y2); c.stroke()
        c.select_font_face(FONT, 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(130); e = c.text_extents("AI")
        c.move_to(cx - e[2] / 2 - e[0], cy + e[3] / 2); c.set_source_rgb(*HL); c.show_text("AI")
    else:  # neural "brain": two lobes of connected nodes
        pts = []
        for lobe in (-1, 1):
            for _ in range(30):
                a, r = rnd.uniform(0, 2 * math.pi), 200 * math.sqrt(rnd.random())
                pts.append((cx + lobe * 95 + r * math.cos(a) * 0.8, cy + r * math.sin(a) * 0.95))
        c.set_line_width(2.5)
        for i, p in enumerate(pts):
            for q in pts[i + 1:]:
                if math.dist(p, q) < 95:
                    c.set_source_rgba(*ACC, 0.55); c.move_to(*p); c.line_to(*q); c.stroke()
        for p in pts:
            glow(*p, 18, HL, 0.7); c.set_source_rgb(1, 1, 1); c.arc(*p, 5.5, 0, 2 * math.pi); c.fill()

# vignette for text legibility
vg = cairo.LinearGradient(0, 0, W * 0.7, 0); vg.add_color_stop_rgba(0, 0, 0, 0, 0.75); vg.add_color_stop_rgba(1, 0, 0, 0, 0)
c.set_source(vg); c.paint()


def big(txt, y, rgb, maxw=600, size=150):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(txt)
    if e[2] > maxw: size *= maxw / e[2]; c.set_font_size(size); e = c.text_extents(txt)
    c.move_to(60 - e[0], y); c.text_path(txt)
    c.set_source_rgb(0, 0, 0); c.set_line_width(size * 0.16); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgb(*rgb); c.fill()
    return e[2]


l1 = A.l1.upper(); l2 = A.l2.upper()
if l2:
    big(l1, 330, (1, 1, 1)); w2 = big(l2, 500, HL)
else:
    w2 = big(l1, 420, HL)

# red attention arrow pointing at the visual
ax, ay = 660, 610
c.set_source_rgb(1, 0.18, 0.2); c.set_line_width(16); c.set_line_cap(cairo.LINE_CAP_ROUND)
c.move_to(ax - 40, ay + 20); c.curve_to(ax + 60, ay + 30, ax + 120, ay - 30, ax + 150, ay - 110); c.stroke()
tip = (ax + 165, ay - 140)
c.move_to(*tip); c.line_to(tip[0] - 50, tip[1] + 35); c.line_to(tip[0] + 18, tip[1] + 62); c.close_path(); c.fill()

# series tag + badge
tag = "SPACE" if space else "AI SKILLS"
c.select_font_face(FONT, 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(38); e = c.text_extents(tag)
c.set_source_rgb(*(GOLD if space else (0.3, 1.0, 0.75))); c.rectangle(50, 50, e[4] + 40, 62); c.fill()
c.set_source_rgb(0.03, 0.03, 0.08); c.move_to(70, 96); c.show_text(tag)
if A.badge:
    c.set_font_size(34); e2 = c.text_extents(A.badge)
    c.set_source_rgb(1, 0.18, 0.2); c.rectangle(80 + e[4] + 30, 50, e2[4] + 36, 62); c.fill()
    c.set_source_rgb(1, 1, 1); c.move_to(80 + e[4] + 48, 94); c.show_text(A.badge)
s.write_to_png(A.out)
print(A.out)
