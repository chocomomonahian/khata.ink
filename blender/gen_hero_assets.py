"""
2D artwork for the photoreal khata + pen (system python + Pillow):  python3 blender/gen_hero_assets.py
    hero_assets/logo.png        khata wordmark, RGBA, sized to the front cover (148 × 210 mm)
    hero_assets/pen_label.png   Gelly Roll barrel print, RGBA, wraps the barrel (u = around, v = along)
    hero_assets/ink.png         handwriting mask for the open page (white on black)
"""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

H = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(H, "hero_assets")
os.makedirs(D, exist_ok=True)


def vfont(path, size, wght=None):
    f = ImageFont.truetype(path, size)
    if wght:
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
    return f


# ---------------------------------------------------------------- cover logo (10 px / mm → 1480 × 2100)
CW, CH = 1480, 2100
im = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
size = 150
f = vfont(os.path.join(H, "fonts", "Jost.ttf"), size, 600)
track = -0.035 * size
x = 0
glyphs = []
for ch in "khata":
    glyphs.append((ch, x))
    x += d.textlength(ch, font=f) + track
word_w = x - track
x0, base = (CW - word_w) / 2, CH * 0.225 + size * 0.22
INK = (240, 235, 229, 255)
for ch, gx in glyphs:
    d.text((x0 + gx, base), ch, font=f, fill=INK, anchor="ls")
kha_w = glyphs[3][1] - track
d.rectangle((x0 + size * 0.02, base + size * 0.14, x0 + kha_w - size * 0.04, base + size * 0.215), fill=INK)
im.save(f"{D}/logo.png")

# ---------------------------------------------------------------- pen barrel label
# barrel: 7.9 mm diameter → 24.8 mm around; printed zone is 118 mm long. 20 px / mm.
LW, LH = int(118 * 20), int(24.8 * 20)
lab = Image.new("RGBA", (LW, LH), (0, 0, 0, 0))
d = ImageDraw.Draw(lab)
BLK = (14, 14, 16, 255)
cy = LH * 0.5
big = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Black.ttf", 118)
small = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 44, index=1)
x = 480


def spiral(cx, cy, r, width):
    pts = []
    for i in range(0, 220):
        a = i / 220 * math.tau * 2.25
        rr = r * (1 - i / 220 * 0.8)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.line(pts, fill=BLK, width=width, joint="curve")


top = cy - 92
for part in ("GELLY R", "LL"):
    d.text((x, top), part, font=big, fill=BLK, anchor="la")
    x += d.textlength(part, font=big)
    if part == "GELLY R":
        spiral(x + 50, top + 76, 44, 17)   # the wordmark's spiral "O"
        x += 104
x += 50
d.text((x, top + 4), "08", font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 112, index=1), fill=BLK, anchor="la")
d.text((480, top + 150), "JAPAN / JAPON / JAPÓN", font=small, fill=BLK, anchor="la")
d.text((1080, top + 150), "SAKURA", font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Black.ttf", 44), fill=BLK, anchor="la")
# white stock label with barcode
bx0, bx1 = 1690, 2330
d.rounded_rectangle((bx0, cy - 96, bx1, cy + 100), 6, fill=(248, 248, 246, 255))
tiny = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 36)
d.text((bx0 + 16, cy - 90), "XPGB08#50", font=tiny, fill=BLK)
random.seed(8)
bxx = bx0 + 16
while bxx < bx1 - 24:
    w = random.choice((3, 3, 5, 8))
    d.rectangle((bxx, cy - 46, bxx + w, cy + 44), fill=BLK)
    bxx += w + random.choice((3, 5, 8))
d.text((bx0 + 16, cy + 52), "#37819", font=tiny, fill=BLK)
d.text((bx0 + 250, cy + 52), "084511378193", font=tiny, fill=BLK)
lab.transpose(Image.FLIP_LEFT_RIGHT).save(f"{D}/pen_label.png")  # the barrel UVs run nib→tail, mirrored

# ---------------------------------------------------------------- handwriting (page 145.5 × 205 mm, 10 px / mm)
PWp, PHp = 1455, 2050
ink = Image.new("L", (PWp, PHp), 0)
hand = vfont(os.path.join(H, "fonts", "Caveat.ttf"), 210, 500)
order = Image.new("L", (PWp, PHp), 255)   # when the pen reaches each pixel: 0 → 255, line by line
LINES = ("write your soul,", "not just words.")
meta = []
for i, line in enumerate(LINES):
    layer = Image.new("L", (PWp, 400), 0)
    ImageDraw.Draw(layer).text((0, 280), line, font=hand, fill=255, anchor="ls")
    layer = layer.rotate(1.4 - i * 0.9, resample=Image.BICUBIC, center=(0, 280))
    lx, ly = 170 + i * 64, int(PHp * 0.34) + i * 250
    ink.paste(layer, (lx, ly - 280), layer)
    w = int(ImageDraw.Draw(layer).textlength(line, font=hand))
    meta.append(dict(x=lx, y=ly, w=w))
    band = Image.linear_gradient("L").rotate(90, expand=True).resize((w + 40, 250))   # left dark → right bright
    lo, hi = 255 * i / len(LINES) + 2, 255 * (i + 1) / len(LINES) - 2
    band = band.point(lambda v: int(lo + (hi - lo) * v / 255))
    order.paste(band, (lx - 20, ly - 190))
order.save(f"{D}/order.png")
import json
json.dump(dict(w=PWp, h=PHp, lines=meta), open(f"{D}/ink.json", "w"))
# gel ink pools at stroke ends and thins mid-stroke: break up the perfect font fill a little
noise = Image.effect_noise((PWp, PHp), 26).filter(ImageFilter.GaussianBlur(2.2))
ink = Image.composite(ink, Image.new("L", ink.size, 0), noise.point(lambda v: 255 if v > 92 else int(v * 2.4)))
ink.filter(ImageFilter.GaussianBlur(0.7)).save(f"{D}/ink.png")
print("hero assets ok")
