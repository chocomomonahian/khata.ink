"""
Handwriting for the story film (system python + Pillow):  python3 blender/gen_story_assets.py
    story_assets/p00_ink.png  p00_order.png  p00.json   the statement the pen writes on camera
    story_assets/p01_ink.png … p10_ink.png              the pages that fill up as time passes
Every glyph is set on its own with a little drift in size, angle and baseline, so no two letters
are identical the way a font's are. Page = 145.5 × 205 mm at 10 px / mm.
"""
import json, math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

H = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(H, "story_assets")
os.makedirs(D, exist_ok=True)
PW, PH = 1455, 2050
FONT = os.path.join(H, "fonts", "Caveat.ttf")


def font(size, wght=500):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_axes([wght])
    except Exception:
        pass
    return f


def write(canvas, text, x, y, size, rng, slope=0.0, loose=1.0):
    """Hand-set one line; returns the x where it ended."""
    f = font(size, rng.choice((480, 500, 520)))
    d = ImageDraw.Draw(canvas)
    x0, pad = x, size
    for ch in text:
        adv = d.textlength(ch, font=f)
        if ch == " ":
            x += adv * rng.uniform(0.85, 1.35)
            continue
        tile = Image.new("L", (int(adv + 2 * pad), int(size * 2.4)), 0)
        ImageDraw.Draw(tile).text((pad, size * 1.5), ch, font=f, fill=255, anchor="ls")
        tile = tile.rotate(rng.uniform(-3.2, 3.2) * loose, resample=Image.BICUBIC, center=(pad, size * 1.5))
        s = 1 + rng.uniform(-0.06, 0.06) * loose
        tile = tile.resize((max(1, int(tile.width * s)), max(1, int(tile.height * s))), Image.BICUBIC)
        yy = y + slope * (x - x0) + rng.uniform(-3.5, 3.5) * loose * size / 120
        canvas.paste(255, (int(x - pad * s), int(yy - size * 1.5 * s)), tile)
        x += adv * s + rng.uniform(-1.5, 2.0) * size / 120
    return x


def finish(ink, seed):
    """Gel ink thins mid-stroke and pools at the ends: break the even fill, then soften the edge."""
    random.seed(seed)
    noise = Image.effect_noise(ink.size, 26).filter(ImageFilter.GaussianBlur(2.2))
    ink = Image.composite(ink, Image.new("L", ink.size, 0), noise.point(lambda v: 255 if v > 88 else int(v * 2.6)))
    return ink.filter(ImageFilter.GaussianBlur(0.7))


# ---------------------------------------------------------------- p00: the statement, with the order the pen lays it down
rng = random.Random(11)
ink = Image.new("L", (PW, PH), 0)
order = Image.new("L", (PW, PH), 255)
LINES = ("write your soul,", "not just words.")
meta = []
for i, line in enumerate(LINES):
    lx, ly = 170 + i * 64, int(PH * 0.34) + i * 250
    slope = -0.024 + i * 0.016
    ex = write(ink, line, lx, ly, 210, rng, slope, loose=0.8)
    w = int(ex - lx)
    meta.append(dict(x=lx, y=ly, w=w, slope=slope))
    band = Image.linear_gradient("L").rotate(90, expand=True).resize((w + 60, 250))
    lo, hi = 255 * i / len(LINES) + 2, 255 * (i + 1) / len(LINES) - 2
    order.paste(band.point(lambda v: int(lo + (hi - lo) * v / 255)), (lx - 30, ly - 190))
finish(ink, 1).save(f"{D}/p00_ink.png")
order.save(f"{D}/p00_order.png")
json.dump(dict(w=PW, h=PH, lines=meta), open(f"{D}/p00.json", "w"))

# ---------------------------------------------------------------- p01…p10: days going by
PAGES = [
    ["day 1", "", "i don't know what to", "write. so i am writing", "that.", "", "it is quiet in here."],
    ["day 2", "", "things i noticed today:", "~ the kettle, before it sings", "~ rain on the tin roof", "~ my own handwriting,", "   after years"],
    ["day 5", "", "maa called. i listened", "the whole way through", "for once.", "", "she laughed at the end.", "i wrote that down so", "i can keep it."],
    ["day 9", "", "an idea, half formed.", "@", "it does not have to be", "good yet. it only has", "to be mine."],
    ["day 14", "", "load-shedding tonight.", "candle, cha, this page.", "", "nothing buzzed.", "nothing asked me", "for anything."],
    ["day 21", "", "what i actually want:", "1. mornings without a screen", "2. to finish one thing", "3. to call people back", "4. sleep"],
    ["day 30", "", "read day 1 again.", "that person was so", "afraid of an empty page.", "", "look at all of this."],
    ["day 44", "", "the rickshaw bells on", "road 11 sound different", "when you are not", "wearing headphones.", "", "who knew."],
    ["day 61", "", "some days it is one line.", "", "that still counts."],
    ["day 90", "", "still here.", "still writing."],
]
for n, lines in enumerate(PAGES, start=1):
    rng = random.Random(100 + n)
    im = Image.new("L", (PW, PH), 0)
    size = rng.choice((112, 118, 124))
    y = 330 + rng.randint(-30, 40)
    x0 = 150 + rng.randint(-10, 30)
    for k, line in enumerate(lines):
        if line == "@":       # a small drawing: a spiral that turns into an arrow
            d = ImageDraw.Draw(im); cx, cy = x0 + 330, y + 120
            pts = [(cx + (14 + i * 0.62) * math.cos(i / 9), cy + (14 + i * 0.62) * math.sin(i / 9) * 0.8) for i in range(210)]
            d.line(pts, fill=255, width=7, joint="curve")
            d.line([pts[-1], (cx + 330, cy - 90)], fill=255, width=7)
            d.line([(cx + 330, cy - 90), (cx + 285, cy - 96)], fill=255, width=7); d.line([(cx + 330, cy - 90), (cx + 312, cy - 46)], fill=255, width=7)
            y += 330
            continue
        if line:
            big = k == 0
            write(im, line, x0 + rng.randint(-8, 14), y, int(size * (1.25 if big else 1)), rng, rng.uniform(-0.02, 0.012))
            if big:           # the date gets an underline, drawn fast
                d = ImageDraw.Draw(im)
                d.line([(x0 - 6, y + 34), (x0 + 150, y + 26), (x0 + 330, y + 30)], fill=255, width=6, joint="curve")
        y += int(size * (1.32 if line else 0.8))
    finish(im, n).save(f"{D}/p{n:02d}_ink.png")
print("story assets ok:", 1 + len(PAGES), "pages")
