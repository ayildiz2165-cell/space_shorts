"""Tuesday Turkish Short (Dogru Bilinen Yanlis #1): "Ay'in karanlik yuzu diye bir sey yok". Warm sunlit gold grade +
red YANLIS stamp (new look vs. the silver-blue moon Short). NASA LRO far side + near side, DSCOVR/EPIC far side over
Earth, Artemis II far-side photo, Blue Marble + reused AI astronomer. Turkish captions, ENGLISH subtitle box.
usage: python3 render.py [stills t1 t2 ...]"""

import json, math, sys, subprocess, os
import numpy as np, cv2, cairocffi as cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NASA = os.environ.get("NASA", "/tmp/claude-0/-home-claude-space-shorts/4da6970f-a603-5069-82cc-9d59c7054e5f/scratchpad/m")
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
RED = (1.0, 0.22, 0.20); SUNC = (1.0, 0.72, 0.30); SILVER = (0.90, 0.90, 0.95); MINT = (0.30, 1.0, 0.75)
def subtitle_en(c, t):
    for l in L:
        if l["start"] - 0.05 <= t < l["end"] + 0.12:
            lines = wrap(c, l["en"], 34, 760)
            h = 22 + 44 * len(lines)
            rrect(c, 90, 1450, 750, h, 16); c.set_source_rgba(0.06, 0.03, 0.02, 0.55); c.fill()
            for k, s in enumerate(lines):
                text(c, s, 465, 1450 + 46 + 44 * k, 34, (0.95, 0.93, 0.90), 0.92, N)
            return

def badge_myth(c):
    font(c, 28); s = "DOĞRU BİLİNEN YANLIŞ #1"; tw = c.text_extents(s)[4]
    rrect(c, 60, 70, tw + 52, 54, 27); c.set_source_rgba(0.10, 0.02, 0.02, 0.75); c.fill_preserve()
    c.set_source_rgba(*RED, 1); c.set_line_width(2.5); c.stroke()
    c.arc(84, 97, 7, 0, 2 * math.pi); c.fill()
    text(c, s, 100, 107, 28, (1, 0.85, 0.80), align="l")

def disc_img(p, R=None):
    im = load(p)
    return im
FAR = np.clip(load(f"{NASA}/far.jpg") * 1.12, 0, 1); FC, FR = 800.0, 800.0
NEAR = cv2.resize(load(f"{NASA}/near.jpg"), (1620, 1620), interpolation=cv2.INTER_AREA); NC, NR = 810.0, 688.0
EARTH = load(f"{NASA}/earth.jpg"); EC, ER = 638.0, 551.0
EPIC = load(f"{NASA}/epic.png")
ART = load(f"{NASA}/art2.jpg")
PERSON = load(os.path.join(REPO, "brand/people/astronomer-woman-milky-way-dome.jpg"))  # 1080x1920
HAZE_W = haze_tex(31, (0.10, 0.22, 0.45))    # warm amber haze (BGR)

def disc_mask(src, cx, cy, R):
    m = np.zeros(src.shape[:2], np.float32); cv2.circle(m, (int(cx), int(cy)), int(R), 1.0, -1, cv2.LINE_AA)
    return src * m[..., None]
FAR = disc_mask(FAR, FC, FC, FR - 2); NEAR = disc_mask(NEAR, NC, NC, NR)

def paste_disc(img, src, cx, cy, R, x, y, r, ang=0.0, glow=None, shade=None):
    s = r / R
    M = cv2.getRotationMatrix2D((cx, cy), ang, s); M[0, 2] += x - cx; M[1, 2] += y - cy
    lay = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    if glow: add_glow(img, x, y, r * 1.3, glow, 0.25)
    if shade is not None:  # sunlight from direction angle (rad): darken the far half softly
        d = ((XX - x) * math.cos(shade) + (YY - y) * math.sin(shade)) / r
        lay *= np.clip(0.5 + 1.6 * d, 0.03, 1.0)[..., None]
    mk = cv2.warpAffine(np.ones(src.shape[:2], np.float32), M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    mk = np.clip((mk - 0.0) * 1.0, 0, 1)
    dr = cv2.circle(np.zeros((H, W), np.float32), (int(x), int(y)), int(r), 1.0, -1, cv2.LINE_AA) * mk
    img *= (1 - dr[..., None]); img += lay * dr[..., None]

def Ls(i, f=0.0): return L[i]["start"] + f * (L[i]["end"] - L[i]["start"]) - 0.06
T1, T2, T3, T4, T5, T6 = (Ls(i) for i in range(1, 7))
T_ART = Ls(4, 0.36)

def sc_hook(t, u, d, ctx, loop=False):
    img = space_bg(t, 0.7, HAZE_W)
    if loop:
        k = eio(u / d); r = 440 + 20 * k; y = 1030 - 20 * k
    else:
        k = eio(u / max(d, 0.1)); r = 460 + 25 * k; y = 1010 + 10 * k
    add_glow(img, -150, 700, 700, (0.35, 0.65, 1.0), 0.35)       # sunlight from the left
    paste_disc(img, FAR, FC, FC, FR, W / 2 - 10, y, r, ang=2 - 4 * (t / TOTAL), glow=(0.7, 0.85, 1.0))
    dust(img, t, 3, 28, (0.6, 0.85, 1.0), 0.3)
    ctx["ui"].append(("hooklabel", u))
    return img

def sc_two(t, u, d, ctx):
    img = space_bg(t, 0.5, HAZE_W)
    k = eio(u / d)
    add_glow(img, W / 2, 330, 260 + 30 * math.sin(t * 4), (0.45, 0.8, 1.0), 0.9)
    cv2.circle(img, (W // 2, 330), 70, (0.75, 0.95, 1.0), -1, cv2.LINE_AA)
    paste_disc(img, NEAR, NC, NC, NR, 255, 930 - 20 * k, 215 + 10 * k, glow=(0.7, 0.85, 1.0))
    paste_disc(img, FAR, FC, FC, FR, 785, 930 - 20 * k, 215 + 10 * k, glow=(0.7, 0.85, 1.0))
    # sun rays reaching both
    lay = np.zeros_like(img)
    for x2 in (255, 785):
        p = eout(u / 0.7)
        cv2.line(lay, (W // 2, 400), (int(W / 2 + (x2 - W / 2) * p), int(400 + (700 - 400) * p)), (0.5, 0.85, 1.0), 4, cv2.LINE_AA)
    img += cv2.GaussianBlur(lay, (0, 0), 4) * 1.8 + lay * 0.6
    ctx["ui"].append(("two", u))
    return img

EPX, EPY = 614.0, 1250.0
def sc_epic(t, u, d, ctx):
    k = eio(u / d)
    s = 0.70 + 0.30 * k
    cx = 1024 + (EPX - 1024) * 0.55 * k; cy = 1060 + (EPY - 1060) * 0.6 * k
    img = cam(EPIC, cx, cy, s, oy=-40)
    img = img * 0 + cv2.warpAffine(EPIC, cv2.getRotationMatrix2D((cx, cy), 0, s) + np.array([[0, 0, W / 2 - cx], [0, 0, H / 2 - 40 - cy]]),
                                   (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    img += space_bg(t, 0.3, HAZE_W) * (img.max(axis=2, keepdims=True) < 0.04)
    ctx["ui"].append(("epic", u, cx, cy, s))
    return img

def sc_lock(t, u, d, ctx):
    img = space_bg(t, 0.4, HAZE_W)
    add_glow(img, -200, 950, 600, (0.35, 0.65, 1.0), 0.3)
    ex, ey, orb = W / 2 - 20, 1000, 330
    paste_disc(img, EARTH, EC, EC, ER, ex, ey, 140, ang=-t * 25, glow=(1.0, 0.7, 0.4), shade=math.pi)
    th = -math.pi / 2 + 2 * math.pi * 0.92 * eio(u / d)
    mx, my = ex + orb * math.cos(th), ey + orb * math.sin(th)
    face = math.atan2(ey - my, ex - mx)     # near side always points to Earth
    paste_disc(img, NEAR, NC, NC, NR, mx, my, 78, ang=-math.degrees(face) + 180 - 90 + 90, shade=math.pi)
    ctx["ui"].append(("lock", u, ex, ey, orb, mx, my, face))
    return img

def sc_near(t, u, d, ctx):
    img = space_bg(t, 0.4, HAZE_W)
    k = eio(u / d)
    paste_disc(img, NEAR, NC, NC, NR, W / 2, 900, 430 + 40 * k, glow=(0.75, 0.85, 1.0))
    dust(img, t, 8, 20, (0.6, 0.85, 1.0), 0.25)
    ctx["ui"].append(("near", u))
    return img

def sc_art(t, u, d, ctx):
    k = eio(u / d)
    img = cam(ART, 1440 - 60 * k, 760, 1.55 + 0.12 * k, ang=-6 + 2 * k)
    ctx["ui"].append(("art", u))
    return img

def sc_person(t, u, d, ctx):
    k = eio(u / d)
    img = cam(PERSON, 540, 900 - 80 * k, 1.04 + 0.07 * k)
    dust(img, t, 5, 22, (0.6, 0.8, 1.0), 0.22)
    ctx["ui"].append(("ailabel", u))
    return img

SCENES = [(0.0, T1, "hook"), (T1, T2, "two"), (T2, T3, "epic"), (T3, T4, "lock"), (T4, T_ART, "near"),
          (T_ART, T5, "art"), (T5, T6, "person"), (T6, TOTAL + 0.1, "loop")]
FN = {"hook": sc_hook, "two": sc_two, "epic": sc_epic, "lock": sc_lock, "near": sc_near, "art": sc_art,
      "person": sc_person, "loop": lambda t, u, d, ctx: sc_hook(t, u, d, ctx, loop=True)}
def scene_at(t):
    for i, (a, b, n) in enumerate(SCENES):
        if a <= t < b: return i
    return len(SCENES) - 1

def fit_text(c, s, x, y, size, rgb, a, stroke, scale=1.0, maxw=820):
    font(c, size * scale); tw = c.text_extents(s)[4]
    if tw > maxw: scale *= maxw / tw
    text(c, s, x, y, size, rgb, a, stroke=stroke, scale=scale)

def stamp(c, x, y, a, pop=1.0):
    """solid red 'YANLIS' card with a white-circle X icon, everything measured to fit inside the card"""
    c.save(); c.translate(x, y); c.rotate(math.radians(-6)); c.scale(pop, pop)
    font(c, 112); s = "YANLIŞ"; e = c.text_extents(s); tw = e[4]
    ic = 92; padl, gap, padr = 34, 28, 44; bh = 150
    bw = padl + ic + gap + tw + padr; x0 = -bw / 2
    # drop shadow + solid card
    rrect(c, x0 + 8, -bh / 2 + 10, bw, bh, 24); c.set_source_rgba(0, 0, 0, 0.45 * a); c.fill()
    rrect(c, x0, -bh / 2, bw, bh, 24)
    g = cairo.LinearGradient(0, -bh / 2, 0, bh / 2)
    g.add_color_stop_rgba(0, 0.93, 0.16, 0.14, a); g.add_color_stop_rgba(1, 0.70, 0.04, 0.05, a)
    c.set_source(g); c.fill_preserve()
    c.set_source_rgba(1, 1, 1, 0.95 * a); c.set_line_width(7); c.stroke()
    # X icon: white circle with a red X
    cx = x0 + padl + ic / 2
    c.arc(cx, 0, ic / 2, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, a); c.fill()
    c.set_source_rgba(0.80, 0.06, 0.06, a); c.set_line_width(13); c.set_line_cap(cairo.LINE_CAP_ROUND)
    d = ic * 0.22
    c.move_to(cx - d, -d); c.line_to(cx + d, d); c.move_to(cx + d, -d); c.line_to(cx - d, d); c.stroke()
    # text, vertically centred on the card
    ty = -(e[1] + e[3] / 2)
    c.move_to(x0 + padl + ic + gap - e[0], ty); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.35 * a); c.set_line_width(6); c.stroke_preserve()
    c.set_source_rgba(1, 1, 1, a); c.fill()
    c.restore()

def hook(c, a, pop=1.0, st=1.0):
    g = cairo.LinearGradient(0, 0, 0, 700)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.6 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, 0, W, 700); c.set_source(g); c.fill()
    s = 0.85 + 0.15 * pop
    fit_text(c, "AY'IN", 465, 290, 120, WHITE, a, 16, s)
    fit_text(c, "KARANLIK YÜZÜ", 465, 430, 132, SUNC, a, 16, s)
    if st > 0: stamp(c, 470, 610, st, 0.8 + 0.2 * back(st))

CHUNKS = [
    (1, 0.00, "ARKA YÜZ", False), (1, 0.45, "AYNI GÜNEŞİ ALIR", True),
    (2, 0.00, "YENİ AY GECESİ", False), (2, 0.55, "ARKASI GÜNDÜZ", True),
    (3, 0.00, "KENDİ ETRAFINDA", False), (3, 0.24, "27,3 GÜN", True), (3, 0.55, "DÜNYA ETRAFINDA", False), (3, 0.80, "27,3 GÜN", True),
    (4, 0.00, "HEP AYNI YÜZ", True), (4, 0.40, "İLK FOTOĞRAF", False), (4, 0.75, "1959", True),
    (5, 0.00, "SEBEP IŞIK DEĞİL", False), (5, 0.50, "HİÇ GÖRMEMEMİZ", True),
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
    fit_text(c, s, 465, 1395, 84, SUNC if hl else WHITE, clamp(u / 0.08), 12, 0.8 + 0.2 * p)

def ui_scene(c, it, t):
    kind, u = it[0], it[1]
    if kind == "hooklabel":
        if u > 1.4: label(c, "Ay'ın arka yüzü · NASA LRO")
    elif kind == "two":
        k = eout((u - 0.2) / 0.5)
        text(c, "GÜNEŞ", W / 2, 470, 34, SUNC, k, B, stroke=6)
        text(c, "Gördüğün yüz", 255, 1230, 40, WHITE, k, B, stroke=7)
        text(c, "Arka yüz", 785, 1230, 40, WHITE, k, B, stroke=7)
        k2 = eout((u - 1.2) / 0.4)
        text(c, "=", W / 2 - 10, 950, 110, SUNC, k2, B, stroke=10)
        label(c, "NASA LRO · near side & far side")
    elif kind == "epic":
        _, u, cx, cy, s = it
        mx = W / 2 + (EPX - cx) * s; my = H / 2 - 40 + (EPY - cy) * s; r = 285 * s
        k = eout((u - 0.4) / 0.5)
        c.set_source_rgba(*SUNC, 0.95 * k); c.set_line_width(6)
        c.arc(mx, my, r + 22, 0, 2 * math.pi); c.stroke()
        rrect(c, 90, 250, 760, 120, 22); c.set_source_rgba(0.06, 0.03, 0.02, 0.6 * k); c.fill()
        text(c, "Ay'ın ARKA YÜZÜ, tam aydınlık", 470, 325, 44, WHITE, k, B)
        label(c, "Real photo · DSCOVR/EPIC, 2015 · NASA/NOAA")
    elif kind == "lock":
        _, u, ex, ey, orb, mx, my, face = it
        c.set_source_rgba(*SILVER, 0.45); c.set_line_width(3); c.set_dash([10, 10])
        c.arc(ex, ey, orb, 0, 2 * math.pi); c.stroke(); c.set_dash([])
        # red marker: the face that always looks at Earth
        px, py = mx + 92 * math.cos(face), my + 92 * math.sin(face)
        c.set_source_rgba(*RED, 1); c.set_line_width(7); c.move_to(mx, my); c.line_to(px, py); c.stroke()
        c.arc(px, py, 11, 0, 2 * math.pi); c.fill()
        k = eio(u / 4.4)
        for j, (lab, y) in enumerate([("Kendi etrafında", 300), ("Dünya etrafında", 420)]):
            a = eout((u - (0.0 if j == 0 else 2.6)) / 0.4)
            rrect(c, 100, y - 50, 740, 96, 18); c.set_source_rgba(0.06, 0.03, 0.02, 0.6 * a); c.fill()
            text(c, lab, 130, y + 12, 38, WHITE, a, B, "l")
            rrect(c, 478, y - 12, 150 * k, 22, 11); c.set_source_rgba(*SUNC, a); c.fill()
            text(c, f"{27.3 * k:4.1f} gün".replace(".", ","), 820, y + 12, 38, SUNC, a, B, "r")
        label(c, "Illustration, not to scale · NASA images")
    elif kind == "near":
        label(c, "Gördüğün yüz · NASA LRO")
    elif kind == "art":
        k = eout((u - 0.3) / 0.4)
        rrect(c, 100, 760, 520, 190, 22); c.set_source_rgba(0.06, 0.03, 0.02, 0.62 * k); c.fill()
        text(c, "1959", 360, 850, 92, SUNC, k, B)
        text(c, "Luna 3 · ilk fotoğraf", 360, 915, 36, WHITE, k, N)
        label(c, "Today: far side photographed by Artemis II crew, April 2026 · NASA")
    elif kind == "ailabel":
        label(c, "AI-generated image · fictional person")

def end_question(c, k):
    rrect(c, 120, 600, 690, 175, 26); c.set_source_rgba(0.06, 0.02, 0.02, 0.62 * k); c.fill()
    text(c, "Sen de karanlık sanıyor muydun?", 465, 662, 38, WHITE, k)
    text(c, "EVET", 330, 745, 60, MINT, k, stroke=8); text(c, "/", 465, 745, 60, WHITE, k, stroke=8)
    text(c, "HAYIR", 610, 745, 60, RED, k, stroke=8)

T_Q = Ls(5, 0.30)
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
    img = finish(img, t, warm=True)
    if flash > 0:
        add_glow(img, W * 0.2, H * 0.3, 900, (0.45, 0.8, 1.0), 0.45 * flash)
        img = np.clip(img, 0, 1)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    for it in ctx["ui"]: ui_scene(c, it, t)
    badge_myth(c)
    if t < L[0]["end"] + 0.1:
        hook(c, 1.0, 1.0, 1.0)
    elif n == "loop":
        kq = (t - a) / 0.35
        st = clamp((t - (TOTAL - 0.30)) / 0.2)
        hook(c, clamp(kq * 1.3), back(kq), st)
    else:
        caption(c, t)
    if n == "person" and t > T_Q:
        end_question(c, eout((t - T_Q) / 0.4))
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
