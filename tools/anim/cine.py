"""CINEMATIC camera toolkit (Ayhan 2026-12-30: "sadece dönen değil — içini göster, sinematik yakınlaştırma, kamera açısı,
profesyonel belgesel gibi"). Everything is a real 3D view that can change every frame:

  bh = CineBlackHole(W, H, rs=0.75)                 # rs = internal render scale (upscaled to W,H)
  img = bh.frame(t, incl=0.3, roll=-5, r0=0.2*H, cx=W/2, cy=H/2, pull=True)   # camera rises/dives/flies in
  g = Globe("jupiter")                              # or "earth" (clouds + city lights), "moon"
  img = g.draw(bg, t, cx, cy, R, lat0, lon0, roll, cut=0..1, layers=[(r_frac, (b,g,r)), ...])
        # lat0/lon0 = point facing the camera (fly to the Great Red Spot / Türkiye), R = zoom (can exceed the screen),
        # cut = animated cutaway wedge showing the interior layers
  K = Keys([(0, dict(R=400, lat0=0)), (6, dict(R=2600, lat0=-21))]); p = K(t)   # eased keyframes for every parameter
  FX: dust (foreground bokeh parallax), flare (anamorphic streaks), finish (grade, vignette, grain), letterbox, mblur
Coordinates: Jupiter texture lon of the Great Red Spot ≈ -47.4°, lat ≈ -21°; Türkiye ≈ lat 39, lon 35."""
import math, numpy as np, cv2
from space_anim import Starfield, TEX
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def ease3(x): x = clamp(x); return x * x * (3 - 2 * x)

class Keys:
    """eased keyframe interpolation: Keys([(t0, {..}), (t1, {..}), ...])(t) -> dict"""
    def __init__(self, ks, ease=eio): self.ks = ks; self.ease = ease
    def __call__(self, t):
        ks = self.ks
        if t <= ks[0][0]: return dict(ks[0][1])
        for (a, pa), (b, pb) in zip(ks, ks[1:]):
            if t <= b:
                u = self.ease((t - a) / max(b - a, 1e-6)); out = dict(pa)
                for k in pb: out[k] = pa.get(k, pb[k]) + (pb[k] - pa.get(k, pb[k])) * u
                return out
        return dict(ks[-1][1])

# ------------------------------------------------------------------ black hole with a free camera
class CineBlackHole:
    def __init__(self, W, H, rs=0.75, seed=5):
        self.W, self.H = W, H; self.w, self.h = int(W * rs), int(H * rs); self.rs = rs
        rng = np.random.default_rng(seed); TW, TH = 2048, 256
        a = np.linspace(0, 2 * np.pi, TW, endpoint=False)[None, :]; v = np.linspace(0, 1, TH)[:, None]
        acc = np.zeros((TH, TW), np.float32)
        for j in range(26):
            k = int(rng.integers(8, 160)); g = rng.uniform(4, 40); ph = rng.uniform(0, 6.28)
            acc += np.sin(a * k + v * g + ph) / (1 + j * 0.35)
        n2 = cv2.resize(rng.standard_normal((TH // 8, TW // 32)).astype(np.float32), (TW, TH), interpolation=cv2.INTER_CUBIC)
        self.tex = (0.70 + 0.30 * np.tanh(acc * 0.45 + n2 * 0.6)).astype(np.float32); self.TW, self.TH = TW, TH
        self.stars = Starfield(self.w, self.h, seed + 1)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32); self.xx, self.yy = xx, yy
        pr = np.random.default_rng(seed + 7)
        self.sA = pr.uniform(0, 1, 900); self.dA = pr.normal(0, 0.11, 900); self.jA = pr.normal(0, 0.06, 900); self.wA = pr.uniform(0.4, 1, 900)
        self.sB = pr.uniform(0, 1, 200); self.pB = pr.uniform(0, 2 * np.pi, 200); self.rB = pr.uniform(3.0, 5.0, 200)
        self._key = None
    def view(self, incl, roll, r0, cx, cy):
        key = (round(incl, 4), round(roll, 3), round(r0, 1), round(cx, 1), round(cy, 1))
        if key == self._key: return
        self._key = key; s = self.rs; r0 *= s; cx *= s; cy *= s
        c, sn = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        x = (self.xx - cx) * c + (self.yy - cy) * sn; y = -(self.xx - cx) * sn + (self.yy - cy) * c
        b = np.sqrt(x * x + y * y) + 1e-3; th = np.arctan2(y, x); TW, TH = self.TW, self.TH
        self.h_ang = ((th % (2 * np.pi)) / (2 * np.pi) * TW).astype(np.float32)
        self.h_rad = np.clip((b - 1.05 * r0) / (2.2 * r0) * TH, 0, TH - 1).astype(np.float32)
        hw = 0.45 + 0.55 * clamp((0.5 - incl) / 0.5)       # halo strongest edge-on, weaker from above
        dop = 1 + 0.55 * np.cos(th - math.pi) * (1 - 0.6 * clamp(incl / 0.9))
        self.h_w = (np.exp(-((b - (1.55 - 0.3 * incl) * r0) / (0.42 * r0)) ** 2) * (b > r0) * dop * hw).astype(np.float32)
        self.h_om = (0.55 * (1.3 * r0 / np.maximum(b, 1.05 * r0)) ** 1.5).astype(np.float32)
        ii = max(incl, 0.03); u = x; vv = y / ii; rd = np.sqrt(u * u + vv * vv) + 1e-3; phd = np.arctan2(vv, u)
        self.d_ang = ((phd % (2 * np.pi)) / (2 * np.pi) * TW).astype(np.float32)
        self.d_rad = np.clip(np.log(rd / (1.35 * r0)) / math.log(5.2 / 1.35) * TH, 0, TH - 1).astype(np.float32)
        band = ((rd > 1.35 * r0) & (rd < 5.2 * r0)).astype(np.float32)
        band *= np.clip((rd - 1.35 * r0) / (0.25 * r0), 0, 1) * np.clip((5.2 * r0 - rd) / (0.8 * r0), 0, 1) * (1.35 * r0 / rd) ** 1.3
        band *= ~((b < 1.02 * r0) & (y < 0))
        dop_d = 1 + 0.6 * np.cos(phd - math.pi) * (1 - 0.6 * clamp(incl / 0.9))
        self.d_w = (band * dop_d).astype(np.float32)
        self.d_om = (0.9 * (1.35 * r0 / np.maximum(rd, 1.35 * r0)) ** 1.5).astype(np.float32)
        self.front = ((y > 0) & (band > 0.001)).astype(np.float32)[..., None]
        hot_h = np.clip(1 - (b - r0) / (1.5 * r0), 0, 1); hot_d = np.clip(1.6 * r0 / rd, 0, 1)
        self.h_col = np.stack([0.06 + 0.7 * hot_h, 0.38 + 0.5 * hot_h, np.ones_like(hot_h)], -1).astype(np.float32)
        self.d_col = np.stack([0.06 + 0.75 * hot_d, 0.38 + 0.5 * hot_d, np.ones_like(hot_d)], -1).astype(np.float32)
        self.ring = (np.exp(-((b - 1.04 * r0) / (0.025 * r0)) ** 2) * 1.5).astype(np.float32)[..., None]
        self.shadow = (b > r0).astype(np.float32)[..., None]
        # gravitational lensing of the background stars (point-lens equation, Einstein radius ~1.7 r0)
        tE2 = (1.7 * r0) ** 2; f = 1 - tE2 / (b * b)
        self.lx = (cx + (self.xx - cx) * f).astype(np.float32); self.ly = (cy + (self.yy - cy) * f).astype(np.float32)
        self.r0p, self.cxp, self.cyp, self.incl, self.c, self.sn = r0, cx, cy, ii, c, sn
    def _proj(self, r, phi, incl):
        x = r * np.cos(phi); y = r * np.sin(phi) * incl
        return x * self.c - y * self.sn + self.cxp, x * self.sn + y * self.c + self.cyp, y
    def _infall(self, t, layer, comp_phi=-2.25, comp_r=6.2):
        r0 = self.r0p
        def path(s_):
            r = r0 * ((comp_r * (1 - s_) ** 1.15 + 1.25 * s_) * (1 + self.jA * (1 - s_)))
            phi = comp_phi + self.dA * (1 - s_) - 7.0 * s_ ** 1.6
            inc = (0.55 + self.incl * 0.5) * (1 - s_) ** 0.7 + self.incl * (1 - (1 - s_) ** 0.7)
            return self._proj(r, phi, inc)
        s_ = (self.sA + t * 0.07) % 1.0; X, Y, yp = path(s_); X2, Y2, _ = path(np.clip(s_ - 0.035, 0, 1))
        lw = max(1.0, r0 / 160)
        for k in range(len(s_)):
            dx, dy = X[k] - self.cxp, Y[k] - self.cyp
            if yp[k] < 0 and dx * dx + dy * dy < (1.02 * r0) ** 2: continue
            hot = s_[k]; bb = (0.35 + 0.9 * hot) * self.wA[k] * min(1, s_[k] * 25)
            cv2.line(layer, (int(X2[k] * 4), int(Y2[k] * 4)), (int(X[k] * 4), int(Y[k] * 4)), (bb * (0.12 + 0.7 * hot), bb * (0.45 + 0.45 * hot), bb),
                     max(1, int(lw * (9 - 6 * hot))), cv2.LINE_AA, shift=2)
        cx, cy, _ = self._proj(np.array([comp_r * r0]), np.array([comp_phi]), 0.55 + self.incl * 0.5)
        if -r0 < cx[0] < self.w + r0 and -r0 < cy[0] < self.h + r0:
            ang = math.degrees(math.atan2(self.cyp - cy[0], self.cxp - cx[0]))
            cv2.circle(layer, (int(cx[0]), int(cy[0])), int(0.55 * r0), (0.25, 0.22, 0.18), -1, cv2.LINE_AA)
            cv2.ellipse(layer, (int(cx[0]), int(cy[0])), (int(0.40 * r0), int(0.28 * r0)), ang, 0, 360, (2.2, 2.0, 1.8), -1, cv2.LINE_AA)
        s_ = (self.sB + t * 0.18) % 1.0
        def sp(s_): return self._proj(r0 * (self.rB * (1 - s_) + 1.3 * s_), self.pB + 9.0 * s_ ** 1.5, self.incl * 1.6)
        X, Y, yp = sp(s_); X2, Y2, _ = sp(np.clip(s_ - 0.03, 0, 1))
        for k in range(len(s_)):
            dx, dy = X[k] - self.cxp, Y[k] - self.cyp
            if yp[k] < 0 and dx * dx + dy * dy < (1.02 * r0) ** 2: continue
            bb = 0.9 * s_[k] * min(1, (1 - s_[k]) * 8)
            cv2.line(layer, (int(X2[k] * 4), int(Y2[k] * 4)), (int(X[k] * 4), int(Y[k] * 4)), (bb * 0.6, bb * 0.85, bb), max(1, int(lw * 2)), cv2.LINE_AA, shift=2)
    def frame(self, t, incl=0.16, roll=-4, r0=None, cx=None, cy=None, pull=True, gain=1.0, star_drift=0.3):
        r0 = r0 or 0.15 * self.H; cx = self.W / 2 if cx is None else cx; cy = self.H / 2 if cy is None else cy
        self.view(incl, roll, r0, cx, cy); TW = self.TW
        halo = cv2.remap(self.tex, (self.h_ang + self.h_om * t * TW / 6.2832) % TW, self.h_rad, cv2.INTER_LINEAR) * self.h_w
        disk = cv2.remap(self.tex, (self.d_ang + self.d_om * t * TW / 6.2832) % TW, self.d_rad, cv2.INTER_LINEAR) * self.d_w
        stars = cv2.remap(self.stars.frame(t, star_drift), self.lx, self.ly, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
        img = halo[..., None] * self.h_col * 1.15 + self.ring + stars * self.shadow
        img = img * (1 - 0.85 * self.front) + disk[..., None] * self.d_col * 1.25
        if pull:
            lay = np.zeros_like(img); self._infall(t, lay); img += lay
        img *= (1 + 0.04 * math.sin(t * 2.1) + 0.03 * math.sin(t * 5.3)) * gain
        sm = cv2.resize(img, (self.w // 4, self.h // 4), interpolation=cv2.INTER_AREA)
        sig = max(1.0, self.r0p / 4 * 0.12)
        glow = cv2.GaussianBlur(sm, (0, 0), sig * 0.25) * 0.8 + cv2.GaussianBlur(sm, (0, 0), sig) * 0.5
        img += cv2.resize(glow, (self.w, self.h), interpolation=cv2.INTER_LINEAR)
        out = (np.clip(1 - np.exp(-img * 0.85), 0, 1) * 255).astype(np.uint8)
        return cv2.resize(out, (self.W, self.H), interpolation=cv2.INTER_CUBIC) if self.rs != 1 else out

# ------------------------------------------------------------------ globe with a free camera + cutaway
class Globe:
    FILES = {"earth": "earth_atmos_2048.jpg", "jupiter": "jupiter_cyl.jpg", "moon": "moon_1024.jpg"}
    def __init__(self, kind, spin=0.2, light=(-0.7, 0.2, 0.6)):
        self.kind = kind; self.spin = spin
        tex = cv2.imread(f"{TEX}/{self.FILES[kind]}"); self.latc = math.pi / 2
        if kind == "jupiter":
            tex = tex[int(tex.shape[0] * 0.06): int(tex.shape[0] * 0.94)]; self.latc = math.radians(79)
        self.tex = tex
        self.cl = cv2.imread(f"{TEX}/earth_clouds_1024.png", cv2.IMREAD_UNCHANGED) if kind == "earth" else None
        self.li = cv2.imread(f"{TEX}/earth_lights_2048.png") if kind == "earth" else None
        L = np.array(light, np.float32); self.L = L / np.linalg.norm(L)
        self.atmo = np.array([1.0, 0.72, 0.42], np.float32) if kind == "earth" else (np.array([0.7, 0.82, 1.0], np.float32) * 0.4)
    def draw(self, bg, t, cx, cy, R, lat0=0.0, lon0=0.0, roll=0.0, cut=0.0, layers=None, cut_start=-90.0):
        H, W = bg.shape[:2]; pad = R * 1.06
        x0, x1 = int(max(0, cx - pad)), int(min(W, cx + pad)); y0, y1 = int(max(0, cy - pad)), int(min(H, cy + pad))
        if x0 >= x1 or y0 >= y1: return bg
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        x = (xx - cx) / R; y = (yy - cy) / R; r2 = x * x + y * y; d = np.sqrt(r2)
        z = np.sqrt(np.clip(1 - r2, 0, 1)); nx, ny, nz = x, -y, z
        cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
        nx, ny = nx * cr - ny * sr, nx * sr + ny * cr
        la = math.radians(lat0); yw = ny * math.cos(la) + nz * math.sin(la); zw = -ny * math.sin(la) + nz * math.cos(la)
        lat = np.arcsin(np.clip(yw, -1, 1)); lon = np.arctan2(nx, zw) + math.radians(lon0) + self.spin * t
        def samp(tex, latc):
            h, w = tex.shape[:2]
            mx = ((lon / (2 * np.pi) + 0.5) % 1.0) * w; my = (0.5 - lat / (2 * latc)) * h
            return cv2.remap(tex, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        L = self.L; x_, y_ = x, -y
        lam = np.clip(x_ * L[0] + y_ * L[1] + z * L[2], -1, 1)
        day = np.clip(lam * 1.25 + 0.06, 0, 1); limb = 0.55 + 0.45 * z ** 0.35
        col = samp(self.tex, self.latc).astype(np.float32) / 255 * (day * limb)[..., None]
        if self.li is not None:
            col += samp(self.li, math.pi / 2).astype(np.float32) / 255 * np.array([0.5, 0.78, 1.0], np.float32) * np.clip(-lam * 3 + 0.2, 0, 1)[..., None] * 1.1
        if self.cl is not None:
            lon += 0.02 * t; c = samp(self.cl, math.pi / 2); ca = c[..., 3:4].astype(np.float32) / 255
            col = col * (1 - ca * 0.85) + ca * 0.95 * (day * limb)[..., None]
        inside = np.clip((1 - d) * R / 1.5, 0, 1)
        if cut > 0 and layers:
            ang = (np.degrees(np.arctan2(-y, x)) - cut_start) % 360
            wedge = (ang < 90 * cut) & (d < 1)
            sec = np.zeros_like(col); rr = d
            prev = 1.0
            for k, (rf, bgr) in enumerate(layers):        # outer -> inner
                m = (rr <= prev) & (rr > (layers[k + 1][0] if k + 1 < len(layers) else -1))
                shade = 0.75 + 0.25 * (1 - rr / max(prev, 1e-3))
                sec[m] = np.array(bgr, np.float32) * shade[m, None]
                prev = layers[k + 1][0] if k + 1 < len(layers) else 0
            # thin dark boundaries between layers + glow at the centre
            for rf, _ in layers[1:]:
                sec *= (1 - 0.6 * np.exp(-((rr - rf) * R / 2.5) ** 2))[..., None]
            sec += np.exp(-(rr / 0.18) ** 2)[..., None] * np.array([0.3, 0.6, 1.0], np.float32) * 0.6
            edge = np.exp(-((ang - 90 * cut) * math.pi / 180 * d * R / 3) ** 2) + np.exp(-(ang * math.pi / 180 * d * R / 3) ** 2)
            col = np.where(wedge[..., None], sec * (1 - 0.5 * np.clip(edge, 0, 1))[..., None], col)
        rim = np.exp(-((d - 1.0) / 0.03) ** 2) * np.clip(lam * 0.8 + 0.5, 0.15, 1)
        col += rim[..., None] * self.atmo * 0.9
        a = np.clip(inside + rim * 0.8, 0, 1)[..., None]
        out = bg.copy(); roi = bg[y0:y1, x0:x1].astype(np.float32) / 255
        out[y0:y1, x0:x1] = (np.clip(roi * (1 - a) + col * a, 0, 1) * 255).astype(np.uint8)
        return out
    def screen_pos(self, cx, cy, R, lat0, lon0, lat, lon, t, roll=0.0):
        """screen position of a surface point (for callouts); None if on the far side"""
        lo = math.radians(lon - lon0) - self.spin * t; la = math.radians(lat); la0 = math.radians(lat0)
        xw, yw, zw = math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)
        ny = yw * math.cos(la0) - zw * math.sin(la0); nz = yw * math.sin(la0) + zw * math.cos(la0); nx = xw
        cr, sr = math.cos(math.radians(-roll)), math.sin(math.radians(-roll)); nx, ny = nx * cr - ny * sr, nx * sr + ny * cr
        return (cx + nx * R, cy - ny * R) if nz > 0 else None

# ------------------------------------------------------------------ camera FX
class Dust:
    """foreground out-of-focus particles drifting past the lens (parallax, depth)"""
    def __init__(self, W, H, n=40, seed=2):
        r = np.random.default_rng(seed); self.W, self.H = W, H
        self.p = np.c_[r.uniform(0, W, n), r.uniform(0, H, n), r.uniform(6, 40, n), r.uniform(0.15, 0.5, n), r.uniform(0.3, 1.5, n)]
    def draw(self, frame, t, vx=-40.0, vy=-8.0, a=1.0):
        lay = np.zeros((self.H // 4, self.W // 4), np.uint8)
        for x, y, s, b, sp in self.p:
            X = (x + vx * sp * t) % self.W; Y = (y + vy * sp * t) % self.H
            cv2.circle(lay, (int(X / 4), int(Y / 4)), max(1, int(s / 4)), int(255 * b * a), -1, cv2.LINE_AA)
        lay = cv2.GaussianBlur(lay, (0, 0), 2.5); lay = cv2.resize(lay, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        return cv2.add(frame, cv2.merge([cv2.convertScaleAbs(lay, alpha=0.8), cv2.convertScaleAbs(lay, alpha=0.9), lay]))
def flare(frame, thr=235, strength=0.55):
    """anamorphic horizontal streaks from the brightest points"""
    sm = cv2.resize(frame, (frame.shape[1] // 4, frame.shape[0] // 4), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(sm, cv2.COLOR_BGR2GRAY); m = cv2.threshold(g, thr, 255, cv2.THRESH_TOZERO)[1]
    if not m.any(): return frame
    st = cv2.blur(m, (151, 3)); st = cv2.blur(st, (101, 1))
    st = cv2.resize(st, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_LINEAR)
    st = cv2.convertScaleAbs(st, alpha=strength * 3)
    return cv2.add(frame, cv2.merge([st, cv2.convertScaleAbs(st, alpha=0.75), cv2.convertScaleAbs(st, alpha=0.45)]))
_FIN = {}
def finish(frame, fi, warm=True):
    H, W = frame.shape[:2]
    if (W, H) not in _FIN:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
        vig = cv2.merge([(255 * (1 - 0.45 * np.clip(r2 - 0.25, 0, 1.6) / 1.6)).astype(np.uint8)] * 3)
        gr = [cv2.resize(cv2.merge([((np.random.default_rng(k).standard_normal((H // 2, W // 2)) * 7) + 128).clip(0, 255).astype(np.uint8)] * 3), (W, H), interpolation=cv2.INTER_NEAREST) for k in range(6)]
        x = np.arange(256) / 255.0; sc = np.clip(x + 0.10 * (x - 0.5) * (1 - abs(2 * x - 1)), 0, 1)
        lut = np.stack([np.clip(sc * 255 + 12 * (1 - x) ** 2, 0, 255), np.clip(sc * 255 + 4 * (1 - x) ** 2, 0, 255), np.clip(sc * 255 + 12 * x ** 2 - 4 * (1 - x) ** 2, 0, 255)], -1).astype(np.uint8).reshape(256, 1, 3)
        _FIN[(W, H)] = (vig, gr, lut)
    vig, gr, lut = _FIN[(W, H)]
    frame = cv2.LUT(frame, lut); frame = cv2.multiply(frame, vig, scale=1 / 255)
    return cv2.addWeighted(frame, 1, gr[fi % 6], 0.13, -0.13 * 128)
def letterbox(frame, a=1.0, ratio=2.39):
    H, W = frame.shape[:2]; bar = int((H - W / ratio) / 2 * a)
    if bar > 0: frame[:bar] = 0; frame[H - bar:] = 0
    return frame

# ------------------------------------------------------------------ Saturn with spinning rings
def saturn_texture(w=2048, h=1024, seed=4):
    """procedural Saturn bands (pale gold / tan / cream) with fine turbulence; equirectangular"""
    r = np.random.default_rng(seed); lat = np.linspace(1, -1, h)[:, None]
    base = np.array([0.55, 0.72, 0.86])                                   # BGR pale gold
    bands = np.zeros((h, 1)); acc = 0
    for k in range(18):
        f = r.uniform(4, 40); ph = r.uniform(0, 6.28); bands += np.sin(lat * f + ph) / (k + 2)
    bands = np.tanh(bands * 1.4)
    n = cv2.resize(r.standard_normal((h // 16, w // 64)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    sw = cv2.resize(r.standard_normal((h // 4, w // 128)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    t = bands + 0.08 * n + 0.04 * sw
    col = np.stack([base[0] + 0.055 * t, base[1] + 0.05 * t, base[2] + 0.04 * t], -1)
    pole = np.clip((np.abs(lat) - 0.75) / 0.25, 0, 1)[..., None]                # bluish-grey poles
    col = col * (1 - pole * 0.4) + pole * 0.4 * np.array([0.62, 0.62, 0.58])
    return (np.clip(col, 0, 1) * 255).astype(np.uint8)

RING = [(1.24, 1.53, 0.18), (1.53, 1.95, 0.95), (1.95, 2.03, 0.05), (2.03, 2.21, 0.65), (2.21, 2.215, 0.02), (2.215, 2.27, 0.55)]  # C, B, Cassini div., A, Encke gap, outer A (radii in Saturn radii)
class Saturn:
    def __init__(self, spin=0.25, light=(-0.75, 0.25, 0.6), seed=6):
        cv2.imwrite(f"{TEX}/saturn_proc.jpg", saturn_texture()); self.g = Globe.__new__(Globe)
        self.g.kind = "saturn"; self.g.spin = spin; self.g.tex = cv2.imread(f"{TEX}/saturn_proc.jpg"); self.g.latc = math.pi / 2
        self.g.cl = None; self.g.li = None; L = np.array(light, np.float32); self.g.L = L / np.linalg.norm(L); self.L = self.g.L
        self.g.atmo = np.array([0.75, 0.85, 1.0], np.float32) * 0.35
        r = np.random.default_rng(seed); TW, TH = 4096, 512
        rad = np.linspace(1.2, 2.3, TH)[:, None]; prof = np.zeros((TH, 1))
        for a, b, o in RING: prof[(rad[:, 0] >= a) & (rad[:, 0] < b)] = o
        rl = np.zeros((TH, 1))
        for k in range(14): rl += np.sin(rad * r.uniform(40, 260) + r.uniform(0, 6.28)) / (k + 2)
        ringlets = 0.78 + 0.22 * np.tanh(rl * 2)                                       # radial ringlet structure
        prof = cv2.GaussianBlur(prof.astype(np.float32), (1, 0), 1.5) if False else prof
        clump = cv2.resize(r.standard_normal((TH // 16, 48)).astype(np.float32), (TW, TH), interpolation=cv2.INTER_CUBIC)   # soft azimuthal clumps show the rotation
        tex = prof * ringlets * (1 + 0.22 * clump)
        tex = cv2.GaussianBlur(tex.astype(np.float32), (0, 0), sigmaX=6, sigmaY=1.2)
        self.rtex = np.clip(tex, 0, 1.2).astype(np.float32)
        self.TW, self.TH = TW, TH
    def draw(self, bg, t, cx, cy, R, ring_tilt=22.0, roll=-8.0, lat0=None, lon0=0.0):
        """ring_tilt = how open the rings look (deg); roll = screen rotation of the ring plane"""
        H, W = bg.shape[:2]; lat0 = ring_tilt if lat0 is None else lat0
        pad = R * 2.35; x0, x1 = int(max(0, cx - pad)), int(min(W, cx + pad)); y0, y1 = int(max(0, cy - pad)), int(min(H, cy + pad))
        out = self.g.draw(bg, t, cx, cy, R, lat0, lon0, roll)                     # planet (also gives us alpha-composited globe)
        if x0 >= x1 or y0 >= y1: return out
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); x = (xx - cx) / R; y = -(yy - cy) / R
        cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll)); xr = x * cr - y * sr; yr = x * sr + y * cr
        ti = math.radians(ring_tilt); nyv, nzv = math.cos(ti), math.sin(ti)        # ring-plane normal (camera space, after roll)
        zr = -(yr * nyv) / max(nzv, 1e-3)                                          # ring-plane depth at this pixel
        # in-plane coordinates
        u = xr; v = yr * nzv - zr * nyv
        rr = np.sqrt(u * u + v * v); phi = np.arctan2(v, u)
        inring = (rr > 1.2) & (rr < 2.3)
        om = 0.35 * (1.5 / np.maximum(rr, 1.2)) ** 1.5                            # Keplerian: inner ring faster
        mx = (((phi + om * t) / (2 * np.pi)) % 1.0 * self.TW).astype(np.float32); my = np.clip((rr - 1.2) / 1.1 * self.TH, 0, self.TH - 1).astype(np.float32)
        dens = cv2.remap(self.rtex, mx, my, cv2.INTER_LINEAR) * inring
        # planet occludes the ring part behind it; planet shadow falls on the ring
        r2 = xr * xr + yr * yr; zs = np.sqrt(np.clip(1 - r2, 0, 1)); behind = (r2 < 1) & (zr < zs)
        P = np.stack([xr, yr, zr], -1); L = np.array([self.L[0], self.L[1], self.L[2]], np.float32)
        pl = P @ L; perp = P - pl[..., None] * L; shadow = ((np.sum(perp ** 2, -1) < 1) & (pl < 0)).astype(np.float32)
        lit = (0.35 + 0.65 * abs(float(L[1] * nyv + L[2] * nzv))) * (1 - 0.85 * shadow)
        col = np.stack([0.62 + 0.25 * dens, 0.74 + 0.2 * dens, 0.86 + 0.1 * dens], -1) * (dens * lit)[..., None]
        a = np.clip(dens ** 0.8 * 1.05, 0, 1) * (~behind)
        roi = out[y0:y1, x0:x1].astype(np.float32) / 255
        out[y0:y1, x0:x1] = (np.clip(roi * (1 - a[..., None]) + col * a[..., None] * 1.15, 0, 1) * 255).astype(np.uint8)
        return out

class NebulaBG:
    """real NASA/ESA image as a far, dim, slowly drifting backdrop behind the stars (depth + realism)"""
    def __init__(self, W, H, path, dim=0.28, blur=2.0):
        im = cv2.imread(path); s = max(W * 1.25 / im.shape[1], H * 1.25 / im.shape[0])
        im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        self.im = cv2.convertScaleAbs(cv2.GaussianBlur(im, (0, 0), blur), alpha=dim); self.W, self.H = W, H
    def frame(self, t, stars=None, sp=6.0):
        h, w = self.im.shape[:2]; ox = int((w - self.W) / 2 + math.sin(t * 0.05) * (w - self.W) / 2 * 0.8); oy = int((h - self.H) / 2)
        f = self.im[oy:oy + self.H, ox:ox + self.W].copy()
        return cv2.add(f, stars) if stars is not None else f
