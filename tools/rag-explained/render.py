"""Long video renderer — AI Skills: How AI reads your files (RAG explained). 1920x1080 @30fps.
Usage: python3 render.py stills t1 t2 ...  |  python3 render.py  (renders seg_*.mp4 + list.txt in scenes/)"""
import cairocffi as cairo, json, math, random, subprocess, os, sys
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1920, 1080, 30
T = json.load(open("timing.json"))
LINES, CHS = T["lines"], T["chapters"]
END = T["total"]
FONT = "Montserrat"
B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
MINT = (0.30, 1.0, 0.75); CYAN = (0.25, 0.85, 1.0); CORAL = (1.0, 0.40, 0.42)
GOLD = (1.0, 0.78, 0.22); VIOLET = (0.62, 0.50, 1.0)
WHITE = (1, 1, 1); SOFT = (0.76, 0.84, 0.95); INK = (0.03, 0.05, 0.10); DIM = (0.45, 0.55, 0.68)

LT = {}
for L in LINES: LT[(L["ch"], L["li"])] = L


def ls(ch, li): return LT[(ch, li)]["start"]
def le(ch, li): return LT[(ch, li)]["end"]


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def eo(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def bo(x):
    x = max(0.0, min(1.0, x)); s = 1.70158; x -= 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, k): return a + (b - a) * k


# ---------------- background layers (painted once) ----------------
BW, BH = W + 400, H + 300
random.seed(7)
bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, BW, BH)
c = cairo.Context(bg)
g = cairo.LinearGradient(0, 0, BW, BH)
g.add_color_stop_rgb(0, 0.012, 0.025, 0.065); g.add_color_stop_rgb(0.55, 0.018, 0.04, 0.10); g.add_color_stop_rgb(1, 0.01, 0.06, 0.085)
c.set_source(g); c.paint()
for _ in range(18):
    x, y, r = random.uniform(0, BW), random.uniform(0, BH), random.uniform(260, 620)
    col = random.choice([(0.10, 0.55, 0.75), (0.25, 0.20, 0.70), (0.05, 0.60, 0.50)])
    rg = cairo.RadialGradient(x, y, 0, x, y, r); rg.add_color_stop_rgba(0, *col, 0.10); rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg); c.paint()
# perspective floor grid (lower half)
c.set_line_width(1.2)
hy = BH * 0.58
for i in range(-30, 31):
    c.set_source_rgba(0.4, 0.85, 1, 0.05); c.move_to(BW / 2 + i * 18, hy); c.line_to(BW / 2 + i * 260, BH); c.stroke()
for j in range(1, 16):
    y = hy + (BH - hy) * (j / 15) ** 2
    c.set_source_rgba(0.4, 0.85, 1, 0.045); c.move_to(0, y); c.line_to(BW, y); c.stroke()
for _ in range(120):
    c.set_source_rgba(0.7, 0.9, 1, random.uniform(0.05, 0.25)); c.arc(random.uniform(0, BW), random.uniform(0, hy), random.uniform(0.6, 1.6), 0, 6.283); c.fill()
bg.flush()
arr = np.frombuffer(bg.get_data(), np.uint8).reshape(BH, BW, 4).copy()
img = Image.fromarray(arr, "RGBA").resize((BW // 4, BH // 4)).filter(ImageFilter.GaussianBlur(9)).resize((BW, BH), Image.BILINEAR)
barr = np.array(img).copy()
barr[..., :3] = np.clip(barr[..., :3].astype(np.int16) + 14, 0, 255).astype(np.uint8)
bgblur = cairo.ImageSurface.create_for_data(bytearray(barr.tobytes()), cairo.FORMAT_ARGB32, BW, BH)
random.seed(11)
BOKEH = [(random.uniform(0, W), random.uniform(0, H), random.uniform(30, 90), random.choice([CYAN, MINT, VIOLET]), random.uniform(0.02, 0.06)) for _ in range(16)]
DUST = [(random.uniform(0, W), random.uniform(0, H), random.uniform(6, 22), random.uniform(1.2, 3.0)) for _ in range(55)]
BGOFF = [0, 0]


def bg_offset(t):
    return -200 + 120 * math.sin(t * 0.045), -150 + 70 * math.sin(t * 0.031 + 1)


# ---------------- drawing helpers ----------------
def font(c, size, w=B): c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)


def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, align="c"):
    if a <= 0.003: return 0
    font(c, size, w)
    xb, yb, tw, th, xa, ya = c.text_extents(s)
    ox = x - (tw / 2 + xb) if align == "c" else (x if align == "l" else x - tw - xb)
    c.move_to(ox, y); c.set_source_rgba(*rgb, a); c.show_text(s); c.new_path()
    return xa


def tw_(c, s, size, w=B): font(c, size, w); return c.text_extents(s)[4]


def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_path(); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.arc(x + w - r, y + r, r, 1.5 * math.pi, 0)
    c.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi); c.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi); c.close_path()


def box(c, x, y, w, h, r, rgb, a, border=None, ba=1.0, lw=3):
    rrect(c, x, y, w, h, r); c.set_source_rgba(*rgb, a); c.fill()
    if border:
        rrect(c, x, y, w, h, r); c.set_source_rgba(*border, ba); c.set_line_width(lw); c.stroke()


def glow(c, x, y, r, rgb, a):
    if a <= 0: return
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *rgb, a); g.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(g); c.arc(x, y, r, 0, 6.2832); c.fill()


def glass(c, x, y, w, h, a=1.0, acc=CYAN, r=26, tint=0.07, bw=2.0):
    """Glassmorphism panel: soft shadow, blurred backdrop, frosted tint, light rim."""
    if a <= 0.003: return
    for i in range(4):
        e = 6 + i * 9
        rrect(c, x - e * 0.5, y + 10 + e * 0.4, w + e, h + e * 0.5, r + e * 0.5); c.set_source_rgba(0, 0, 0, 0.10 * a); c.fill()
    c.save(); rrect(c, x, y, w, h, r); c.clip()
    c.save(); c.identity_matrix(); c.set_source_surface(bgblur, *BGOFF); c.paint_with_alpha(0.92 * a); c.restore()
    g = cairo.LinearGradient(x, y, x + w * 0.4, y + h)
    g.add_color_stop_rgba(0, 1, 1, 1, (tint + 0.06) * a); g.add_color_stop_rgba(1, 1, 1, 1, tint * 0.4 * a)
    c.set_source(g); c.paint()
    glow(c, x + w * 0.15, y, max(w, h) * 0.55, acc, 0.10 * a)
    c.restore()
    rrect(c, x, y, w, h, r)
    g = cairo.LinearGradient(x, y, x + w, y + h)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.45 * a); g.add_color_stop_rgba(0.5, *acc, 0.25 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0.08 * a)
    c.set_source(g); c.set_line_width(bw); c.stroke()


def wrap(c, s, size, maxw, w=B):
    font(c, size, w); out, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if c.text_extents(trial)[4] > maxw and cur: out.append(cur); cur = word
        else: cur = trial
    if cur: out.append(cur)
    return out


def typed(c, s, x, y, size, prog, rgb=WHITE, a=1.0, w=N, maxw=800, lh=1.35, cursor=True, t=0):
    """Typewriter text, wrapped; returns number of lines."""
    lines = wrap(c, s, size, maxw, w)
    n = int(len(s) * max(0, min(1, prog))); done = 0
    for j, l in enumerate(lines):
        part = l[:max(0, n - done)]; done += len(l) + 1
        if part: text(c, part, x, y + j * size * lh, size, rgb, a, w, "l")
        if cursor and 0 < prog < 1 and done - len(l) - 1 <= n <= done:
            cx_ = x + tw_(c, part, size, w) + 4
            if int(t * 4) % 2 == 0:
                c.set_source_rgba(*MINT, a); c.rectangle(cx_, y + j * size * lh - size * 0.8, 3, size * 0.95); c.fill()
    return len(lines)


def pill(c, s, x, y, size, fg, bgc, a=1.0, pad=22, align="c"):
    w_ = tw_(c, s, size) + pad * 2; h_ = size * 1.75
    x0 = x - w_ / 2 if align == "c" else x
    box(c, x0, y - h_ / 2, w_, h_, h_ / 2, bgc, a)
    text(c, s, x0 + w_ / 2, y + size * 0.36, size, fg, a)
    return w_


def check(c, x, y, s, a=1.0, col=MINT):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.set_source_rgba(*col, a); c.arc(0, 0, 30, 0, 6.2832); c.fill()
    c.set_source_rgba(*INK, a); c.set_line_width(7); c.set_line_cap(1); c.set_line_join(1)
    c.move_to(-13, 1); c.line_to(-3, 11); c.line_to(14, -9); c.stroke(); c.restore()


def cross(c, x, y, s, a=1.0, col=CORAL):
    c.save(); c.translate(x, y); c.scale(s, s)
    c.set_source_rgba(*col, a); c.arc(0, 0, 30, 0, 6.2832); c.fill()
    c.set_source_rgba(*INK, a); c.set_line_width(7); c.set_line_cap(1)
    c.move_to(-11, -11); c.line_to(11, 11); c.move_to(11, -11); c.line_to(-11, 11); c.stroke(); c.restore()


def page_icon(c, x, y, w, h, a=1.0, col=WHITE, lines=6, hl=-1, hlcol=MINT, fill=0.9):
    if a <= 0: return
    box(c, x, y, w, h, max(3, w * 0.06), (0.93, 0.95, 0.99), fill * a)
    for i in range(lines):
        ly = y + h * 0.16 + i * h * 0.72 / max(1, lines)
        ww = w * (0.72 if i % 3 == 2 else 0.8)
        c.set_source_rgba(*(hlcol if i == hl else (0.55, 0.62, 0.75)), a * (1 if i == hl else 0.8))
        c.rectangle(x + w * 0.1, ly, ww, max(1.5, h * 0.035)); c.fill()


def stamp(c, s, x, y, k, col=CORAL, size=70, rot=-0.15):
    if k <= 0: return
    c.save(); c.translate(x, y); c.rotate(rot); sc = 1.7 - 0.7 * eo(k); c.scale(sc, sc)
    w_ = tw_(c, s, size) + 60
    box(c, -w_ / 2, -size * 0.85, w_, size * 1.5, 14, col, 0.15 * min(1, k), border=col, ba=min(1, k), lw=7)
    text(c, s, 0, size * 0.3, size, col, min(1, k)); c.restore()


def focus(c, a):
    """Depth-of-field: blur & darken everything drawn so far (active card goes on top)."""
    if a <= 0: return
    c.save(); c.identity_matrix(); c.set_source_surface(bgblur, *BGOFF); c.paint_with_alpha(0.85 * a)
    c.set_source_rgba(0.0, 0.02, 0.05, 0.35 * a); c.paint(); c.restore()


def recap(c, t, ch, li, s, col=MINT):
    k = eo((t - ls(ch, li)) / 0.4)
    if k <= 0: return
    focus(c, k)
    c.save(); c.translate(W / 2, 470); sc = 0.9 + 0.1 * bo(k); c.scale(sc, sc)
    glass(c, -560, -150, 1120, 300, k, col, r=34, tint=0.10)
    pill(c, "RECAP", 0, -85, 30, INK, col, k)
    lines = wrap(c, s, 54, 1000)
    for j, l in enumerate(lines): text(c, l, 0, 10 + j * 70 - (len(lines) - 1) * 20, 54, WHITE, k)
    c.restore()


def tilt(c, cx, cy, t, amt=1.0):
    """Gentle pseudo-3D tilt: slight shear + scale oscillation around a pivot."""
    c.translate(cx, cy)
    sx = 1 + 0.012 * amt * math.sin(t * 0.7)
    c.transform(cairo.Matrix(sx, 0.006 * amt * math.sin(t * 0.5), 0.010 * amt * math.sin(t * 0.6 + 1), 1, 0, 0))
    c.translate(-cx, -cy)


# ---------------- Chapter 0: cold open ----------------
CH0_PAGES = [(i % 30, i // 30) for i in range(300)]
random.seed(5)
HOT = set(random.sample(range(300), 4))


def ch0(c, t):
    k0 = 1.0 if t < 0.05 else 1.0
    # L0 hook — fully composed at frame 0
    s1 = ls(0, 1)
    out0 = ease((t - s1 + 0.3) / 0.5)
    if out0 < 1:
        a = 1 - out0
        c.save(); tilt(c, 1350, 520, t)
        # stacked handbook
        for i in range(9, -1, -1):
            page_icon(c, 1180 + i * 9, 230 - i * 9 + 6 * math.sin(t * 2 + i), 340, 440, a, hl=3 if i == 0 else -1)
        text(c, "HANDBOOK.pdf", 1350, 740, 40, WHITE, a)
        text(c, "300 pages", 1350, 790, 32, SOFT, a, N)
        # eye with strike
        ex, ey = 1350, 450
        glow(c, ex, ey, 180, CORAL, 0.25 * a)
        c.set_source_rgba(*INK, 0.85 * a); c.arc(ex, ey, 92, 0, 6.283); c.fill()
        c.set_line_width(8); c.set_source_rgba(*WHITE, a)
        c.move_to(ex - 60, ey); c.curve_to(ex - 25, ey - 40, ex + 25, ey - 40, ex + 60, ey); c.curve_to(ex + 25, ey + 40, ex - 25, ey + 40, ex - 60, ey); c.stroke()
        c.arc(ex, ey, 16, 0, 6.283); c.fill()
        st = 0.35 + 0.65 * ease((t - 0.2) / 0.5)
        c.set_source_rgba(*CORAL, a); c.set_line_width(12); c.set_line_cap(1)
        c.move_to(ex - 62, ey - 62); c.line_to(ex - 62 + 124 * st, ey - 62 + 124 * st); c.stroke()
        c.restore()
        text(c, "YOUR AI NEVER", 120, 420, 104, WHITE, a, B, "l")
        text(c, "READ YOUR FILE", 120, 540, 104, MINT, a, B, "l")
        c.set_source_rgba(*MINT, a); c.rectangle(124, 585, 380 * eo(t / 0.8 + 0.4), 10); c.fill()
    # L1 chat: question + perfect answer
    if s1 - 0.3 <= t < ls(0, 2) + 0.3:
        a = eo((t - s1 + 0.2) / 0.4) * (1 - ease((t - ls(0, 2) + 0.1) / 0.4))
        c.save(); tilt(c, 960, 480, t)
        glass(c, 360, 200, 1200, 520, a, CYAN)
        page_icon(c, 410, 250, 70, 90, a)
        text(c, "HANDBOOK.pdf · 300 pages", 500, 305, 32, SOFT, a, N, "l")
        q = "How many vacation days do I get after 3 years?"
        box(c, 600, 380, 910, 90, 30, (0.16, 0.30, 0.45), 0.9 * a)
        typed(c, q, 630, 438, 36, (t - s1 - 0.1) / 1.4, WHITE, a, N, 880, t=t)
        p = eo((t - s1 - 2.2) / 0.4)
        if p > 0:
            glow(c, 470, 560, 50, MINT, 0.6 * a * p)
            text(c, "AI", 470, 572, 30, INK, a * p)
            c.set_source_rgba(*MINT, a * p); c.arc(470, 560, 34, 0, 6.283); c.fill(); text(c, "AI", 470, 571, 28, INK, a * p)
            box(c, 530, 510, 640, 100, 30, (0.05, 0.24, 0.20), 0.92 * a * p, border=MINT, ba=a * p)
            typed(c, "22 days, from page 42.", 560, 575, 42, (t - s1 - 2.3) / 0.9, MINT, a * p, B, 600, t=t)
            sec = min(2.1, max(0, (t - s1 - 2.2) * 1.5))
            text(c, f"answered in {sec:.1f} s", 1190, 572, 28, SOFT, a * p, N, "l")
            check(c, 1500, 562, bo((t - s1 - 3.4) / 0.4), a)
        c.restore()
    # L2/L3: 300 pages grid, only 4 snippets lit
    s2 = ls(0, 2)
    if s2 - 0.3 <= t < ls(0, 4) + 0.2:
        a = eo((t - s2 + 0.2) / 0.5) * (1 - ease((t - ls(0, 4) + 0.2) / 0.4))
        fall = ease((t - ls(0, 3)) / 1.6)
        x0, y0, pw, ph, gx, gy = 330, 190, 34, 44, 42, 54
        for i, (q, r) in enumerate(CH0_PAGES):
            ap = ease((t - s2 - i * 0.004) / 0.3) * a
            if ap <= 0: continue
            x, y = x0 + q * gx, y0 + r * gy
            hot = i in HOT
            lit = ease((t - s2 - 1.6) / 0.5)
            if hot:
                glow(c, x + pw / 2, y + ph / 2, 60 * lit, MINT, 0.6 * lit * ap)
                page_icon(c, x, y, pw, ph, ap, lines=4, hl=1 if lit > 0.5 else -1)
            else:
                dy = fall * (300 + (i * 37) % 200) * (fall ** 1.5)
                page_icon(c, x, y + dy, pw, ph, ap * (1 - 0.65 * lit) * (1 - fall), lines=4, fill=0.55)
        n = int(4 * ease((t - s2 - 1.6) / 0.6))
        text(c, f"{n}", 960, 830, 84, MINT, a, B)
        text(c, "short snippets reach the model", 960, 880, 34, SOFT, a, N)
        if fall > 0:
            text(c, "the rest: never sent", 960, 160, 36, CORAL, a * fall, B)
    # L4: RAG acronym
    s4 = ls(0, 4)
    if s4 - 0.3 <= t < ls(0, 5) + 0.2:
        a = eo((t - s4 + 0.2) / 0.4) * (1 - ease((t - ls(0, 5) + 0.2) / 0.4))
        words = [("R", "etrieval", CYAN, "look it up"), ("A", "ugmented", VIOLET, "add it to the prompt"), ("G", "eneration", MINT, "write the answer")]
        for j, (L, rest, col, sub) in enumerate(words):
            e = eo((t - s4 - 0.9 - j * 0.35) / 0.5)
            x = 960 + (j - 1) * 230 * (1 - e) + (j - 1) * 0 - 520 * e + j * 0
            y = 520 if e == 0 else lerp(520, 330 + j * 170, e)
            x = lerp(760 + j * 200, 520, e)
            sz = lerp(220, 120, e)
            glow(c, x, y - sz * 0.35, sz * 0.9, col, 0.25 * a)
            text(c, L, x, y, sz, col, a, B, "c")
            if e > 0:
                text(c, rest, x + 45, y, 100, WHITE, a * e, B, "l")
                text(c, sub, x + 760, y - 10, 34, SOFT, a * ease((e - 0.5) * 2), N, "l")
    # L5/L6: the four steps
    s5 = ls(0, 5)
    if t >= s5 - 0.3:
        a = eo((t - s5 + 0.2) / 0.4)
        steps = [("1", "Chunk", CYAN), ("2", "Embed", VIOLET), ("3", "Retrieve", GOLD), ("4", "Generate", MINT)]
        warn = ease((t - ls(0, 6)) / 0.5)
        for j, (n_, s, col) in enumerate(steps):
            e = bo((t - s5 - 0.7 - j * 0.35) / 0.45)
            if e <= 0: continue
            x = 300 + j * 440; y = 460
            if j < 3 and e > 0.9:
                fl = (t * 0.8 + j * 0.3) % 1
                c.set_source_rgba(*SOFT, 0.5 * a); c.set_line_width(3); c.move_to(x + 170, y); c.line_to(x + 270, y); c.stroke()
                glow(c, x + 170 + 100 * fl, y, 14, col, 0.9 * a)
            c.save(); c.translate(x, y); c.scale(min(1.1, e), min(1.1, e))
            hot = j == 3 and warn > 0
            glass(c, -160, -120, 320, 240, a, CORAL if hot else col)
            glow(c, 0, -40, 70, CORAL if hot else col, 0.35 * a)
            text(c, n_, 0, -12, 80, CORAL if hot else col, a)
            text(c, s, 0, 70, 44, WHITE, a)
            c.restore()
        if warn > 0:
            glow(c, 1620, 460, 260, CORAL, 0.18 * warn * (0.7 + 0.3 * math.sin(t * 5)))
            text(c, "confident…", 1620, 700, 44, WHITE, warn, B)
            text(c, "and still wrong?", 1620, 760, 44, CORAL, ease((t - ls(0, 6) - 1.5) / 0.5), B)


# ---------------- Chapter 1: why not the whole file ----------------
def ch1(c, t):
    C = 1
    # L0 question
    if t < ls(C, 1) + 0.3:
        a = eo((t - ls(C, 0)) / 0.4) * (1 - ease((t - ls(C, 1) + 0.1) / 0.4))
        glass(c, 360, 330, 1200, 260, a, VIOLET)
        typed(c, "Why not just give the AI the whole file?", 420, 480, 58, (t - ls(C, 0)) / 1.6, WHITE, a, B, 1100, t=t)
    # L1 training cutoff timeline
    if ls(C, 1) - 0.3 <= t < ls(C, 2) + 0.2:
        s = ls(C, 1); a = eo((t - s + 0.2) / 0.4) * (1 - ease((t - ls(C, 2) + 0.2) / 0.4))
        p = ease((t - s) / 2.2)
        text(c, "WHAT THE MODEL LEARNED FROM", 240, 300, 34, SOFT, a, B, "l")
        box(c, 240, 340, 1100, 70, 20, WHITE, 0.07 * a)
        g = cairo.LinearGradient(240, 0, 1340, 0); g.add_color_stop_rgba(0, *CYAN, 0.9 * a); g.add_color_stop_rgba(1, *VIOLET, 0.9 * a)
        rrect(c, 240, 340, 1100 * p + 1, 70, 20); c.set_source(g); c.fill()
        text(c, "public text, books, code…", 270, 387, 32, INK, a * ease(p * 3), B, "l")
        if p > 0.95:
            c.set_source_rgba(*GOLD, a); c.set_line_width(5); c.move_to(1340, 320); c.line_to(1340, 450); c.stroke()
            pill(c, "CUTOFF", 1340, 480, 28, INK, GOLD, a)
        e = eo((t - s - 2.8) / 0.5)
        if e > 0:
            glass(c, 1440, 280, 300, 330, a * e, CORAL)
            page_icon(c, 1530, 320, 120, 150, a * e)
            # padlock
            lx, ly = 1590, 520
            c.set_source_rgba(*CORAL, a * e); c.set_line_width(8); c.arc(lx, ly - 10, 26, math.pi, 0); c.stroke()
            box(c, lx - 38, ly - 10, 76, 56, 10, CORAL, a * e)
            text(c, "your files", 1590, 660, 32, WHITE, a * e, B)
            cross(c, 1720, 300, bo((t - s - 3.4) / 0.4), a)
    # L2–L5 context window
    s2 = ls(C, 2)
    if s2 - 0.3 <= t < ls(C, 6) + 0.2:
        a = eo((t - s2 + 0.2) / 0.4) * (1 - ease((t - ls(C, 6) + 0.2) / 0.4))
        wx, wy, ww, wh = 260, 210, 760, 560
        glass(c, wx, wy, ww, wh, a, CYAN, tint=0.05)
        text(c, "CONTEXT WINDOW", wx + 30, wy + 55, 34, CYAN, a, B, "l")
        text(c, "the model's working memory", wx + 30, wy + 100, 28, SOFT, a, N, "l")
        fillA = ease((t - s2 - 0.5) / 4.0) * (1 - ease((t - ls(C, 4)) / 0.3))
        nchip = int(84 * fillA)
        for j in range(nchip):
            q_, r_ = j % 12, j // 12
            col = [CYAN, VIOLET, MINT, GOLD][(j * 7) % 4]
            box(c, wx + 40 + q_ * 57, wy + wh - 60 - r_ * 30, 48, 22, 6, col, 0.35 * a)
        if nchip and t < ls(C, 3):
            text(c, f"{int(100 * fillA * 0.3)}% full", wx + ww - 30, wy + 55, 30, MINT, a, B, "r")
        # tokens (L3)
        s3 = ls(C, 3)
        if t >= s3 - 0.2:
            k = eo((t - s3) / 0.4) * (1 - ease((t - ls(C, 4) + 0.3) / 0.4))
            toks = ["Full", "-time", " staff", " get", " 22", " days"]
            x = wx + 40
            for j, tk in enumerate(toks):
                e = bo((t - s3 - 0.5 - j * 0.18) / 0.35)
                if e <= 0: continue
                w_ = tw_(c, tk.strip(), 38) + 34
                col = [CYAN, VIOLET, MINT, GOLD][j % 4]
                box(c, x, 330, w_, 66, 14, col, 0.22 * k * min(1, e), border=col, ba=k * min(1, e), lw=2)
                text(c, tk.strip(), x + w_ / 2, 376, 38, WHITE, k * min(1, e))
                x += w_ + 12
            text(c, "1 token ≈ ¾ of an English word", wx + 40, 460, 36, WHITE, k * ease((t - s3 - 2) / 0.5), B, "l")
            text(c, "(illustrative split)", wx + 40, 505, 26, DIM, k * ease((t - s3 - 2) / 0.5), N, "l")
        # documents pour in (L4)
        s4 = ls(C, 4)
        if t >= s4 - 0.2:
            k = eo((t - s4) / 0.4)
            n = int(10000 * ease((t - s4 - 0.3) / 3.0))
            fill = min(1.0, n / 1800)
            rrect(c, wx + 20, wy + 140 + (wh - 160) * (1 - fill), ww - 40, (wh - 160) * fill, 14)
            c.set_source_rgba(*CYAN, 0.18 * k); c.fill()
            random.seed(3)
            for j in range(80):
                ph = (t - s4) * 1.4 - j * 0.05
                if ph <= 0: continue
                x = random.uniform(1150, 1750); y0 = random.uniform(150, 350)
                y = y0 + ph * 500
                if fill >= 1 and y > wy + 140: y = wy + 140 + (y - wy - 140) * 0.2
                xx = x - (x - (wx + ww - 40)) * ease(ph) if not fill >= 1 else x - 120 * ease(ph)
                if y > 1000: continue
                page_icon(c, xx, y, 40, 52, k * 0.8, lines=4)
            text(c, f"{n:,}", 1460, 250, 96, CORAL if fill >= 1 else WHITE, k, B)
            text(c, "company documents", 1460, 305, 34, SOFT, k, N)
            if fill >= 1:
                text(c, "DOESN'T FIT", wx + ww / 2, wy + wh / 2 + 40, 64, CORAL, k * (0.7 + 0.3 * math.sin(t * 6)), B)
        # slow, expensive, lost in the middle (L5)
        s5 = ls(C, 5)
        if t >= s5 - 0.2:
            k = eo((t - s5) / 0.4)
            focus(c, k)
            glass(c, 380, 230, 1160, 520, k, GOLD)
            metrics = [("slower", "⏱", GOLD, 0.82), ("pricier", "$", CORAL, 0.9)]
            for j, (lab, ic, col, v) in enumerate(metrics):
                y = 330 + j * 110; e = ease((t - s5 - 0.3 - j * 0.3) / 1.2)
                text(c, lab, 440, y + 12, 40, WHITE, k, B, "l")
                box(c, 660, y - 22, 800, 44, 22, WHITE, 0.08 * k)
                box(c, 660, y - 22, max(44, 800 * v * e), 44, 22, col, 0.85 * k)
            text(c, "details in the middle get missed", 440, 590, 38, WHITE, k * ease((t - s5 - 2.4) / 0.5), B, "l")
            for j in range(12):
                mid = 1 - abs(j - 5.5) / 5.5
                e = ease((t - s5 - 2.6 - j * 0.05) / 0.4)
                page_icon(c, 440 + j * 88, 630, 64, 82, k * e * (1 - 0.7 * mid * ease((t - s5 - 3.4) / 0.6)), lines=4)
    # L6–L11 open-book exam
    s6 = ls(C, 6)
    if s6 - 0.3 <= t < ls(C, 12):
        a = eo((t - s6 + 0.2) / 0.5) * (1 - ease((t - ls(C, 12) + 0.3) / 0.3))
        c.save(); tilt(c, 960, 500, t)
        # exam sheet
        ex = eo((t - s6) / 0.6)
        c.save(); c.translate(560, 500); c.rotate(-0.04)
        box(c, -230, -300, 460, 600, 16, (0.96, 0.97, 0.99), a * ex)
        text(c, "OPEN-BOOK EXAM", 0, -230, 36, INK, a * ex)
        c.set_source_rgba(*INK, 0.25 * a * ex); c.set_line_width(3); c.move_to(-180, -205); c.line_to(180, -205); c.stroke()
        text(c, "Q1. Vacation days", -180, -140, 30, INK, a * ex, B, "l")
        text(c, "after 3 years?", -180, -100, 30, INK, a * ex, N, "l")
        for j in range(5):
            c.set_source_rgba(*INK, 0.15 * a * ex); c.rectangle(-180, -30 + j * 50, 360, 3); c.fill()
        c.restore()
        # open book
        bk = eo((t - s6 - 0.8) / 0.8)
        bx, by = 1240, 520
        c.save(); c.translate(bx, by)
        for side in (-1, 1):
            c.save(); c.scale(side, 1)
            c.move_to(0, -170); c.curve_to(120, -195 + 20 * (1 - bk), 260, -180, 300 * bk + 10, -170)
            c.line_to(300 * bk + 10, 190); c.curve_to(260, 180, 120, 170, 0, 200); c.close_path()
            c.set_source_rgba(0.93, 0.95, 0.99, a * bk); c.fill()
            for j in range(7):
                c.set_source_rgba(0.55, 0.62, 0.75, 0.8 * a * bk); c.rectangle(40, -120 + j * 40, 210 * bk, 5); c.fill()
            c.restore()
        c.set_source_rgba(*INK, 0.4 * a * bk); c.set_line_width(3); c.move_to(0, -170); c.line_to(0, 200); c.stroke()
        c.restore()
        text(c, "THE TEXTBOOK", bx, 790, 32, SOFT, a * bk, B)
        # L7 student looks up; L8 right vs wrong page
        s7, s8, s9 = ls(C, 7), ls(C, 8), ls(C, 9)
        if t >= s7:
            m = ease((t - s7) / 1.2)
            mx = lerp(bx - 300, bx + 140, m) + 30 * math.sin(t * 2); my = by - 40 + 20 * math.cos(t * 2.3)
            c.set_source_rgba(*WHITE, a); c.set_line_width(10); c.arc(mx, my, 60, 0, 6.283); c.stroke()
            c.set_line_cap(1); c.move_to(mx + 42, my + 42); c.line_to(mx + 100, my + 100); c.stroke()
            glow(c, mx, my, 60, CYAN, 0.35 * a)
        if t >= s8:
            e1 = bo((t - s8 - 0.3) / 0.4); e2 = bo((t - s8 - 2.6) / 0.4)
            if e1 > 0:
                check(c, 560, 470, e1 * 1.4, a); text(c, "right page → aces it", 560, 560, 30, MINT, a * min(1, e1), B)
            if e2 > 0:
                cross(c, 1240, 470, e2 * 1.4, a); text(c, "wrong page → confident, wrong", 1240, 860, 30, CORAL, a * min(1, e2), B)
        c.restore()
        # L9 lookup message
        if s9 <= t < ls(C, 10):
            k = eo((t - s9) / 0.4) * (1 - ease((t - ls(C, 10) + 0.3) / 0.3))
            pill(c, "1. look up the right pages   →   2. answer with them open", 960, 180, 32, INK, MINT, k)
        # L10 paper card
        s10 = ls(C, 10)
        if s10 <= t < ls(C, 11) + 0.2:
            k = eo((t - s10) / 0.45) * (1 - ease((t - ls(C, 11)) / 0.4))
            focus(c, k)
            c.save(); c.translate(960, 480); sc = 0.92 + 0.08 * bo(k); c.scale(sc, sc)
            glass(c, -620, -210, 1240, 420, k, VIOLET, tint=0.10)
            pill(c, "RESEARCH PAPER · 2020", -400, -140, 28, INK, VIOLET, k)
            typed(c, "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", -560, -40, 46, (t - s10 - 0.3) / 1.6, WHITE, k, B, 1120, cursor=False)
            text(c, "Patrick Lewis et al. · NeurIPS 2020", -560, 120, 34, SOFT, k * ease((t - s10 - 1.8) / 0.5), N, "l")
            c.restore()
        # L11 student in mind
        s11 = ls(C, 11)
        if t >= s11:
            k = eo((t - s11) / 0.4)
            pill(c, "keep this student in mind", 960, 180, 34, INK, GOLD, k)
    if t >= ls(C, 12) - 0.1:
        recap(c, t, C, 12, "The model doesn't know your files. It looks things up.")


# ---------------- Chapter 2: chunking ----------------
def ch2(c, t):
    C = 2
    s0 = ls(C, 0)
    a = eo((t - s0 + 0.3) / 0.5) * (1 - ease((t - ls(C, 8) + 0.1) / 0.3))
    # big page on the left with text lines; scanning knife
    px, py, pw, ph = 200, 170, 520, 680
    c.save(); tilt(c, 460, 500, t, 1.5)
    box(c, px, py, pw, ph, 18, (0.95, 0.96, 0.99), 0.95 * a)
    text(c, "Employee Handbook", px + 40, py + 70, 34, INK, a, B, "l")
    text(c, "(fictional example)", px + 40, py + 105, 22, (0.4, 0.45, 0.55), a, N, "l")
    nl = 22
    cut = ease((t - s0 - 1.5) / 3.5)
    for i in range(nl):
        ly = py + 150 + i * 23
        hl = (i == 14 and t >= ls(C, 3))
        c.set_source_rgba(*((0.1, 0.75, 0.55) if hl else (0.45, 0.52, 0.65)), a)
        c.rectangle(px + 40, ly, pw - 80 - (60 if i % 4 == 3 else 0), 8 if hl else 6); c.fill()
    # cut lines every ~5 text lines
    for j in range(1, 5):
        e = ease((cut * 5 - j + 0.6) / 0.6)
        if e <= 0: continue
        y = py + 150 + j * 5 * 23 - 8
        c.set_source_rgba(*CORAL, a); c.set_line_width(4); c.set_dash([14, 10])
        c.move_to(px - 20, y); c.line_to(px - 20 + (pw + 40) * e, y); c.stroke(); c.set_dash([])
    if 0 < cut < 1:
        y = py + 150 + cut * 5 * 5 * 23
        glow(c, px + pw / 2, y, 280, CORAL, 0.15 * a)
    text(c, "p. 42", px + pw - 40, py + ph - 30, 28, INK, a, B, "r")
    c.restore()
    # chunk cards flowing into a grid on the right
    s1, s2 = ls(C, 1), ls(C, 2)
    gx0, gy0 = 860, 180
    if t >= s1 - 0.2:
        k = eo((t - s1) / 0.4)
        nshow = int(60 * ease((t - s2) / 3.0)) if t >= s2 else 1
        for i in range(max(1, nshow)):
            q, r = i % 12, i // 12
            x, y = gx0 + q * 82, gy0 + r * 70
            e = eo((t - (s2 if i else s1) - i * 0.04) / 0.4) if i else k
            hot = (i == 0 and t >= ls(C, 3))
            col = MINT if hot else CYAN
            box(c, x, y, 70, 56, 10, col, (0.25 if not hot else 0.5) * a * e, border=col, ba=0.8 * a * e, lw=2)
            for j in range(3):
                c.set_source_rgba(*WHITE, 0.6 * a * e); c.rectangle(x + 10, y + 13 + j * 12, 50 - (14 if j == 2 else 0), 4); c.fill()
        if t < s2:
            glass(c, gx0 + 100, 200, 740, 200, k, CYAN)
            text(c, "CHUNK", gx0 + 140, 270, 40, CYAN, k, B, "l")
            text(c, "a paragraph, or a few hundred words", gx0 + 140, 340, 36, WHITE, k, N, "l")
        else:
            n = int(600 * ease((t - s2) / 3.0))
            text(c, f"≈ {n}", 1340, 650, 110, WHITE, a, B)
            text(c, "chunks", 1340, 710, 38, SOFT, a, N)
            e = eo((t - s2 - 2.6) / 0.4)
            if e > 0:
                pill(c, "p. 42 · §Time off · handbook.pdf", 1340, 790, 30, INK, MINT, a * e)
    # L3/L4 the page-42 sentence callout
    s3 = ls(C, 3)
    if s3 <= t < ls(C, 5):
        k = eo((t - s3) / 0.4) * (1 - ease((t - ls(C, 5) + 0.3) / 0.3))
        focus(c, 0.75 * k)
        c.save(); c.translate(960, 460); sc = 0.9 + 0.1 * bo(k); c.scale(sc, sc)
        glass(c, -680, -170, 1360, 340, k, MINT, tint=0.1)
        pill(c, "CHUNK #251 · p. 42", -470, -105, 28, INK, MINT, k)
        typed(c, "\u201cFull-time staff get 22 days of paid time off after 3 years of service.\u201d", -620, -10, 48, (t - s3 - 0.3) / 2.6, WHITE, k, B, 1240, cursor=False)
        if t >= ls(C, 4):
            e = eo((t - ls(C, 4)) / 0.4)
            glow(c, 520, 110, 120, GOLD, 0.4 * e)
            text(c, "remember this one", 300, 125, 34, GOLD, k * e, B, "l")
        c.restore()
    # L5 overlap
    s5 = ls(C, 5)
    if s5 <= t < ls(C, 6):
        k = eo((t - s5) / 0.4) * (1 - ease((t - ls(C, 6) + 0.3) / 0.3))
        focus(c, 0.75 * k)
        glass(c, 260, 200, 1400, 560, k, CYAN)
        text(c, "OVERLAP", 320, 270, 36, CYAN, k, B, "l")
        sent = ["…policy applies to all staff.", "Full-time staff get 22 days", "of paid time off after 3 years.", "Part-time staff…"]
        sl = ease((t - s5 - 0.6) / 0.8)
        for j, s in enumerate(sent):
            text(c, s, 360, 360 + j * 80, 40, MINT if j in (1, 2) else SOFT, k, B if j in (1, 2) else N, "l")
        # chunk A brackets lines 0–2, chunk B lines 1–3
        for col, y0_, y1_, x in ((CYAN, 320, 560, 320 - 30 * sl), (VIOLET, 400, 650, 1300 + 30 * sl)):
            c.set_source_rgba(*col, k); c.set_line_width(6)
            c.move_to(x + (20 if x < 900 else -20), y0_); c.line_to(x, y0_); c.line_to(x, y1_); c.line_to(x + (20 if x < 900 else -20), y1_); c.stroke()
        text(c, "chunk A", 240, 300, 28, CYAN, k * sl, B, "l")
        text(c, "chunk B", 1380, 680, 28, VIOLET, k * sl, B, "l")
        e = eo((t - s5 - 2.5) / 0.4)
        rrect(c, 340, 400, 1000, 160, 14); c.set_source_rgba(*MINT, 0.10 * k * e); c.fill()
        text(c, "shared lines: the sentence stays whole", 960, 730, 34, MINT, k * e, B)
    # L6 size matters
    s6 = ls(C, 6)
    if s6 <= t < ls(C, 8):
        k = eo((t - s6) / 0.4) * (1 - ease((t - ls(C, 8) + 0.3) / 0.3))
        focus(c, 0.75 * k)
        glass(c, 220, 190, 1480, 600, k, GOLD)
        text(c, "CHUNK SIZE", 280, 260, 36, GOLD, k, B, "l")
        sx = 0.5 + 0.42 * math.sin((t - s6) * 0.9 - 1.6)
        box(c, 300, 330, 1320, 16, 8, WHITE, 0.15 * k)
        box(c, 300, 330, 1320 * sx, 16, 8, GOLD, 0.9 * k)
        glow(c, 300 + 1320 * sx, 338, 40, GOLD, 0.7 * k)
        c.set_source_rgba(*WHITE, k); c.arc(300 + 1320 * sx, 338, 18, 0, 6.283); c.fill()
        e1 = eo((t - s6 - 1.4) / 0.4); e2 = eo((t - s6 - 3.6) / 0.4)
        glass(c, 300, 420, 600, 280, k * e1, CORAL)
        text(c, "TOO SMALL", 340, 480, 34, CORAL, k * e1, B, "l")
        text(c, "\u201c…after 3 years.\u201d", 340, 560, 38, WHITE, k * e1, N, "l")
        text(c, "after 3 years of… what?", 340, 640, 30, SOFT, k * e1, N, "l")
        glass(c, 1020, 420, 600, 280, k * e2, CORAL)
        text(c, "TOO BIG", 1060, 480, 34, CORAL, k * e2, B, "l")
        for j in range(5):
            c.set_source_rgba(*(MINT if j == 3 else DIM), k * e2); c.rectangle(1060, 530 + j * 26, 500 - (j % 2) * 80, 8 if j == 3 else 6); c.fill()
        text(c, "the key line drowns", 1060, 680, 30, SOFT, k * e2, N, "l")
        s7 = ls(C, 7)
        if t >= s7:
            e = eo((t - s7) / 0.4)
            focus(c, e)
            glass(c, 360, 300, 1200, 380, e, MINT, tint=0.1)
            text(c, "SMART SPLITS", 420, 370, 36, MINT, e, B, "l")
            for j, (lab, ok) in enumerate([("split at headings", True), ("keep tables whole", True), ("every 500 words, blindly", False)]):
                y = 450 + j * 75; ee = bo((t - s7 - 0.4 - j * 0.5) / 0.4)
                (check if ok else cross)(c, 450, y - 12, 0.8 * ee, e)
                text(c, lab, 510, y, 40, WHITE if ok else SOFT, e * min(1, ee), B if ok else N, "l")
    if t >= ls(C, 8) - 0.1:
        recap(c, t, C, 8, "One big file becomes hundreds of labeled pieces.", CYAN)


# ---------------- Chapter 3 & 4: the map of meaning ----------------
MX0, MY0, MW, MH = 270, 170, 860, 590        # map rect (origin = bottom-left)
PTS = [("vacation days", 0.24, 0.86, MINT), ("paid time off", 0.33, 0.80, MINT), ("annual leave policy", 0.19, 0.73, MINT),
       ("sick leave", 0.11, 0.60, CYAN), ("holiday calendar", 0.42, 0.67, CYAN), ("salary bands", 0.86, 0.26, GOLD),
       ("bonus rules", 0.78, 0.38, GOLD), ("expense claims", 0.69, 0.16, GOLD), ("parking rules", 0.10, 0.10, CORAL),
       ("laptop setup", 0.36, 0.13, CORAL), ("travel per diem", 0.60, 0.52, VIOLET)]
random.seed(9)
ANON = []
for (_, px_, py_, col) in PTS:
    for _ in range(4):
        ANON.append((min(0.97, max(0.03, px_ + random.gauss(0, 0.06))), min(0.97, max(0.03, py_ + random.gauss(0, 0.06))), col))
EDGES = [(0, 1), (0, 2), (1, 2), (1, 4), (2, 3), (5, 6), (6, 7), (6, 10), (8, 9), (4, 10)]
Q = (0.27, 0.84)


def mp(x, y): return MX0 + x * MW, MY0 + (1 - y) * MH


def draw_map(c, t, a, t_in, labels=True, dim_far=0.0, hide_q=True):
    if a <= 0: return
    glass(c, MX0 - 60, MY0 - 50, MW + 120, MH + 110, a, VIOLET, tint=0.04)
    c.set_source_rgba(*SOFT, 0.6 * a); c.set_line_width(3)
    c.move_to(MX0, MY0); c.line_to(MX0, MY0 + MH); c.line_to(MX0 + MW, MY0 + MH); c.stroke()
    text(c, "about money →", MX0 + MW, MY0 + MH + 45, 28, SOFT, a, N, "r")
    c.save(); c.translate(MX0 - 22, MY0); c.rotate(-math.pi / 2); text(c, "about time away from work →", 0, 0, 28, SOFT, a, N, "r"); c.restore()
    for i, (x, y, col) in enumerate(ANON):
        e = ease((t - t_in - 0.3 - i * 0.02) / 0.4)
        X, Y = mp(x, y)
        c.set_source_rgba(*col, 0.45 * a * e); c.arc(X + 3 * math.sin(t + i), Y + 3 * math.cos(t * 1.1 + i), 6, 0, 6.283); c.fill()
    # glowing edges with flowing particles
    for (i, j) in EDGES:
        e = ease((t - t_in - 1.2) / 0.8)
        x1, y1 = mp(PTS[i][1], PTS[i][2]); x2, y2 = mp(PTS[j][1], PTS[j][2])
        c.set_source_rgba(*PTS[i][3], 0.25 * a * e); c.set_line_width(2); c.move_to(x1, y1); c.line_to(x2, y2); c.stroke()
        f = (t * 0.35 + i * 0.17) % 1
        glow(c, lerp(x1, x2, f), lerp(y1, y2, f), 10, PTS[i][3], 0.8 * a * e)
    for i, (lab, x, y, col) in enumerate(PTS):
        e = bo((t - t_in - 0.2 - i * 0.12) / 0.4)
        if e <= 0: continue
        X, Y = mp(x, y)
        glow(c, X, Y, 34, col, 0.5 * a * min(1, e))
        c.set_source_rgba(*WHITE, a * min(1, e)); c.arc(X, Y, 9 * e, 0, 6.283); c.fill()
        if labels: text(c, lab, X + 18, Y - 14, 26, WHITE, a * min(1, e) * (1 - dim_far * (0 if col == MINT else 0.7)), B, "l")


def ch3(c, t):
    C = 3
    s0 = ls(C, 0)
    a_end = 1 - ease((t - ls(C, 9) + 0.1) / 0.3)
    # L0/L1: chunk -> numbers
    if t < ls(C, 2):
        k = eo((t - s0 + 0.2) / 0.5) * (1 - ease((t - ls(C, 2) + 0.4) / 0.4))
        glass(c, 200, 300, 620, 300, k, MINT)
        pill(c, "CHUNK #251", 340, 360, 26, INK, MINT, k)
        typed(c, "Full-time staff get 22 days of paid time off after 3 years…", 240, 450, 34, 1, WHITE, k, N, 540, cursor=False)
        e = ease((t - s0 - 2.0) / 1.0)
        for j in range(8):
            ff = (t * 0.9 + j / 8) % 1
            glow(c, lerp(840, 1080, ff), 450 + 30 * math.sin(ff * 6.28 + j), 12, VIOLET, 0.8 * k * e)
        nums = [0.12, -0.48, 0.91, 0.03, -0.27, 0.66, -0.85, 0.40]
        glass(c, 1100, 250, 620, 400, k * e, VIOLET)
        text(c, "EMBEDDING", 1140, 310, 32, VIOLET, k * e, B, "l")
        for j, v in enumerate(nums):
            ee = ease((t - s0 - 2.4 - j * 0.12) / 0.3)
            shown = v * ee + 0.9 * (1 - ee) * math.sin(t * 20 + j)
            text(c, f"{shown:+.2f}", 1160 + (j % 4) * 140, 400 + (j // 4) * 70, 36, WHITE, k * e, B, "l")
        text(c, "…", 1160, 560, 40, SOFT, k * e, B, "l")
        s1 = ls(C, 1)
        if t >= s1:
            ee = eo((t - s1) / 0.4)
            text(c, "made by a separate, smaller embedding model", 960, 790, 38, MINT, k * ee, B)
    # L2+ map
    s2 = ls(C, 2)
    if s2 - 0.3 <= t < ls(C, 7) + 0.3:
        a = eo((t - s2 + 0.2) / 0.5) * (1 - ease((t - ls(C, 7)) / 0.4))
        draw_map(c, t, a, s2, dim_far=ease((t - ls(C, 5)) / 0.5) if t < ls(C, 6) else 0)
        # side callouts
        s3, s4, s5, s6 = ls(C, 3), ls(C, 4), ls(C, 5), ls(C, 6)
        if s3 <= t < s5:
            k = eo((t - s3) / 0.4) * (1 - ease((t - s5 + 0.3) / 0.3))
            glass(c, 1260, 230, 480, 380, k, CYAN)
            text(c, "2-D TOY MAP", 1300, 295, 32, CYAN, k, B, "l")
            text(c, "x = money", 1300, 380, 38, WHITE, k, N, "l")
            text(c, "y = time off", 1300, 440, 38, WHITE, k, N, "l")
            if t >= s4:
                e = eo((t - s4) / 0.4)
                text(c, "similar meaning", 1300, 520, 34, MINT, k * e, B, "l")
                text(c, "= nearby", 1300, 565, 34, MINT, k * e, B, "l")
        if s5 <= t < s6:
            k = eo((t - s5) / 0.4) * (1 - ease((t - s6 + 0.3) / 0.3))
            x1, y1 = mp(0.24, 0.86); x2, y2 = mp(0.33, 0.80); x3, y3 = mp(0.10, 0.10)
            c.set_source_rgba(*MINT, k); c.set_line_width(4); c.arc((x1 + x2) / 2, (y1 + y2) / 2, 95, 0, 6.283); c.stroke()
            e = ease((t - s5 - 2.5) / 0.6)
            c.set_source_rgba(*CORAL, k * e); c.set_line_width(3); c.set_dash([10, 8]); c.move_to(x1, y1); c.line_to(lerp(x1, x3, e), lerp(y1, y3, e)); c.stroke(); c.set_dash([])
            glass(c, 1260, 260, 480, 330, k, MINT)
            text(c, "0 shared words,", 1300, 340, 36, WHITE, k, B, "l")
            text(c, "still neighbors", 1300, 390, 36, MINT, k, B, "l")
            text(c, "parking rules:", 1300, 480, 32, SOFT, k * e, N, "l")
            text(c, "far away", 1300, 525, 36, CORAL, k * e, B, "l")
        if s6 <= t < ls(C, 8):
            k = eo((t - s6) / 0.4) * (1 - ease((t - ls(C, 7) + 0.3) / 0.3))
            glass(c, 1240, 210, 520, 470, k, VIOLET)
            text(c, "REAL EMBEDDINGS", 1280, 275, 30, VIOLET, k, B, "l")
            d = int(lerp(2, 1536, ease((t - s6 - 0.6) / 2.4)))
            text(c, f"{d:,}", 1500, 420, 110, WHITE, k, B)
            text(c, "dimensions (one common size)", 1500, 475, 28, SOFT, k, N)
            for j in range(22):
                hgt = 40 + 50 * abs(math.sin(j * 1.7 + t * 2))
                c.set_source_rgba(*VIOLET, 0.7 * k); c.rectangle(1290 + j * 20, 620 - hgt, 12, hgt); c.fill()
    # L7 dimensions are hidden aspects -> shown in 6 overlay; L8 vector DB
    s7, s8 = ls(C, 7), ls(C, 8)
    if s7 - 0.1 <= t < ls(C, 9):
        k = eo((t - s7 + 0.1) / 0.4) * (1 - ease((t - ls(C, 9) + 0.2) / 0.3))
        if t < s8:
            for j in range(14):
                ang = j / 14 * 6.283 + t * 0.2
                x, y = 960 + 360 * math.cos(ang), 480 + 250 * math.sin(ang)
                c.set_source_rgba(*VIOLET, 0.5 * k); c.set_line_width(2); c.move_to(960, 480); c.line_to(x, y); c.stroke()
                glow(c, x, y, 22, [VIOLET, CYAN, MINT][j % 3], 0.8 * k)
            glow(c, 960, 480, 120, VIOLET, 0.5 * k)
            text(c, "hidden aspects of meaning", 960, 495, 42, WHITE, k, B)
            text(c, "learned, not hand-labeled", 960, 800, 34, SOFT, k, N)
        else:
            e = eo((t - s8) / 0.5)
            cx_, cy_ = 960, 420
            for j in range(3):
                y = cy_ + 60 - j * 110
                c.save(); c.translate(cx_, y + 60); c.scale(1, 0.28); c.arc(0, 0, 230, 0, 6.283); c.restore()
                c.set_source_rgba(*VIOLET, 0.25 * k * e); c.fill()
                c.save(); c.translate(cx_, y); c.scale(1, 0.28); c.arc(0, 0, 230, 0, 6.283); c.restore()
                c.set_source_rgba(*VIOLET, 0.55 * k * e); c.set_line_width(4); c.stroke()
                c.rectangle(cx_ - 230, y, 460, 60); c.set_source_rgba(*VIOLET, 0.18 * k * e); c.fill()
            glow(c, cx_, cy_ - 100, 200, VIOLET, 0.35 * k * e)
            for j in range(12):
                ff = ((t - s8) * 0.7 + j / 12) % 1
                x = lerp(300 + (j % 4) * 60, cx_, ff); y = lerp(200 + (j // 4) * 120, cy_ - 140, ff)
                c.set_source_rgba(*CYAN, k * e * (1 - ff)); c.rectangle(x - 18, y - 12, 36, 24); c.fill()
            text(c, "VECTOR DATABASE", cx_, 680, 46, WHITE, k * e, B)
            n = int(600 * ease((t - s8 - 0.3) / 2.5))
            text(c, f"{n} vectors · ready to search", cx_, 735, 32, SOFT, k * e, N)
    if t >= ls(C, 9) - 0.1:
        recap(c, t, C, 9, "Every chunk now has an address on the map of meaning.", VIOLET)


def ch4(c, t):
    C = 4
    s0 = ls(C, 0)
    # L0 question typed
    if t < ls(C, 1) + 0.2:
        k = eo((t - s0 + 0.2) / 0.4) * (1 - ease((t - ls(C, 1)) / 0.4))
        glass(c, 330, 330, 1260, 270, k, GOLD)
        text(c, "YOU ASK", 380, 400, 30, GOLD, k, B, "l")
        typed(c, "How many vacation days do I get after 3 years?", 380, 490, 50, (t - s0 - 0.2) / 2.2, WHITE, k, B, 1180, t=t)
    s1 = ls(C, 1)
    if s1 - 0.2 <= t < ls(C, 9):
        a = eo((t - s1 + 0.2) / 0.5) * (1 - ease((t - ls(C, 9) + 0.2) / 0.3))
        draw_map(c, t, a, s1 - 3)
        qx, qy = mp(*Q)
        e = bo((t - s1 - 0.8) / 0.5)
        sx, sy = lerp(960, qx, eo((t - s1 - 0.3) / 1.0)), lerp(150, qy, eo((t - s1 - 0.3) / 1.0))
        if t >= s1 + 0.3:
            pulse = 0.7 + 0.3 * math.sin(t * 5)
            glow(c, sx, sy, 70 * pulse, GOLD, 0.8 * a)
            c.save(); c.translate(sx, sy); c.rotate(t)
            c.set_source_rgba(*GOLD, a); c.move_to(0, -20)
            for j in range(1, 10): r = 20 if j % 2 == 0 else 8; c.line_to(r * math.sin(j * math.pi / 5), -r * math.cos(j * math.pi / 5))
            c.close_path(); c.fill(); c.restore()
            text(c, "your question", sx - 28, sy + 8, 28, GOLD, a * min(1, max(0, e)), B, "r")
        # L2/L3 keyword vs meaning
        s2, s3 = ls(C, 2), ls(C, 3)
        if s2 <= t < ls(C, 4):
            k = eo((t - s2) / 0.4) * (1 - ease((t - ls(C, 4) + 0.3) / 0.3))
            glass(c, 1240, 200, 540, 520, k, GOLD)
            text(c, "\u201cvacation days\u201d", 1280, 280, 38, GOLD, k, B, "l")
            text(c, "vs.", 1280, 335, 30, SOFT, k, N, "l")
            text(c, "\u201cpaid time off\u201d", 1280, 395, 38, MINT, k, B, "l")
            e1 = bo((t - s2 - 2.4) / 0.4)
            if e1 > 0:
                cross(c, 1310, 480, 0.8 * e1, k); text(c, "keyword search: miss", 1360, 492, 30, CORAL, k * min(1, e1), B, "l")
            e2 = bo((t - s3 - 0.3) / 0.4)
            if t >= s3 and e2 > 0:
                check(c, 1310, 580, 0.8 * e2, k); text(c, "meaning search: hit", 1360, 592, 30, MINT, k * min(1, e2), B, "l")
                x1, y1 = mp(0.33, 0.80)
                c.set_source_rgba(*MINT, k); c.set_line_width(4); c.move_to(qx, qy); c.line_to(x1, y1); c.stroke()
        # L4/L5 cosine arrows
        s4, s5 = ls(C, 4), ls(C, 5)
        if s4 <= t < ls(C, 6) + 0.3:
            k = eo((t - s4) / 0.4) * (1 - ease((t - ls(C, 6)) / 0.4))
            ox, oy = MX0, MY0 + MH
            def arrow(x, y, col, p):
                X, Y = lerp(ox, x, p), lerp(oy, y, p)
                c.set_source_rgba(*col, k); c.set_line_width(5); c.move_to(ox, oy); c.line_to(X, Y); c.stroke()
                ang = math.atan2(Y - oy, X - ox)
                c.move_to(X, Y); c.line_to(X - 22 * math.cos(ang - 0.4), Y - 22 * math.sin(ang - 0.4)); c.line_to(X - 22 * math.cos(ang + 0.4), Y - 22 * math.sin(ang + 0.4)); c.close_path(); c.fill()
            arrow(qx, qy, GOLD, ease((t - s4 - 0.3) / 0.6))
            near = mp(0.33, 0.80); far = mp(0.86, 0.26)
            arrow(*near, MINT, ease((t - s4 - 1.0) / 0.6))
            arrow(*far, CORAL, ease((t - s4 - 1.6) / 0.6))
            if t >= s5:
                e = ease((t - s5) / 0.8)
                aq = math.atan2(qy - oy, qx - ox); an = math.atan2(near[1] - oy, near[0] - ox); af = math.atan2(far[1] - oy, far[0] - ox)
                c.set_source_rgba(*MINT, k * e); c.set_line_width(5); c.arc(ox, oy, 190, aq, aq + (an - aq) * e); c.stroke()
                c.set_source_rgba(*CORAL, k * e); c.set_line_width(5); c.arc(ox, oy, 120, aq, aq + (af - aq) * e); c.stroke()
            glass(c, 1240, 230, 540, 420, k, MINT)
            text(c, "COSINE SIMILARITY", 1280, 295, 30, MINT, k, B, "l")
            v1 = 0.99 * ease((t - s4 - 1.2) / 1.0); v2 = 0.62 * ease((t - s4 - 1.8) / 1.0)
            text(c, f"{v1:.2f}", 1280, 410, 80, MINT, k, B, "l"); text(c, "paid time off", 1500, 400, 28, WHITE, k, N, "l")
            text(c, f"{v2:.2f}", 1280, 530, 80, CORAL, k, B, "l"); text(c, "salary bands", 1500, 520, 28, WHITE, k, N, "l")
            text(c, "small angle = similar (toy numbers)", 1280, 610, 24, SOFT, k, N, "l")
        # L6/L7 top-4 list
        s6, s7 = ls(C, 6), ls(C, 7)
        if s6 <= t < ls(C, 9):
            k = eo((t - s6) / 0.4) * (1 - ease((t - ls(C, 9) + 0.3) / 0.3))
            rows = [("p. 42", "Paid time off after 3 years", 0.89), ("p. 43", "Time-off table (continued)", 0.84),
                    ("p. 41", "Annual leave policy", 0.81), ("p. 17", "Holiday calendar", 0.77)]
            glass(c, 1180, 180, 640, 560, k, GOLD)
            text(c, "TOP 4", 1220, 245, 34, GOLD, k, B, "l")
            for j, (pg, lab, sc) in enumerate(rows):
                e = eo((t - s6 - 0.3 - j * 0.3) / 0.4)
                y = 300 + j * 100
                if t >= s7 and j == 0:
                    glow(c, 1500, y + 41, 300, CYAN, 0.18 * k * ease((t - s7 - 1.2) / 0.5))
                box(c, 1210, y, 580, 82, 16, GOLD if j == 0 else WHITE, (0.22 if j == 0 else 0.07) * k * e)
                text(c, pg, 1235, y + 52, 30, GOLD, k * e, B, "l")
                text(c, lab, 1330, y + 50, 24, WHITE, k * e, N, "l")
                text(c, f"{sc * e:.2f}", 1770, y + 52, 28, MINT, k * e, B, "r")
            text(c, "the other 596 chunks: ignored", 1500, 735, 26, SOFT, k * ease((t - s6 - 1.8) / 0.5), N)
            if t >= s7:
                pill(c, "+ keyword search & rerank", 1500, 150, 28, INK, CYAN, eo((t - s7) / 0.4) * k)
    # L8 debatable claim
    s8 = ls(C, 8)
    if s8 <= t < ls(C, 9):
        k = eo((t - s8) / 0.4) * (1 - ease((t - ls(C, 9) + 0.2) / 0.3))
        focus(c, k)
        c.save(); c.translate(960, 470); sc = 0.9 + 0.1 * bo(k); c.scale(sc, sc)
        glass(c, -700, -230, 1400, 460, k, CORAL, tint=0.1)
        pill(c, "HOT TAKE", -520, -165, 28, INK, CORAL, k)
        text(c, "Many \u201challucinations\u201d about your files", 0, -50, 50, WHITE, k, B)
        text(c, "aren't the model's fault.", 0, 20, 50, WHITE, k, B)
        e = eo((t - s8 - 4.2) / 0.5)
        text(c, "The search grabbed the wrong pages.", 0, 120, 46, CORAL, k * e, B)
        c.restore()
        stamp(c, "SEARCH MISS", 1500, 820, (t - s8 - 5.0) / 0.35, CORAL, 46)
    if t >= ls(C, 9) - 0.1:
        recap(c, t, C, 9, "Your question is matched by meaning, not exact words.", GOLD)


# ---------------- Chapter 5: augment & generate ----------------
def ch5(c, t):
    C = 5
    s0 = ls(C, 0)
    pa = eo((t - s0 + 0.2) / 0.5) * (1 - ease((t - ls(C, 4)) / 0.4))
    # prompt assembly card (left)
    if pa > 0:
        c.save(); tilt(c, 700, 480, t)
        glass(c, 160, 150, 1080, 730, pa, CYAN, tint=0.05)
        text(c, "WHAT THE MODEL RECEIVES", 200, 210, 30, CYAN, pa, B, "l")
        s1 = ls(C, 1)
        ei = eo((t - s1) / 0.4)
        box(c, 200, 240, 1000, 110, 14, VIOLET, 0.18 * pa * ei, border=VIOLET, ba=0.7 * pa * ei, lw=2)
        text(c, "hidden instruction", 220, 272, 22, VIOLET, pa * ei, B, "l")
        typed(c, "Answer using ONLY these sources, and cite them.", 220, 318, 32, (t - s1 - 0.3) / 1.8, WHITE, pa * ei, N, 960, t=t)
        srcs = [("SOURCE 1 · p. 42", "Full-time staff get 22 days of paid time off after 3 years…", MINT),
                ("SOURCE 2 · p. 43", "Time-off table (continued): years of service | days …", GOLD)]
        for j, (h, body, col) in enumerate(srcs):
            e = eo((t - s0 - 0.8 - j * 0.6) / 0.5)
            if e <= 0: continue
            y = 380 + j * 140 + 0
            xoff = 400 * (1 - e)
            box(c, 200 + xoff, y, 1000, 120, 14, col, 0.12 * pa * e, border=col, ba=0.6 * pa * e, lw=2)
            text(c, h, 220 + xoff, y + 38, 24, col, pa * e, B, "l")
            text(c, body, 220 + xoff, y + 86, 28, WHITE, pa * e, N, "l")
        eq = eo((t - s0 - 2.4) / 0.5)
        box(c, 200, 680, 1000, 90, 14, GOLD, 0.15 * pa * eq, border=GOLD, ba=0.6 * pa * eq, lw=2)
        text(c, "QUESTION", 220, 712, 22, GOLD, pa * eq, B, "l")
        text(c, "How many vacation days do I get after 3 years?", 220, 752, 30, WHITE, pa * eq, N, "l")
        s2 = ls(C, 2)
        if t >= s2:
            for j in range(10):
                ff = ((t - s2) * 0.6 + j / 10) % 1
                glow(c, lerp(1240, 1330, ff), 510 + 20 * math.sin(j), 10, MINT, 0.8 * pa)
        c.restore()
        # model + output (right)
        s3 = ls(C, 3)
        e = eo((t - s3 + 0.5) / 0.5) if t >= s3 - 0.5 else 0
        if e > 0:
            glow(c, 1560, 300, 120, MINT, 0.5 * pa * e * (0.8 + 0.2 * math.sin(t * 4)))
            c.set_source_rgba(*MINT, pa * e); c.arc(1560, 300, 60, 0, 6.283); c.fill()
            text(c, "AI", 1560, 315, 40, INK, pa * e, B)
            glass(c, 1300, 420, 520, 300, pa * e, MINT)
            typed(c, "After 3 years you get 22 days of paid time off. (p. 42)", 1340, 500, 36, (t - s3 - 0.3) / 2.2, WHITE, pa * e, B, 450, t=t)
            check(c, 1760, 690, bo((t - s3 - 3.0) / 0.4), pa * e)
    # L4–L7 split table failure
    s4 = ls(C, 4)
    if s4 - 0.2 <= t < ls(C, 7) + 0.3:
        a = eo((t - s4 + 0.2) / 0.5) * (1 - ease((t - ls(C, 7)) / 0.4))
        rows = [("Years of service", "Days"), ("1–2", "20"), ("3–5", "22"), ("6+", "25")]
        s5 = ls(C, 5)
        sp = ease((t - s5) / 0.8)
        for j, (a_, b_) in enumerate(rows):
            y = 260 + j * 90 + (70 * sp if j >= 2 else 0)
            inB = j >= 2
            col = (GOLD if not inB else CORAL)
            dimB = 1 - 0.75 * ease((t - s5 - 2.2) / 0.6) if inB else 1
            box(c, 220, y, 760, 80, 8, WHITE, (0.14 if j == 0 else 0.07) * a * dimB)
            text(c, a_, 250, y + 52, 34, WHITE, a * dimB, B if j == 0 else N, "l")
            text(c, b_, 940, y + 52, 34, WHITE, a * dimB, B if j == 0 else N, "r")
        if sp > 0:
            c.set_source_rgba(*CORAL, a * sp); c.set_line_width(4); c.set_dash([16, 10])
            c.move_to(190, 260 + 2 * 90 + 30 * sp); c.line_to(1010, 260 + 2 * 90 + 30 * sp); c.stroke(); c.set_dash([])
            text(c, "chunk A · retrieved", 220, 235, 26, GOLD, a * sp, B, "l")
            text(c, "chunk B · not retrieved", 220, 700 + 0, 26, CORAL, a * sp, B, "l")
        s6 = ls(C, 6)
        if t >= s6:
            e = eo((t - s6) / 0.4)
            glass(c, 1120, 260, 640, 330, a * e, CORAL)
            c.set_source_rgba(*MINT, a * e); c.arc(1180, 330, 34, 0, 6.283); c.fill(); text(c, "AI", 1180, 342, 26, INK, a * e)
            typed(c, "After 3 years you get 20 days. (p. 42)", 1240, 345, 38, (t - s6 - 0.2) / 1.4, WHITE, a * e, B, 480, t=t)
            text(c, "100% confident · cites a real page", 1160, 520, 28, SOFT, a * e * ease((t - s6 - 1.8) / 0.4), N, "l")
            stamp(c, "WRONG", 1500, 720, (t - s6 - 2.6) / 0.35, CORAL, 70)
    s7 = ls(C, 7)
    if t >= s7:
        k = eo((t - s7) / 0.4)
        focus(c, k * 0.9)
        if True:
            text(c, "quotes your file", 960, 440, 74, WHITE, k, B)
            text(c, "…and is still wrong", 960, 540, 74, CORAL, ease((t - s7 - 1.6) / 0.5), B)


# ---------------- Chapter 6: tips + outro ----------------
TIPS = [("1", "Use the document's words", "\u201cHow many days of paid time off after 3 years?\u201d", CYAN),
        ("2", "One specific question", "Ask 1 question, not 5 at once.", VIOLET),
        ("3", "Ask for the exact quote", "\u201cQuote the sentence and give the page.\u201d", GOLD),
        ("4", "Allow \u201cnot found\u201d", "\u201cIf the sources don't say, tell me you couldn't find it.\u201d", MINT)]


def ch6(c, t):
    C = 6
    s0 = ls(C, 0)
    tips_a = eo((t - s0 + 0.2) / 0.5) * (1 - ease((t - ls(C, 5)) / 0.4))
    if tips_a > 0:
        text(c, "GET BETTER ANSWERS", 960, 175, 52, WHITE, tips_a, B)
        for j, (n_, head, ex, col) in enumerate(TIPS):
            st = ls(C, 1 + j)
            e = bo((t - st + 0.1) / 0.5)
            if e <= 0: continue
            q, r = j % 2, j // 2
            x, y = 180 + q * 800, 230 + r * 330
            active = st <= t < (ls(C, 2 + j) if j < 3 else ls(C, 5))
            c.save(); c.translate(x + 380, y + 140); sc = min(1, e) * (1.0 if active else 0.96); c.scale(sc, sc)
            glass(c, -380, -140, 760, 290, tips_a * (1 if active else 0.6), col, tint=0.09 if active else 0.04)
            glow(c, -300, -70, 60, col, 0.6 * tips_a)
            text(c, n_, -300, -48, 64, col, tips_a, B)
            text(c, head, -230, -55, 40, WHITE, tips_a * (1 if active else 0.7), B, "l")
            typed(c, ex, -330, 30, 32, (t - st - 0.4) / 2.0 if active else 1, SOFT if not active else WHITE, tips_a * (1 if active else 0.6), N, 680, cursor=active, t=t)
            c.restore()
    # L5 check the quote
    s5, s6 = ls(C, 5), ls(C, 6)
    if s5 - 0.2 <= t < s6 + 0.3:
        k = eo((t - s5 + 0.2) / 0.4) * (1 - ease((t - s6) / 0.4))
        page_icon(c, 520, 240, 340, 440, k, lines=10, hl=6)
        text(c, "p. 42", 690, 720, 34, WHITE, k, B)
        mx = 690 + 40 * math.sin(t * 2); my = 450 + 20 * math.cos(t * 2)
        c.set_source_rgba(*WHITE, k); c.set_line_width(10); c.arc(mx, my, 70, 0, 6.283); c.stroke()
        c.set_line_cap(1); c.move_to(mx + 50, my + 50); c.line_to(mx + 115, my + 115); c.stroke()
        sec = min(10, (t - s5) * 3.2)
        text(c, f"{sec:4.1f} s", 1300, 480, 120, MINT, k, B)
        text(c, "to verify the quote", 1300, 550, 36, SOFT, k, N)
    # L6 test with known answers
    s7 = ls(C, 7)
    if s6 <= t < s7 + 0.3:
        k = eo((t - s6) / 0.4) * (1 - ease((t - s7) / 0.4))
        glass(c, 360, 230, 1200, 480, k, CYAN)
        text(c, "BUILDING YOUR OWN? TEST IT", 420, 300, 34, CYAN, k, B, "l")
        qs = [("Days off after 3 yrs?", "22", True), ("Parking permit cost?", "found", True), ("Pet policy?", "not found", True)]
        for j, (q, ans, ok) in enumerate(qs):
            e = bo((t - s6 - 0.6 - j * 0.6) / 0.4)
            y = 390 + j * 100
            text(c, q, 420, y, 38, WHITE, k * min(1, max(0, e)), N, "l")
            text(c, "known: " + ans, 1240, y, 32, MINT, k * min(1, max(0, e)), B, "r")
            if e > 0: check(c, 1420, y - 12, 0.7 * e, k)
    # L7 the student again
    s8 = ls(C, 8)
    if s7 <= t < s8 + 0.3:
        k = eo((t - s7) / 0.4) * (1 - ease((t - s8) / 0.4))
        c.save(); tilt(c, 960, 470, t)
        for j, rot in ((0, -0.08), (1, 0.08)):
            c.save(); c.translate(760 + j * 200, 470); c.rotate(rot)
            page_icon(c, -95, -130, 190, 250, k, lines=8, hl=4 if j else -1)
            c.restore()
        glow(c, 1060, 440, 140, MINT, 0.35 * k)
        check(c, 1120, 330, 1.4 * bo((t - s7 - 1.6) / 0.4), k)
        c.restore()
        text(c, "Your job: help it open the right page", 960, 760, 48, WHITE, k * ease((t - s7 - 0.8) / 0.5), B)
    # L8 recap pipeline
    s9 = ls(C, 9)
    if s8 <= t < s9 + 0.3:
        s7 = s8
        k = eo((t - s7) / 0.4) * (1 - ease((t - s9) / 0.4))
        steps = [("Chunk", CYAN), ("Embed", VIOLET), ("Retrieve", GOLD), ("Generate", MINT)]
        stp = ls(C, 8)
        for j, (s, col) in enumerate(steps):
            e = bo((t - s7 - 0.1 - j * 0.55) / 0.4)
            if e <= 0: continue
            x = 300 + j * 440
            c.save(); c.translate(x, 460); c.scale(min(1.1, e), min(1.1, e))
            glass(c, -170, -90, 340, 180, k, col)
            text(c, s, 0, 16, 50, col, k, B)
            c.restore()
            if j < 3 and e > 0.9:
                glow(c, x + 220, 460, 18, col, 0.9 * k)
        e = eo((t - s7 - 2.5) / 0.5)
        text(c, "That's RAG.", 960, 720, 90, WHITE, k * e, B)
    # L9/L10 end: next video + subscribe
    s8 = s9; s9 = ls(C, 10)
    if t >= s8:
        k = eo((t - s8) / 0.5)
        c.save(); tilt(c, 760, 470, t)
        glass(c, 260, 220, 900, 500, k, MINT, tint=0.08)
        pill(c, "WATCH NEXT", 410, 280, 26, INK, MINT, k)
        box(c, 310, 320, 800, 290, 18, INK, 0.7 * k)
        glow(c, 900, 470, 160, MINT, 0.35 * k)
        text(c, "WHY AI", 350, 430, 66, WHITE, k, B, "l")
        text(c, "GUESSES", 350, 510, 66, MINT, k, B, "l")
        text(c, "instead of \u201cI don't know\u201d", 350, 570, 30, SOFT, k, N, "l")
        c.set_source_rgba(*WHITE, 0.9 * k); c.move_to(940, 420); c.line_to(940, 520); c.line_to(1025, 470); c.close_path(); c.fill()
        c.restore()
        if t >= s9:
            e = bo((t - s9) / 0.5)
            c.save(); c.translate(1500, 470); c.scale(max(0.01, e), max(0.01, e))
            glow(c, 0, 0, 220, CORAL, 0.35)
            box(c, -210, -60, 420, 120, 60, (0.93, 0.18, 0.22), 1)
            text(c, "SUBSCRIBE", 0, 18, 48, WHITE, 1, B)
            c.restore()
            text(c, "new AI skill every Mon & Fri", 1500, 600, 32, SOFT, min(1, e), N)


SCENES = [ch0, ch1, ch2, ch3, ch4, ch5, ch6]


def chapter_of(t):
    cur = 0
    for ch in CHS:
        if ch["i"] > 0 and t >= ch["card"]: cur = ch["i"]
    return cur


def tracker(c, t, ci):
    names = ["", "Why not the whole file", "Chunk", "Embed", "Retrieve", "Generate", "Better answers"]
    a = 1 if ci > 0 else ease((t - 3) / 0.5) * 0  # hidden in the cold open
    if ci == 0: return
    text(c, "RAG EXPLAINED", 60, 70, 24, MINT, 0.9, B, "l")
    for j in range(1, 7):
        x = 60 + (j - 1) * 34
        col = MINT if j <= ci else (0.35, 0.45, 0.55)
        c.set_source_rgba(*col, 0.95 if j == ci else 0.7); c.arc(x + 8, 100, 8 if j == ci else 6, 0, 6.283); c.fill()
    text(c, names[ci], 290, 108, 24, WHITE, 0.85, N, "l")


def chapter_card(c, t):
    for ch in CHS:
        if ch["i"] == 0: continue
        t0 = ch["card"] - 0.25; t1 = ch["start"] + 0.35
        if t0 <= t < t1:
            u = (t - t0) / (t1 - t0)
            a = eo(u / 0.2) * (1 - ease((u - 0.82) / 0.18))
            # light-leak flash
            fl = math.exp(-((u - 0.1) / 0.08) ** 2)
            c.save(); c.identity_matrix()
            g = cairo.LinearGradient(0, 0, W, H); g.add_color_stop_rgba(0, 1, 0.75, 0.4, 0.0); g.add_color_stop_rgba(0.5, 1, 0.8, 0.5, 0.30 * fl); g.add_color_stop_rgba(1, 0.4, 0.9, 1, 0.0)
            c.set_source(g); c.paint(); c.restore()
            focus(c, a)
            c.save(); c.translate(W / 2, 480); sc = 0.8 + 0.2 * eo(u / 0.3) + 0.25 * ease((u - 0.8) / 0.2); c.scale(sc, sc)
            col = [MINT, VIOLET, CYAN, VIOLET, GOLD, CORAL, MINT][ch["i"]]
            glass(c, -620, -190, 1240, 380, a, col, r=40, tint=0.1)
            text(c, f"CHAPTER {ch['i']}", 0, -90, 34, col, a, B)
            title = ch["title"]
            size = 84 if tw_(c, title, 84) < 1120 else 84 * 1120 / tw_(c, title, 84)
            text(c, title, 0, 30, size, WHITE, a, B)
            text(c, ch["tr"], 0, 110, 38, SOFT, a, N)
            c.set_source_rgba(*col, a); c.rectangle(-200 * eo(u / 0.5), 140, 400 * eo(u / 0.5), 5); c.fill()
            c.restore()
            return a
    return 0


def subtitle(c, t):
    for i, L in enumerate(LINES):
        nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else END
        end = min(nxt - 0.02, L["end"] + 0.6)
        if L["start"] - 0.05 <= t < end:
            lines = wrap(c, L["tr"], 40, 1480, N)
            font(c, 40, N)
            bh = 24 + 54 * len(lines)
            bw = max(c.text_extents(x)[4] for x in lines) + 56
            y0 = 1040 - bh
            box(c, W / 2 - bw / 2, y0, bw, bh, 16, (0, 0, 0), 0.66)
            for j, x in enumerate(lines):
                e = c.text_extents(x)
                c.move_to(W / 2 - e[4] / 2, y0 + 52 + 54 * j); c.set_source_rgb(1, 1, 1); c.show_text(x)
            return


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    ox, oy = bg_offset(t); BGOFF[0], BGOFF[1] = ox, oy
    c.set_source_surface(bg, ox, oy); c.paint()
    for (x, y, r, col, al) in BOKEH:                      # mid parallax layer
        glow(c, (x + t * 6) % (W + 200) - 100, y + 20 * math.sin(t * 0.2 + x), r * 2, col, al)
    ci = chapter_of(t)
    ch = CHS[ci]
    # slow push-in per chapter
    t_ch = t - (ch["card"] if ch["card"] is not None else 0)
    dur = ch["end"] - (ch["card"] if ch["card"] is not None else 0)
    z = 1.0 + 0.035 * ease(t_ch / max(1, dur))
    c.save(); c.translate(W / 2, 470); c.scale(z, z); c.translate(-W / 2, -470)
    SCENES[ci](c, t)
    # previous chapter tail (fades out under the card)
    c.restore()
    chapter_card(c, t)
    for (px, py, sp, r) in DUST:                           # near parallax layer
        y = (py - t * sp) % H; x = (px + math.sin(t * 0.5 + py) * 20)
        c.set_source_rgba(0.7, 0.95, 1, 0.16); c.arc(x, y, r, 0, 6.283); c.fill()
    tracker(c, t, ci)
    subtitle(c, t)
    return s


FINISH = ("split[a][b];[b]scale=480:270,gblur=sigma=6,scale=1920:1080,curves=all='0/0 0.55/0.08 1/0.9'[gl];"
          "[a][gl]blend=all_mode=screen:all_opacity=0.55,"
          "colorbalance=bs=0.04:bm=0.02:rh=0.02,vignette=angle=PI/4.6,"
          "rgbashift=rh=-1:bh=1,noise=alls=4:allf=t,format=yuv420p")


def render_seg(args):
    si, f0, f1 = args
    out = f"scenes/seg{si:03d}.mp4"
    if os.path.exists(out): return out
    tmp = out + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-vf", FINISH, "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "1500k", "-bufsize", "3000k",
                          "-g", "60", tmp], stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        sfc = frame(fi / FPS); sfc.flush(); p.stdin.write(bytes(sfc.get_data()))
    p.stdin.close(); assert p.wait() == 0
    os.rename(tmp, out); return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        os.makedirs("stills", exist_ok=True)
        for tt in sys.argv[2:]:
            frame(float(tt)).write_to_png(f"stills/{float(tt):07.2f}.png")
        sys.exit()
    from multiprocessing import Pool
    os.makedirs("scenes", exist_ok=True)
    total_f = int(math.ceil(END * FPS)); step = 450
    jobs = [(i, f, min(total_f, f + step)) for i, f in enumerate(range(0, total_f, step))]
    with Pool(2) as pool:
        outs = pool.map(render_seg, jobs, chunksize=1)
    with open("scenes/list.txt", "w") as lf:
        for o in outs: lf.write(f"file '{os.path.basename(o)}'\n")
    print("done", len(outs))
