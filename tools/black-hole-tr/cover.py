"""Cover for "Kara Deliğe Düşersen Ne Olur?" — 1280x720, two variants + 320px check sheet.
Concept: (a) claim: after the horizon you have 12.8 seconds (NASA sim) / small BH = spaghetti;
(b) metaphor: a huge glowing black hole on the right with a tiny, stretched astronaut figure at its edge, circled red;
(c) viewer wonders: "what happens in those 12.8 seconds — would I feel it?" (title asks, cover gives the number)."""
import cv2, numpy as np, cairocffi as cairo, math, sys
W, H = 1280, 720
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/space_shorts/videos"
bh = cv2.imread("/tmp/claude-0/work/bh_hero.png")

def base(fx, s):
    h, w = bh.shape[:2]; sc = s * W / w
    M = np.float32([[sc, 0, W * fx - w / 2 * sc], [0, sc, H / 2 - h / 2 * sc]])
    im = cv2.warpAffine(bh, M, (W, H), flags=cv2.INTER_AREA)
    im = cv2.convertScaleAbs(im, alpha=1.25, beta=-8)
    # warm orange push
    im = cv2.merge([cv2.convertScaleAbs(im[..., 0], alpha=0.75), im[..., 1], cv2.convertScaleAbs(im[..., 2], alpha=1.1)])
    g = np.clip(np.linspace(0.35, 1.3, W), 0, 1)[None, :, None]
    return (im * g).astype(np.uint8)

def draw(img, lines, cols, fig, tagtxt, tagcol, sub=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    y = 250
    for k, (s, size) in enumerate(lines):
        c.select_font_face("Montserrat", 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
        c.move_to(46, y); c.text_path(s); c.set_source_rgba(0, 0, 0, 1); c.set_line_width(16); c.stroke_preserve()
        c.set_source_rgb(*cols[k]); c.fill(); y += size * 0.98
    if sub:
        c.set_font_size(42); c.move_to(50, y + 6); c.text_path(sub); c.set_source_rgb(0, 0, 0); c.set_line_width(10); c.stroke_preserve()
        c.set_source_rgb(1, 1, 1); c.fill()
    x, yy, stretch = fig
    # stretched astronaut silhouette (spaghetti) + red ring
    c.save(); c.translate(x, yy); c.rotate(-0.5); c.scale(1 / stretch ** 0.5, stretch)
    c.set_source_rgb(0.75, 0.95, 1); c.arc(0, -16, 7, 0, 2 * math.pi); c.fill()
    c.rectangle(-6, -8, 12, 22); c.fill(); c.rectangle(-6, 14, 4, 14); c.fill(); c.rectangle(2, 14, 4, 14); c.fill()
    c.restore()
    c.set_source_rgb(1, 0.15, 0.12); c.set_line_width(8); c.arc(x, yy, 58, 0, 2 * math.pi); c.stroke()
    c.set_line_width(7); c.move_to(x - 70, yy + 40); c.line_to(x - 150, yy + 110); c.stroke()
    c.set_font_size(32); c.move_to(x - 230, yy + 150); c.text_path("SEN"); c.set_source_rgb(0, 0, 0); c.set_line_width(8); c.stroke_preserve()
    c.set_source_rgb(1, 1, 1); c.fill()
    c.set_font_size(24); tw = c.text_extents(tagtxt)[4] + 34
    c.new_sub_path(); c.arc(60, 46, 20, math.pi / 2, 1.5 * math.pi); c.arc(40 + tw - 20, 46, 20, -math.pi / 2, math.pi / 2); c.close_path()
    c.set_source_rgb(*tagcol); c.fill(); c.move_to(57, 55); c.set_source_rgb(0.03, 0.04, 0.1); c.show_text(tagtxt)
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data()); al = a[..., 3:4].astype(np.float32) / 255
    return (img * (1 - al) + a[..., :3]).astype(np.uint8)

A = draw(base(0.80, 1.15), [("12,8", 190), ("SANİYE", 104)], [(1, 0.32, 0.25), (1, 1, 1)], (948, 330, 2.6), "UZAY · TÜRKÇE BELGESEL", (1, 0.6, 0.2),
         sub="…ufuktan sonra")
Bm = draw(base(0.78, 1.1), [("SPAGETTİ", 128), ("OLURSUN", 110)], [(1, 0.8, 0.25), (1, 1, 1)], (948, 340, 3.2), "UZAY · TÜRKÇE BELGESEL", (0.4, 0.85, 1))
cv2.imwrite(f"{OUT}/2026-12-30-kara-delige-dusersen-cover.png", A)
cv2.imwrite("/tmp/claude-0/work/coverB.png", Bm)
sm = [cv2.resize(x, (320, 180), interpolation=cv2.INTER_AREA) for x in (A, Bm)]
top = np.hstack([A, Bm]); bot = np.zeros((200, 2560, 3), np.uint8); bot[10:190, 20:340] = sm[0]; bot[10:190, 1300:1620] = sm[1]
cv2.imwrite("/tmp/claude-0/work/cover_sheet.jpg", cv2.resize(np.vstack([top, bot]), None, fx=0.6, fy=0.6))
print("ok")
