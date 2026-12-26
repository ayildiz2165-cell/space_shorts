"""Cover for "How Big Is the Universe, Really?" — 1280x720, two variants + 320px check sheet.
Concept: (a) claim: the part we can see is 93 billion light-years wide, and we can never reach 94 % of it;
(b) metaphor: Webb's deep field (a grain-of-sand patch full of galaxies) with a tiny circled "YOU";
(c) viewer wonders: "what's beyond it — does it ever end?" (title asks the question, cover gives the number)."""
import cv2, numpy as np, cairocffi as cairo, math, sys
W, H = 1280, 720
NASA = "/tmp/claude-0/work/nasa"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/space_shorts/videos"

def base(src, fx, fy, s, dark):
    im = cv2.imread(src); h, w = im.shape[:2]; sc = s * W / w
    M = np.float32([[sc, 0, W / 2 - fx * w * sc], [0, sc, H / 2 - fy * h * sc]])
    im = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_AREA)
    # darken left for text
    g = np.linspace(dark, 1.0, W)[None, :, None] ** 1.0
    return (im * np.clip(g * 1.25, 0, 1)).astype(np.uint8)

def draw(img, lines, cols, ring, tagtxt, tagcol, sub=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(surf)
    y = 250 if len(lines) == 2 else 200
    for k, (s, size) in enumerate(lines):
        c.select_font_face("Montserrat", 0, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
        c.move_to(50, y); c.text_path(s)
        c.set_source_rgba(0, 0, 0, 1); c.set_line_width(16); c.stroke_preserve()
        c.set_source_rgb(*cols[k]); c.fill()
        y += size * 1.02
    if sub:
        c.set_font_size(40); c.move_to(54, y + 10); c.text_path(sub); c.set_source_rgb(0, 0, 0); c.set_line_width(10); c.stroke_preserve()
        c.set_source_rgb(1, 1, 1); c.fill()
    x, yy, r, lab = ring
    c.set_source_rgb(1, 0.15, 0.12); c.set_line_width(9); c.arc(x, yy, r, 0, 2 * math.pi); c.stroke()
    c.set_font_size(34); c.move_to(x - 40, yy + r + 44); c.text_path(lab); c.set_source_rgb(0, 0, 0); c.set_line_width(8); c.stroke_preserve()
    c.set_source_rgb(1, 1, 1); c.fill()
    # series tag
    c.set_font_size(24); tw = c.text_extents(tagtxt)[4] + 34
    c.new_sub_path(); c.arc(40 + 20, 46, 20, math.pi / 2, 1.5 * math.pi); c.arc(40 + tw - 20, 46, 20, -math.pi / 2, math.pi / 2); c.close_path()
    c.set_source_rgb(*tagcol); c.fill(); c.move_to(57, 55); c.set_source_rgb(0.03, 0.04, 0.1); c.show_text(tagtxt)
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data())
    al = a[..., 3:4].astype(np.float32) / 255
    return (img * (1 - al) + a[..., :3]).astype(np.uint8)

webb = f"{NASA}/webb_first_deep_field.png"
A = base(webb, 0.42, 0.45, 1.25, 0.25)
# a soft bright speck for "YOU" target on the right
cv2.circle(A, (1010, 300), 7, (255, 255, 230), -1, cv2.LINE_AA)
A = cv2.add(A, cv2.GaussianBlur(np.where(np.zeros_like(A) == 0, 0, 0).astype(np.uint8), (0, 0), 1))
A = draw(A, [("93 BILLION", 118), ("LIGHT-YEARS", 92)], [(1, 0.8, 0.2), (1, 1, 1)], (1010, 300, 46, "YOU"), "SPACE · COSMOS TV", (1, 0.78, 0.22),
         sub="…and that's just what we SEE")
Bm = base(f"{NASA}/GSFC_20171208_Archive_e001651.jpg", 0.55, 0.5, 1.2, 0.25)
Bm = draw(Bm, [("94%", 190), ("GONE FOREVER", 82)], [(1, 0.3, 0.25), (1, 1, 1)], (1000, 360, 60, "US"), "SPACE · COSMOS TV", (0.4, 0.85, 1))
cv2.imwrite(f"{OUT}/2026-12-26-how-big-is-the-universe-cover.png", A)
cv2.imwrite("/tmp/claude-0/work/coverB.png", Bm)
sm = [cv2.resize(x, (320, 180), interpolation=cv2.INTER_AREA) for x in (A, Bm)]
top = np.hstack([A, Bm]); bot = np.zeros((200, 2560, 3), np.uint8); bot[10:190, 20:340] = sm[0]; bot[10:190, 1300:1620] = sm[1]
cv2.imwrite("/tmp/claude-0/work/cover_sheet.jpg", cv2.resize(np.vstack([top, bot]), None, fx=0.6, fy=0.6))
print("ok")
