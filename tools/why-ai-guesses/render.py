"""Procedural renderer — AI Skill Short: why AI guesses instead of saying "I don't know". 1080x1920 @30fps.
Usage: python3 render.py stills t1 t2 ...   |   python3 render.py   (renders scenes/ + list.txt)"""
import cairocffi as cairo, json, math, random, subprocess, os, sys

W, H, FPS = 1080, 1920, 30
T = json.load(open("timing.json"))
LINES = T["lines"]
END = T["total"] + 1.2
FONT = "Montserrat"
CX = 505                       # content centre (keeps right 150 px clear)
MINT = (0.30, 1.0, 0.75)
CYAN = (0.25, 0.85, 1.0)
CORAL = (1.0, 0.36, 0.36)
INK = (0.03, 0.06, 0.10)
PANEL = (0.06, 0.10, 0.17)
SOFT = (0.78, 0.86, 0.95)
B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL

# ---------- static background: navy + dot grid + faint circuit traces ----------
random.seed(42)
bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W + 240, H + 240)
c = cairo.Context(bg)
g = cairo.LinearGradient(0, 0, W, H + 240)
g.add_color_stop_rgb(0, 0.015, 0.035, 0.07)
g.add_color_stop_rgb(0.5, 0.02, 0.05, 0.10)
g.add_color_stop_rgb(1, 0.01, 0.07, 0.09)
c.set_source(g); c.paint()
for _ in range(14):
    x, y, r = random.uniform(0, W + 240), random.uniform(0, H + 240), random.uniform(250, 520)
    rg = cairo.RadialGradient(x, y, 0, x, y, r)
    col = random.choice([(0.1, 0.6, 0.5), (0.1, 0.4, 0.7)])
    rg.add_color_stop_rgba(0, *col, 0.07); rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg); c.paint()
for gx in range(0, W + 240, 48):
    for gy in range(0, H + 240, 48):
        c.set_source_rgba(0.5, 0.9, 1, 0.07); c.arc(gx, gy, 1.6, 0, 2 * math.pi); c.fill()
c.set_line_width(2)
for _ in range(26):
    x, y = random.randrange(0, W + 240, 48), random.randrange(0, H + 240, 48)
    c.set_source_rgba(0.3, 1, 0.75, 0.06); c.move_to(x, y)
    for _ in range(4):
        if random.random() < 0.5: x += random.choice([-1, 1]) * 48 * random.randint(1, 4)
        else: y += random.choice([-1, 1]) * 48 * random.randint(1, 4)
        c.line_to(x, y)
    c.stroke(); c.set_source_rgba(0.3, 1, 0.75, 0.16); c.arc(x, y, 4, 0, 2 * math.pi); c.fill()
random.seed(3)
PARTS = [(random.uniform(0, W), random.uniform(0, H), random.uniform(10, 40), random.uniform(1.5, 3.5)) for _ in range(40)]


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def ease_out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def back_out(x):
    x = max(0.0, min(1.0, x)); s = 1.70158; x -= 1; return x * x * ((s + 1) * x + s) + 1


def font(c, size, w=B):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)


def text(c, s, x, y, size, rgb=(1, 1, 1), a=1.0, w=B, align="c", stroke=0):
    font(c, size, w)
    xb, yb, tw, th, xa, ya = c.text_extents(s)
    ox = x - (tw / 2 + xb) if align == "c" else (x if align == "l" else x - tw - xb)
    c.move_to(ox, y); c.text_path(s)
    if stroke:
        c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
    return xa


def rrect(c, x, y, w, h, r):
    c.new_path(); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.arc(x + w - r, y + r, r, 1.5 * math.pi, 0)
    c.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi); c.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi); c.close_path()


def box(c, x, y, w, h, r, rgb, a, border=None, ba=1.0, lw=3):
    rrect(c, x, y, w, h, r); c.set_source_rgba(*rgb, a); c.fill()
    if border:
        rrect(c, x, y, w, h, r); c.set_source_rgba(*border, ba); c.set_line_width(lw); c.stroke()


def wrap(c, s, size, maxw, w=B):
    font(c, size, w); out, cur = [], ""
    for word in s.split():
        trial = (cur + " " + word).strip()
        if c.text_extents(trial)[4] > maxw and cur: out.append(cur); cur = word
        else: cur = trial
    if cur: out.append(cur)
    return out


def bubble(c, s, y, side, a=1.0, size=46, fill=PANEL, col=(1, 1, 1), border=None, chars=None, maxw=560, scale=1.0):
    """Chat bubble. side 'ai' = left with avatar, 'me' = right aligned at x=910."""
    full = wrap(c, s, size, maxw)
    shown = s if chars is None else s[:max(0, int(chars))]
    lines = wrap(c, shown, size, maxw) if shown else [""]
    font(c, size)
    bw = max(c.text_extents(l)[4] for l in full) + 64
    bh = 34 + size * 1.25 * len(full)
    x = 200 if side == "ai" else 910 - bw
    c.save()
    px, py = (x, y) if side == "ai" else (x + bw, y)
    c.translate(px, py); c.scale(scale, scale); c.translate(-px, -py)
    if side == "ai":
        rg = cairo.RadialGradient(140, y + 40, 4, 140, y + 40, 40)
        rg.add_color_stop_rgba(0, *MINT, a); rg.add_color_stop_rgba(1, *CYAN, a)
        c.set_source(rg); c.arc(140, y + 40, 38, 0, 2 * math.pi); c.fill()
        text(c, "AI", 140, y + 52, 30, INK, a=a)
    box(c, x, y, bw, bh, 30, fill, 0.92 * a, border=border, ba=a)
    font(c, size)
    for j, l in enumerate(lines):
        c.move_to(x + 32, y + 17 + size * 1.0 + size * 1.25 * j); c.set_source_rgba(*col, a); c.show_text(l)
    c.restore()
    return x, bw, bh


def badge(c):
    font(c, 40); tw = c.text_extents("AI SKILL")[4]
    box(c, CX - tw / 2 - 50, 150, tw + 100, 74, 37, MINT, 0.95)
    c.set_source_rgba(*INK, 1); c.arc(CX - tw / 2 - 22, 187, 9, 0, 2 * math.pi); c.fill()
    text(c, "AI SKILL", CX + 10, 202, 40, INK)


# ---------- captions ----------
CHUNKS = []
for L in LINES:
    words = L["cap"].split()
    groups, cur = [], []
    for w_ in words:
        cur.append(w_)
        if len(cur) >= 3 or w_[-1] in ".,?!:\"" or len(" ".join(cur)) > 12:
            groups.append(" ".join(cur)); cur = []
    if cur: groups.append(" ".join(cur))
    tot = sum(len(x) + 3 for x in groups); t0 = L["start"]; dur = L["end"] - L["start"]
    for gtxt in groups:
        d = dur * (len(gtxt) + 3) / tot
        CHUNKS.append((t0, t0 + d, gtxt)); t0 += d
KEY_MINT = ("GUESS", "next", "word", "birthday", "multiple", "365", "1 ", "fix", "sure", "Follow", "Patterns")
KEY_RED = ("ZERO", "WRONG", "can't", "know.\"")


def caption(c, t):
    for i, (a, b, s) in enumerate(CHUNKS):
        nb = CHUNKS[i + 1][0] if i + 1 < len(CHUNKS) else b + 0.6
        if a <= t < max(b, min(nb, b + 0.25)):
            k = ease_out((t - a) / 0.12)
            size = 88 * (0.86 + 0.14 * back_out((t - a) / 0.18))
            S = s.upper()
            font(c, size); tw = c.text_extents(S)[2]
            if tw > 790: size *= 790 / tw
            col = (1, 1, 1)
            if any(kw in s + " " for kw in KEY_MINT): col = MINT
            if any(kw in s for kw in KEY_RED): col = CORAL
            text(c, S, CX, 1375, size, col, a=k, stroke=16)
            return


def subtitle_tr(c, t):
    for i, L in enumerate(LINES):
        nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else END
        if L["start"] - 0.05 <= t < nxt:
            lines = wrap(c, L["tr"], 39, 760, N)
            font(c, 39, N)
            bh = 22 + 50 * len(lines)
            bw = max(c.text_extents(x)[4] for x in lines) + 48
            box(c, CX - bw / 2, 1450, bw, bh, 18, (0, 0, 0), 0.64)
            for j, x in enumerate(lines):
                e = c.text_extents(x)
                c.move_to(CX - e[4] / 2, 1450 + 50 + 50 * j); c.set_source_rgb(1, 1, 1); c.show_text(x)
            return


# ---------- scenes ----------
def s_hook(c, t, u, dur):
    bubble(c, "When was my cat born?", 380, "me", a=ease_out(t / 0.25), fill=(0.16, 0.30, 0.42))
    # "I don't know" gets struck out
    a1 = ease_out((t - 0.15) / 0.25)
    dim = 1 - 0.6 * ease((t - 1.0) / 0.3)
    x, bw, bh = bubble(c, "I don't know.", 560, "ai", a=a1 * dim, col=SOFT)
    st = ease((t - 0.55) / 0.35)
    if st > 0:
        c.set_source_rgba(*CORAL, a1); c.set_line_width(9); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(x + 20, 560 + bh / 2); c.line_to(x + 20 + (bw - 40) * st, 560 + bh / 2); c.stroke()
    # confident guess pops in
    p = (t - 1.05) / 0.35
    if p > 0:
        bubble(c, "September 10!", 740, "ai", a=ease_out(p), size=62, fill=(0.05, 0.22, 0.18), border=MINT, scale=0.6 + 0.4 * back_out(p))
        q = ease((t - 1.4) / 0.9)
        text(c, "CONFIDENCE", 200, 990, 34, SOFT, a=ease_out(p), align="l")
        box(c, 200, 1010, 640, 42, 21, (1, 1, 1), 0.12 * ease_out(p))
        if q > 0.03: box(c, 200, 1010, 640 * q, 42, 21, MINT, 0.95)
        text(c, f"{int(100 * q)}%", 860, 1045, 44, MINT, a=ease_out(p), align="l")


def s_nextword(c, t, u, dur):
    k = ease_out(t / 0.4)
    box(c, 110, 330, 790, 170, 28, PANEL, 0.9 * k, border=CYAN, ba=0.6 * k)
    fly = ease((u - 0.48) / 0.2)
    text(c, "The cat sat on the", 150, 435, 56, (1, 1, 1), a=k, align="l")
    font(c, 56); bx = 150 + c.text_extents("The cat sat on the ")[4]
    c.set_source_rgba(*MINT, k * (0.5 + 0.5 * math.sin(t * 9) ** 2) * (1 - fly)); c.rectangle(bx, 445, 150, 7); c.fill()
    opts = [("mat", 0.71), ("floor", 0.14), ("sofa", 0.09), ("roof", 0.06)]
    text(c, "NEXT-WORD ODDS", 130, 600, 34, SOFT, a=k, align="l")
    for j, (wd, p) in enumerate(opts):
        y = 640 + j * 130
        e = ease((t - 0.3 - j * 0.18) / 0.7)
        col = MINT if j == 0 else CYAN
        text(c, wd, 130, y + 62, 50, (1, 1, 1), a=ease(e * 3), align="l", w=B if j == 0 else N)
        box(c, 330, y + 18, 480, 56, 16, (1, 1, 1), 0.08 * k)
        if e > 0.02: box(c, 330, y + 18, max(20, 480 * p * e / 0.71), 56, 16, col, 0.9 if j == 0 else 0.5)
        text(c, f"{int(100 * p * e)}%", 900, y + 63, 40, col, a=ease(e * 3), align="r") if j else \
            text(c, f"{int(100 * p * e)}%", 795, y + 63, 40, INK, a=ease(e * 3), align="r")
    if fly > 0:  # winning word flies into the blank
        sx, sy = 130, 702; ex, ey = bx, 435
        x = sx + (ex - sx) * fly; y = sy + (ey - sy) * fly - math.sin(math.pi * fly) * 120
        text(c, "mat", x, y, 56, MINT, align="l")


def s_patterns(c, t, u, dur):
    k = ease_out(t / 0.4)
    box(c, 110, 300, 790, 300, 28, PANEL, 0.9 * k, border=MINT, ba=0.5 * k)
    text(c, "PATTERN", 150, 365, 40, MINT, a=k, align="l")
    seq = ["2", "4", "6", "8"]
    for j, s in enumerate(seq):
        e = ease_out((t - 0.2 - j * 0.15) / 0.3)
        text(c, s, 190 + j * 120, 500, 84, (1, 1, 1), a=e)
    e = back_out((t - 0.9) / 0.35)
    if e > 0:
        text(c, "→ 10", 680, 500, 84, MINT, a=min(1, e))
        text(c, "EASY", 860, 365, 36, MINT, a=min(1, e), align="r")
    # random fact: 365-dot calendar with a wandering guess cursor
    k2 = ease_out((u - 0.33) / 0.15)
    if k2 > 0:
        box(c, 110, 650, 790, 640, 28, PANEL, 0.9 * k2, border=CORAL, ba=0.5 * k2)
        text(c, "RANDOM FACT", 150, 715, 40, CORAL, a=k2, align="l")
        text(c, "cat's birthday = ?", 860, 715, 36, SOFT, a=k2, align="r", w=N)
        cols, sp = 25, 29
        x0, y0 = CX - (cols - 1) * sp / 2, 790
        random.seed(int(t * 7))
        hot = random.randrange(365)
        for d in range(365):
            r_, q = divmod(d, cols)
            appear = ease((u - 0.33 - d / 365 * 0.3) / 0.08)
            if appear <= 0: continue
            on = d == hot and u > 0.6
            c.set_source_rgba(*(CORAL if on else CYAN), (1 if on else 0.35) * appear)
            c.arc(x0 + q * sp, y0 + r_ * sp, 13 if on else 8, 0, 2 * math.pi); c.fill()
        if u > 0.6:
            text(c, "NO PATTERN TO LEARN", CX, 1262, 38, CORAL, a=ease((u - 0.6) / 0.1))


def s_exam(c, t, u, dur):
    k = ease_out(t / 0.4)
    c.save(); c.translate(CX, 800); c.rotate(-0.035 * (1 - k) - 0.02); c.translate(-CX, -800)
    box(c, 150, 330 + 60 * (1 - k), 710, 900, 18, (0.96, 0.97, 0.99), k)
    oy = 60 * (1 - k)
    text(c, "AI EXAM", 200, 410 + oy, 44, INK, a=k, align="l")
    c.set_source_rgba(*INK, 0.25 * k); c.set_line_width(3); c.move_to(200, 440 + oy); c.line_to(810, 440 + oy); c.stroke()
    text(c, "Q7. When was the cat born?", 200, 520 + oy, 40, INK, a=k, align="l", w=N)
    opts = ["Mar 3", "Jul 21", "Sep 10", "Dec 1"]
    for j, o in enumerate(opts):
        y = 620 + j * 120 + oy
        e = ease((t - 0.3 - j * 0.12) / 0.3)
        c.set_source_rgba(*INK, e); c.set_line_width(4); c.arc(230, y - 14, 26, 0, 2 * math.pi); c.stroke()
        text(c, "ABCD"[j], 230, y - 1, 28, INK, a=e)
        text(c, o, 290, y, 44, INK, a=e, align="l")
        if j == 2:
            f = ease((u - 0.55) / 0.15)
            if f > 0:
                c.set_source_rgba(0.05, 0.55, 0.42, f); c.arc(230, y - 14, 24 * f, 0, 2 * math.pi); c.fill()
                text(c, "GUESS", 760, y, 34, (0.05, 0.55, 0.42), a=f, align="r")
    e = ease((t - 0.9) / 0.3); y = 1100 + oy
    c.set_source_rgba(*INK, 0.5 * e); c.set_line_width(4); c.arc(230, y - 14, 26, 0, 2 * math.pi); c.stroke()
    text(c, "E", 230, y - 1, 28, INK, a=0.5 * e)
    text(c, "I don't know", 290, y, 44, INK, a=0.5 * e, align="l", w=N)
    text(c, "0 pts", 800, y, 34, (0.8, 0.2, 0.2), a=e, align="r")
    c.restore()


def counter(c, x, y, w, h, title, big, sub, col, a, pop):
    box(c, x, y, w, h, 28, PANEL, 0.92 * a, border=col, ba=0.7 * a)
    text(c, title, x + w / 2, y + 70, 36, col, a=a)
    text(c, big, x + w / 2, y + 260, 120 * (1 + 0.12 * math.sin(math.pi * min(1, pop))), (1, 1, 1), a=a)
    text(c, sub, x + w / 2, y + 340, 32, SOFT, a=a, w=N)


def s_score(c, t, u, dur):
    a1 = ease_out(t / 0.35)
    n = int(365 * ease(min(1, (u - 0.05) / 0.35)))
    counter(c, 110, 380, 380, 420, "GUESS", f"1/{max(1, n)}", "chance of points", MINT, a1, max(0, (u - 0.4) * 6))
    a2 = ease_out((u - 0.5) / 0.12)
    if a2 > 0:
        counter(c, 520, 380, 380, 420, "\"I DON'T KNOW\"", "0", "points. Always.", CORAL, a2, max(0, (u - 0.62) * 6))
    if u > 0.75:
        e = ease_out((u - 0.75) / 0.15)
        text(c, ">", CX, 950, 120, MINT, a=e)
        text(c, "a guess still beats honesty", CX, 1060, 40, SOFT, a=e, w=N)


def s_board(c, t, u, dur):
    k = ease_out(t / 0.35)
    text(c, "LEADERBOARD", CX, 370, 54, (1, 1, 1), a=k)
    rows = [("Guesser", 0.92, MINT, "#1"), ("Honest", 0.55, CYAN, "#2")]
    for j, (nm, v, col, rk) in enumerate(rows):
        y = 440 + j * 150
        e = ease((t - 0.2) / 1.0)
        text(c, rk, 130, y + 72, 48, col, a=k, align="l")
        text(c, nm, 220, y + 72, 44, (1, 1, 1), a=k, align="l", w=N)
        box(c, 470, y + 30, 420, 56, 18, (1, 1, 1), 0.08 * k)
        if e > 0.05: box(c, 470, y + 30, 420 * v * e, 56, 18, col, 0.85)
    p = (u - 0.5) / 0.12
    if p > 0:
        x, bw, bh = bubble(c, "September 10!", 820, "ai", a=ease_out(p), size=62, fill=(0.05, 0.22, 0.18), border=MINT)
        text(c, "100% confident", 200, 1030, 38, MINT, a=ease_out(p), align="l", w=N)
        s = (u - 0.72) / 0.12
        if s > 0:
            c.save(); c.translate(720, 930); c.rotate(-0.18); sc = 1.8 - 0.8 * ease_out(s); c.scale(sc, sc)
            box(c, -150, -55, 300, 110, 14, CORAL, 0.18 * min(1, s), border=CORAL, ba=min(1, s), lw=7)
            text(c, "WRONG", 0, 25, 64, CORAL, a=min(1, s))
            c.restore()


def s_fix(c, t, u, dur):
    k = ease_out(t / 0.3)
    glow = cairo.RadialGradient(CX, 600, 30, CX, 600, 700)
    glow.add_color_stop_rgba(0, *MINT, 0.14 * k); glow.add_color_stop_rgba(1, *MINT, 0)
    c.set_source(glow); c.paint()
    box(c, 110, 320, 790, 360, 28, PANEL, 0.95 * k, border=MINT, ba=k, lw=4)
    text(c, "ADD TO YOUR PROMPT", 150, 385, 34, MINT, a=k, align="l")
    msg = "If you're not sure, say \"I don't know.\""
    nchar = len(msg) * ease(min(1, (t - 0.15) / 1.15))
    lines = wrap(c, msg, 56, 700)
    shown = msg[:int(nchar)]; done = 0
    for j, l in enumerate(lines):
        part = shown[done:done + len(l)]; done += len(l) + 1
        text(c, part, 150, 490 + j * 76, 56, (1, 1, 1), a=k, align="l")
    if nchar < len(msg) and int(t * 3) % 2 == 0:
        pass
    p = (u - 0.62) / 0.15
    if p > 0:
        bubble(c, "I don't know. Can you share a source?", 760, "ai", a=ease_out(p), size=46, fill=(0.05, 0.22, 0.18), border=MINT, maxw=600)
        e = back_out((u - 0.78) / 0.15)
        if e > 0:
            c.save(); c.translate(CX, 1130); c.scale(max(0.01, e), max(0.01, e))
            c.set_source_rgba(*MINT, 1); c.arc(0, 0, 58, 0, 2 * math.pi); c.fill()
            c.set_source_rgba(*INK, 1); c.set_line_width(12); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.move_to(-26, 2); c.line_to(-6, 22); c.line_to(28, -18); c.stroke()
            c.restore()


def s_outro(c, t, u, dur):
    # loops back to the hook's chat
    bubble(c, "When was my cat born?", 380, "me", a=ease_out(t / 0.4), fill=(0.16, 0.30, 0.42))
    k = back_out((t - 0.2) / 0.4)
    if k > 0:
        c.save(); c.translate(CX, 760); c.scale(k, k)
        box(c, -260, -70, 520, 140, 70, MINT, 1)
        text(c, "FOLLOW", 0, 22, 66, INK)
        c.restore()
        text(c, "a new video every day", CX, 900, 40, SOFT, a=min(1, k), w=N)


SCENES = [s_hook, s_nextword, s_patterns, s_exam, s_score, s_board, s_fix, s_outro]
BOUNDS = [0] + [l["start"] for l in LINES[1:]] + [END]


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.set_source_surface(bg, -120 + math.sin(t * 0.09) * 70, -120 - t * 2.6); c.paint()
    for (px, py, sp, r) in PARTS:
        y = (py - t * sp) % H
        c.set_source_rgba(*MINT, 0.18); c.arc(px, y, r, 0, 2 * math.pi); c.fill()
    for i, fn in enumerate(SCENES):
        if BOUNDS[i] <= t < BOUNDS[i + 1]:
            dur = BOUNDS[i + 1] - BOUNDS[i]; lt = t - BOUNDS[i]; u = lt / dur
            ent = ease_out(lt / 0.3)
            c.save(); c.translate(0, 50 * (1 - ent))
            c.push_group(); fn(c, lt, u, dur); c.pop_group_to_source(); c.paint_with_alpha(ent)
            c.restore()
    badge(c)
    caption(c, t)
    subtitle_tr(c, t)
    return s


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for tt in sys.argv[2:]:
            frame(float(tt)).write_to_png(f"still_{tt}.png")
        sys.exit()
    os.makedirs("scenes", exist_ok=True)
    with open("scenes/list.txt", "w") as lf:
        for si in range(len(BOUNDS) - 1):
            f0, f1 = round(BOUNDS[si] * FPS), round(BOUNDS[si + 1] * FPS)
            out = f"scenes/s{si}.mp4"; tmp = f"scenes/s{si}.tmp.mp4"
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                  "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
            for fi in range(f0, f1):
                sfc = frame(fi / FPS); sfc.flush(); p.stdin.write(bytes(sfc.get_data()))
            p.stdin.close()
            assert p.wait() == 0
            os.rename(tmp, out); lf.write(f"file 's{si}.mp4'\n")
    print("done")
