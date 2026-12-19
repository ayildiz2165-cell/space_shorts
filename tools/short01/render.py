"""Procedural renderer for Short #1 — Venus: day longer than year. 1080x1920 @30fps."""
import cairocffi as cairo, json, math, random, subprocess, os, sys

W, H, FPS = 1080, 1920, 30
T = json.load(open("timing.json"))
LINES = T["lines"]
END = T["total"] + 1.2
FONT = "Montserrat"
GOLD = (1.0, 0.80, 0.25)
CREAM = (1.0, 0.93, 0.78)

# ---------- static background ----------
random.seed(7)
bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W + 200, H + 200)
c = cairo.Context(bg)
g = cairo.LinearGradient(0, 0, 0, H + 200)
g.add_color_stop_rgb(0, 0.02, 0.03, 0.09)
g.add_color_stop_rgb(0.55, 0.04, 0.04, 0.13)
g.add_color_stop_rgb(1, 0.08, 0.04, 0.10)
c.set_source(g); c.paint()
for _ in range(60):  # nebula haze
    x, y, r = random.uniform(0, W + 200), random.uniform(0, H + 200), random.uniform(150, 420)
    rg = cairo.RadialGradient(x, y, 0, x, y, r)
    col = random.choice([(0.35, 0.15, 0.45), (0.15, 0.2, 0.5), (0.5, 0.25, 0.15)])
    rg.add_color_stop_rgba(0, *col, 0.035); rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg); c.paint()
for _ in range(900):
    x, y = random.uniform(0, W + 200), random.uniform(0, H + 200)
    r = random.choice([0.6, 0.8, 1.0, 1.2, 1.6, 2.2]) if random.random() > 0.02 else 3.0
    c.set_source_rgba(1, 1, 1, random.uniform(0.25, 0.95))
    c.arc(x, y, r, 0, 2 * math.pi); c.fill()


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def ease_out(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3


def text(c, s, x, y, size, rgb=(1, 1, 1), a=1.0, weight=cairo.FONT_WEIGHT_BOLD, align="c", stroke=0):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight)
    c.set_font_size(size)
    xb, yb, tw, th, xa, ya = c.text_extents(s)
    ox = x - (tw / 2 + xb) if align == "c" else (x if align == "l" else x - tw - xb)
    c.move_to(ox, y)
    c.text_path(s)
    if stroke:
        c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
    return tw


def venus(c, cx, cy, R, spin, glow=1.0):
    # atmosphere glow
    rg = cairo.RadialGradient(cx, cy, R * 0.9, cx, cy, R * 1.45)
    rg.add_color_stop_rgba(0, 1.0, 0.8, 0.45, 0.35 * glow); rg.add_color_stop_rgba(1, 1.0, 0.6, 0.3, 0)
    c.set_source(rg); c.arc(cx, cy, R * 1.45, 0, 2 * math.pi); c.fill()
    c.save(); c.arc(cx, cy, R, 0, 2 * math.pi); c.clip()
    base = cairo.RadialGradient(cx - R * .3, cy - R * .3, R * .1, cx, cy, R)
    base.add_color_stop_rgb(0, 1.0, 0.92, 0.72); base.add_color_stop_rgb(0.7, 0.92, 0.70, 0.42); base.add_color_stop_rgb(1, 0.70, 0.45, 0.22)
    c.set_source(base); c.paint()
    # cloud bands (move with spin -> negative = retrograde look)
    for i in range(14):
        yy = cy - R + (i + 0.5) * (2 * R / 14)
        amp = R * 0.05
        c.new_path()
        for k in range(0, 61):
            xx = cx - R * 1.2 + k * (R * 2.4 / 60)
            ph = (xx / R) * 3 + spin * (1 + 0.15 * (i % 3)) + i * 1.7
            c.line_to(xx, yy + math.sin(ph) * amp)
        light = (i % 2 == 0)
        c.set_source_rgba(1, 0.97, 0.86, 0.09) if light else c.set_source_rgba(0.6, 0.38, 0.18, 0.08)
        c.set_line_width(R * 0.11); c.stroke()
    # terminator shading
    sh = cairo.LinearGradient(cx - R, cy - R, cx + R, cy + R)
    sh.add_color_stop_rgba(0, 0, 0, 0, 0); sh.add_color_stop_rgba(0.55, 0, 0, 0, 0.05); sh.add_color_stop_rgba(1, 0, 0, 0.05, 0.78)
    c.set_source(sh); c.paint()
    c.restore()


def sun(c, cx, cy, R, a=1.0):
    rg = cairo.RadialGradient(cx, cy, 0, cx, cy, R * 3.2)
    rg.add_color_stop_rgba(0, 1, 0.95, 0.7, 0.9 * a); rg.add_color_stop_rgba(0.3, 1, 0.75, 0.3, 0.35 * a); rg.add_color_stop_rgba(1, 1, 0.5, 0.2, 0)
    c.set_source(rg); c.arc(cx, cy, R * 3.2, 0, 2 * math.pi); c.fill()
    c.set_source_rgba(1, 0.97, 0.85, a); c.arc(cx, cy, R, 0, 2 * math.pi); c.fill()


def arrow_arc(c, cx, cy, r, a0, a1, rgb, lw=10, alpha=1):
    c.set_source_rgba(*rgb, alpha); c.set_line_width(lw); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.new_path()
    if a1 > a0: c.arc(cx, cy, r, a0, a1)
    else: c.arc_negative(cx, cy, r, a0, a1)
    c.stroke()
    ex, ey = cx + r * math.cos(a1), cy + r * math.sin(a1)
    d = 1 if a1 > a0 else -1
    tang = a1 + d * math.pi / 2
    s = lw * 2.6
    c.move_to(ex + s * math.cos(tang), ey + s * math.sin(tang))
    c.line_to(ex + s * 0.9 * math.cos(tang + 2.5), ey + s * 0.9 * math.sin(tang + 2.5))
    c.line_to(ex + s * 0.9 * math.cos(tang - 2.5), ey + s * 0.9 * math.sin(tang - 2.5))
    c.close_path(); c.fill()


def pill(c, x, y, w, h, rgb, a):
    r = h / 2
    c.new_path(); c.arc(x + r, y + r, r, math.pi / 2, 3 * math.pi / 2); c.arc(x + w - r, y + r, r, -math.pi / 2, math.pi / 2); c.close_path()
    c.set_source_rgba(*rgb, a); c.fill()


# ---------- captions: chunk each line into 2-4 word groups timed by char length ----------
CHUNKS = []
for L in LINES:
    words = L["cap"].split()
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 3 or w[-1] in ".,?!" or len(" ".join(cur)) > 11:
            groups.append(" ".join(cur)); cur = []
    if cur: groups.append(" ".join(cur))
    tot = sum(len(g) + 3 for g in groups); t0 = L["start"]; dur = L["end"] - L["start"]
    for gtxt in groups:
        d = dur * (len(gtxt) + 3) / tot
        CHUNKS.append((t0, t0 + d, gtxt)); t0 += d
KEY = ("243", "225", "backwards", "west", "east", "460°C", "lead", "longer", "year.", "Follow")


def caption(c, t):
    for i, (a, b, s) in enumerate(CHUNKS):
        nb = CHUNKS[i + 1][0] if i + 1 < len(CHUNKS) else b + 0.6
        if a <= t < max(b, min(nb, b + 0.25)):
            k = ease_out((t - a) / 0.12)
            size = 92 * (0.85 + 0.15 * k)
            c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
            tw = c.text_extents(s.upper())[2]
            if tw > 880: size *= 880 / tw
            hl = any(kw in s for kw in KEY)
            text(c, s.upper(), W / 2, 1375, size, GOLD if hl else (1, 1, 1), a=k, weight=cairo.FONT_WEIGHT_BOLD, stroke=16)
            return


def subtitle_tr(c, t):
    """Turkish subtitle line under the English captions (wraps to 2 lines)."""
    for i, L in enumerate(LINES):
        nxt = LINES[i + 1]["start"] if i + 1 < len(LINES) else L["end"] + 0.8
        if L["start"] - 0.05 <= t < nxt:
            c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(39)
            words, lines, cur = L.get("tr", "").split(), [], ""
            for w in words:
                trial = (cur + " " + w).strip()
                if c.text_extents(trial)[4] > 930 and cur: lines.append(cur); cur = w
                else: cur = trial
            if cur: lines.append(cur)
            if not lines: return
            bh = 22 + 50 * len(lines)
            bw = max(c.text_extents(x)[4] for x in lines) + 48
            y0 = 1450
            r = 18
            c.new_path(); c.arc(W / 2 - bw / 2 + r, y0 + r, r, math.pi, 1.5 * math.pi); c.arc(W / 2 + bw / 2 - r, y0 + r, r, 1.5 * math.pi, 0)
            c.arc(W / 2 + bw / 2 - r, y0 + bh - r, r, 0, 0.5 * math.pi); c.arc(W / 2 - bw / 2 + r, y0 + bh - r, r, 0.5 * math.pi, math.pi); c.close_path()
            c.set_source_rgba(0, 0, 0, 0.62); c.fill()
            for j, x in enumerate(lines):
                e = c.text_extents(x)
                c.move_to(W / 2 - e[4] / 2, y0 + 50 + 50 * j); c.set_source_rgb(1, 1, 1); c.show_text(x)
            return


def counter_card(c, label, val, unit, y, a, rgb):
    pill(c, 140, y, 800, 190, (0.05, 0.06, 0.14), 0.78 * a)
    text(c, label, W / 2, y + 62, 40, (0.8, 0.85, 1), a=a, weight=cairo.FONT_WEIGHT_NORMAL)
    text(c, f"{val} {unit}", W / 2, y + 150, 78, rgb, a=a)


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(s)
    c.set_source_surface(bg, -100 + math.sin(t * 0.07) * 60, -100 - t * 2.2); c.paint()
    L = [l["start"] for l in LINES]
    # top badge
    pill(c, W / 2 - 230, 150, 460, 74, (1, 0.8, 0.25), 0.95)
    text(c, "SPACE FACT", W / 2, 202, 40, (0.05, 0.05, 0.12))

    if t < L[1]:  # hook
        k = ease_out(t / 1.2)
        venus(c, W / 2, 820, 330 * (0.85 + 0.15 * k), -t * 0.6)
        text(c, "VENUS", W / 2, 400, 120, CREAM, a=k)
    elif t < L[2]:  # day counter
        u = (t - L[1]) / (L[2] - L[1])
        venus(c, W / 2, 860, 270, -t * 2.2)
        arrow_arc(c, W / 2, 860, 360, -0.4, -2.6, GOLD, lw=12, alpha=ease(u * 3))
        counter_card(c, "1 DAY ON VENUS", int(243 * ease(min(1, u * 1.3))), "Earth days", 1100 - 900 + 950, ease(u * 4), GOLD) if False else \
            counter_card(c, "1 DAY ON VENUS", int(243 * ease(min(1, u * 1.3))), "Earth days", 300, ease(u * 4), GOLD)
    elif t < L[3]:  # orbit
        u = (t - L[2]) / (L[3] - L[2])
        cx, cy, R = W / 2, 800, 330
        c.set_source_rgba(1, 1, 1, 0.25); c.set_line_width(3); c.set_dash([10, 14]); c.arc(cx, cy, R, 0, 2 * math.pi); c.stroke(); c.set_dash([])
        sun(c, cx, cy, 70)
        ang = -math.pi / 2 + 2 * math.pi * ease(u * 1.05)
        c.set_source_rgba(*GOLD, 0.8); c.set_line_width(8); c.arc(cx, cy, R, -math.pi / 2, ang); c.stroke()
        venus(c, cx + R * math.cos(ang), cy + R * math.sin(ang), 62, -t * 2, glow=0.6)
        counter_card(c, "1 YEAR ON VENUS", int(225 * ease(min(1, u * 1.05))), "Earth days", 300, ease(u * 4), (0.6, 0.9, 1))
    elif t < L[4]:  # race bars
        u = (t - L[3]) / (L[4] - L[3])
        for j, (lab, n, col, y) in enumerate([("YEAR", 225, (0.6, 0.9, 1), 560), ("DAY", 243, GOLD, 860)]):
            text(c, lab, 140, y - 30, 56, col, align="l")
            pill(c, 140, y, 800, 90, (1, 1, 1), 0.12)
            p = min(1, ease(u * 1.15) * 243 / n)
            if p > 0.02: pill(c, 140, y, max(90, 800 * p), 90, col, 0.95)
            text(c, f"{int(n * p)}", max(220, 140 + 800 * p - 24), y + 63, 50, (0.05, 0.05, 0.12), align="r")
        if ease(u * 1.15) * 243 >= 225:
            k = ease_out((u - 225 / 243 / 1.15) * 6)
            pill(c, W / 2 - 300, 1060, 600, 110, (0.3, 1, 0.55), 0.92 * k)
            text(c, "YEAR OVER FIRST!", W / 2, 1133, 52, (0.03, 0.1, 0.05), a=k)
    elif t < L[5]:  # retrograde
        u = (t - L[4]) / (L[5] - L[4])
        venus(c, W / 2, 900, 270, t * 3.0)
        arrow_arc(c, W / 2, 900, 360, -2.6, -0.5, (1, 0.35, 0.3), lw=14, alpha=ease(u * 3))
        text(c, "SPINS BACKWARDS", W / 2, 340, 72, (1, 0.45, 0.4), a=ease(u * 3))
        text(c, "(retrograde rotation)", W / 2, 405, 40, (0.85, 0.85, 0.95), a=ease(u * 3), weight=cairo.FONT_WEIGHT_NORMAL)
    elif t < L[6]:  # sunrise in west
        u = (t - L[5]) / (L[6] - L[5])
        sky = cairo.LinearGradient(0, 300, 0, 1200)
        sky.add_color_stop_rgba(0, 0.45, 0.28, 0.12, ease(u * 3) * 0.9); sky.add_color_stop_rgba(1, 0.9, 0.55, 0.2, ease(u * 3) * 0.9)
        c.set_source(sky); c.rectangle(0, 0, W, 1200); c.fill()
        sx = 160 + 760 * ease(u); sy = 1150 - math.sin(math.pi * ease(u)) * 650
        sun(c, sx, sy, 60, a=0.85)
        c.set_source_rgb(0.35, 0.18, 0.08); c.move_to(0, 1200)
        for k in range(0, 21): c.line_to(k * W / 20, 1180 - 30 * math.sin(k * 1.3) - 15 * math.cos(k * 2.7))
        c.line_to(W, H); c.line_to(0, H); c.close_path(); c.fill()
        text(c, "W", 110, 1300, 70, GOLD); text(c, "E", W - 110, 1300, 70, (0.85, 0.85, 0.95))
        text(c, "RISES", 110, 1360, 30, GOLD); text(c, "SETS", W - 110, 1360, 30, (0.85, 0.85, 0.95))
    elif t < L[7]:  # heat
        u = (t - L[6]) / (L[7] - L[6])
        heat = cairo.RadialGradient(W / 2, 900, 50, W / 2, 900, 900)
        heat.add_color_stop_rgba(0, 1, 0.3, 0.05, 0.45 * ease(u * 2)); heat.add_color_stop_rgba(1, 0.5, 0.05, 0.0, 0)
        c.set_source(heat); c.paint()
        x0, y0, y1 = W / 2 - 40, 1150, 330  # thermometer
        c.new_path(); c.arc(W / 2, y1 + 40, 40, math.pi, 0); c.line_to(x0 + 80, y0); c.line_to(x0, y0); c.close_path(); c.set_source_rgba(1, 1, 1, 0.15); c.fill()
        temp = 465 * ease(min(1, u * 1.6))
        top = y0 - (y0 - y1) * temp / 500
        c.set_source_rgba(1, 0.3 + 0.3 * (1 - temp / 465), 0.1, 1); c.rectangle(x0 + 18, top, 44, y0 - top); c.fill()
        c.arc(W / 2, y0 + 40, 75, 0, 2 * math.pi); c.fill()
        text(c, f"{int(temp)}°C", W / 2 + 90, top + 30, 86, (1, 0.6, 0.3), align="l")
        ly = y0 - (y0 - y1) * 327 / 500
        c.set_source_rgba(1, 1, 1, 0.7); c.set_line_width(4); c.move_to(x0 - 40, ly); c.line_to(x0, ly); c.stroke()
        text(c, "LEAD MELTS", x0 - 55, ly - 8, 36, (0.9, 0.9, 0.95), align="r", a=ease((temp - 300) / 40))
        text(c, "327°C", x0 - 55, ly + 40, 36, (0.9, 0.9, 0.95), align="r", a=ease((temp - 300) / 40), weight=cairo.FONT_WEIGHT_NORMAL)
    else:  # outro
        u = (t - L[7]) / 1.5
        venus(c, W / 2, 760, 240, -t * 0.8)
        k = ease_out(u)
        pill(c, W / 2 - 260, 1080, 520, 120, (1, 0.25, 0.25), k)
        text(c, "SUBSCRIBE", W / 2, 1160, 60, (1, 1, 1), a=k)
    pill(c, W / 2 - 230, 150, 460, 74, (1, 0.8, 0.25), 0.95)
    text(c, "SPACE FACT", W / 2, 202, 40, (0.05, 0.05, 0.12))
    caption(c, t)
    subtitle_tr(c, t)
    return s


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        for tt in sys.argv[2:]:
            frame(float(tt)).write_to_png(f"still_{tt}.png")
        sys.exit()
    bounds = [0] + [l["start"] for l in LINES[1:]] + [END]
    os.makedirs("scenes", exist_ok=True)
    n = 0
    with open("scenes/list.txt", "w") as lf:
        for si in range(len(bounds) - 1):
            f0, f1 = round(bounds[si] * FPS), round(bounds[si + 1] * FPS)
            out = f"scenes/s{si}.mp4"; tmp = f"scenes/s{si}.tmp.mp4"
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                  "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
            for fi in range(f0, f1):
                sfc = frame(fi / FPS); sfc.flush(); p.stdin.write(bytes(sfc.get_data()))
            p.stdin.close()
            assert p.wait() == 0
            os.rename(tmp, out); lf.write(f"file 's{si}.mp4'\n")
    print("done")
