"""Reel/Short renderer: AI finds what Ctrl+F can't. 1080x1920 @30fps, frame 0 = composed hook, seamless loop.
Usage: python3 render.py stills t1 t2 ... | python3 render.py OUT.mp4 (video only, film finish)"""
import cairocffi as cairo, json, math, random, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1920, 30
T = json.load(open("timing.json")); LN = T["lines"]; END = T["total"] + 0.25
B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
MINT = (0.30, 1.0, 0.75); CYAN = (0.25, 0.85, 1.0); CORAL = (1.0, 0.36, 0.40); GOLD = (1.0, 0.80, 0.20)
VIOLET = (0.62, 0.50, 1.0); WHITE = (1, 1, 1); SOFT = (0.78, 0.86, 0.95); INK = (0.03, 0.05, 0.10)
CX = 505


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def eo(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def bo(x):
    x = max(0.0, min(1.0, x)); s = 1.70158; x -= 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, k): return a + (b - a) * k
def st(i): return LN[i]["start"]


# background: brighter, saturated teal/violet (frame-0 thumb test)
BW, BH = W + 300, H + 300
bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, BW, BH); c = cairo.Context(bg)
g = cairo.LinearGradient(0, 0, BW, BH); g.add_color_stop_rgb(0, 0.03, 0.07, 0.16); g.add_color_stop_rgb(0.5, 0.03, 0.12, 0.20); g.add_color_stop_rgb(1, 0.06, 0.05, 0.18)
c.set_source(g); c.paint()
random.seed(2)
for _ in range(14):
    x, y, r = random.uniform(0, BW), random.uniform(0, BH), random.uniform(300, 700)
    col = random.choice([(0.1, 0.7, 0.8), (0.4, 0.3, 0.9), (0.1, 0.8, 0.6)])
    rg = cairo.RadialGradient(x, y, 0, x, y, r); rg.add_color_stop_rgba(0, *col, 0.16); rg.add_color_stop_rgba(1, *col, 0)
    c.set_source(rg); c.paint()
for gx in range(0, BW, 54):
    for gy in range(0, BH, 54):
        c.set_source_rgba(0.6, 0.9, 1, 0.06); c.arc(gx, gy, 1.6, 0, 6.283); c.fill()
bg.flush()
arr = np.frombuffer(bg.get_data(), np.uint8).reshape(BH, BW, 4).copy()
im = Image.fromarray(arr, "RGBA").resize((BW // 4, BH // 4)).filter(ImageFilter.GaussianBlur(8)).resize((BW, BH))
ba = np.array(im).copy(); ba[..., :3] = np.clip(ba[..., :3].astype(np.int16) + 16, 0, 255).astype(np.uint8)
bgblur = cairo.ImageSurface.create_for_data(bytearray(ba.tobytes()), cairo.FORMAT_ARGB32, BW, BH)
OFF = [0, 0]
random.seed(5)
DUST = [(random.uniform(0, W - 150), random.uniform(0, H), random.uniform(10, 40), random.uniform(1.5, 3.5)) for _ in range(40)]


def font(c, size, w=B): c.select_font_face("Montserrat", 0, w); c.set_font_size(size)
def tw(c, s, size, w=B): font(c, size, w); return c.text_extents(s)[4]


def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, align="c", stroke=0):
    if a <= 0.003: return
    font(c, size, w); e = c.text_extents(s)
    ox = x - (e[2] / 2 + e[0]) if align == "c" else (x if align == "l" else x - e[2] - e[0])
    c.move_to(ox, y); c.text_path(s)
    if stroke: c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.set_line_join(1); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()


def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_path(); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.arc(x + w - r, y + r, r, 1.5 * math.pi, 0)
    c.arc(x + w - r, y + h - r, r, 0, 0.5 * math.pi); c.arc(x + r, y + h - r, r, 0.5 * math.pi, math.pi); c.close_path()


def box(c, x, y, w, h, r, rgb, a, border=None, ba=1.0, lw=3):
    rrect(c, x, y, w, h, r); c.set_source_rgba(*rgb, a); c.fill()
    if border: rrect(c, x, y, w, h, r); c.set_source_rgba(*border, ba); c.set_line_width(lw); c.stroke()


def glow(c, x, y, r, rgb, a):
    if a <= 0: return
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *rgb, a); g.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(g); c.arc(x, y, r, 0, 6.283); c.fill()


def glass(c, x, y, w, h, a=1.0, acc=CYAN, r=30):
    if a <= 0.003: return
    for i in range(4):
        e = 8 + i * 10; rrect(c, x - e / 2, y + 12 + e * 0.4, w + e, h + e / 2, r + e / 2); c.set_source_rgba(0, 0, 0, 0.1 * a); c.fill()
    c.save(); rrect(c, x, y, w, h, r); c.clip()
    c.save(); c.identity_matrix(); c.set_source_surface(bgblur, *OFF); c.paint_with_alpha(0.95 * a); c.restore()
    c.set_source_rgba(1, 1, 1, 0.09 * a); c.paint(); glow(c, x + w * 0.2, y, max(w, h) * 0.6, acc, 0.14 * a); c.restore()
    rrect(c, x, y, w, h, r); g = cairo.LinearGradient(x, y, x + w, y + h)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.5 * a); g.add_color_stop_rgba(0.5, *acc, 0.3 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0.08 * a)
    c.set_source(g); c.set_line_width(2.5); c.stroke()


def check(c, x, y, s, a=1.0):
    if s <= 0: return
    c.save(); c.translate(x, y); c.scale(s, s); c.set_source_rgba(*MINT, a); c.arc(0, 0, 40, 0, 6.283); c.fill()
    c.set_source_rgba(*INK, a); c.set_line_width(9); c.set_line_cap(1); c.set_line_join(1)
    c.move_to(-17, 1); c.line_to(-4, 14); c.line_to(19, -12); c.stroke(); c.restore()


def page_card(c, a, hl, t, y0=560):
    """Handbook page with 'paid time off' line highlighted — used at frame 0 and at the loop end."""
    glass(c, 95, y0, 820, 520, a, MINT)
    text(c, "handbook.pdf · p. 42", 140, y0 + 70, 34, SOFT, a, N, "l")
    for j in range(6):
        y = y0 + 130 + j * 62
        if j == 2:
            glow(c, 300, y + 10, 220 * hl, MINT, 0.35 * a * hl)
            box(c, 130, y - 30, 600, 70, 14, MINT, 0.25 * a * hl)
            text(c, "22 days of", 140, y + 18, 42, WHITE, a, N, "l")
            text(c, "paid time off", 375, y + 18, 42, MINT, a, B, "l")
        else:
            c.set_source_rgba(0.75, 0.82, 0.92, 0.35 * a); c.rectangle(140, y, 700 - (180 if j % 3 == 1 else 0), 12); c.fill()


MAP = [("paid time off", 0.66, 0.30, MINT), ("vacation days", 0.0, 0.0, GOLD), ("annual leave", 0.50, 0.42, MINT),
       ("sick leave", 0.20, 0.42, CYAN), ("salary bands", 0.80, 0.82, VIOLET), ("bonus rules", 0.66, 0.90, VIOLET),
       ("parking rules", 0.12, 0.88, CORAL), ("laptop setup", 0.30, 0.74, CORAL)]
MX, MY, MW, MH = 120, 470, 780, 800


def mp(x, y): return MX + x * MW, MY + y * MH


def draw_map(c, t, a, t0, q=0.0):
    glass(c, 80, 420, 860, 900, a, VIOLET)
    for i, (lab, x, y, col) in enumerate(MAP):
        if i == 1: continue
        e = bo((t - t0 - i * 0.08) / 0.4)
        if e <= 0: continue
        X, Y = mp(x, y)
        X += 6 * math.sin(t * 1.3 + i); Y += 6 * math.cos(t * 1.1 + i)
        glow(c, X, Y, 50, col, 0.6 * a * min(1, e)); c.set_source_rgba(1, 1, 1, a * min(1, e)); c.arc(X, Y, 12 * e, 0, 6.283); c.fill()
        text(c, lab, X, Y - 32, 34, WHITE, a * min(1, e), B)


def frame(t):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s)
    OFF[0], OFF[1] = -150 + 60 * math.sin(t * 0.2), -150 - t * 3
    c.set_source_surface(bg, *OFF); c.paint()
    z = 1.0 + 0.012 * (t % 4)          # constant gentle push-in
    c.save(); c.translate(CX, 900); c.scale(z, z); c.translate(-CX, -900)
    t1, t2, t3, t4, t5, t6 = [st(i) for i in range(1, 7)]
    # S0 hook (frame 0 fully composed) — also the loop target
    if t < t1 + 0.2:
        a = 1 - ease((t - t1 + 0.1) / 0.3)
        text(c, "AI FINDS WHAT", CX, 300, 92, WHITE, a, B, stroke=14)
        text(c, "CTRL+F CAN'T", CX, 410, 104, MINT, a, B, stroke=14)
        page_card(c, a, 1.0, t)
        e = eo((t - 1.6) / 0.4) if t > 0.05 else 0
        box(c, 230, 1150, 600, 96, 48, GOLD, 0.95 * a * e)
        text(c, "\U0001F50E", 280, 1212, 40, INK, 0) ; text(c, "\u201cvacation days?\u201d", 530, 1213, 44, INK, a * e, B)
    # S1 Ctrl+F fails
    if t1 - 0.1 <= t < t2 + 0.2:
        a = eo((t - t1 + 0.1) / 0.3) * (1 - ease((t - t2 + 0.1) / 0.3))
        page_card(c, a * 0.6, 0.0, t)
        box(c, 130, 420, 760, 110, 24, (0.95, 0.96, 0.99), a)
        text(c, "Find:", 165, 492, 40, INK, a, B, "l")
        n = int(len("vacation days") * eo((t - t1) / 0.6))
        text(c, "vacation days"[:n], 290, 492, 42, INK, a, N, "l")
        e = bo((t - t1 - 0.9) / 0.4)
        if e > 0:
            c.save(); c.translate(CX, 1210); c.scale(min(1.2, e), min(1.2, e))
            box(c, -260, -70, 520, 140, 30, CORAL, 0.9 * a); text(c, "0 results", 0, 24, 66, WHITE, a, B); c.restore()
    # S2 text -> numbers -> point
    if t2 - 0.1 <= t < t3 + 0.2:
        a = eo((t - t2 + 0.1) / 0.3) * (1 - ease((t - t3 + 0.1) / 0.3))
        glass(c, 95, 430, 820, 260, a, MINT)
        text(c, "\u201c22 days of paid time off…\u201d", CX, 540, 44, WHITE, a, B)
        nums = ["+0.12", "−0.48", "+0.91", "−0.27", "+0.66", "…"]
        for j, v in enumerate(nums):
            e = eo((t - t2 - 0.6 - j * 0.12) / 0.3)
            text(c, v, 180 + j * 140, 630, 38, MINT, a * e, B)
        fl = ease((t - t2 - 2.0) / 1.2)
        if fl > 0:
            glass(c, 160, 780, 700, 520, a * fl, VIOLET)
            text(c, "MAP OF MEANING", CX, 850, 38, VIOLET, a * fl, B)
            X, Y = lerp(CX, 620, fl), lerp(640, 1100, fl)
            glow(c, X, Y, 70, MINT, 0.8 * a); c.set_source_rgba(1, 1, 1, a); c.arc(X, Y, 16, 0, 6.283); c.fill()
    # S3/S4/S5 map
    if t3 - 0.1 <= t < t6 + 0.2:
        a = eo((t - t3 + 0.1) / 0.3) * (1 - ease((t - t6 + 0.1) / 0.3))
        draw_map(c, t, a, t3)
        p1 = mp(*MAP[0][1:3]); p2 = mp(*MAP[2][1:3])
        if t < t4:
            k = ease((t - t3 - 0.4) / 0.5)
            c.set_source_rgba(*MINT, a * k); c.set_line_width(5); c.new_path(); c.arc((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, 170 * k + 1, 0, 6.283); c.stroke()
        if t4 <= t < t5 + 0.1:
            k = eo((t - t4) / 0.3); pk = mp(*MAP[6][1:3])
            c.set_source_rgba(*CORAL, a * k); c.set_line_width(6); c.set_dash([14, 10]); c.move_to(*p1); c.line_to(lerp(p1[0], pk[0], k), lerp(p1[1], pk[1], k)); c.stroke(); c.set_dash([])
            glow(c, pk[0], pk[1], 110, CORAL, 0.5 * a * k)
        if t >= t5:
            k = eo((t - t5) / 0.8)
            qx, qy = lerp(CX, p1[0] - 70, k), lerp(380, p1[1] - 90, k)
            glow(c, qx, qy, 90, GOLD, 0.9 * a)
            c.save(); c.translate(qx, qy); c.rotate(t * 1.5); c.set_source_rgba(*GOLD, a); c.move_to(0, -30)
            for j in range(1, 10): r = 30 if j % 2 == 0 else 12; c.line_to(r * math.sin(j * math.pi / 5), -r * math.cos(j * math.pi / 5))
            c.close_path(); c.fill(); c.restore()
            text(c, "vacation days?", qx - 20, qy - 50, 36, GOLD, a * k, B, "r")
            if k >= 1:
                c.set_source_rgba(*MINT, a); c.set_line_width(6); c.move_to(qx, qy); c.line_to(*p1); c.stroke()
            ck = bo((t - t5 - 1.2) / 0.4)
            if ck > 0:
                box(c, 560, 1180, 320, 90, 45, MINT, a * min(1, ck)); text(c, "p. 42", 690, 1240, 44, INK, a * min(1, ck), B)
                check(c, 830, 1225, 0.9 * min(1, ck), a)
    # S6 loop back: zoom into the page -> frame-0 layout
    if t >= t6 - 0.1:
        a = eo((t - t6 + 0.1) / 0.35)
        sc = lerp(1.25, 1.0, eo((t - t6) / 1.2))
        c.save(); c.translate(CX, 820); c.scale(sc, sc); c.translate(-CX, -820)
        page_card(c, a, ease((t - t6 - 1.0) / 1.0), t)
        c.restore()
        k = ease((t - (END - 0.9)) / 0.6)       # hook text returns at the very end -> matches frame 0
        text(c, "AI FINDS WHAT", CX, 300, 92, WHITE, k, B, stroke=14)
        text(c, "CTRL+F CAN'T", CX, 410, 104, MINT, k, B, stroke=14)
    c.restore()
    for (px, py, sp, r) in DUST:
        c.set_source_rgba(*MINT, 0.16); c.arc(px, (py - t * sp) % H, r, 0, 6.283); c.fill()
    # badge
    font(c, 36); bw = tw(c, "AI EXPLAINED #2", 36) + 80
    box(c, CX - bw / 2, 140, bw, 70, 35, MINT, 0.95); text(c, "AI EXPLAINED #2", CX, 188, 36, INK)
    caption(c, t); subtitle(c, t)
    return s


CH = []
for L in LN:
    words = L["cap"].split(); groups, cur = [], []
    for w_ in words:
        cur.append(w_)
        if len(cur) >= 3 or w_[-1] in ".,?!:…" or len(" ".join(cur)) > 13: groups.append(" ".join(cur)); cur = []
    if cur: groups.append(" ".join(cur))
    tot = sum(len(x) + 3 for x in groups); t0 = L["start"]; d = L["end"] - L["start"]
    for gt in groups:
        dd = d * (len(gt) + 3) / tot; CH.append((t0, t0 + dd, gt)); t0 += dd


def caption(c, t):
    for i, (a, b, s) in enumerate(CH):
        nb = CH[i + 1][0] if i + 1 < len(CH) else END
        if a <= t < max(b, min(nb, b + 0.2)) or (i == 0 and t < a):
            k = 1.0 if t < 0.05 else eo((t - a) / 0.1)
            size = 84 * (0.88 + 0.12 * bo((t - a) / 0.16))
            caps = [wd for wd in s.split() if wd.strip(".,?!:…+").isupper() and len(wd.strip(".,?!:…")) > 1 or any(ch.isdigit() for ch in wd)]
            col = CORAL if any(x in s for x in ("ZERO", "NOTHING")) else (GOLD if "VACATION" in s or "THERE" in s or "PARKING" in s else (MINT if caps else WHITE))
            S = s.upper(); font(c, size); w_ = c.text_extents(S)[2]
            if w_ > 800: size *= 800 / w_
            text(c, S, CX, 1375, size, col, k, B, stroke=16)
            return


def subtitle(c, t):
    for i, L in enumerate(LN):
        nxt = LN[i + 1]["start"] if i + 1 < len(LN) else END + 1
        if (L["start"] - 0.05 <= t < nxt) or (i == 0 and t < L["start"]):
            font(c, 34, N); words = L["tr"].split(); lines, cur = [], ""
            for w_ in words:
                tr_ = (cur + " " + w_).strip()
                if c.text_extents(tr_)[4] > 760 and cur: lines.append(cur); cur = w_
                else: cur = tr_
            lines.append(cur)
            bw = max(c.text_extents(x)[4] for x in lines) + 44; bh = 20 + 46 * len(lines)
            box(c, CX - bw / 2, 1450, bw, bh, 16, (0, 0, 0), 0.5)
            for j, x in enumerate(lines):
                e = c.text_extents(x); c.move_to(CX - e[4] / 2, 1450 + 46 + 46 * j); c.set_source_rgba(1, 1, 1, 0.88); c.show_text(x)
            c.new_path(); return


FINISH = ("split[a][b];[b]scale=270:480,gblur=sigma=5,scale=1080:1920,curves=all='0/0 0.55/0.08 1/0.9'[gl];"
          "[a][gl]blend=all_mode=screen:all_opacity=0.55,colorbalance=bs=0.04:bm=0.02,vignette=angle=PI/5,"
          "rgbashift=rh=-1:bh=1,noise=alls=4:allf=t,format=yuv420p")

if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for tt in sys.argv[2:]: frame(float(tt)).write_to_png(f"still_{tt}.png")
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-vf", FINISH, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", sys.argv[1]], stdin=subprocess.PIPE)
    for fi in range(int(END * FPS)):
        sf_ = frame(fi / FPS); sf_.flush(); p.stdin.write(bytes(sf_.get_data()))
    p.stdin.close(); assert p.wait() == 0; print("ok")
