"""PILOT (not for the Space channel): silent stylized 'build from scratch' time-lapse — a little builder character turns an empty
floating-island clearing into a log cabin. Own isometric 3D engine in cairo (faces sorted by view depth, sun-lit), slow camera orbit,
day/night time-lapse, particles, and a fast 'rewind' at the end so the Short loops seamlessly. No speech, no words except a day counter.
  python3 render.py stills 0 5 12 ...   |   python3 render.py video out.mp4 a b   |   python3 render.py events events.json"""
import math, sys, json, subprocess, numpy as np, cv2, cairocffi as cairo
W, H, FPS = 1080, 1920, 30; TOTAL = 40.0; NF = int(TOTAL * FPS)
S = 68.0; CX, CY = W / 2, 1040.0
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def eback(x):  # ease-out with a tiny settle
    x = clamp(x); return 1 - (1 - x) ** 3
def mix(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(len(a)))
RNG = np.random.default_rng(12)
# ------------------------------------------------------------------ build timeline (build-time seconds)
FOOT_X, FOOT_Y = 2.5, 2.0; LOG_H = 0.32; Z0 = 0.35; NL = 8
def build_time(t):
    if t <= 36.0: return t
    if t <= 38.8: return 36.0
    return 36.0 * (1 - eio((t - 38.8) / 1.2))
EV = []          # (time, kind) for the sound design
TREES_CUT = [(-1.2, 0.6, 1.2), (1.4, -0.8, 2.4), (0.2, 1.4, 3.6)]       # x, y, chop time
TREES = [(-5.6, -4.8), (-4.6, -5.9), (-6.0, 1.5), (-5.4, 4.2), (5.8, -5.2), (4.2, -6.0), (6.0, -1.8), (-2.4, -5.8), (1.0, -6.1), (-6.2, -1.6)]
STONES = []
for i in range(16):
    u = i / 16; per = 2 * (2 * FOOT_X + 2 * FOOT_Y); d = u * per
    if d < 2 * FOOT_X: x, y = -FOOT_X + d, FOOT_Y
    elif d < 2 * FOOT_X + 2 * FOOT_Y: x, y = FOOT_X, FOOT_Y - (d - 2 * FOOT_X)
    elif d < 4 * FOOT_X + 2 * FOOT_Y: x, y = FOOT_X - (d - 2 * FOOT_X - 2 * FOOT_Y), -FOOT_Y
    else: x, y = -FOOT_X, -FOOT_Y + (d - 4 * FOOT_X - 2 * FOOT_Y)
    STONES.append((x, y, 6.0 + i * 0.18)); EV.append((6.0 + i * 0.18 + 0.15, "stone"))
LOGS = []        # (axis, x0, x1, fixed, z, t, color)
k = 0
for L in range(NL):
    z = Z0 + L * LOG_H
    for side in range(4):
        tt = 9.0 + k * (11.0 / (NL * 4)); k += 1
        col = mix((0.55, 0.35, 0.18), (0.68, 0.45, 0.24), RNG.random())
        if side == 0:      # front wall y=+FOOT_Y with door gap
            segs = [(-FOOT_X - 0.25, -0.55), (0.55, FOOT_X + 0.25)] if L < 6 else [(-FOOT_X - 0.25, FOOT_X + 0.25)]
            for a, b in segs: LOGS.append(("x", a, b, FOOT_Y, z, tt, col))
        elif side == 1:    # right wall x=+FOOT_X with window gap
            segs = [(-FOOT_Y + 0.15, -0.6), (0.6, FOOT_Y - 0.15)] if 2 <= L <= 4 else [(-FOOT_Y + 0.15, FOOT_Y - 0.15)]
            for a, b in segs: LOGS.append(("y", a, b, FOOT_X, z, tt, col))
        elif side == 2: LOGS.append(("x", -FOOT_X - 0.25, FOOT_X + 0.25, -FOOT_Y, z, tt, col))
        else: LOGS.append(("y", -FOOT_Y + 0.15, FOOT_Y - 0.15, -FOOT_X, z, tt, col))
        EV.append((tt + 0.28, "log"))
ZTOP = Z0 + NL * LOG_H; RIDGE = ZTOP + 1.55
ROOF = [(s, j, 21.5 + (j * 2 + (0 if s > 0 else 1)) * 0.28) for j in range(8) for s in (1, -1)]
for s, j, tt in ROOF: EV += [(tt + 0.2, "hammer"), (tt + 0.36, "hammer")]
CHIM = [(26.0 + i * 0.17) for i in range(12)]
for tt in CHIM: EV.append((tt + 0.12, "stone"))
EV += [(28.2, "door"), (28.9, "hammer"), (29.1, "hammer")]
FENCE = [(-6.0 + i * 1.33, 5.6, 29.6 + i * 0.22) for i in range(8)] + [(5.6, 4.3 - i * 1.4, 31.4 + i * 0.22) for i in range(4)]
for x, y, tt in FENCE: EV.append((tt + 0.15, "hammer"))
EV += [(1.2 + j * 1.2 + q * 0.22, "chop") for j in range(3) for q in range(3)] + [(1.2 + j * 1.2 + 0.95, "fall") for j in range(3)]
EV += [(33.2, "fire")]
PATH = [(0.0 + 0.15 * math.sin(i), 2.7 + i * 0.6) for i in range(6)]
# ------------------------------------------------------------------ geometry
class Scene:
    def __init__(self, ang, sun, tint):
        self.ang = ang; self.c, self.s = math.cos(ang), math.sin(ang); self.sun = sun; self.tint = tint
        self.faces = []; self.flat = []
    def P(self, x, y, z):
        xr = x * self.c - y * self.s; yr = x * self.s + y * self.c
        return CX + (xr - yr) * 0.866 * S, CY + (xr + yr) * 0.5 * S - z * S, xr + yr + z
    def N(self, n):
        return (n[0] * self.c - n[1] * self.s, n[0] * self.s + n[1] * self.c, n[2])
    def poly(self, pts, col, n, glow=0.0, layer=None, alpha=1.0, two=False):
        nr = self.N(n); vis = nr[0] + nr[1] + nr[2]
        if vis <= 0 and not two: return
        if vis <= 0: n = (-n[0], -n[1], -n[2])
        lam = max(0.0, n[0] * self.sun[0] + n[1] * self.sun[1] + n[2] * self.sun[2])
        sh = 0.42 + 0.68 * lam
        c = tuple(min(1, col[i] * sh * self.tint[i] + glow * (1.0, 0.75, 0.35)[i]) for i in range(3))
        pp = [self.P(*p) for p in pts]; d = sum(p[2] for p in pp) / len(pp)
        (self.flat if layer is not None else self.faces).append((layer if layer is not None else d, [(p[0], p[1]) for p in pp], c, alpha))
    def box(self, x0, y0, z0, x1, y1, z1, col, endcol=None, glow=0.0, axis=None):
        ec = endcol or col
        cx_ = col if axis != "x" else ec; cy_ = col if axis != "y" else ec
        self.poly([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], tuple(min(1, v * 1.08) for v in col), (0, 0, 1), glow)
        self.poly([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], cx_, (1, 0, 0), glow)
        self.poly([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], cx_, (-1, 0, 0), glow)
        self.poly([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], cy_, (0, 1, 0), glow)
        self.poly([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], cy_, (0, -1, 0), glow)
    def pyramid(self, x, y, z, r, h, col, rot=0.0, tilt=0.0, tx=1.0):
        bs = [(x + r * math.cos(rot + q * math.pi / 2), y + r * math.sin(rot + q * math.pi / 2), z) for q in range(4)]
        ap = (x, y, z + h); pts = bs + [ap]
        if tilt: pts = [self.tilted(p, x, y, tilt, tx) for p in pts]
        bs, ap = pts[:4], pts[4]
        for q in range(4):
            a, b = bs[q], bs[(q + 1) % 4]
            n = np.cross(np.subtract(b, a), np.subtract(ap, a)); n = n / (np.linalg.norm(n) + 1e-9)
            self.poly([a, b, ap], col, tuple(n))
    def tilted(self, p, bx, by, tilt, tx):  # rotate around a horizontal axis through the base (tree falling)
        x, y, z = p[0] - bx, p[1] - by, p[2]; c, s = math.cos(tilt), math.sin(tilt)
        return (bx + x * c + z * s * tx, by + y, x * -s * tx + z * c) if True else p
def tree(sc, x, y, scale=1.0, tilt=0.0):
    tr = (0.40, 0.26, 0.15); g1 = (0.16, 0.45, 0.24); g2 = (0.20, 0.55, 0.28)
    if tilt == 0:
        sc.box(x - 0.15 * scale, y - 0.15 * scale, 0, x + 0.15 * scale, y + 0.15 * scale, 0.9 * scale, tr)
    else:
        pts = [(x - 0.15, y - 0.15, 0), (x + 0.15, y + 0.15, 0.9)]
        p1 = sc.tilted((x, y, 0.9 * scale), x, y, tilt, 1.0)
        sc.box(min(x, p1[0]) - 0.15, y - 0.15, 0, max(x, p1[0]) + 0.15, y + 0.15, max(0.3, p1[2]), tr)
    for j, (z, r, h) in enumerate(((0.7, 1.05, 1.4), (1.5, 0.85, 1.25), (2.2, 0.6, 1.1))):
        sc.pyramid(x, y, z * scale, r * scale, h * scale, g1 if j % 2 == 0 else g2, rot=0.4 + j * 0.3, tilt=tilt)
# ------------------------------------------------------------------ character "Usta" (yellow beanie, red scarf, blue overalls)
def usta(sc, x, y, t, mode="walk", face=0.0):
    return usta_s(_Scaled(sc, x, y, 1.45), x, y, t, mode)
class _Scaled:
    def __init__(self, sc, x, y, k): self.sc, self.x, self.y, self.k = sc, x, y, k
    def box(self, x0, y0, z0, x1, y1, z1, col, *a, **kw):
        f = lambda v, o: o + (v - o) * self.k
        self.sc.box(f(x0, self.x), f(y0, self.y), z0 * self.k, f(x1, self.x), f(y1, self.y), z1 * self.k, col, *a, **kw)
def usta_s(sc, x, y, t, mode="walk"):
    bob = abs(math.sin(t * 9)) * 0.06 if mode == "walk" else 0.0
    sw = math.sin(t * 9) * 0.12 if mode == "walk" else 0.0
    if mode == "sit":
        sc.box(x - 0.22, y - 0.16, 0.0, x + 0.22, y + 0.16, 0.38, (0.25, 0.35, 0.6))            # sitting legs/log
        z0 = 0.38
    else:
        sc.box(x - 0.2, y - 0.08 + sw, 0, x - 0.04, y + 0.08 + sw, 0.55, (0.2, 0.28, 0.5))
        sc.box(x + 0.04, y - 0.08 - sw, 0, x + 0.2, y + 0.08 - sw, 0.55, (0.2, 0.28, 0.5)); z0 = 0.55
    z0 += bob
    sc.box(x - 0.24, y - 0.15, z0, x + 0.24, y + 0.15, z0 + 0.6, (0.25, 0.42, 0.78))              # overalls
    sc.box(x - 0.26, y - 0.17, z0 + 0.5, x + 0.26, y + 0.17, z0 + 0.62, (0.85, 0.2, 0.18))          # scarf
    sc.box(x - 0.18, y - 0.16, z0 + 0.62, x + 0.18, y + 0.16, z0 + 0.95, (0.96, 0.78, 0.62))        # head
    sc.box(x - 0.2, y - 0.18, z0 + 0.9, x + 0.2, y + 0.18, z0 + 1.08, (1.0, 0.8, 0.15))             # beanie
    sc.box(x - 0.06, y - 0.06, z0 + 1.08, x + 0.06, y + 0.06, z0 + 1.16, (1.0, 0.92, 0.5))          # pom-pom
    if mode == "work":                                                                              # hammer arm
        a = 0.6 + 0.6 * math.sin(t * 14)
        hx, hz = x + 0.32 + 0.25 * math.cos(a), z0 + 0.5 + 0.35 * math.sin(a)
        sc.box(x + 0.24, y - 0.05, z0 + 0.35, hx, y + 0.05, hz, (0.25, 0.42, 0.78))
        sc.box(hx - 0.08, y - 0.08, hz, hx + 0.08, y + 0.08, hz + 0.12, (0.5, 0.5, 0.55))
def usta_pos(bt):
    """where the builder is and what he does at build-time bt"""
    keys = [(0.0, (3.6, 3.4), "walk"), (1.0, (-0.4, 0.9), "work"), (2.2, (2.1, -0.6), "work"), (3.4, (0.9, 1.8), "work"),
            (4.6, (4.0, 3.0), "walk"), (6.0, (-2.9, 2.6), "work"), (7.5, (3.0, 2.5), "work"), (9.0, (3.0, -2.6), "work"),
            (11.0, (0.0, 3.1), "work"), (14.0, (3.5, 0.6), "work"), (17.0, (-3.4, -2.6), "work"), (20.0, (3.6, 2.8), "work"),
            (24.0, (-3.6, 2.9), "work"), (26.0, (-3.0, -3.0), "work"), (28.0, (0.2, 3.0), "work"), (29.5, (-5.0, 4.8), "work"),
            (31.4, (4.8, 3.4), "work"), (33.0, (2.6, 4.2), "sit")]
    for (ta, pa, ma), (tb, pb, mb) in zip(keys, keys[1:]):
        if bt < tb:
            u = (bt - ta) / (tb - ta)
            if u < 0.75: return pa, ma
            v = eio((u - 0.75) / 0.25); return (pa[0] + (pb[0] - pa[0]) * v, pa[1] + (pb[1] - pa[1]) * v), "walk"
    return keys[-1][1], keys[-1][2]
# ------------------------------------------------------------------ sky / light (time-lapse days, then night)
SKY = {"night": ((0.03, 0.04, 0.12), (0.08, 0.10, 0.25)), "dawn": ((0.98, 0.62, 0.45), (0.45, 0.55, 0.85)),
       "day": ((0.62, 0.84, 0.98), (0.30, 0.58, 0.92)), "dusk": ((1.0, 0.55, 0.35), (0.35, 0.30, 0.62))}
def daylight(bt):
    """returns (sky_lo, sky_hi, sun_vec, tint, night 0..1, sun_screen_u)"""
    D = 8.0
    if bt < 32.0: u = (bt % D) / D
    else: u = 0.82 + 0.18 * clamp((bt - 32.0) / 2.0) * 0.999
    if bt >= 34.0: u = 0.999
    build = bt < 32.0
    el = math.sin(math.pi * clamp(u / 0.82))
    if u < 0.82:
        if u < 0.12: a, b, v = "dawn", "day", u / 0.12
        elif u < 0.68: a, b, v = "day", "day", 0
        else: a, b, v = "day", "dusk", (u - 0.68) / 0.14
        night = 0.0
    else:
        a, b, v = "dusk", "night", clamp((u - 0.82) / 0.08) * (0.55 if build else 1.0); night = v
    lo = mix(SKY[a][0], SKY[b][0], eio(v)); hi = mix(SKY[a][1], SKY[b][1], eio(v))
    az = math.pi * clamp(u / 0.82)
    sun = np.array([math.cos(az) * 0.8, -0.35, 0.25 + el]); sun = sun / np.linalg.norm(sun)
    warm = 1 - el
    tint = mix((1.0, 0.97, 0.92), (1.08, 0.82, 0.66), warm * 0.8)
    tint = mix(tint, (0.38, 0.45, 0.75), night)
    return lo, hi, sun, tint, night, clamp(u / 0.82)
# ------------------------------------------------------------------ frame
STARS = [(RNG.uniform(0, W), RNG.uniform(0, 1250), RNG.uniform(0.5, 2.2), RNG.uniform(0, 6.28)) for _ in range(260)]
CLOUDS = [(RNG.uniform(-200, W + 200), RNG.uniform(470, 640), RNG.uniform(60, 110), RNG.uniform(8, 18)) for _ in range(5)]
MOUNT = [[(x, 1250 - 160 * abs(math.sin(x * 0.004 + s)) - 70 * math.sin(x * 0.013 + 2 * s)) for x in range(-20, W + 40, 40)] for s in (0.5, 1.9)]
def frame(fi, T=None):
    t = fi / FPS if T is None else T; bt = build_time(t)
    ang = 0.30 * math.sin(2 * math.pi * t / TOTAL)
    lo, hi, sun, tint, night, su = daylight(bt)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *hi); g.add_color_stop_rgb(0.62, *lo); g.add_color_stop_rgb(1, *mix(lo, (0, 0, 0), 0.35))
    c.set_source(g); c.paint()
    if night > 0:
        for x, y, r, ph in STARS:
            c.set_source_rgba(1, 1, 0.95, night * (0.5 + 0.5 * math.sin(t * 2 + ph))); c.arc(x, y, r, 0, 6.283); c.fill()
    # sun / moon disc moving across the sky
    if night < 0.6:
        sx = 120 + su * (W - 240); sy = 820 - 560 * math.sin(math.pi * su)
        rg = cairo.RadialGradient(sx, sy, 0, sx, sy, 160); rg.add_color_stop_rgba(0, 1, 0.95, 0.75, 0.9 * (1 - night)); rg.add_color_stop_rgba(1, 1, 0.9, 0.6, 0)
        c.set_source(rg); c.arc(sx, sy, 160, 0, 6.283); c.fill(); c.set_source_rgba(1, 0.97, 0.85, 1 - night); c.arc(sx, sy, 46, 0, 6.283); c.fill()
    else:
        c.set_source_rgba(0.95, 0.95, 1.0, night); c.arc(840, 380, 40, 0, 6.283); c.fill()
        c.set_source_rgb(*hi); c.arc(858, 370, 36, 0, 6.283); c.fill()
    for j, m in enumerate(MOUNT):        # distant hills
        col = mix(mix(lo, hi, 0.5), (0.1, 0.15, 0.25), 0.35 + 0.2 * j); c.move_to(-20, H)
        for x, y in m: c.line_to(x, y + 90 * j)
        c.line_to(W + 40, H); c.close_path(); c.set_source_rgba(*mix(col, (0.02, 0.03, 0.08), night * 0.7), 0.85); c.fill()
    for x, y, r, sp in CLOUDS:
        xx = (x + t * sp * 4) % (W + 400) - 200; c.new_path()
        for q in range(4): c.new_sub_path(); c.arc(xx + q * r * 0.6, y + (q % 2) * 14, r * (0.55 + 0.15 * (q % 2)), 0, 6.283)
        c.set_fill_rule(cairo.FILL_RULE_WINDING); c.set_source_rgba(*mix((1, 1, 1), lo, 0.2 + 0.6 * night), 0.5 - 0.3 * night); c.fill()
    sc = Scene(ang, sun, tint)
    # island (layer 0)
    E = 7.0
    sc.poly([(-E, -E, 0), (E, -E, 0), (E, E, 0), (-E, E, 0)], (0.36, 0.66, 0.30), (0, 0, 1), layer=0)
    for (n, pts, col) in (((1, 0, 0), [(E, -E, -0.3), (E, E, -0.3), (E, E, 0), (E, -E, 0)], (0.33, 0.6, 0.27)),
                          ((0, 1, 0), [(-E, E, -0.3), (E, E, -0.3), (E, E, 0), (-E, E, 0)], (0.33, 0.6, 0.27)),
                          ((-1, 0, 0), [(-E, -E, -0.3), (-E, E, -0.3), (-E, E, 0), (-E, -E, 0)], (0.33, 0.6, 0.27)),
                          ((0, -1, 0), [(-E, -E, -0.3), (E, -E, -0.3), (E, -E, 0), (-E, -E, 0)], (0.33, 0.6, 0.27))):
        sc.poly(pts, col, n, layer=0.2)
        dp = [(p[0], p[1], -0.3 if p[2] == 0 else -2.2) for p in pts]
        sc.poly(dp, (0.45, 0.30, 0.18), n, layer=0.1)
        sp_ = [(p[0], p[1], -2.2 if p[2] == 0 else -2.9) for p in pts]
        sc.poly(sp_, (0.42, 0.42, 0.46), n, layer=0.05)
    # clearing + blueprint + path (flat layer)
    cl = eio((bt - 5.0) / 1.0)
    if cl > 0:
        m = 0.6
        sc.poly([(-FOOT_X - m, -FOOT_Y - m, 0.01), (FOOT_X + m, -FOOT_Y - m, 0.01), (FOOT_X + m, FOOT_Y + m, 0.01), (-FOOT_X - m, FOOT_Y + m, 0.01)],
                mix((0.36, 0.66, 0.30), (0.62, 0.48, 0.30), cl), (0, 0, 1), layer=1)
    for i, (px, py) in enumerate(PATH):
        a = clamp((bt - 30.0 - i * 0.2) / 0.3)
        if a > 0: sc.poly([(px - 0.3, py - 0.2, 0.02), (px + 0.3, py - 0.2, 0.02), (px + 0.3, py + 0.2, 0.02), (px - 0.3, py + 0.2, 0.02)], (0.7, 0.7, 0.72), (0, 0, 1), layer=2, alpha=a)
    # trees
    for x, y in TREES: tree(sc, x, y, 1.0)
    for x, y, tc in TREES_CUT:
        if bt < tc: tree(sc, x, y, 1.0)
        elif bt < tc + 0.9: tree(sc, x, y, 1.0, tilt=1.45 * eio((bt - tc) / 0.9) ** 2)
        elif bt < tc + 1.4:
            a = 1 - (bt - tc - 0.9) / 0.5; sc.box(x - 0.15, y - 0.15, 0, x + 0.15, y + 0.15, 0.25 * a + 0.01, (0.40, 0.26, 0.15))
    # log pile grows with chopped trees, shrinks as walls rise
    pile = sum(1 for _, _, tc in TREES_CUT if bt > tc + 1.0) * 3
    used = sum(1 for lg in LOGS if bt > lg[5])
    left = max(0, pile + 6 - used // 3) if bt > 2.2 else 0
    for i in range(min(left, 9)):
        r, q = divmod(i, 3); sc.box(4.2 + q * 0.34 - r * 0.17, 2.4, 0.3 * r, 4.5 + q * 0.34 - r * 0.17, 4.2, 0.3 * r + 0.3, (0.58, 0.38, 0.2), (0.85, 0.68, 0.45), axis="y")
    # foundation stones
    for x, y, ts in STONES:
        a = eback((bt - ts) / 0.25)
        if a > 0: sc.box(x - 0.32, y - 0.32, 0, x + 0.32, y + 0.32, Z0 * a, (0.6, 0.6, 0.63))
    # logs (slide down into place)
    for ax, a0, a1, fx, z, ts, col in LOGS:
        u = (bt - ts) / 0.3
        if u <= 0: continue
        zz = z + 1.6 * (1 - eback(u)); end = (0.86, 0.68, 0.45)
        if ax == "x": sc.box(a0, fx - 0.16, zz, a1, fx + 0.16, zz + LOG_H - 0.02, col, end, axis="x")
        else: sc.box(fx - 0.16, a0, zz, fx + 0.16, a1, zz + LOG_H - 0.02, col, end, axis="y")
    # gables
    ga = eio((bt - 20.0) / 1.4)
    if ga > 0:
        for xg in (-FOOT_X, FOOT_X):
            top = ZTOP + (RIDGE - ZTOP) * ga
            sc.poly([(xg, -FOOT_Y, ZTOP), (xg, FOOT_Y, ZTOP), (xg, 0, top)], (0.62, 0.42, 0.22), (1 if xg > 0 else -1, 0, 0))
    # roof planks
    for s_, j, ts in ROOF:
        u = eback((bt - ts) / 0.3)
        if u <= 0: continue
        x0 = -FOOT_X - 0.5 + j * (2 * FOOT_X + 1.0) / 8; x1 = x0 + (2 * FOOT_X + 1.0) / 8 - 0.02
        ye, ze, yr, zr = s_ * (FOOT_Y + 0.5), ZTOP - 0.3, 0.0, RIDGE + 0.05
        lift = 1.2 * (1 - u)
        n = (0, s_ * 0.6, 0.8); col = mix((0.62, 0.24, 0.18), (0.72, 0.30, 0.22), (j % 3) / 3)
        sc.poly([(x0, ye, ze + lift), (x1, ye, ze + lift), (x1, yr, zr + lift), (x0, yr, zr + lift)], col, n)
        sc.poly([(x0, ye, ze - 0.12 + lift), (x1, ye, ze - 0.12 + lift), (x1, ye, ze + lift), (x0, ye, ze + lift)], (0.45, 0.18, 0.12), (0, s_, 0))
    # chimney
    for i, ts in enumerate(CHIM):
        a = eback((bt - ts) / 0.2)
        if a > 0:
            z = i * 0.45; sc.box(-1.9, -1.3, z, -1.2, -0.6, z + 0.45 * a, (0.55, 0.53, 0.55) if i % 2 else (0.62, 0.6, 0.62))
    # door + window (glow at night)
    if bt > 28.0:
        a = eback((bt - 28.0) / 0.3)
        sc.box(-0.5, FOOT_Y - 0.1, Z0, 0.5, FOOT_Y + 0.05, Z0 + 1.9 * a, (0.42, 0.25, 0.12))
    if bt > 28.7:
        gw = night * (0.85 + 0.15 * math.sin(t * 7))
        sc.box(FOOT_X - 0.08, -0.6, Z0 + 2 * LOG_H, FOOT_X + 0.12, 0.6, Z0 + 5 * LOG_H, (0.55, 0.75, 0.85), glow=gw)
    # fence + lantern + flowers
    for x, y, ts in FENCE:
        a = eback((bt - ts) / 0.2)
        if a > 0: sc.box(x - 0.09, y - 0.09, 0, x + 0.09, y + 0.09, 0.8 * a, (0.6, 0.42, 0.25))
    if bt > 32.2:
        sc.box(-6.0, 5.55, 0.55, 5.65, 5.65, 0.65, (0.6, 0.42, 0.25)); sc.box(5.55, -0.0, 0.55, 5.65, 5.65, 0.65, (0.6, 0.42, 0.25))
    if bt > 32.5:
        sc.box(1.4, 2.9, 0, 1.5, 3.0, 1.4, (0.25, 0.25, 0.28)); sc.box(1.3, 2.8, 1.4, 1.6, 3.1, 1.7, (1, 0.85, 0.5), glow=night)
    # campfire at night
    fire = clamp((bt - 33.0) / 0.6)
    if fire > 0:
        for q in range(5):
            a_ = q * 1.256; sc.box(3.4 + 0.45 * math.cos(a_) - 0.1, 4.6 + 0.45 * math.sin(a_) - 0.1, 0, 3.4 + 0.45 * math.cos(a_) + 0.1, 4.6 + 0.45 * math.sin(a_) + 0.1, 0.15, (0.5, 0.5, 0.52))
        for q in range(3):
            h = (0.55 + 0.25 * math.sin(t * 11 + q * 2)) * fire
            sc.pyramid(3.4 + 0.12 * math.cos(q * 2.1), 4.6 + 0.12 * math.sin(q * 2.1), 0.05, 0.18, h, (1.0, 0.55 + 0.2 * q, 0.1), rot=q)
    pos, mode = usta_pos(bt)
    usta(sc, pos[0], pos[1], t, mode)
    # draw: flat layers first, then depth-sorted faces
    for _, pts, col, a in sorted(sc.flat, key=lambda f: f[0]) + sorted(sc.faces, key=lambda f: f[0]):
        c.move_to(*pts[0])
        for p in pts[1:]: c.line_to(*p)
        c.close_path(); c.set_source_rgba(*col, a); c.fill_preserve(); c.set_source_rgba(*mix(col, (0, 0, 0), 0.25), 0.5 * a); c.set_line_width(1.0); c.stroke()
    # warm light pools, smoke, fireflies
    if night > 0:
        for (wx, wy, wz, r, k_) in ((FOOT_X, 0, Z0 + 3.5 * LOG_H, 260, 0.35), (3.4, 4.6, 0.3, 300 * fire, 0.45), (1.45, 2.95, 1.55, 170, 0.35)):
            if r <= 0: continue
            px, py, _ = sc.P(wx, wy, wz); rg = cairo.RadialGradient(px, py, 0, px, py, r)
            rg.add_color_stop_rgba(0, 1, 0.75, 0.35, k_ * night * (0.9 + 0.1 * math.sin(t * 9))); rg.add_color_stop_rgba(1, 1, 0.6, 0.2, 0)
            c.set_source(rg); c.arc(px, py, r, 0, 6.283); c.fill()
        for q in range(14):
            fx = (q * 97 % 13) - 6.5 + 0.6 * math.sin(t * 0.9 + q); fy = (q * 53 % 13) - 6.5 + 0.6 * math.cos(t * 0.7 + q)
            px, py, _ = sc.P(fx, fy, 0.8 + 0.4 * math.sin(t * 1.3 + q)); c.set_source_rgba(1, 0.95, 0.5, night * (0.5 + 0.5 * math.sin(t * 4 + q)))
            c.arc(px, py, 3.5, 0, 6.283); c.fill()
    if bt > 31.0:
        px, py, _ = sc.P(-1.55, -0.95, CHIM and 12 * 0.45)
        for q in range(9):
            age = ((t * 0.5 + q / 9) % 1.0)
            c.set_source_rgba(0.9, 0.9, 0.92, 0.45 * (1 - age) * clamp((bt - 31) / 1)); c.arc(px + 40 * age + 10 * math.sin(q + t), py - 260 * age, 10 + 34 * age, 0, 6.283); c.fill()
    # chips when a log lands
    for ax, a0, a1, fx, z, ts, col in LOGS:
        u = (bt - ts - 0.28) / 0.35
        if 0 < u < 1:
            mx_ = (a0 + a1) / 2; wx, wy = (mx_, fx) if ax == "x" else (fx, mx_); px, py, _ = sc.P(wx, wy, z)
            for q in range(8):
                aa = q * 0.785 + ts; d = 60 * u
                c.set_source_rgba(0.95, 0.85, 0.6, 1 - u); c.arc(px + math.cos(aa) * d, py - 30 * u + math.sin(aa) * d * 0.5 + 40 * u * u, 4, 0, 6.283); c.fill()
    # HUD: day counter (language-neutral) + blueprint hint at the start
    day = 1 + int(round(39 * clamp(bt / 34.0)))
    c.select_font_face("Montserrat", 0, 1); c.set_font_size(104); s = f"DAY {day}"; tw = c.text_extents(s)[4]
    c.move_to(W / 2 - tw / 2, 300); c.text_path(s); c.set_source_rgba(0, 0, 0, 0.55); c.set_line_width(12); c.stroke()
    c.move_to(W / 2 - tw / 2, 300); c.set_source_rgb(1, 0.93, 0.75); c.show_text(s)
    bw = 520; c.set_source_rgba(0, 0, 0, 0.35); c.rectangle(W / 2 - bw / 2, 335, bw, 14); c.fill()
    c.set_source_rgb(1.0, 0.8, 0.2); c.rectangle(W / 2 - bw / 2, 335, bw * clamp(bt / 34.0), 14); c.fill()
    bp = 1 - eio((bt - 4.6) / 0.8)
    if bp > 0:     # dashed blueprint of the cabin on frame 0
        c.set_source_rgba(1, 1, 1, 0.85 * bp); c.set_line_width(5); c.set_dash([18, 12], -t * 40)
        for z in (0.0, ZTOP):
            pts = [sc.P(-FOOT_X, -FOOT_Y, z), sc.P(FOOT_X, -FOOT_Y, z), sc.P(FOOT_X, FOOT_Y, z), sc.P(-FOOT_X, FOOT_Y, z)]
            c.move_to(*pts[0][:2]); [c.line_to(*p[:2]) for p in pts[1:]]; c.close_path(); c.stroke()
        for x_, y_ in ((-FOOT_X, -FOOT_Y), (FOOT_X, -FOOT_Y), (FOOT_X, FOOT_Y), (-FOOT_X, FOOT_Y)):
            a, b = sc.P(x_, y_, 0), sc.P(x_, y_, ZTOP); c.move_to(*a[:2]); c.line_to(*b[:2]); c.stroke()
        for xg in (-FOOT_X, FOOT_X):
            a, b, d = sc.P(xg, -FOOT_Y, ZTOP), sc.P(xg, 0, RIDGE), sc.P(xg, FOOT_Y, ZTOP); c.move_to(*a[:2]); c.line_to(*b[:2]); c.line_to(*d[:2]); c.stroke()
        a, b = sc.P(-FOOT_X, 0, RIDGE), sc.P(FOOT_X, 0, RIDGE); c.move_to(*a[:2]); c.line_to(*b[:2]); c.stroke(); c.set_dash([])
    img = np.ndarray((H, W, 4), np.uint8, surf.get_data())[..., :3].copy()
    return img
_V = None
def finish(img, fi):
    global _V
    if _V is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
        _V = (cv2.merge([(255 * (1 - 0.35 * np.clip(r2 - 0.35, 0, 1.6) / 1.6)).astype(np.uint8)] * 3),
              [cv2.resize(cv2.merge([((np.random.default_rng(k).standard_normal((H // 2, W // 2)) * 6) + 128).clip(0, 255).astype(np.uint8)] * 3), (W, H), interpolation=cv2.INTER_NEAREST) for k in range(6)])
    v, gr = _V
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA); bl = cv2.GaussianBlur(small, (0, 0), 6)
    g_ = cv2.cvtColor(bl, cv2.COLOR_BGR2GRAY); m_ = (g_ > 215).astype(np.uint8)[..., None]
    bl = cv2.resize(bl * m_, (W, H))
    img = cv2.addWeighted(img, 1, bl, 0.30, 0)                       # soft bloom on bright bits (fire, windows, sun)
    img = cv2.multiply(img, v, scale=1 / 255)
    return cv2.addWeighted(img, 1, gr[fi % 6], 0.10, -0.10 * 128)
def full(fi): return finish(frame(fi), fi)
if __name__ == "__main__":
    if sys.argv[1] == "stills":
        for s in sys.argv[2:]: cv2.imwrite(f"/tmp/claude-0/work/bp_{s}.jpg", full(int(float(s) * FPS)))
    elif sys.argv[1] == "events":
        ev = sorted(EV); json.dump({"total": TOTAL, "events": ev}, open(sys.argv[2], "w"))
    else:
        a, b = int(sys.argv[3]), int(sys.argv[4])
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-b:v", "8M", "-maxrate", "11M", "-bufsize", "16M", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for fi in range(a, min(b, NF)): p.stdin.write(full(fi).tobytes())
        p.stdin.close(); p.wait(); print("done", a, b)
