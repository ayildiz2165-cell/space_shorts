"""Reusable MOVING space hero shots (Ayhan 2026-12-30: "kara delik, Dünya, gezegenler sabit fotoğraf gibi duruyor").
All heavy maps are precomputed once; each frame is a few cv2.remap calls on uint8/float32 -> fast on 2 CPU cores.

  bh = BlackHole(W, H, r0=0.15*H);  frame = bh.frame(t, zoom=1.0, rot=0.0)       # spinning Keplerian disk, lensed halo
  pl = Planet("earth", R=520, tilt=23.4, spin=0.25, clouds=True, lights=True); img, alpha = pl.render(t)
  frame = pl.composite(bg, t, cx, cy)                                              # paste on any background
  bg = Starfield(W, H).frame(t)                                                    # 3 parallax layers + twinkle

Textures (download once per run into TEX):
  earth_atmos_2048.jpg, earth_clouds_1024.png, earth_lights_2048.png, moon_1024.jpg
      https://raw.githubusercontent.com/mrdoob/three.js/dev/examples/textures/planets/<file>  (derived from NASA Blue Marble / public domain)
  jupiter_cyl.jpg = NASA PIA07782 (Cassini cylindrical map) https://images-assets.nasa.gov/image/PIA07782/PIA07782~orig.jpg
"""
import math, numpy as np, cv2
TEX = "/tmp/claude-0/work/tex"

class Starfield:
    def __init__(self, W, H, seed=3):
        self.W, self.H = W, H; pad = 300; r = np.random.default_rng(seed); self.pad = pad
        self.layers = []
        for n, s0, s1 in ((3500, 1, 3), (700, 2, 5), (120, 4, 8)):
            im = np.zeros((H + pad, W + pad), np.uint8)
            for x, y, b, s in zip(r.uniform(0, W + pad, n), r.uniform(0, H + pad, n), r.uniform(0.3, 1, n) ** 2, r.uniform(s0, s1, n)):
                cv2.circle(im, (int(x * 4), int(y * 4)), int(s * 2), int(255 * b), -1, cv2.LINE_AA, shift=2)
            self.layers.append(cv2.GaussianBlur(im, (0, 0), 0.8))
        self.tw = r.uniform(0, 6.28, 8)
    def frame(self, t, drift=1.0):
        W, H, pad = self.W, self.H, self.pad; acc = np.zeros((H, W), np.uint8)
        for i, lay in enumerate(self.layers):
            sp = (3 + i * 9) * drift; x0 = int((pad / 2 + t * sp) % pad); y0 = int((pad / 2 + t * sp * 0.3) % pad)
            s = lay[y0:y0 + H, x0:x0 + W]
            if i == 2: s = cv2.convertScaleAbs(s, alpha=0.75 + 0.25 * math.sin(t * 3 + self.tw[0]))   # twinkle
            acc = cv2.add(acc, s)
        out = cv2.merge([acc, acc, acc]); return cv2.add(out, np.full_like(out, (12, 6, 4)))

class BlackHole:
    """Spinning accretion disk (inner parts orbit faster), lensed far-side halo, photon ring, Doppler beaming."""
    def __init__(self, W, H, r0=None, incl=0.16, seed=5, tilt_deg=-4):
        self.W, self.H = W, H; r0 = r0 or 0.15 * H; self.r0 = r0
        rng = np.random.default_rng(seed)
        # polar streak texture (angle x log-radius), tileable in angle
        TW, TH = 2048, 256
        a = np.linspace(0, 2 * np.pi, TW, endpoint=False)[None, :]; v = np.linspace(0, 1, TH)[:, None]
        acc = np.zeros((TH, TW), np.float32)
        for j in range(26):
            k = int(rng.integers(8, 160)); g = rng.uniform(4, 40); ph = rng.uniform(0, 6.28)
            acc += np.sin(a * k + v * g + ph) / (1 + j * 0.35)
        n2 = cv2.resize(rng.standard_normal((TH // 8, TW // 32)).astype(np.float32), (TW, TH), interpolation=cv2.INTER_CUBIC)
        tex = 0.70 + 0.30 * np.tanh(acc * 0.45 + n2 * 0.6)
        self.tex = np.tile(tex, (1, 2)).astype(np.float32); self.TW, self.TH = TW, TH
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        c, s = math.cos(math.radians(tilt_deg)), math.sin(math.radians(tilt_deg))
        x = (xx - W / 2) * c + (yy - H / 2) * s; y = -(xx - W / 2) * s + (yy - H / 2) * c
        b = np.sqrt(x * x + y * y) + 1e-3; th = np.arctan2(y, x)
        # halo (lensed back of the disk) as a ring around the shadow
        self.h_ang = ((th % (2 * np.pi)) / (2 * np.pi) * TW).astype(np.float32)
        self.h_rad = np.clip((b - 1.05 * r0) / (2.2 * r0) * TH, 0, TH - 1).astype(np.float32)
        self.h_w = (np.exp(-((b - 1.55 * r0) / (0.42 * r0)) ** 2) * (b > r0)).astype(np.float32)
        self.h_om = (0.55 * (1.3 * r0 / np.maximum(b, 1.05 * r0)) ** 1.5).astype(np.float32)
        # front disk (inclined): disk-plane coordinates
        u = x; vv = y / incl; rd = np.sqrt(u * u + vv * vv) + 1e-3; phd = np.arctan2(vv, u)
        self.d_ang = ((phd % (2 * np.pi)) / (2 * np.pi) * TW).astype(np.float32)
        self.d_rad = np.clip(np.log(rd / (1.35 * r0)) / math.log(5.2 / 1.35) * TH, 0, TH - 1).astype(np.float32)
        band = ((rd > 1.35 * r0) & (rd < 5.2 * r0)).astype(np.float32)
        band *= np.clip((rd - 1.35 * r0) / (0.25 * r0), 0, 1) * np.clip((5.2 * r0 - rd) / (0.8 * r0), 0, 1) * (1.35 * r0 / rd) ** 1.3
        band *= ~((b < 1.02 * r0) & (y < 0))
        self.d_w = band.astype(np.float32)
        self.d_om = (0.9 * (1.35 * r0 / np.maximum(rd, 1.35 * r0)) ** 1.5).astype(np.float32)   # Keplerian: inner faster
        self.front = ((y > 0) & (band > 0.001)).astype(np.float32)
        dop_h = 1 + 0.55 * np.cos(th - math.pi); dop_d = 1 + 0.6 * np.cos(phd - math.pi)
        hot_h = np.clip(1 - (b - r0) / (1.5 * r0), 0, 1); hot_d = np.clip(1.6 * r0 / rd, 0, 1)
        self.h_w *= dop_h; self.d_w *= dop_d
        self.h_col = np.stack([0.06 + 0.7 * hot_h, 0.38 + 0.5 * hot_h, np.ones_like(hot_h)], -1).astype(np.float32)
        self.d_col = np.stack([0.06 + 0.75 * hot_d, 0.38 + 0.5 * hot_d, np.ones_like(hot_d)], -1).astype(np.float32)
        self.ring = (np.exp(-((b - 1.04 * r0) / (0.025 * r0)) ** 2) * 1.5 * (0.8 + 0.2 * dop_h)).astype(np.float32)
        self.shadow = (b > r0).astype(np.float32)
        self.incl = incl; self.tc, self.ts = c, s
        pr = np.random.default_rng(seed + 7)
        self.sA = pr.uniform(0, 1, 900); self.dA = pr.normal(0, 0.11, 900); self.jA = pr.normal(0, 0.06, 900); self.wA = pr.uniform(0.4, 1, 900)
        self.sB = pr.uniform(0, 1, 160); self.pB = pr.uniform(0, 2 * np.pi, 160); self.rB = pr.uniform(3.0, 5.0, 160)
        self.stars = Starfield(W, H, seed + 1)
        del yy, xx, x, y, b, th, u, vv, rd, phd
    def _proj(self, r, phi, incl):
        x = r * np.cos(phi); y = r * np.sin(phi) * incl
        X = x * self.tc - y * self.ts + self.W / 2; Y = x * self.ts + y * self.tc + self.H / 2
        return X, Y, y
    def infall(self, t, layer, stream=True, sparks=True, comp_phi=-2.25, comp_r=6.2):
        """draw matter being PULLED IN: a gas stream torn from a companion star + infalling sparks (additive, float32 BGR)"""
        r0 = self.r0
        if stream:
            s_ = (self.sA + t * 0.07) % 1.0                         # 0 = at the companion, 1 = swallowed
            r = r0 * ((comp_r * (1 - s_) ** 1.15 + 1.25 * s_) * (1 + self.jA * (1 - s_)))
            phi = comp_phi + self.dA * (1 - s_) - 7.0 * s_ ** 1.6     # winds up faster near the hole
            incl = 0.55 * (1 - s_) ** 0.7 + self.incl * (1 - (1 - s_) ** 0.7)
            X, Y, yp = self._proj(r, phi, incl)
            s2 = np.clip(s_ - 0.035, 0, 1); r2 = r0 * ((comp_r * (1 - s2) ** 1.15 + 1.25 * s2) * (1 + self.jA * (1 - s2)))
            X2, Y2, _ = self._proj(r2, comp_phi + self.dA * (1 - s2) - 7.0 * s2 ** 1.6, 0.55 * (1 - s2) ** 0.7 + self.incl * (1 - (1 - s2) ** 0.7))
            for k in range(len(s_)):
                dx, dy = X[k] - self.W / 2, Y[k] - self.H / 2
                if yp[k] < 0 and dx * dx + dy * dy < (1.02 * r0) ** 2: continue   # behind the shadow
                hot = s_[k]; b = (0.35 + 0.9 * hot) * self.wA[k] * min(1, s_[k] * 25)
                col = (b * (0.12 + 0.7 * hot), b * (0.45 + 0.45 * hot), b)
                cv2.line(layer, (int(X2[k] * 4), int(Y2[k] * 4)), (int(X[k] * 4), int(Y[k] * 4)), col, max(2, int(9 - 6 * hot)), cv2.LINE_AA, shift=2)
            # the companion star being torn apart
            cx, cy, _ = self._proj(np.array([comp_r * r0]), np.array([comp_phi]), 0.55)
            ang = math.degrees(math.atan2(self.H / 2 - cy[0], self.W / 2 - cx[0]))
            cv2.circle(layer, (int(cx[0]), int(cy[0])), int(0.55 * r0), (0.25, 0.22, 0.18), -1, cv2.LINE_AA)   # glow
            cv2.ellipse(layer, (int(cx[0]), int(cy[0])), (int(0.40 * r0), int(0.28 * r0)), ang, 0, 360, (2.2, 2.0, 1.8), -1, cv2.LINE_AA)   # tidally stretched star
        if sparks:
            s_ = (self.sB + t * 0.18) % 1.0
            r = r0 * (self.rB * (1 - s_) + 1.3 * s_); phi = self.pB + 9.0 * s_ ** 1.5
            X, Y, yp = self._proj(r, phi, self.incl * 1.6)
            s2 = np.clip(s_ - 0.03, 0, 1); X2, Y2, _ = self._proj(r0 * (self.rB * (1 - s2) + 1.3 * s2), self.pB + 9.0 * s2 ** 1.5, self.incl * 1.6)
            for k in range(len(s_)):
                dx, dy = X[k] - self.W / 2, Y[k] - self.H / 2
                if yp[k] < 0 and dx * dx + dy * dy < (1.02 * r0) ** 2: continue
                b = 0.9 * s_[k] * min(1, (1 - s_[k]) * 8)
                cv2.line(layer, (int(X2[k] * 4), int(Y2[k] * 4)), (int(X[k] * 4), int(Y[k] * 4)), (b * 0.6, b * 0.85, b), 2, cv2.LINE_AA, shift=2)
    def frame(self, t, gain=1.0, star_drift=0.3, pull=True):
        TW = self.TW
        mx = (self.h_ang + self.h_om * t * TW / (2 * np.pi)) % TW
        halo = cv2.remap(self.tex, mx, self.h_rad, cv2.INTER_LINEAR) * self.h_w
        mx = (self.d_ang + self.d_om * t * TW / (2 * np.pi)) % TW
        disk = cv2.remap(self.tex, mx, self.d_rad, cv2.INTER_LINEAR) * self.d_w
        flick = 1 + 0.04 * math.sin(t * 2.1) + 0.03 * math.sin(t * 5.3)
        img = halo[..., None] * self.h_col * 1.15 + self.ring[..., None]
        dk = disk[..., None] * self.d_col * 1.25
        bg = self.stars.frame(t, star_drift).astype(np.float32) / 255 * self.shadow[..., None]
        f = self.front[..., None]
        img = (img + bg) * (1 - 0.85 * f) + dk
        if pull:
            lay = np.zeros_like(img); self.infall(t, lay); img += lay
        img *= flick * gain
        small = cv2.resize(img, (self.W // 4, self.H // 4), interpolation=cv2.INTER_AREA)
        glow = cv2.GaussianBlur(small, (0, 0), self.r0 * 0.03) * 0.8 + cv2.GaussianBlur(small, (0, 0), self.r0 * 0.12) * 0.5
        img += cv2.resize(glow, (self.W, self.H), interpolation=cv2.INTER_LINEAR)
        img = 1 - np.exp(-img * 0.85)
        return (np.clip(img, 0, 1) * 255).astype(np.uint8)

class Planet:
    """Textured rotating sphere: axial tilt, day/night terminator, optional clouds + city lights, atmosphere rim."""
    SPECS = {"earth": ("earth_atmos_2048.jpg", (1.0, 0.55, 0.25)), "jupiter": ("jupiter_cyl.jpg", None), "moon": ("moon_1024.jpg", None)}
    def __init__(self, kind, R, tilt=0.0, spin=0.2, light=(-0.6, -0.25, 0.75), clouds=False, lights=False, atmo=True, lat_cover=90):
        self.R = R; self.spin = spin; S = 2 * R + 2
        f, _ = self.SPECS[kind]
        tex = cv2.imread(f"{TEX}/{f}")
        if kind == "jupiter":        # Cassini map is cropped near the poles: crop the grey fill and pad with edge colour
            tex = tex[int(tex.shape[0] * 0.06): int(tex.shape[0] * 0.94)]
            lat_cover = 79
        self.tex = tex; self.lat_cover = lat_cover
        self.cl = cv2.imread(f"{TEX}/earth_clouds_1024.png", cv2.IMREAD_UNCHANGED) if clouds else None
        self.li = cv2.imread(f"{TEX}/earth_lights_2048.png") if lights else None
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); x = (xx - S / 2 + 0.5) / R; y = (yy - S / 2 + 0.5) / R
        r2 = x * x + y * y; inside = r2 <= 1.0; z = np.sqrt(np.clip(1 - r2, 0, 1))
        nx, ny, nz = x, -y, z
        a = math.radians(tilt); ny2 = ny * math.cos(a) - nx * math.sin(a); nx2 = nx * math.cos(a) + ny * math.sin(a)
        self.lat = np.arcsin(np.clip(ny2, -1, 1)).astype(np.float32); self.lon0 = np.arctan2(nx2, nz).astype(np.float32)
        L = np.array(light, np.float32); L /= np.linalg.norm(L)
        lam = np.clip(nx * L[0] + ny * (-L[1]) + nz * L[2], -1, 1)
        self.day = np.clip(lam * 1.25 + 0.08, 0, 1).astype(np.float32)          # soft terminator
        self.night = np.clip(-lam * 3 + 0.2, 0, 1).astype(np.float32) * inside
        edge = np.clip((1 - np.sqrt(r2)) * R / 1.5, 0, 1)
        self.alpha = edge.astype(np.float32)
        self.limb = (0.55 + 0.45 * z ** 0.35).astype(np.float32)
        # atmosphere rim (outside + inside the limb), lit side brighter
        d = np.sqrt(r2)
        rim = np.exp(-((d - 1.0) / 0.035) ** 2) * np.clip(lam * 0.8 + 0.5, 0.15, 1) * (1.0 if kind == 'earth' else 0.35) if atmo else np.zeros_like(d)
        self.rim = rim.astype(np.float32); self.S = S
        self.mapy = ((0.5 - self.lat / math.radians(2 * lat_cover)) * self.tex.shape[0]).astype(np.float32)
        self.atmo_col = np.array([1.0, 0.75, 0.45], np.float32) if kind == "earth" else np.array([0.75, 0.85, 1.0], np.float32)
    def _sample(self, tex, lon, mapy_scale=None):
        h, w = tex.shape[:2]
        mx = ((lon / (2 * np.pi) + 0.5) % 1.0) * w
        my = self.mapy * (h / self.tex.shape[0]) if mapy_scale is None else mapy_scale
        return cv2.remap(tex, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    def render(self, t):
        lon = self.lon0 + self.spin * t
        col = self._sample(self.tex, lon).astype(np.float32) / 255
        col = col * (self.day * self.limb)[..., None]
        if self.li is not None:
            li = self._sample(self.li, lon).astype(np.float32) / 255
            col += li * np.array([0.55, 0.8, 1.0], np.float32) * self.night[..., None] * 0.9
        if self.cl is not None:
            c = self._sample(self.cl, lon + 0.02 * t, ((0.5 - self.lat / math.pi) * self.cl.shape[0]))
            ca = c[..., 3:4].astype(np.float32) / 255 if c.shape[2] == 4 else c[..., :1].astype(np.float32) / 255
            col = col * (1 - ca * 0.85) + ca * 0.95 * (self.day * self.limb)[..., None]
        col += self.rim[..., None] * self.atmo_col * 0.9
        return np.clip(col * 255, 0, 255).astype(np.uint8), np.clip(self.alpha + self.rim * 0.8, 0, 1)
    def composite(self, bg, t, cx, cy, scale=1.0):
        img, a = self.render(t)
        if scale != 1.0:
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR); a = cv2.resize(a, None, fx=scale, fy=scale)
        h, w = img.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
        H, W = bg.shape[:2]; xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xa >= xb or ya >= yb: return bg
        sub = img[ya - y0:yb - y0, xa - x0:xb - x0].astype(np.float32); aa = a[ya - y0:yb - y0, xa - x0:xb - x0, None]
        roi = bg[ya:yb, xa:xb].astype(np.float32)
        out = bg.copy(); out[ya:yb, xa:xb] = (roi * (1 - aa) + sub * aa).astype(np.uint8)
        # soft outer glow of the atmosphere
        return out
