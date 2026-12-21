"""Bespoke thumbnail for the RAG video (1280x720). Concept: a huge stack of unread pages,
an AI eye whose scan beam lights up ONE pulled-out snippet -> "IT SKIPPED 99%".
Usage: python3 cover.py OUT.png LINE1 LINE2"""
import math, random, sys
import cairocffi as cairo

W, H = 1280, 720
OUT, L1, L2 = sys.argv[1], sys.argv[2], sys.argv[3]
MINT = (0.30, 1.0, 0.75); CYAN = (0.25, 0.85, 1.0); RED = (1.0, 0.2, 0.25); GOLD = (1.0, 0.8, 0.2)
s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
rnd = random.Random(3)


def glow(x, y, r, rgb, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *rgb, a); g.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(g); c.arc(x, y, r, 0, 6.2832); c.fill()


def rrect(x, y, w, h, r):
    c.new_path(); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.arc(x + w - r, y + r, r, 1.5 * math.pi, 0)
    c.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi); c.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi); c.close_path()


# background
g = cairo.LinearGradient(0, 0, W, H); g.add_color_stop_rgb(0, 0.01, 0.02, 0.06); g.add_color_stop_rgb(1, 0.02, 0.10, 0.14)
c.set_source(g); c.paint()
glow(930, 380, 520, CYAN, 0.30)
glow(1010, 300, 260, MINT, 0.18)

# the stack: ~40 visible sheets in perspective, dim = unread
sx, sy = 830, 150
for i in range(40, -1, -1):
    x = sx + i * 4.2; y = sy + i * 9.0
    c.save(); c.translate(x, y); c.transform(cairo.Matrix(1, -0.10, 0.18, 1, 0, 0))
    shade = 0.55 + 0.35 * (1 - i / 40)
    rrect(0, 0, 300, 150, 6); c.set_source_rgb(shade * 0.9, shade * 0.93, shade); c.fill()
    rrect(0, 0, 300, 150, 6); c.set_source_rgba(0, 0, 0, 0.25); c.set_line_width(1.5); c.stroke()
    if i == 0:
        for j in range(6):
            c.set_source_rgba(0.45, 0.5, 0.6, 0.7); c.rectangle(24, 22 + j * 20, 250 - (60 if j % 3 == 2 else 0), 6); c.fill()
    c.restore()
# dim veil over the stack (unread)
g = cairo.LinearGradient(820, 0, 1280, 0); g.add_color_stop_rgba(0, 0, 0.02, 0.06, 0.15); g.add_color_stop_rgba(1, 0, 0.02, 0.06, 0.55)
c.set_source(g); c.rectangle(800, 100, 480, 600); c.fill()
c.save(); c.translate(1235, 560); c.rotate(-math.pi / 2)
c.select_font_face("Montserrat", 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(34); c.set_source_rgba(1, 1, 1, 0.55); c.move_to(0, 0); c.show_text("300 PAGES"); c.restore()

# the AI eye (top-right) and its scan beam
ex, ey = 1150, 95
bx, by = 860, 470          # snippet centre
c.move_to(ex, ey); c.line_to(bx - 150, by - 26); c.line_to(bx + 150, by + 26); c.close_path()
g = cairo.LinearGradient(ex, ey, bx, by); g.add_color_stop_rgba(0, *CYAN, 0.55); g.add_color_stop_rgba(1, *MINT, 0.12)
c.set_source(g); c.fill()
glow(ex, ey, 95, CYAN, 0.8)
c.set_source_rgb(0.02, 0.05, 0.1); c.arc(ex, ey, 44, 0, 6.2832); c.fill()
c.set_source_rgb(*CYAN); c.set_line_width(6); c.arc(ex, ey, 44, 0, 6.2832); c.stroke()
glow(ex, ey, 26, (1, 1, 1), 1.0); c.set_source_rgb(1, 1, 1); c.arc(ex, ey, 12, 0, 6.2832); c.fill()

# the one pulled-out snippet, bright and glowing
glow(bx, by, 230, MINT, 0.55)
c.save(); c.translate(bx, by); c.rotate(-0.08)
rrect(-160, -48, 320, 96, 10); c.set_source_rgb(1, 1, 1); c.fill()
for j in range(3):
    c.set_source_rgb(*((0.05, 0.75, 0.55) if j == 1 else (0.55, 0.6, 0.7))); c.rectangle(-130, -24 + j * 22, 250 - (70 if j == 2 else 0), 9 if j == 1 else 7); c.fill()
c.restore()
# red circle around the snippet
c.save(); c.translate(bx, by); c.scale(1.0, 0.52); c.rotate(-0.08)
c.set_source_rgb(*RED); c.set_line_width(12); c.arc(0, 0, 215, 0.15, 6.0); c.stroke(); c.restore()

# left: vignette for text, then huge text
vg = cairo.LinearGradient(0, 0, 760, 0); vg.add_color_stop_rgba(0, 0, 0, 0, 0.7); vg.add_color_stop_rgba(1, 0, 0, 0, 0)
c.set_source(vg); c.paint()


def big(txt, y, rgb, size, maxw=700):
    c.select_font_face("Montserrat", 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(txt)
    if e[2] > maxw: size *= maxw / e[2]; c.set_font_size(size); e = c.text_extents(txt)
    c.move_to(55 - e[0], y); c.text_path(txt)
    c.set_source_rgb(0, 0, 0); c.set_line_width(size * 0.17); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgb(*rgb); c.fill()


big(L1, 330, (1, 1, 1), 128)
big(L2, 560, MINT, 230, maxw=620)
# series tag
c.select_font_face("Montserrat", 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(34)
c.set_source_rgb(*MINT); rrect(50, 46, 210, 58, 8); c.fill()
c.set_source_rgb(0.02, 0.04, 0.08); c.move_to(70, 87); c.show_text("AI SKILLS")
s.write_to_png(OUT)
print(OUT)
