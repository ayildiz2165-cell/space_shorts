"""Cosmos & Code brand assets: profile picture (800x800) and banner (2560x1440)."""
import cairocffi as cairo, math, random, sys, os

NAVY = (0.03, 0.05, 0.14)
GOLD = (1.0, 0.78, 0.22)
CYAN = (0.25, 0.85, 1.0)
VIOLET = (0.55, 0.35, 1.0)
FONT = "Montserrat"
OUT = sys.argv[1] if len(sys.argv) > 1 else "."


def stars(c, w, h, n, seed=3):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        r = rnd.choice([0.7, 1.0, 1.3, 1.8, 2.4])
        c.set_source_rgba(1, 1, 1, rnd.uniform(0.25, 0.9)); c.arc(x, y, r, 0, 2 * math.pi); c.fill()


def glow(c, x, y, r, rgb, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *rgb, a); g.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(g); c.arc(x, y, r, 0, 2 * math.pi); c.fill()


def planet(c, cx, cy, R, net=True):
    glow(c, cx, cy, R * 1.7, VIOLET, 0.45)
    c.save(); c.arc(cx, cy, R, 0, 2 * math.pi); c.clip()
    g = cairo.LinearGradient(cx - R, cy - R, cx + R, cy + R)
    g.add_color_stop_rgb(0, *CYAN); g.add_color_stop_rgb(0.55, *VIOLET); g.add_color_stop_rgb(1, 0.12, 0.06, 0.35)
    c.set_source(g); c.paint()
    if net:  # neural-network lattice on the planet = "code"
        rnd = random.Random(11)
        pts = [(cx + rnd.uniform(-R, R) * 0.85, cy + rnd.uniform(-R, R) * 0.85) for _ in range(16)]
        pts = [p for p in pts if (p[0] - cx) ** 2 + (p[1] - cy) ** 2 < (R * 0.88) ** 2]
        c.set_line_width(max(1.5, R * 0.018))
        for i, a in enumerate(pts):
            for b in pts[i + 1:]:
                if math.dist(a, b) < R * 0.7:
                    c.set_source_rgba(1, 1, 1, 0.35); c.move_to(*a); c.line_to(*b); c.stroke()
        for p in pts:
            c.set_source_rgba(1, 1, 1, 0.9); c.arc(*p, R * 0.045, 0, 2 * math.pi); c.fill()
    sh = cairo.RadialGradient(cx - R * 0.4, cy - R * 0.4, R * 0.2, cx, cy, R * 1.05)
    sh.add_color_stop_rgba(0, 1, 1, 1, 0.18); sh.add_color_stop_rgba(0.6, 0, 0, 0, 0); sh.add_color_stop_rgba(1, 0, 0, 0.05, 0.55)
    c.set_source(sh); c.paint(); c.restore()


def ring(c, cx, cy, R, tilt, lw, front):
    """Orbit ring; front=True draws only the half in front of the planet."""
    c.save(); c.translate(cx, cy); c.rotate(tilt); c.scale(1, 0.28)
    c.set_line_width(lw / 0.28 * 0.28)
    c.new_path()
    if front: c.arc(0, 0, R, 0, math.pi)
    else: c.arc(0, 0, R, math.pi, 2 * math.pi)
    c.restore()
    c.set_source_rgba(*GOLD, 0.95); c.set_line_width(lw); c.stroke()


def logo(c, cx, cy, R):
    ring(c, cx, cy, R * 1.75, -0.35, R * 0.09, front=False)
    planet(c, cx, cy, R)
    ring(c, cx, cy, R * 1.75, -0.35, R * 0.09, front=True)
    # satellite / data node on the ring
    a = 0.55; rx, ry = R * 1.75 * math.cos(a), R * 1.75 * 0.28 * math.sin(a)
    x = cx + rx * math.cos(-0.35) - ry * math.sin(-0.35); y = cy + rx * math.sin(-0.35) + ry * math.cos(-0.35)
    glow(c, x, y, R * 0.35, GOLD, 0.8); c.set_source_rgb(1, 0.95, 0.8); c.arc(x, y, R * 0.11, 0, 2 * math.pi); c.fill()


def text(c, s, x, y, size, rgb, a=1, align="c", weight=cairo.FONT_WEIGHT_BOLD, spacing=0):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight); c.set_font_size(size)
    tw = c.text_extents(s)[4] + spacing * (len(s) - 1)
    ox = x - tw / 2 if align == "c" else x
    for ch in s:
        c.move_to(ox, y); c.text_path(ch); ox += c.text_extents(ch)[4] + spacing
    c.set_source_rgba(*rgb, a); c.fill()
    return tw


# ---------- profile picture ----------
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 800, 800); c = cairo.Context(s)
g = cairo.RadialGradient(400, 400, 50, 400, 400, 560)
g.add_color_stop_rgb(0, 0.09, 0.10, 0.28); g.add_color_stop_rgb(1, *NAVY)
c.set_source(g); c.paint(); stars(c, 800, 800, 140)
logo(c, 400, 400, 175)
s.write_to_png(os.path.join(OUT, "profile_800.png"))

# ---------- banner 2560x1440 (safe area 1546x423 centered) ----------
W, H = 2560, 1440
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
g = cairo.LinearGradient(0, 0, W, 0)
g.add_color_stop_rgb(0, 0.02, 0.03, 0.10); g.add_color_stop_rgb(0.5, *NAVY); g.add_color_stop_rgb(1, 0.06, 0.04, 0.16)
c.set_source(g); c.paint(); stars(c, W, H, 1300)
glow(c, 330, 720, 600, VIOLET, 0.20); glow(c, 2300, 720, 600, CYAN, 0.14)
# left: space side (ringed planet), right: AI side (network)
logo(c, 330, 720, 120)
rnd = random.Random(5)
nodes = [(rnd.uniform(2110, 2480), rnd.uniform(560, 880)) for _ in range(22)]
c.set_line_width(2)
for i, a in enumerate(nodes):
    for b in nodes[i + 1:]:
        if math.dist(a, b) < 170:
            c.set_source_rgba(*CYAN, 0.35); c.move_to(*a); c.line_to(*b); c.stroke()
for p in nodes:
    glow(c, *p, 22, CYAN, 0.6); c.set_source_rgba(1, 1, 1, 0.95); c.arc(*p, 5, 0, 2 * math.pi); c.fill()
# center text inside safe area
text(c, "COSMOS", W / 2 - 25, 700, 120, (1, 1, 1), align="c", spacing=6) if False else None
c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(124)
w1 = c.text_extents("COSMOS ")[4]; w2 = c.text_extents("& ")[4]; w3 = c.text_extents("CODE")[4]
x0 = W / 2 - (w1 + w2 + w3) / 2
for word, col, w in (("COSMOS ", (1, 1, 1), w1), ("& ", GOLD, w2), ("CODE", CYAN, w3)):
    c.move_to(x0, 715); c.text_path(word); c.set_source_rgb(*col); c.fill(); x0 += w
text(c, "SPACE WONDERS  ·  AI SKILLS  ·  NEW VIDEO EVERY DAY", W / 2, 800, 40, (0.85, 0.88, 1), weight=cairo.FONT_WEIGHT_NORMAL, spacing=2)
# pill
c.new_path(); c.arc(W / 2 - 430 + 34, 880, 34, math.pi / 2, 3 * math.pi / 2); c.arc(W / 2 + 430 - 34, 880, 34, -math.pi / 2, math.pi / 2); c.close_path()
c.set_source_rgba(*GOLD, 0.95); c.fill()
text(c, "SHORTS DAILY  ·  LONG VIDEOS MON / WED / FRI", W / 2, 893, 27, NAVY, spacing=1)
s.write_to_png(os.path.join(OUT, "banner_2560x1440.png"))
print("ok")
