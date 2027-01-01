"""TR Short 2027-01-01: "Yüzüğündeki Altın Dünya'da Oluşmadı" (Doğru Bilinen Yanlış #2 · Uzay & Para) — 1080x1920,
Turkish voice, Turkish keyword captions, ENGLISH subtitle box, seamless loop.
Hero: AI-generated fictional woman with a glowing gold ring under the Milky Way (Canva), procedural neutron-star inspiral with
spacetime ripples, ESO kilonova artist's impression + gold spark burst, real Hubble photo of the GW170817 kilonova in NGC 4993,
ten gold Earths, a to-scale 22.6 m cube of all mined gold next to a person, stardust flowing into the ring.
New look vs previous Shorts: black-gold + ice-blue neutron light, red myth stamp.
  python3 render.py stills 0 5 9 ...   |   python3 render.py video out.mp4 A B   |   python3 render.py controls controls.json"""
import json, math, os, sys, subprocess, numpy as np, cv2, cairocffi as cairo
sys.path.insert(0, "/home/claude/space_shorts/tools/anim")
from cine import Globe, eio, finish, flare, Dust
from space_anim import Starfield
W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = "/tmp/claude-0/work"; IMG = WORK + "/img"
TM = json.load(open(os.path.join(HERE, "timing.json"))); L = TM["lines"]; TOTAL = TM["total"]; NF = int(round(TOTAL * FPS))
F = "Montserrat"; B, N = cairo.FONT_WEIGHT_BOLD, cairo.FONT_WEIGHT_NORMAL
GOLD = (1.0, 0.80, 0.30); WHITE = (1, 1, 1); ICE = (0.55, 0.85, 1.0); MINT = (0.35, 1.0, 0.78); RED = (1, 0.3, 0.3)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def back(x): x = clamp(x); c1 = 1.70158; return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2
stars = Starfield(W, H, 21); dust = Dust(W, H, 26, 9); earth = Globe("earth", spin=0.0)
PERSON = cv2.imread("/home/claude/space_shorts/brand/people/woman-night-sky-glowing-gold-ring.jpg")
RING = (865, 805)
ART = cv2.imread(IMG + "/heic1717b.jpg"); HUB = cv2.imread(IMG + "/heic1717c.jpg")
# kilonova art: 9:16 crop around the explosion, downscaled once
_cw = int(ART.shape[0] * 9 / 16); _x0 = 2490 - _cw // 2; ART = cv2.resize(ART[:, _x0:_x0 + _cw], (1215, 2160), interpolation=cv2.INTER_AREA)
def warp(im, s, cx, cy, tx=W / 2, ty=H / 2, rot=0.0):
    M = cv2.getRotationMatrix2D((cx, cy), rot, s); M[0, 2] += tx - cx; M[1, 2] += ty - cy
    return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def bg(t, tint=(10, 6, 2)):
    b = stars.frame(t, 0.4); return cv2.add(b, np.full_like(b, tint))
# ---------------------------------------------------------------- gold sparks (additive, deterministic)
def sparks(t, cx, cy, n=140, speed=520, life=1.6, seed=5, col=(70, 190, 255), size=9, spread=1.0, t0=0.0):
    lay = np.zeros((H // 2, W // 2, 3), np.uint8); r = np.random.default_rng(seed)
    ang = r.uniform(0, 2 * np.pi, n); sp = r.uniform(0.25, 1.0, n) * speed * spread; off = r.uniform(0, life, n)
    for a_, s_, o_ in zip(ang, sp, off):
        age = ((t - t0 + o_) % life) / life; d = s_ * life * (1 - (1 - age) ** 2) * 0.6
        x = cx + math.cos(a_) * d; y = cy + math.sin(a_) * d
        k = (1 - age) ** 1.5; cv2.circle(lay, (int(x * 2), int(y * 2)), max(1, int(size * (0.4 + 0.6 * k))), tuple(int(v * k) for v in col), -1, cv2.LINE_AA, shift=2)
    lay = cv2.add(lay, cv2.GaussianBlur(lay, (0, 0), 4)); return cv2.resize(lay, (W, H))
def glow(fr, x, y, rad, col, inten):
    sm = np.zeros((H // 4, W // 4), np.float32); yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    g = np.exp(-(((xx - x / 4) ** 2 + (yy - y / 4) ** 2) / (rad / 4) ** 2)) * inten
    g = cv2.resize((g * 255).clip(0, 255).astype(np.uint8), (W, H))
    return cv2.add(fr, cv2.merge([cv2.convertScaleAbs(g, alpha=col[2]), cv2.convertScaleAbs(g, alpha=col[1]), cv2.convertScaleAbs(g, alpha=col[0])]))
_YY, _XX = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
def glow(fr, x, y, rad, col, inten):
    g = np.exp(-(((_XX - x / 4) ** 2 + (_YY - y / 4) ** 2) / (rad / 4) ** 2)) * inten
    g = cv2.resize((g * 255).clip(0, 255).astype(np.uint8), (W, H))
    return cv2.add(fr, cv2.merge([cv2.convertScaleAbs(g, alpha=col[2]), cv2.convertScaleAbs(g, alpha=col[1]), cv2.convertScaleAbs(g, alpha=col[0])]))
# ---------------------------------------------------------------- text helpers
def font(c, s, w=B): c.select_font_face(F, 0, w); c.set_font_size(s)
def text(c, s, x, y, size, rgb=WHITE, a=1.0, w=B, stroke=10, align="c"):
    font(c, size, w); wd = c.text_extents(s)[4]; x0 = x - wd / 2 if align == "c" else x
    if stroke: c.move_to(x0, y); c.text_path(s); c.set_source_rgba(0, 0, 0, 0.88 * a); c.set_line_width(stroke); c.set_line_join(1); c.stroke()
    c.set_source_rgba(*rgb, a); c.move_to(x0, y); c.show_text(s); return wd
def fit(c, s, x, y, size, rgb, a, stroke, maxw=860):
    font(c, size); tw = c.text_extents(s)[4]
    if tw > maxw: size *= maxw / tw
    text(c, s, x, y, size, rgb, a, B, stroke)
def rrect(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def wrap(c, s, size, maxw, w=B):
    font(c, size, w); out = [""]
    for wd in s.split():
        t2 = (out[-1] + " " + wd).strip()
        if c.text_extents(t2)[4] > maxw and out[-1]: out.append(wd)
        else: out[-1] = t2
    return out
def badge(c):
    font(c, 28); s = "DOĞRU BİLİNEN YANLIŞ #2"; tw = c.text_extents(s)[4]
    rrect(c, 60, 70, tw + 52, 54, 27); c.set_source_rgba(0.08, 0.02, 0.02, 0.8); c.fill_preserve()
    c.set_source_rgba(1, 0.32, 0.28, 1); c.set_line_width(2.5); c.stroke(); c.arc(84, 97, 7, 0, 2 * math.pi); c.fill()
    text(c, s, 100, 107, 28, (1, 0.45, 0.4), 1, B, 0, "l")
    font(c, 24); s2 = "UZAY & PARA"; tw2 = c.text_extents(s2)[4]; x2 = 60 + tw + 52 + 14
    if x2 + tw2 + 36 < W - 150:
        rrect(c, x2, 76, tw2 + 36, 42, 21); c.set_source_rgba(*GOLD, 0.95); c.fill(); text(c, s2, x2 + 18, 106, 24, (0.12, 0.07, 0.0), 1, B, 0, "l")
def credit(c, s, y=160):
    font(c, 21, N); c.set_source_rgba(0.85, 0.85, 0.88, 0.66); c.move_to(62, y); c.show_text(s)
def callout(c, x, y, s, col, a=1.0, size=40):
    font(c, size); tw = c.text_extents(s)[4]; bx = x - tw / 2 - 22
    rrect(c, bx, y - size - 14, tw + 44, size + 30, 14); c.set_source_rgba(0.03, 0.02, 0.0, 0.74 * a); c.fill_preserve()
    c.set_source_rgba(*col, 0.95 * a); c.set_line_width(3); c.stroke(); text(c, s, x, y, size, col, a, B, 0)
def stamp(c, x, y, a, pop=1.0):
    """solid red 'YANLIŞ' card (1.3x the first version), white-circle X icon, thick white border, drop shadow, -6° tilt"""
    c.save(); c.translate(x, y); c.rotate(math.radians(-6)); c.scale(1.3 * pop, 1.3 * pop)
    font(c, 112); s = "YANLIŞ"; e = c.text_extents(s); tw = e[4]
    ic = 92; padl, gap, padr = 34, 28, 44; bh = 146; bw = padl + ic + gap + tw + padr; x0 = -bw / 2
    rrect(c, x0 + 8, -bh / 2 + 10, bw, bh, 24); c.set_source_rgba(0, 0, 0, 0.45 * a); c.fill()
    rrect(c, x0, -bh / 2, bw, bh, 24); g = cairo.LinearGradient(0, -bh / 2, 0, bh / 2)
    g.add_color_stop_rgba(0, 0.93, 0.16, 0.14, a); g.add_color_stop_rgba(1, 0.70, 0.04, 0.05, a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(1, 1, 1, 0.95 * a); c.set_line_width(7); c.stroke()
    cx = x0 + padl + ic / 2; c.arc(cx, 0, ic / 2, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, a); c.fill()
    c.set_source_rgba(0.80, 0.06, 0.06, a); c.set_line_width(13); c.set_line_cap(cairo.LINE_CAP_ROUND); d = ic * 0.22
    c.move_to(cx - d, -d); c.line_to(cx + d, d); c.move_to(cx + d, -d); c.line_to(cx - d, d); c.stroke()
    ty = -(e[1] + e[3] / 2); c.move_to(x0 + padl + ic + gap - e[0], ty); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.35 * a); c.set_line_width(6); c.stroke_preserve(); c.set_source_rgba(1, 1, 1, a); c.fill()
    c.restore()
# ---------------------------------------------------------------- scenes
def line_at(T):
    k = 0
    for i, ln in enumerate(L):
        if T >= ln["start"] - 0.05: k = i
    st = L[k]["start"]; en = L[k + 1]["start"] if k + 1 < len(L) else TOTAL
    return k, T - st, en - st
def ring_glow(fr, t, x, y, s=1.0):
    pul = 0.75 + 0.25 * math.sin(t * 5.0)
    fr = glow(fr, x, y, 70 * s, (1.0, 0.75, 0.3), 0.55 * pul); fr = glow(fr, x, y, 20 * s, (1.0, 0.95, 0.7), 0.9 * pul)
    return fr
def scene_open(t, lt, u, fi):
    """AI woman + glowing ring under the Milky Way; myth + red YANLIŞ stamp fully composed at frame 0"""
    s = 1.0 + 0.045 * eio(lt / max(u, 0.1)); fr = warp(PERSON, s, W / 2, H * 0.45)
    rx = W / 2 + (RING[0] - W / 2) * s; ry = H * 0.45 + (RING[1] - H * 0.45) * s
    fr = ring_glow(fr, t, rx, ry); fr = cv2.add(fr, sparks(t, rx, ry, 60, 90, 1.4, 3, (90, 200, 255), 6))
    fr = flare(fr, 240, 0.35)
    def ov(c):
        g = cairo.LinearGradient(0, 0, 0, 760); g.add_color_stop_rgba(0, 0, 0, 0, 0.55); g.add_color_stop_rgba(1, 0, 0, 0, 0)
        c.rectangle(0, 0, W, 760); c.set_source(g); c.fill()
        fit(c, "ALTIN", 470, 320, 150, WHITE, 1, 16); fit(c, "DÜNYA'DA OLUŞTU", 470, 470, 112, GOLD, 1, 16)
        pop = 1 + 0.06 * math.sin(math.pi * clamp((t % 2.4) / 0.35)) if t > 0.6 else 1.0
        stamp(c, 470, 640, 1, pop)
        credit(c, "AI-generated image (fictional person)")
    return fr, ov
def scene_spiral(t, lt, u, fi):
    """two neutron stars spiral in (orbit shrinks, speeds up), spacetime ripples, ice-blue glow"""
    p = clamp(lt / u); fr = bg(t, (14, 6, 3)); cx, cy = W / 2, 820
    r0 = 330 * (1 - 0.78 * p ** 1.6) + 18; ph = 2.2 * math.pi * (p * 3.0 + 2.2 * p ** 3.5); inc = 0.42
    # ripples: expanding ellipses, faster as the orbit tightens
    rip = np.zeros((H // 2, W // 2, 3), np.uint8)
    for j in range(9):
        rr = ((lt * (120 + 220 * p) + j * 95) % 860)
        a_ = int(150 * (1 - rr / 860) * (0.5 + 0.5 * p))
        cv2.ellipse(rip, (int(cx / 2), int(cy / 2)), (int(rr / 2), int(rr * inc / 2)), 0, 0, 360, (a_, int(a_ * 0.75), int(a_ * 0.35)), 2, cv2.LINE_AA)
    fr = cv2.add(fr, cv2.resize(cv2.GaussianBlur(rip, (0, 0), 1.5), (W, H)))
    pts = []
    for sgn in (1, -1):
        x = cx + sgn * r0 * math.cos(ph); y = cy + sgn * r0 * inc * math.sin(ph); pts.append((x, y))
    # trails
    tr = np.zeros((H // 2, W // 2, 3), np.uint8)
    for k in range(40):
        q = max(0.0, p - k * 0.006); r_ = 330 * (1 - 0.78 * q ** 1.6) + 18; ph_ = 2.2 * math.pi * (q * 3.0 + 2.2 * q ** 3.5)
        for sgn in (1, -1):
            x = cx + sgn * r_ * math.cos(ph_); y = cy + sgn * r_ * inc * math.sin(ph_); b = int(200 * (1 - k / 40))
            cv2.circle(tr, (int(x * 2), int(y * 2)), 10, (b, int(b * 0.8), int(b * 0.45)), -1, cv2.LINE_AA, shift=2)
    fr = cv2.add(fr, cv2.resize(cv2.GaussianBlur(tr, (0, 0), 2), (W, H)))
    for x, y in pts:
        fr = glow(fr, x, y, 90, (0.55, 0.8, 1.0), 0.55); fr = glow(fr, x, y, 22, (1, 1, 1), 1.0)
    fr = flare(fr, 235, 0.55); fr = dust.draw(fr, t, -30, -10, 0.2)
    def ov(c):
        callout(c, pts[0][0], pts[0][1] - 70, "NÖTRON YILDIZI", ICE, clamp(lt / 0.4) * (1 - clamp((p - 0.7) / 0.2)), 30)
        callout(c, W / 2, 330, "ÖLÜ YILDIZLAR ÇARPIŞIYOR", ICE, clamp((lt - 0.3) / 0.4), 44)
        credit(c, "Illustration (not to scale)")
    return fr, ov
ELEM = [("Au", "79", "ALTIN", GOLD, 0.35), ("Pt", "78", "PLATİN", (0.85, 0.88, 0.95), 0.85)]
def scene_merge(t, lt, u, fi):
    p = clamp(lt / u); s = 1.0 + 0.16 * eio(p)
    fr = warp(ART, s * 0.889, 607, 1080, W / 2, H / 2 - 60, 2 * p)
    fr = cv2.add(fr, sparks(t, W / 2, H / 2 - 60, 220, 950, 1.5, 11, (60, 185, 255), 10, 1.0, L[3]["start"]))
    fr = flare(fr, 235, 0.5)
    if lt < 0.35: fr = cv2.add(fr, np.full_like(fr, int(200 * (1 - lt / 0.35))))    # collision flash
    def ov(c):
        for j, (sym, num, name, col, t0) in enumerate(ELEM):
            a = clamp((lt - t0) / 0.3); sc = back(a)
            if a <= 0: continue
            x = W / 2 - 190 + j * 380; y = 470
            c.save(); c.translate(x, y); c.scale(sc, sc)
            rrect(c, -130, -130, 260, 260, 22); c.set_source_rgba(0.06, 0.04, 0.0, 0.82); c.fill_preserve()
            c.set_source_rgba(*col, 1); c.set_line_width(5); c.stroke()
            text(c, num, -100, -82, 34, col, 1, B, 0, "l"); text(c, sym, 0, 50, 130, col, 1, B, 0); text(c, name, 0, 108, 34, WHITE, 1, B, 0)
            c.restore()
        credit(c, "Artist's impression: ESO/L. Calçada/M. Kornmesser")
    return fr, ov
KN = (560, 640)   # kilonova position in heic1717c
def scene_seen(t, lt, u, fi):
    p = clamp(lt / u); s = 1.36 + 0.42 * eio(p)
    cx = 682 + (KN[0] - 682) * eio(min(1, p * 1.3)); cy = 729 + (KN[1] - 729) * eio(min(1, p * 1.3))
    fr = warp(HUB, s, cx, cy, W / 2, 800)
    kx = W / 2 + (KN[0] - cx) * s; ky = 800 + (KN[1] - cy) * s
    fr = glow(fr, kx, ky, 26, (1.0, 0.85, 0.6), 0.5 + 0.3 * math.sin(t * 6))
    def ov(c):
        a = clamp((lt - 0.5) / 0.4); rr = 46 + 6 * math.sin(t * 4)
        c.set_source_rgba(1, 0.35, 0.3, a); c.set_line_width(6); c.arc(kx, ky, rr, 0, 2 * math.pi); c.stroke()
        c.move_to(kx + rr * 0.7, ky - rr * 0.7); c.line_to(kx + 150, ky - 190); c.stroke()
        callout(c, min(W - 330, kx + 170), ky - 205, "KİLONOVA · 17.08.2017", (1, 0.5, 0.45), a, 36)
        callout(c, W / 2, 360, "GERÇEK FOTOĞRAF · HUBBLE", WHITE, clamp(lt / 0.4), 34)
        credit(c, "Real photo: NASA/ESA Hubble · NGC 4993 (heic1717c)")
    return fr, ov
_GE = {}
def gold_earth(t):
    key = int(t * FPS) // 2
    if key not in _GE:
        _GE.clear(); earth.L = np.array([-0.6, 0.3, 0.75], np.float32) / np.linalg.norm([-0.6, 0.3, 0.75])
        pat = earth.draw(np.zeros((240, 240, 3), np.uint8), t, 120, 120, 100, 15, 40 * t, -10, 0)
        g = cv2.cvtColor(pat, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
        g = np.clip(g * 1.6, 0, 1) ** 0.8
        gold = np.stack([g * 60 + g ** 3 * 150, g * 175 + g ** 3 * 70, g * 255], -1).clip(0, 255).astype(np.uint8)
        _GE[key] = gold
    return _GE[key]
def scene_tenearths(t, lt, u, fi):
    p = clamp(lt / u); fr = bg(t, (4, 8, 14)); fr = glow(fr, W / 2, 820, 520, (1.0, 0.6, 0.2), 0.18)
    ge = gold_earth(t); n_ = min(10, int(lt / (u * 0.6) * 10) + 1)
    pos = []
    for j in range(10):
        row, col_ = divmod(j, 5); x = 150 + col_ * 185; y = 640 + row * 250 + 14 * math.sin(t * 1.5 + j); pos.append((x, y))
    for j in range(n_):
        x, y = pos[j]; a = clamp((lt - j * u * 0.06) / 0.25); sc = 0.78 * back(a)
        if sc <= 0.05: continue
        sz = max(8, int(240 * sc)); pat = cv2.resize(ge, (sz, sz)); x0, y0 = int(x - sz / 2), int(y - sz / 2)
        roi = fr[y0:y0 + sz, x0:x0 + sz]; fr[y0:y0 + sz, x0:x0 + sz] = cv2.max(roi, pat)
        fr = glow(fr, x, y, 110 * sc, (1.0, 0.7, 0.25), 0.22)
    fr = dust.draw(fr, t, -20, -12, 0.25)
    def ov(c):
        text(c, f"× {n_}", W / 2, 470, 150, GOLD, 1, B, 14)
        callout(c, W / 2, 1110, "EN AZ 10 DÜNYA KÜTLESİ", GOLD, clamp((lt - u * 0.62) / 0.3), 40)
        credit(c, "Illustration · Earth map: NASA Blue Marble")
    return fr, ov
def scene_cube(t, lt, u, fi):
    """all gold ever mined: a cube ~22.6 m wide, to scale with a 1.75 m person"""
    p = clamp(lt / u); fr = bg(t, (6, 5, 4))
    # ground glow + city dusk gradient
    fr = glow(fr, W / 2, 1200, 600, (0.35, 0.25, 0.15), 0.35)
    def ov(c):
        m = 17.0 + 3.0 * eio(p)            # pixels per metre (slow push-in)
        gx, gy = W / 2 - 60, 1170           # ground point (front corner)
        side = 22.6 * m; dx, dy = side * 0.866, side * 0.5
        grow = eio(clamp(lt / 1.0)); hgt = side * grow
        # ground line
        c.set_source_rgba(0.5, 0.5, 0.6, 0.4); c.set_line_width(2); c.move_to(60, gy - dy * 0.3 + 2); c.line_to(W - 160, gy - dy * 0.3 + 2); c.stroke()
        # cube faces (left, right, top)
        A = (gx, gy); Lp = (gx - dx, gy - dy); Rp = (gx + dx, gy - dy)
        def face(pts, c0, c1):
            g = cairo.LinearGradient(pts[0][0], pts[0][1], pts[2][0], pts[2][1])
            g.add_color_stop_rgb(0, *c0); g.add_color_stop_rgb(1, *c1); c.move_to(*pts[0])
            for q in pts[1:]: c.line_to(*q)
            c.close_path(); c.set_source(g); c.fill_preserve(); c.set_source_rgba(1, 0.92, 0.6, 0.7); c.set_line_width(2); c.stroke()
        face([A, Lp, (Lp[0], Lp[1] - hgt), (A[0], A[1] - hgt)], (0.55, 0.36, 0.06), (0.85, 0.6, 0.15))
        face([A, Rp, (Rp[0], Rp[1] - hgt), (A[0], A[1] - hgt)], (0.75, 0.52, 0.1), (1.0, 0.8, 0.3))
        face([(A[0], A[1] - hgt), (Lp[0], Lp[1] - hgt), (gx, gy - 2 * dy - hgt), (Rp[0], Rp[1] - hgt)], (1.0, 0.86, 0.45), (1.0, 0.95, 0.7))
        # shine sweep on the right face
        sw = (t * 0.5) % 1.6 - 0.3
        if False and 0 < sw < 1:
            c.set_source_rgba(1, 1, 0.9, 0.25); x1 = A[0] + dx * sw
            c.move_to(x1, A[1] - dy * sw); c.line_to(x1 + 40, A[1] - dy * sw - 20); c.line_to(x1 + 40, A[1] - dy * sw - 20 - hgt); c.line_to(x1, A[1] - dy * sw - hgt); c.close_path(); c.fill()
        # person 1.75 m
        px, py = gx + dx + 60, gy - dy * 0.3; ph = 1.75 * m
        c.set_source_rgba(0.95, 0.95, 1, 0.95); c.arc(px, py - ph + ph * 0.09, ph * 0.09, 0, 2 * math.pi); c.fill()
        c.rectangle(px - ph * 0.09, py - ph * 0.8, ph * 0.18, ph * 0.45); c.fill(); c.rectangle(px - ph * 0.08, py - ph * 0.36, ph * 0.07, ph * 0.36); c.fill(); c.rectangle(px + ph * 0.01, py - ph * 0.36, ph * 0.07, ph * 0.36); c.fill()
        callout(c, px + 10, py - ph - 30, "1,75 m", WHITE, clamp((lt - 1.0) / 0.3), 26)
        # dimension line
        a = clamp((lt - 0.9) / 0.4); c.set_source_rgba(*GOLD, a); c.set_line_width(4)
        c.move_to(Rp[0] + 30, Rp[1]); c.line_to(Rp[0] + 30, Rp[1] - hgt); c.stroke()
        callout(c, W / 2, 360, "≈ 22,6 m", GOLD, a, 70)
        callout(c, W / 2, 470, "224.200 TON · TÜM ZAMANLAR", WHITE, clamp((lt - 1.6) / 0.4), 34)
        credit(c, "Illustration to scale · data: World Gold Council (Q3 2026)")
    return fr, ov
def scene_ring(t, lt, u, fi):
    """push into the ring; gold stardust streams from the Milky Way into it"""
    p = clamp(lt / u); s = 1.0 + 0.55 * eio(p); cx = W / 2 + (RING[0] - W / 2) * 0.6 * eio(p); cy = H * 0.45 + (RING[1] - H * 0.45) * 0.6 * eio(p)
    fr = warp(PERSON, s, cx, cy, W / 2 + (cx - W / 2), H * 0.45 + (cy - H * 0.45))
    rx = W / 2 + (cx - W / 2) + (RING[0] - cx) * s; ry = H * 0.45 + (cy - H * 0.45) + (RING[1] - cy) * s
    lay = np.zeros((H // 2, W // 2, 3), np.uint8); r = np.random.default_rng(17)
    for j in range(90):
        sx, sy = r.uniform(150, 1000), r.uniform(-50, 450); off = r.uniform(0, 1.8)
        q = ((lt + off) % 1.8) / 1.8; e = q ** 1.7
        x = sx + (rx - sx) * e + 60 * math.sin(q * 3 + j) * (1 - e); y = sy + (ry - sy) * e
        b = math.sin(math.pi * q); cv2.circle(lay, (int(x * 2), int(y * 2)), 8, (int(70 * b), int(190 * b), int(255 * b)), -1, cv2.LINE_AA, shift=2)
    fr = cv2.add(fr, cv2.add(cv2.resize(lay, (W, H)), cv2.resize(cv2.GaussianBlur(lay, (0, 0), 3), (W, H))))
    fr = ring_glow(fr, t, rx, ry, s); fr = flare(fr, 240, 0.35)
    def ov(c):
        q = "Yüzüğüne artık farklı bakacak mısın?"; yq = 300
        text(c, q, W / 2 - 30, yq, 42, WHITE, clamp(lt / 0.3), B, 8)
        for (lb, col, x) in (("EVET", MINT, W / 2 - 200), ("HAYIR", RED, W / 2 + 140)):
            rrect(c, x - 130, yq + 30, 260, 92, 22); c.set_source_rgba(0.05, 0.03, 0.0, 0.78); c.fill_preserve(); c.set_source_rgba(*col, 0.9); c.set_line_width(4); c.stroke()
            text(c, lb, x, yq + 95, 52, col, 1, B, 0)
        credit(c, "AI-generated image (fictional person)")
    return fr, ov
SCN = {"open": scene_open, "spiral": scene_spiral, "merge": scene_merge, "seen": scene_seen, "tenearths": scene_tenearths, "cube": scene_cube, "ring": scene_ring}
CAPC = {"open": GOLD, "spiral": ICE, "merge": GOLD, "seen": WHITE, "tenearths": GOLD, "cube": GOLD, "ring": GOLD}
def compose(fi, T=None):
    T = fi / FPS if T is None else T; k, lt, u = line_at(T); ln = L[k]
    fr, ov = SCN[ln["scene"]](T, lt, u, fi)
    if k > 0 and lt < 0.14 and ln["scene"] != "merge": fr = cv2.add(fr, np.full_like(fr, int(60 * (1 - lt / 0.14))))   # silent light-flash cut
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    ov(c); badge(c)
    if k > 0:
        pop = 1 + 0.07 * math.sin(math.pi * clamp(lt / 0.25))
        caps = wrap(c, ln["cap"], 112, 900)
        for j, s in enumerate(caps):
            sz = 112 if len(caps) == 1 else 96; y = 1340 - 58 * (len(caps) - 1) + j * 116
            c.save(); c.translate(W / 2, y); c.scale(pop, pop); text(c, s, 0, 0, sz, CAPC[ln["scene"]] if j == 0 else WHITE, 1, B, 16); c.restore()
    sl = wrap(c, ln["en"], 34, 840, B); lh = 46; hb = lh * len(sl) + 24; y0 = 1450
    wb = max(c.text_extents(s)[4] for s in sl) + 48
    rrect(c, W / 2 - wb / 2, y0, wb, hb, 16); c.set_source_rgba(0, 0, 0, 0.55); c.fill()
    for j, s in enumerate(sl): text(c, s, W / 2, y0 + 12 + lh * (j + 1) - 12, 34, (0.95, 0.94, 0.9), 0.92, B, 0)
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()); al = cv2.merge([255 - a[..., 3]] * 3)
    return finish(cv2.add(cv2.multiply(fr, al, scale=1 / 255), a[..., :3]), fi)
F0 = None
def frame(fi):
    global F0
    f = compose(fi); T = fi / FPS
    if T > TOTAL - 0.45:                              # seamless loop: dissolve into frame 0
        if F0 is None: F0 = compose(0, 0.0)
        a = eio((T - (TOTAL - 0.45)) / 0.45); f = cv2.addWeighted(f, 1 - a, F0, a, 0)
    return f
def controls(fi):
    T = fi / FPS; k, lt, u = line_at(T); sc = L[k]["scene"]; p = clamp(lt / u)
    if sc in ("spiral", "merge"): return dict(scene="bh", close=(0.3 + 0.7 * p) if sc == "spiral" else 1.0 - 0.6 * p, pan=0.0)
    if sc == "seen": return dict(scene="earth", close=0.3 + 0.4 * p, pan=-0.2)
    return dict(scene="earth", close={"open": 0.5, "tenearths": 0.6, "cube": 0.4, "ring": 0.4 + 0.5 * p}[sc], pan=0.3 if sc in ("open", "ring") else 0.0)
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for s in sys.argv[2:]: cv2.imwrite(f"{WORK}/gold_{s}.jpg", frame(int(float(s) * FPS)))
    elif sys.argv[1] == "controls":
        json.dump({"fps": FPS, "total": TOTAL, "frames": [controls(i) for i in range(NF)]}, open(sys.argv[2], "w"))
    else:
        a, b = int(sys.argv[3]), int(sys.argv[4])
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-b:v", "9M", "-maxrate", "12M", "-bufsize", "18M", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for fi in range(a, min(b, NF)): p.stdin.write(frame(fi).tobytes())
        p.stdin.close(); p.wait(); print("done", a, b)
