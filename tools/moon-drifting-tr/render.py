"""Sunday Turkish-narration Short: "Ay her yil 3,8 cm uzaklasiyor" (Moon drifts 3.8 cm/yr). Moonlit silver-blue
grade + green-laser accent. NASA LRO Moon, Blue Marble, Apollo 14 LRRR + Canva AI astronomer. Turkish captions,
ENGLISH subtitle box (Sunday rule). usage: python3 render.py [stills t1 t2 ...]"""

import json, math, sys, subprocess, os
import numpy as np, cv2, cairocffi as cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NASA = os.environ.get("NASA", "/tmp/claude-0/-home-claude-space-shorts/fee7f57c-1aed-5739-9199-d197d0f473e3/scratchpad/m")
TM = json.load(open(os.path.join(HERE, "timing.json")))
L = TM["lines"]; TOTAL = TM["total"]
NF = int(round(TOTAL * FPS))
FONT = "Montserrat"
B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.78, 0.22); ICE = (0.55, 0.85, 1.0); WHITE = (1, 1, 1)

def load(p):
    return cv2.imread(p, cv2.IMREAD_COLOR).astype(np.float32) / 255.0


# ---------- helpers ----------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def cam(img, cx, cy, s, ang=0.0, ox=0.0, oy=0.0):
    """map source point (cx,cy) to frame centre (+offset), scale s (out px per src px), rotate ang deg"""
    M = cv2.getRotationMatrix2D((cx, cy), ang, s)
    M[0, 2] += W / 2 + ox - cx; M[1, 2] += H / 2 + oy - cy
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
R2 = ((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2
VIG = (1 - 0.42 * np.clip(R2 - 0.25, 0, 1.6) / 1.6)[..., None].astype(np.float32)

rng0 = np.random.default_rng(7)
def starfield(n, seed, size):
    r = np.random.default_rng(seed)
    return r.uniform(0, 1, (n, 2)), r.uniform(0.3, 1.0, n), r.uniform(0.5, size, n)
STARS = [starfield(260, 1, 1.6), starfield(90, 2, 2.6), starfield(25, 3, 4.0)]
# nebula haze texture (low-res noise, colored)
def haze_tex(seed, tint):
    r = np.random.default_rng(seed)
    acc = np.zeros((480, 270), np.float32)
    for k, sz in enumerate([4, 8, 16, 32]):
        n = r.standard_normal((sz * 2, sz)).astype(np.float32)
        acc += cv2.resize(n, (270, 480), interpolation=cv2.INTER_CUBIC) / (k + 1)
    acc = np.clip((acc - acc.mean()) / acc.std() * 0.5 + 0.2, 0, 1) ** 1.6
    return acc[..., None] * np.array(tint, np.float32)
HAZE = haze_tex(11, (0.55, 0.25, 0.30))   # BGR: violet-blue haze
HAZE2 = haze_tex(5, (0.45, 0.30, 0.12))

def space_bg(t, drift=1.0, haze=HAZE):
    """3-layer parallax: haze (slow), far stars, near stars."""
    hz = cv2.resize(haze, (int(W * 1.2), int(H * 1.2)))
    ox = int(40 + 30 * math.sin(t * 0.25 * drift)); oy = int(60 + t * 6 * drift) % 120
    img = hz[oy:oy + H, ox:ox + W].copy() * 0.55
    img += np.array([0.035, 0.018, 0.012], np.float32)
    for li, (pos, br, sz) in enumerate(STARS):
        sp = (4 + li * 14) * drift
        xs = ((pos[:, 0] * W + t * sp * 0.6) % W).astype(int)
        ys = ((pos[:, 1] * H + t * sp) % H).astype(int)
        tw = 0.75 + 0.25 * np.sin(t * 3 + np.arange(len(br)))
        for x, y, b, s, w in zip(xs, ys, br, sz, tw):
            cv2.circle(img, (int(x), int(y)), max(1, int(s / 1.6)), (float(b * w),) * 3, -1, cv2.LINE_AA)
    return img

def add_glow(img, x, y, r, col, a):
    d = ((XX - x) ** 2 + (YY - y) ** 2) / (r * r)
    img += (np.exp(-d)[..., None] * np.array(col, np.float32) * a)

def dust(img, t, seed=3, n=40, col=(0.75, 0.85, 1.0), a=0.5):
    """foreground bokeh particles (nearest parallax layer)"""
    r = np.random.default_rng(seed); p = r.uniform(0, 1, (n, 2)); s = r.uniform(3, 9, n); v = r.uniform(10, 40, n)
    lay = np.zeros_like(img)
    for (px, py), ss, vv in zip(p, s, v):
        x = (px * W + t * vv * 0.4) % W; y = (py * H - t * vv) % H
        cv2.circle(lay, (int(x), int(y)), int(ss), col, -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 3)
    img += lay * a

def finish(img, t, warm=True):
    # grade: teal shadows, warm highlights
    lum = img.mean(axis=2, keepdims=True)
    img = img + (1 - lum) * np.array([0.035, 0.02, -0.01], np.float32) * 0.8 + lum * np.array([-0.02, 0.01, 0.035], np.float32) * (0.9 if warm else 0.3)
    # bloom
    hi = np.clip(img - 0.62, 0, None)
    sm = cv2.resize(hi, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    sm = cv2.GaussianBlur(sm, (0, 0), 6)
    img = img + cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR) * 0.9
    # chromatic aberration at the edges
    b, g, r = cv2.split(img)
    Mr = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1.004); Mb = cv2.getRotationMatrix2D((W / 2, H / 2), 0, 0.996)
    r = cv2.warpAffine(r, Mr, (W, H), borderMode=cv2.BORDER_REFLECT); b = cv2.warpAffine(b, Mb, (W, H), borderMode=cv2.BORDER_REFLECT)
    img = cv2.merge([b, g, r]) * VIG
    # animated grain
    gr = np.random.default_rng(int(t * FPS) + 99).standard_normal((H // 2, W // 2)).astype(np.float32)
    gr = cv2.resize(gr, (W, H), interpolation=cv2.INTER_LINEAR)
    img += gr[..., None] * 0.022
    return np.clip(img, 0, 1)

# ---------- cairo UI ----------
def font(c, size, w=B):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, w); c.set_font_size(size)

def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, align="c", stroke=0, scale=1.0):
    font(c, size * scale)
    e = c.text_extents(s); tw = e[4]
    xx = x - tw / 2 if align == "c" else (x - tw if align == "r" else x)
    c.move_to(xx, y); c.text_path(s)
    if stroke:
        c.set_source_rgba(0, 0, 0, 0.85 * a); c.set_line_width(stroke); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*rgb, a); c.fill()
    return tw

def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def badge(c):
    font(c, 30); s = "SPACE FACT"; tw = c.text_extents(s)[4]
    rrect(c, 60, 70, tw + 52, 54, 27); c.set_source_rgba(0.03, 0.05, 0.12, 0.72); c.fill_preserve()
    c.set_source_rgba(*GOLD, 1); c.set_line_width(2.5); c.stroke()
    c.arc(84, 97, 7, 0, 2 * math.pi); c.fill()
    text(c, s, 100, 108, 30, GOLD, align="l")

def label(c, s, a=1.0):
    font(c, 24, N); tw = c.text_extents(s)[4]
    rrect(c, 60, 140, tw + 28, 38, 10); c.set_source_rgba(0, 0, 0, 0.45 * a); c.fill()
    text(c, s, 74, 167, 24, (0.85, 0.88, 0.95), a, N, "l")

def wrap(c, s, size, maxw, w=N):
    font(c, size, w); out, cur = [], ""
    for wd in s.split():
        tst = (cur + " " + wd).strip()
        if c.text_extents(tst)[4] > maxw and cur: out.append(cur); cur = wd
        else: cur = tst
    out.append(cur); return out

def subtitle_tr(c, t):
    for l in L:
        if l["start"] - 0.05 <= t < l["end"] + 0.12:
            lines = wrap(c, l["tr"], 34, 760)
            h = 22 + 44 * len(lines)
            rrect(c, 90, 1450, 750, h, 16); c.set_source_rgba(0.02, 0.03, 0.08, 0.55); c.fill()
            for k, s in enumerate(lines):
                text(c, s, 465, 1450 + 46 + 44 * k, 34, (0.93, 0.93, 0.93), 0.92, N)
            return



# ---------- this video ----------
LASER = (0.35, 1.0, 0.45); SILVER = (0.86, 0.91, 1.0); RED = (1.0, 0.32, 0.30); SUNC = (1.0, 0.55, 0.25)
def subtitle_en(c, t):
    for l in L:
        if l["start"] - 0.05 <= t < l["end"] + 0.12:
            lines = wrap(c, l["en"], 34, 760)
            h = 22 + 44 * len(lines)
            rrect(c, 90, 1450, 750, h, 16); c.set_source_rgba(0.02, 0.03, 0.08, 0.55); c.fill()
            for k, s in enumerate(lines):
                text(c, s, 465, 1450 + 46 + 44 * k, 34, (0.93, 0.93, 0.93), 0.92, N)
            return

def badge_tr(c):
    font(c, 30); s = "UZAY GERÇEĞİ"; tw = c.text_extents(s)[4]
    rrect(c, 60, 70, tw + 52, 54, 27); c.set_source_rgba(0.03, 0.05, 0.12, 0.72); c.fill_preserve()
    c.set_source_rgba(*GOLD, 1); c.set_line_width(2.5); c.stroke()
    c.arc(84, 97, 7, 0, 2 * math.pi); c.fill()
    text(c, s, 100, 108, 30, GOLD, align="l")

MOON = load(f"{NASA}/moon2k.jpg"); MC, MR = 1000.0, 849.0       # disc centre / radius in src px
EARTH = load(f"{NASA}/earth2k.jpg"); EC, ER = 998.0, 850.0
LRRR = load(f"{NASA}/lrrr2k.jpg")
PERSON = load(os.path.join(REPO, "brand/people/astronomer-woman-observatory-green-laser-moon.jpg"))  # 1080x1920
HAZE_M = haze_tex(23, (0.50, 0.32, 0.18))    # cold blue haze (BGR)

def paste_disc(img, src, cx, cy, R, x, y, r, ang=0.0, glow=None):
    """screen a sphere image (on black) so that its disc (cx,cy,R) lands at (x,y) with radius r"""
    s = r / R
    M = cv2.getRotationMatrix2D((cx, cy), ang, s); M[0, 2] += x - cx; M[1, 2] += y - cy
    lay = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    if glow: add_glow(img, x, y, r * 1.35, glow, 0.22)
    np.maximum(img, lay, out=img)

def Ls(i, f=0.0): return L[i]["start"] + f * (L[i]["end"] - L[i]["start"]) - 0.06
T1, T2, T3, T4, T5, T6 = (Ls(i) for i in range(1, 7))
T_LR = Ls(2, 0.47)      # person -> reflector
T_SUN = Ls(5, 0.42)     # "Hayır" -> sun swells

def sc_moon(t, u, d, ctx, loop=False):
    img = space_bg(t, 0.8, HAZE_M)
    if loop:  # end: pull back toward the frame-0 composition (seamless loop)
        k = eio(u / d)
        r = 430 + 40 * k; y = 1000 + 30 * k
    else:
        k = eio(u / max(d, 0.1)); r = 470 + 30 * k; y = 1030 - 40 * k
    paste_disc(img, MOON, MC, MC, MR, W / 2 - 15, y, r, ang=-4 + 3 * (t / TOTAL), glow=(0.9, 0.85, 0.8))
    dust(img, t, 3, 30, (0.85, 0.9, 1.0), 0.35)
    # drifting-away arrow on the hook
    ctx["ui"].append(("arrow", u))
    return img

def sc_ruler(t, u, d, ctx):
    img = space_bg(t, 0.6, HAZE_M)
    k = eio(u / d)
    paste_disc(img, MOON, MC, MC, MR, W / 2 + 330, 260 - 30 * k, 520 * (1 + 0.05 * k), ang=8)
    img *= 0.6
    ctx["ui"].append(("ruler", u))
    return img

def sc_person(t, u, d, ctx):
    k = eio(u / d)
    img = cam(PERSON, 540, 760 - 120 * k, 1.04 + 0.06 * k)
    dust(img, t, 5, 25, (0.6, 1.0, 0.7), 0.25)
    ctx["ui"].append(("ailabel", u))
    return img

def sc_lrrr(t, u, d, ctx):
    k = eio(u / d)
    img = cam(LRRR, 1040, 1300, 1.25 + 0.25 * k, ang=0.0, oy=-60)
    # green laser pulse from the top hitting the reflector and bouncing back
    p = (u * 1.6) % 1.0
    lay = np.zeros_like(img)
    x0 = W / 2; ytop = -20; yhit = H / 2 - 60 + 40
    yy = ytop + (yhit - ytop) * min(1, p * 2) if p < 0.5 else yhit - (yhit - ytop) * (p - 0.5) * 2
    cv2.line(lay, (int(x0), int(ytop)), (int(x0), int(yhit)), (0.25, 0.9, 0.3), 3, cv2.LINE_AA)
    cv2.circle(lay, (int(x0), int(yy)), 16, (0.6, 1.0, 0.6), -1, cv2.LINE_AA)
    lay = cv2.GaussianBlur(lay, (0, 0), 5) * 2.2 + lay * 0.8
    img += lay
    if p < 0.55 and p > 0.45: add_glow(img, x0, yhit, 160, (0.4, 1.0, 0.5), 0.6)
    ctx["ui"].append(("lrlabel", u))
    return img

def sc_dist(t, u, d, ctx):
    img = space_bg(t, 0.5, HAZE_M)
    k = eio(u / d)
    paste_disc(img, EARTH, EC, EC, ER, 230, 1180, 240 + 10 * k, ang=-t * 3, glow=(1.0, 0.7, 0.4))
    paste_disc(img, MOON, MC, MC, MR, 780 + 10 * k, 330 - 8 * k, 95, glow=(0.9, 0.9, 0.9))
    ctx["ui"].append(("dist", u))
    return img

def sc_day(t, u, d, ctx):
    img = space_bg(t, 0.5, HAZE_M)
    k = eio(u / d)
    # Earth spinning big at the bottom, Moon bigger & closer, drifting away while the clock runs
    paste_disc(img, EARTH, EC, EC, ER, W / 2, 1500, 700, ang=-40 * u)
    paste_disc(img, MOON, MC, MC, MR, 760 + 40 * k, 330 - 60 * k, 210 - 90 * k, glow=(0.9, 0.9, 0.9))
    ctx["ui"].append(("clock", u))
    return img

def sc_sun(t, u, d, ctx):
    img = space_bg(t, 0.4, HAZE_M)
    s0 = T_SUN - T5
    g = eio((u - s0) / max(0.3, d - s0))
    # tiny Earth + Moon, red giant swelling in from the right
    paste_disc(img, EARTH, EC, EC, ER, 330, 900, 70, glow=(1.0, 0.7, 0.4))
    paste_disc(img, MOON, MC, MC, MR, 470, 820, 20)
    R = 120 + 900 * g; x = W + 260 - 200 * g
    add_glow(img, x, 900, R * 1.25, (0.15, 0.35, 1.0), 0.9 * (0.3 + 0.7 * g))
    cv2.circle(img, (int(x), 900), int(R), (0.16, 0.36, 1.0), -1, cv2.LINE_AA)
    add_glow(img, x, 900, R * 0.9, (0.35, 0.6, 1.0), 0.45)
    ctx["ui"].append(("sun", u))
    return img

SCENES = [(0.0, T1, "moon"), (T1, T2, "ruler"), (T2, T_LR, "person"), (T_LR, T3, "lrrr"),
          (T3, T4, "dist"), (T4, T5, "day"), (T5, T6, "sun"), (T6, TOTAL + 0.1, "loop")]
FN = {"moon": sc_moon, "ruler": sc_ruler, "person": sc_person, "lrrr": sc_lrrr, "dist": sc_dist,
      "day": sc_day, "sun": sc_sun, "loop": lambda t, u, d, ctx: sc_moon(t, u, d, ctx, loop=True)}
def scene_at(t):
    for i, (a, b, n) in enumerate(SCENES):
        if a <= t < b: return i
    return len(SCENES) - 1

def fit_text(c, s, x, y, size, rgb, a, stroke, scale=1.0, maxw=820):
    font(c, size * scale); tw = c.text_extents(s)[4]
    if tw > maxw: scale *= maxw / tw
    text(c, s, x, y, size, rgb, a, stroke=stroke, scale=scale)

def hook(c, a, pop=1.0):
    g = cairo.LinearGradient(0, 0, 0, 640)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.55 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, 0, W, 640); c.set_source(g); c.fill()
    s = 0.85 + 0.15 * pop
    fit_text(c, "AY KAÇIYOR", 465, 330, 140, WHITE, a, 16, s)
    fit_text(c, "3,8 CM / YIL", 465, 480, 150, GOLD, a, 16, s)

CHUNKS = [
    (1, 0.00, "TIRNAĞIN", False), (1, 0.45, "KADAR HIZLI", True),
    (2, 0.00, "AY'DA AYNALAR", False), (2, 0.50, "+ LAZER", True),
    (3, 0.00, "1969'DAN BERİ", False), (3, 0.55, "+2 METRE", True),
    (4, 0.00, "1,4 MİLYAR YIL ÖNCE", False), (4, 0.45, "AY DAHA YAKIN", False), (4, 0.68, "GÜN = 18 SAAT", True),
    (5, 0.00, "TERK EDER Mİ?", False), (5, 0.33, "HAYIR", True), (5, 0.55, "GÜNEŞ ŞİŞECEK", True),
    (6, 0.00, "O GÜNE KADAR…", False),
]
def caption(c, t):
    cur = None
    for i, (li, f, s, hl) in enumerate(CHUNKS):
        l = L[li]; st = l["start"] + f * (l["end"] - l["start"])
        nxt = CHUNKS[i + 1] if i + 1 < len(CHUNKS) else None
        en = l["end"] + 0.12
        if nxt and nxt[0] == li: en = L[li]["start"] + nxt[1] * (l["end"] - l["start"])
        if st <= t < en: cur = (s, hl, t - st)
    if not cur: return
    s, hl, u = cur
    p = back(u / 0.22)
    fit_text(c, s, 465, 1395, 84, GOLD if hl else WHITE, clamp(u / 0.08), 12, 0.8 + 0.2 * p)

def ui_scene(c, kind, u, t):
    if kind == "arrow":
        # small animated "away" arrow above the Moon + live distance ticker
        a = 0.85; y0 = 590 - 18 * (u * 1.4 % 1.0)
        c.set_source_rgba(*SILVER, a * 0.9); c.set_line_width(6)
        c.move_to(905, 900); c.line_to(905, 720); c.stroke()
        c.move_to(880, 745); c.line_to(905, 705); c.line_to(930, 745); c.stroke()
    elif kind == "ruler":
        k = eout(u / 0.9)
        x0, y0, w = 150, 900, 640  # 0..4 cm => 640 px
        rrect(c, x0 - 30, y0 - 120, w + 60, 230, 24); c.set_source_rgba(0.02, 0.04, 0.08, 0.55); c.fill()
        c.set_source_rgba(*SILVER, 0.9); c.set_line_width(3)
        c.move_to(x0, y0); c.line_to(x0 + w, y0); c.stroke()
        for mm in range(0, 41):
            x = x0 + w * mm / 40; hh = 46 if mm % 10 == 0 else (30 if mm % 5 == 0 else 16)
            c.move_to(x, y0); c.line_to(x, y0 - hh); c.stroke()
            if mm % 10 == 0: text(c, f"{mm // 10}", x, y0 + 50, 34, SILVER, 0.9, N)
        text(c, "cm", x0 + w + 2, y0 + 50, 26, SILVER, 0.7, N, "l")
        fx = x0 + w * 0.95 * k
        rrect(c, x0, y0 - 92, max(12, fx - x0), 26, 13); c.set_source_rgba(*GOLD, 0.95); c.fill()
        text(c, f"{3.8 * k:.1f} cm".replace(".", ","), fx, y0 - 108, 46, GOLD, 1.0, B, "c", stroke=6)
        text(c, "= 1 YIL", x0 + w / 2, y0 + 170, 52, WHITE, clamp((u - 0.5) / 0.3), B, stroke=8)
        label(c, "Ölçek gösterimi · Illustration")
    elif kind == "ailabel":
        label(c, "AI-generated image · fictional person")
    elif kind == "lrlabel":
        label(c, "Apollo 14 laser reflector, 1971 · NASA")
    elif kind == "dist":
        k = eout(u / 0.8)
        x1, y1, x2, y2 = 300, 1080, 760, 400
        c.set_source_rgba(*SILVER, 0.8); c.set_line_width(3); c.set_dash([14, 10])
        c.move_to(x1, y1); c.line_to(x1 + (x2 - x1) * k, y1 + (y2 - y1) * k); c.stroke(); c.set_dash([])
        text(c, "384.400 km", 560, 760, 52, WHITE, k, B, stroke=8)
        yr = int(1969 + (2026 - 1969) * eio((u - 0.3) / 2.2))
        cm = 3.8 * (yr - 1969) / 100
        rrect(c, 520, 840, 340, 130, 20); c.set_source_rgba(0.02, 0.04, 0.08, 0.6 * k); c.fill()
        text(c, f"{yr}", 690, 895, 46, SILVER, k, B)
        text(c, f"+{cm:.1f} m".replace(".", ","), 690, 950, 50, GOLD, k, B)
        label(c, "Earth & Moon not to scale · NASA images")
    elif kind == "clock":
        k = eio((u - 0.4) / 3.6)
        hrs = 18 + 6 * k
        cx, cy, r = 300, 520, 150
        c.arc(cx, cy, r + 14, 0, 2 * math.pi); c.set_source_rgba(0.02, 0.04, 0.08, 0.6); c.fill()
        c.set_source_rgba(*SILVER, 0.9); c.set_line_width(4); c.arc(cx, cy, r, 0, 2 * math.pi); c.stroke()
        c.set_source_rgba(*GOLD, 0.95); c.set_line_width(14)
        c.arc(cx, cy, r - 18, -math.pi / 2, -math.pi / 2 + 2 * math.pi * hrs / 24); c.stroke()
        text(c, f"{int(round(hrs))}", cx, cy + 22, 78, WHITE, 1, B)
        text(c, "SAAT", cx, cy + 66, 28, SILVER, 0.9, N)
        lab = "1,4 milyar yıl önce" if k < 0.02 else ("bugün" if k > 0.98 else "")
        if lab: text(c, lab, cx, cy + r + 70, 36, WHITE, 0.95, B, stroke=6)
        label(c, "Illustration · NASA Earth & Moon images")
    elif kind == "sun":
        label(c, "Illustration · Sun as a red giant in ~5 billion years")

def end_question(c, k):
    rrect(c, 140, 600, 650, 170, 26); c.set_source_rgba(0.02, 0.03, 0.06, 0.6 * k); c.fill()
    text(c, "Ay olmasa yaşar mıydık?", 465, 662, 42, WHITE, k)
    text(c, "EVET", 330, 740, 60, LASER, k, stroke=8); text(c, "/", 465, 740, 60, WHITE, k, stroke=8)
    text(c, "HAYIR", 610, 740, 60, RED, k, stroke=8)

TR_D = 0.16
def frame(fi):
    t = fi / FPS
    ctx = {"ui": []}
    i = scene_at(t)
    a, b, n = SCENES[i]
    img = FN[n](t, t - a, b - a, ctx)
    flash = 0.0
    if i + 1 < len(SCENES) and t > b - TR_D:
        k = (t - (b - TR_D)) / TR_D
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + 0.35 * k * k), (W, H), borderMode=cv2.BORDER_REFLECT)
        img = cv2.blur(img, (1 + int(40 * k), 1)) if i % 2 else cv2.blur(img, (1, 1 + int(40 * k)))
        flash = k
    if i > 0 and t < a + TR_D:
        k = 1 - (t - a) / TR_D
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 - 0.15 * k), (W, H), borderMode=cv2.BORDER_REFLECT)
        img = cv2.blur(img, (1 + int(40 * k), 1)) if i % 2 == 0 else cv2.blur(img, (1, 1 + int(40 * k)))
        flash = max(flash, k)
    img = finish(img, t, warm=False)
    if flash > 0:
        add_glow(img, W * 0.5, H * 0.25, 900, (0.55, 1.0, 0.6), 0.45 * flash)
        img = np.clip(img, 0, 1)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    for kind, u in ctx["ui"]: ui_scene(c, kind, u, t)
    badge_tr(c)
    if t < L[0]["end"] + 0.1:
        hook(c, 1.0, 1.0)
        if t > 1.5: label(c, "NASA LRO Moon image")
    elif n == "loop":
        kq = (t - a) / 0.35
        hook(c, clamp(kq * 1.3), back(kq))
    else:
        caption(c, t)
    if n == "sun" and t > T_SUN + 1.0:
        end_question(c, eout((t - T_SUN - 1.0) / 0.4))
    subtitle_en(c, t)
    surf.flush()
    ov = np.frombuffer(surf.get_data(), np.uint8).reshape(H, W, 4).astype(np.float32) / 255.0
    al = ov[..., 3:4]
    out = img * (1 - al) + ov[..., :3]
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        os.makedirs("stills", exist_ok=True)
        for s in sys.argv[2:]:
            fi = min(NF - 1, int(float(s) * FPS))
            cv2.imwrite(f"stills/s_{float(s):05.2f}.jpg", frame(fi), [cv2.IMWRITE_JPEG_QUALITY, 88])
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-b:v", "9M", "-maxrate", "12M", "-bufsize", "18M",
                          "-pix_fmt", "yuv420p", "-g", "60", "-movflags", "+faststart", "video_only.mp4"], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for k, fr in enumerate(pool.imap(frame, range(NF), chunksize=4)):
            p.stdin.write(fr.tobytes())
            if k % 120 == 0: print(k, "/", NF, flush=True)
    p.stdin.close(); p.wait(); print("done", NF)
