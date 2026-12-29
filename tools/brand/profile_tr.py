"""Round-safe 800x800 profile pictures for the Turkish channel names (YouTube crops a circle; must read at 48 px).
NASA LRO Moon (GSFC e000868) + gold orbit ring with a tiny Earth. usage: NASA=<dir> python3 profile_tr.py"""
import os, math, numpy as np, cv2, cairocffi as cairo
S = 800; NASA = os.environ["NASA"]; OUT = os.path.join(os.path.dirname(__file__), "..", "..", "brand")
GOLD = (1.0, 0.78, 0.22)

def base():
    img = np.zeros((S, S, 3), np.float32); img[:] = (0.09, 0.045, 0.025)
    r = np.random.default_rng(2)
    for x, y, b in zip(r.integers(0, S, 260), r.integers(0, S, 260), r.uniform(0.2, 0.8, 260)):
        cv2.circle(img, (int(x), int(y)), 1, (b, b, b), -1, cv2.LINE_AA)
    moon = cv2.imread(f"{NASA}/near.jpg").astype(np.float32) / 255
    R, c0, rr, cx, cy = 1375, 1621, 300, S / 2, S / 2
    s = rr / R; M = np.float32([[s, 0, cx - c0 * s], [0, s, cy - c0 * s]])
    lay = cv2.warpAffine(moon, M, (S, S), flags=cv2.INTER_AREA)
    YY, XX = np.mgrid[0:S, 0:S].astype(np.float32); d = np.hypot(XX - cx, YY - cy)
    m = (np.clip(rr - d, 0, 1.5) / 1.5)[..., None]
    img += (np.exp(-((d - rr) / 30) ** 2) * (d > rr))[..., None] * 0.35
    img = img * (1 - m) + lay * m * 0.62          # dim the Moon so the letters read
    return img

def text(c, s, x, y, size, rgb, sw):
    c.select_font_face("Montserrat", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    e = c.text_extents(s); c.move_to(x - e[4] / 2 - e[0], y); c.text_path(s)
    c.set_source_rgba(0, 0, 0, 0.75); c.set_line_width(sw); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgba(*rgb, 1); c.fill()

def build(name, initials):
    img = base()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(surf)
    # gold orbit ring (tilted ellipse) with a tiny Earth
    c.save(); c.translate(S / 2, S / 2); c.rotate(math.radians(-18)); c.scale(1, 0.32)
    c.arc(0, 0, 345, math.radians(200), math.radians(520)); c.restore()
    c.set_source_rgba(*GOLD, 0.95); c.set_line_width(12); c.stroke()
    a = math.radians(20); ex, ey = 345 * math.cos(a), 345 * 0.32 * math.sin(a)
    rx = S / 2 + ex * math.cos(math.radians(-18)) - ey * math.sin(math.radians(-18))
    ry = S / 2 + ex * math.sin(math.radians(-18)) + ey * math.cos(math.radians(-18))
    g = cairo.RadialGradient(rx - 8, ry - 8, 2, rx, ry, 26); g.add_color_stop_rgb(0, 0.6, 0.85, 1); g.add_color_stop_rgb(1, 0.1, 0.35, 0.8)
    c.arc(rx, ry, 26, 0, 2 * math.pi); c.set_source(g); c.fill()
    text(c, initials, S / 2, 445, 250, (1, 1, 1), 22)
    # gold TR badge
    c.select_font_face("Montserrat", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(96)
    e = c.text_extents("TR"); w, h = e[4] + 60, 120; x0, y0 = S / 2 - w / 2, 500
    c.new_sub_path(); r = 22
    c.arc(x0 + w - r, y0 + r, r, -math.pi / 2, 0); c.arc(x0 + w - r, y0 + h - r, r, 0, math.pi / 2)
    c.arc(x0 + r, y0 + h - r, r, math.pi / 2, math.pi); c.arc(x0 + r, y0 + r, r, math.pi, 1.5 * math.pi); c.close_path()
    c.set_source_rgba(*GOLD, 1); c.fill()
    c.move_to(S / 2 - e[4] / 2 - e[0], y0 + h / 2 - e[1] - e[3] / 2); c.set_source_rgba(0.04, 0.05, 0.12, 1); c.show_text("TR")
    surf.flush()
    ov = np.frombuffer(surf.get_data(), np.uint8).reshape(S, S, 4).astype(np.float32) / 255
    out = img * (1 - ov[..., 3:4]) + ov[..., :3]
    cv2.imwrite(os.path.join(OUT, name), (np.clip(out, 0, 1) * 255).astype(np.uint8))

build("profile_uzay_bilimi_tr_800.png", "UB")
build("profile_uzay_meraki_turkiye_800.png", "UM")
