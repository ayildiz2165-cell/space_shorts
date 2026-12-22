"""Neutron star Short: "1 teaspoon = Mount Everest".
Photo layers (AI person, NASA photos/concepts) + procedural layers (numpy/cv2) + cairo UI,
with 2.5D camera, zoom-through transitions, bloom, CA, vignette, grain, grade.
usage: python3 render.py [stills t1 t2 ...]   (no args = full render to out.mp4)"""
import json, math, sys, subprocess, os
import numpy as np, cv2, cairocffi as cairo
from multiprocessing import Pool

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
NASA = "/home/claude/work/nasa"
TM = json.load(open(os.path.join(HERE, "timing.json")))
L = TM["lines"]; TOTAL = TM["total"]
NF = int(round(TOTAL * FPS))
FONT = "Montserrat"
B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.78, 0.22); ICE = (0.55, 0.85, 1.0); WHITE = (1, 1, 1)

def load(p):
    return cv2.imread(p, cv2.IMREAD_COLOR).astype(np.float32) / 255.0

PERSON = load(os.path.join(REPO, "brand/people/astrophysicist-woman-teaspoon-glow.jpg"))
EVER = load(f"{NASA}/STS058-101-014.jpg")
PULS = load(f"{NASA}/PIA21085.jpg")
NYC = load(f"{NASA}/iss074e0003055.jpg")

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

def hook(c, a, pop=1.0, tr=True):
    """frame-0 hook: '1 TEASPOON' / '= MOUNT EVEREST' + small Turkish line"""
    g = cairo.LinearGradient(0, 0, 0, 720)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.30 * a); g.add_color_stop_rgba(0.45, 0, 0, 0, 0.50 * a); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    c.rectangle(0, 0, W, 720); c.set_source(g); c.fill()
    s = 0.85 + 0.15 * pop
    text(c, "1 TEASPOON", 465, 345, 122, WHITE, a, stroke=14, scale=s)
    text(c, "= MOUNT EVEREST", 465, 465, 84, GOLD, a, stroke=12, scale=s)
    if tr:
        text(c, "1 çay kaşığı = Everest Dağı", 465, 540, 38, (0.92, 0.94, 1.0), a * 0.95, N, stroke=6)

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

# English keyword chunks: (line, start fraction, text, highlight)
CHUNKS = [
    (1, 0.00, "NEUTRON STAR", True), (1, 0.30, "CRUSHED CORE", False), (1, 0.62, "GIANT STAR", False), (1, 0.82, "EXPLODES", True),
    (2, 0.00, "1.4 SUNS", True), (2, 0.40, "SQUEEZED INTO", False), (2, 0.66, "A TINY BALL", True),
    (3, 0.00, "GRAVITY", False), (3, 0.22, "CRUSHES ATOMS", True), (3, 0.62, "ONLY NEUTRONS", True),
    (4, 0.00, "716 SPINS", True), (4, 0.30, "EVERY SECOND", False), (4, 0.58, "FASTER THAN", False), (4, 0.78, "A BLENDER", True),
    (5, 0.00, "NOT EVEN", False), (5, 0.20, "A REAL STAR?", True), (5, 0.66, "BURNS NO FUEL", True),
    (6, 0.00, "DON'T", False), (6, 0.22, "SCOOP IT UP", True),
]
def caption(c, t):
    cur = None
    for i, (li, f, s, hl) in enumerate(CHUNKS):
        l = L[li]; st = l["start"] + f * (l["end"] - l["start"])
        nxt = CHUNKS[i + 1] if i + 1 < len(CHUNKS) else None
        en = l["end"] + 0.1
        if nxt and nxt[0] == li: en = L[li]["start"] + nxt[1] * (l["end"] - l["start"])
        if st <= t < en: cur = (s, hl, t - st)
    if not cur: return
    s, hl, u = cur
    p = back(u / 0.22)
    text(c, s, 465, 1395, 84, GOLD if hl else WHITE, clamp(u / 0.08), stroke=12, scale=0.8 + 0.2 * p)

def counter_txt(c, s, x, y, size, col, a=1.0):
    text(c, s, x, y, size, col, a, stroke=10)

# ---------- scenes ----------
T0 = L[0]["start"]; T_EV = 1.75
T1 = L[1]["start"] - 0.06; T2 = L[2]["start"] - 0.06; T3 = L[3]["start"] - 0.06
T4 = L[4]["start"] - 0.06; T5 = L[5]["start"] - 0.06; T6 = L[6]["start"] - 0.06
SCENES = [(0, T_EV, "person_a"), (T_EV, T1, "everest"), (T1, T2, "pulsar"), (T2, T3, "city"),
          (T3, T4, "atoms"), (T4, T5, "spin"), (T5, T6, "monitor"), (T6, TOTAL + 0.01, "person_b")]
PCX, PCY, PS = 768, 1376, W / 1536

def sc_person_a(t, u, d, ctx):
    z = 1.0 + 0.045 * eio(u / 1.75)
    img = cam(PERSON, PCX, PCY, PS * z, 0, 0, 0)
    add_glow(img, 395 + 0 * u, 890, 120 + 15 * math.sin(t * 6), (1.0, 0.9, 0.6), 0.25)
    dust(img, t, a=0.35)
    return img

def sc_everest(t, u, d, ctx):
    z = 1.08 + 0.10 * eio(u / d)
    img = cam(EVER, 952, 960, z, -3 * eio(u / d))
    img = img * 0.9 + 0.02
    dust(img, t, seed=8, col=(1, 1, 1), a=0.25)
    ctx["ui"].append(("everest", u))
    return img

def sc_pulsar(t, u, d, ctx):
    z = 0.95 + 0.55 * eio(u / d)
    img = cam(PULS, 1920, 1080, z * H / 2160, 2 * math.sin(u * 0.4), 0, -60)
    dust(img, t, seed=4, col=(1.0, 0.8, 0.9), a=0.3)
    # supernova shockwave at "giant star explodes"
    te = 0.80 * d
    if u > te:
        k = (u - te) / 0.9
        rad = 80 + 900 * eout(k)
        ring = np.exp(-((np.sqrt((XX - W / 2) ** 2 + (YY - H / 2 + 60) ** 2) - rad) / 40) ** 2)
        img += ring[..., None] * np.array([0.9, 0.85, 1.0], np.float32) * (1 - clamp(k)) * 0.8
        add_glow(img, W / 2, H / 2 - 60, 260, (0.9, 0.95, 1.0), 1.3 * math.exp(-k * 3))
    ctx["ui"].append(("pulsar", u))
    return img

def neutron_ball(img, x, y, r, rot, a=1.0):
    """textured neutron star sphere (texture from NASA/JPL concept PIA21085), spinning in-plane"""
    sz = int(2 * r) + 4
    M = cv2.getRotationMatrix2D((1920, 1080), rot, r / 150.0)
    M[0, 2] += sz / 2 - 1920; M[1, 2] += sz / 2 - 1080
    tex = cv2.warpAffine(PULS, M, (sz, sz), flags=cv2.INTER_LINEAR)
    yy, xx = np.mgrid[0:sz, 0:sz].astype(np.float32)
    d = np.sqrt((xx - sz / 2) ** 2 + (yy - sz / 2) ** 2) / r
    mask = np.clip((1 - d) * r / 2, 0, 1)[..., None]
    limb = (1 - 0.35 * d ** 2)[..., None]
    tex = tex * limb + np.array([0.25, 0.12, 0.02], np.float32) * (d ** 3)[..., None]
    x0, y0 = int(x - sz / 2), int(y - sz / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + sz), min(H, y0 + sz)
    if xb <= xa or yb <= ya: return
    sub = img[ya:yb, xa:xb]; m = mask[ya - y0:yb - y0, xa - x0:xb - x0] * a
    sub[:] = sub * (1 - m) + tex[ya - y0:yb - y0, xa - x0:xb - x0] * m * 0.82
    add_glow(img, x, y, r * 1.5, (1.0, 0.8, 0.5), 0.35 * a)

def sc_city(t, u, d, ctx):
    z = 1.55 + 0.12 * eio(u / d)
    img = cam(NYC, 1010 + 40 * eio(u / d), 700, z, 0)
    img = img * 1.15
    k = eout((u - 0.35) / 1.2)
    if k > 0:
        add_glow(img, W / 2, 860, 420 * k, (1.0, 0.75, 0.45), 0.22 * k)
        neutron_ball(img, W / 2, 860, 300 * (0.3 + 0.7 * back((u - 0.35) / 1.0)), u * 20, k)
    dust(img, t, seed=5, col=(0.8, 0.9, 1.0), a=0.25)
    ctx["ui"].append(("city", u))
    return img

def sc_atoms(t, u, d, ctx):
    img = space_bg(t, 1.2, HAZE2)
    ctx["ui"].append(("atoms", u))
    return img

def beams(img, x, y, ang, length, a):
    lay = np.zeros((H // 2, W // 2), np.float32)
    for sgn in (1, -1):
        for k in range(4):  # motion-blur subframes
            aa = ang + k * 3.0
            ex = x / 2 + sgn * math.cos(math.radians(aa)) * length / 2; ey = y / 2 + sgn * math.sin(math.radians(aa)) * length / 2
            px, py = -math.sin(math.radians(aa)), math.cos(math.radians(aa))
            w = length * 0.09
            pts = np.array([[x / 2, y / 2], [ex + px * w, ey + py * w], [ex - px * w, ey - py * w]], np.int32)
            tmp = np.zeros_like(lay); cv2.fillPoly(tmp, [pts], 1.0, cv2.LINE_AA)
            lay = np.maximum(lay, tmp * (1 - k * 0.22))
    lay = cv2.GaussianBlur(lay, (0, 0), 9)
    lay = cv2.resize(lay, (W, H))
    img += lay[..., None] * np.array([1.0, 0.85, 0.75], np.float32) * a

def sc_spin(t, u, d, ctx):
    img = space_bg(t, 2.0, HAZE)
    spin = 360 * (u * (0.5 + 1.8 * ease(u / d)))   # visibly accelerating spin
    beams(img, W / 2, 820, 35 + spin, 2600, 0.9)
    neutron_ball(img, W / 2, 820, 150 + 10 * math.sin(u * 2), -spin * 0.9)
    add_glow(img, W / 2, 820, 260, (1.0, 0.85, 0.7), 0.5)
    ctx["ui"].append(("spin", u))
    return img

def sc_monitor(t, u, d, ctx):
    # start on the monitor pulsar, tilt down to her face
    k = eio(u / d)
    cy = 640 + (1250 - 640) * k; cx = 700 + 300 * k
    img = cam(PERSON, cx, cy, PS * (1.75 - 0.35 * k), 0)
    dust(img, t, seed=6, a=0.3)
    ctx["ui"].append(("monitor", u))
    return img

def sc_person_b(t, u, d, ctx):
    z = 1.0 + 0.10 * (1 - eout(u / d))   # settles exactly on the frame-0 composition
    img = cam(PERSON, PCX, PCY, PS * z, 0)
    add_glow(img, 395, 890, 120 + 15 * math.sin(t * 6), (1.0, 0.9, 0.6), 0.25 * eout(u / d))
    dust(img, t, a=0.35)
    return img

FN = {"person_a": sc_person_a, "everest": sc_everest, "pulsar": sc_pulsar, "city": sc_city, "atoms": sc_atoms,
      "spin": sc_spin, "monitor": sc_monitor, "person_b": sc_person_b}

def scene_at(t):
    for i, (a, b, n) in enumerate(SCENES):
        if a <= t < b: return i
    return len(SCENES) - 1

def render_scene(i, t, ctx):
    a, b, n = SCENES[i]
    return FN[n](t, t - a, b - a, ctx)

# ---------- UI per scene ----------
def ui_scene(c, kind, u, t):
    if kind == "everest":
        label(c, "Mount Everest from orbit · NASA (STS-58)")
        k = eout((u - 0.1) / 0.5)
        c.set_source_rgba(*GOLD, 1); c.set_line_width(5)
        c.move_to(540, 960); c.line_to(540 + 160 * k, 960 - 160 * k); c.line_to(540 + 160 * k + 120 * k, 960 - 160 * k); c.stroke()
        c.arc(540, 960, 14 + 4 * math.sin(t * 8), 0, 2 * math.pi); c.stroke()
        if k > 0.6: text(c, "EVEREST", 700, 780, 46, GOLD, clamp((k - 0.6) / 0.4), stroke=8)
    elif kind == "pulsar":
        label(c, "Artist's concept · NASA/JPL-Caltech")
    elif kind == "city":
        label(c, "New York at night from the ISS · NASA · not to scale")
        k = eout((u - 1.0) / 1.0)
        if k > 0:
            sun = 1.4 * k
            text(c, f"{sun:.1f}", 330, 470, 150, GOLD, 1, stroke=14)
            text(c, "× SUN'S MASS", 330, 530, 40, WHITE, k, stroke=7)
        k2 = eout((u - 2.4) / 0.8)
        if k2 > 0:
            r = 300; y = 860
            c.set_source_rgba(*ICE, k2); c.set_line_width(4)
            c.move_to(W / 2 - r, y + r + 40); c.line_to(W / 2 - r + 2 * r * k2, y + r + 40); c.stroke()
            for xx in (W / 2 - r, W / 2 - r + 2 * r * k2):
                c.move_to(xx, y + r + 22); c.line_to(xx, y + r + 58); c.stroke()
            text(c, "≈ 20 km", W / 2, y + r + 110, 56, ICE, k2, stroke=8)
    elif kind == "atoms":
        atoms_draw(c, u, t)
    elif kind == "spin":
        label(c, "Illustration")
        d = T5 - T4
        k = eout(u / (0.55 * d))
        n = int(round(716 * k))
        text(c, f"{n}", 465, 1180, 190, GOLD, 1, stroke=16, scale=1.0 + 0.06 * math.sin(min(u, 2.4) * 30) * (1 - k))
        text(c, "SPINS PER SECOND", 465, 1250, 44, WHITE, 1, stroke=8)
    elif kind == "monitor":
        pass

def atoms_draw(c, u, t):
    """atoms with electron clouds get crushed into a packed neutron lattice"""
    d = T4 - T3
    k = eio((u - 0.6) / (0.6 * d))            # 0 = atoms, 1 = crushed
    cx, cy = 465, 820
    sp = 230 * (1 - k) + 44 * k              # lattice spacing shrinks
    n = 2 if k < 0.5 else 5
    rows = range(-16, 17); cols = range(-12, 13)
    # pressure arrows
    pa = clamp((u - 0.3) / 0.4) * (1 - clamp((k - 0.9) / 0.1))
    for sgn in (-1, 1):
        for yy in (-160, 0, 160):
            x0 = cx + sgn * (470 - 60 * k)
            c.move_to(x0, cy + yy); c.line_to(x0 - sgn * 70, cy + yy)
            c.set_source_rgba(1, 0.45, 0.3, 0.8 * pa); c.set_line_width(10); c.stroke()
            c.move_to(x0 - sgn * 95, cy + yy); c.line_to(x0 - sgn * 62, cy + yy - 22); c.line_to(x0 - sgn * 62, cy + yy + 22); c.close_path(); c.fill()
    for i in rows:
        for j in cols:
            x = cx + j * sp + (sp / 2 if i % 2 else 0); y = cy + i * sp * 0.87
            if not (40 < x < 900 and 330 < y < 1330): continue
            if math.hypot(x - cx, y - cy) > 400 + 900 * (1 - k): continue
            orb = 85 * (1 - k)
            if orb > 4:
                for e in range(2):
                    c.save(); c.translate(x, y); c.rotate(e * 1.1 + 0.3); c.scale(1, 0.38)
                    c.arc(0, 0, orb, 0, 2 * math.pi); c.restore()
                    c.set_source_rgba(0.5, 0.8, 1, 0.45 * (1 - k)); c.set_line_width(2); c.stroke()
                    ang = t * 4 + e * 2 + i + j
                    ex = x + orb * math.cos(ang) * math.cos(e * 1.1 + 0.3) - orb * 0.38 * math.sin(ang) * math.sin(e * 1.1 + 0.3)
                    ey = y + orb * math.cos(ang) * math.sin(e * 1.1 + 0.3) + orb * 0.38 * math.sin(ang) * math.cos(e * 1.1 + 0.3)
                    c.arc(ex, ey, 6, 0, 2 * math.pi); c.set_source_rgba(0.4, 0.9, 1, 1 - k); c.fill()
            rad = 16 + 6 * k
            g = cairo.RadialGradient(x - rad * 0.35, y - rad * 0.35, 1, x, y, rad)
            col = (1.0, 0.55, 0.35) if k < 0.5 else (0.75, 0.82, 0.95)
            g.add_color_stop_rgba(0, 1, 1, 1, 1); g.add_color_stop_rgba(0.55, *col, 1); g.add_color_stop_rgba(1, col[0] * 0.45, col[1] * 0.45, col[2] * 0.6, 1)
            c.arc(x, y, rad, 0, 2 * math.pi); c.set_source(g); c.fill()
    lab = "ATOMS" if k < 0.45 else "NEUTRONS"
    text(c, lab, 465, 300, 64, ICE if k < 0.45 else GOLD, 1, stroke=10)

# ---------- frame ----------
TR_D = 0.16
def frame(fi):
    t = fi / FPS
    ctx = {"ui": []}
    i = scene_at(t)
    img = render_scene(i, t, ctx)
    a, b, n = SCENES[i]
    # zoom-through transitions with motion blur + light flash
    flash = 0.0
    if i + 1 < len(SCENES) and t > b - TR_D:
        k = (t - (b - TR_D)) / TR_D
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 + 0.35 * k * k), (W, H), borderMode=cv2.BORDER_REFLECT)
        img = cv2.blur(img, (1, 1 + int(40 * k)))
        flash = k
    if i > 0 and t < a + TR_D:
        k = 1 - (t - a) / TR_D
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, H / 2), 0, 1 - 0.15 * k), (W, H), borderMode=cv2.BORDER_REFLECT)
        img = cv2.blur(img, (1, 1 + int(40 * k)))
        flash = max(flash, k)
    img = finish(img, t, warm=SCENES[i][2] not in ("atoms",))
    if flash > 0:
        add_glow(img, W * 0.7, H * 0.3, 900, (0.55, 0.8, 1.0), 0.6 * flash)
        img = np.clip(img, 0, 1)
    # UI
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    for kind, u in ctx["ui"]: ui_scene(c, kind, u, t)
    badge(c)
    if t < L[0]["end"] + 0.1:
        hook(c, 1.0, 1.0)
    elif n == "person_b":
        tb = L[6]["start"] + 0.55 * (L[6]["end"] - L[6]["start"])   # "...one teaspoon" → hook rebuilds
        k = (t - tb) / 0.45
        if k > 0: hook(c, clamp(k * 1.3), back(k))
        caption(c, t) if k <= 0 else None
    else:
        caption(c, t)
    if n == "monitor":
        pass
    subtitle_tr(c, t)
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
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "video_only.mp4"],
                         stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for k, fr in enumerate(pool.imap(frame, range(NF), chunksize=4)):
            p.stdin.write(fr.tobytes())
            if k % 60 == 0: print(k, "/", NF, flush=True)
    p.stdin.close(); p.wait(); print("done", NF)
