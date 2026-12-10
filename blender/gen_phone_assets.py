"""
Generates every 2D texture the phone scene needs (system python + Pillow):
    python3 blender/gen_phone_assets.py

    phone_assets/icons/icon_XX.png   original app-icon designs (no real logos)
    phone_assets/badges/badge_X.png  red notification badges
    phone_assets/cards/card_X.png    notification banners
    phone_assets/feed.png            tall doom-scroll feed (from phone_assets/feed_src/*.webp|png)
    phone_assets/overlay.png         status bar, island, stacked banners (RGBA, full phone front)
    phone_assets/mask.png            lit screen area (white) vs bezel (black)
"""
import glob, math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "phone_assets")
for sub in ("icons", "badges", "cards", "feed_src"):
    os.makedirs(os.path.join(D, sub), exist_ok=True)
random.seed(4)


def font(size, weight="Bold"):
    try:
        f = ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", size)
        f.set_variation_by_name(weight)
        return f
    except Exception:
        return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size, index=1 if weight != "Regular" else 0)


def gradient(size, c0, c1, angle=60):
    w, h = size
    g = Image.new("RGB", size)
    px = g.load()
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    for y in range(h):
        for x in range(w):
            t = min(1, max(0, ((x / w - 0.5) * ca + (y / h - 0.5) * sa) + 0.5))
            px[x, y] = tuple(int(c0[i] + (c1[i] - c0[i]) * t) for i in range(3))
    return g


# ---------------------------------------------------------------- icons
S = 512
W = (255, 255, 255)


def g_play(d):  d.polygon([(190, 150), (190, 362), (372, 256)], fill=W)
def g_heart(d):
    d.ellipse((130, 150, 266, 286), fill=W); d.ellipse((246, 150, 382, 286), fill=W)
    d.polygon([(140, 250), (372, 250), (256, 390)], fill=W)
def g_chat(d):
    d.rounded_rectangle((120, 140, 392, 330), 70, fill=W); d.polygon([(170, 310), (160, 400), (250, 325)], fill=W)
def g_cam(d):
    d.rounded_rectangle((116, 116, 396, 396), 80, outline=W, width=30); d.ellipse((196, 196, 316, 316), outline=W, width=30)
    d.ellipse((326, 150, 360, 184), fill=W)
def g_bolt(d):  d.polygon([(290, 100), (160, 290), (250, 290), (220, 412), (360, 220), (270, 220)], fill=W)
def g_ring(d):  d.ellipse((126, 126, 386, 386), outline=W, width=44)
def g_mail(d):
    d.rounded_rectangle((110, 160, 402, 352), 30, outline=W, width=28); d.line([(120, 175), (256, 280), (392, 175)], fill=W, width=28)
def g_bag(d):
    d.rounded_rectangle((140, 200, 372, 400), 30, fill=W); d.arc((196, 120, 316, 260), 180, 360, fill=W, width=26)
def g_star(d):
    p = []
    for i in range(10):
        r = 150 if i % 2 == 0 else 62
        a = -math.pi / 2 + i * math.pi / 5
        p.append((256 + r * math.cos(a), 262 + r * math.sin(a)))
    d.polygon(p, fill=W)
def g_bell(d):
    d.pieslice((146, 130, 366, 420), 180, 360, fill=W); d.rectangle((146, 270, 366, 340), fill=W)
    d.rounded_rectangle((120, 330, 392, 364), 16, fill=W); d.ellipse((228, 368, 284, 420), fill=W)
def g_video(d):
    d.rounded_rectangle((100, 170, 320, 342), 40, fill=W); d.polygon([(330, 256), (412, 190), (412, 322)], fill=W)
def g_bars(d):
    for i, h in enumerate((120, 200, 150, 240)):
        d.rounded_rectangle((128 + i * 70, 390 - h, 174 + i * 70, 390), 16, fill=W)
def g_pin(d):
    d.ellipse((166, 110, 346, 290), fill=W); d.polygon([(186, 250), (326, 250), (256, 410)], fill=W)
def text(t, size=300):
    def f(d):
        d.text((256, 262), t, font=font(size, "Heavy"), fill=W, anchor="mm")
    return f


ICONS = [
    ((0, 200, 215), (0, 110, 255), g_cam), ((12, 12, 14), (40, 40, 48), g_play), ((255, 130, 0), (255, 70, 20), g_play),
    ((30, 120, 255), (0, 80, 220), text("e")), ((40, 210, 110), (10, 170, 80), g_chat), ((255, 220, 0), (255, 190, 0), g_bolt),
    ((130, 60, 255), (220, 60, 200), g_ring), ((0, 170, 255), (0, 120, 240), g_mail), ((255, 90, 0), (255, 50, 80), g_heart),
    ((20, 20, 24), (60, 60, 70), text("X", 280)), ((255, 70, 150), (255, 120, 90), g_bag), ((90, 80, 255), (60, 40, 200), g_video),
    ((255, 180, 0), (255, 120, 0), g_star), ((235, 30, 60), (180, 0, 60), g_bell), ((0, 200, 190), (0, 150, 220), g_bars),
    ((30, 30, 34), (10, 10, 12), text("N", 300)), ((255, 60, 60), (255, 130, 60), g_pin), ((120, 220, 60), (40, 180, 60), text("$")),
    ((250, 250, 250), (220, 220, 226), None), ((170, 70, 255), (90, 40, 230), text("@", 280)), ((255, 40, 100), (120, 0, 220), text("#", 290)),
    ((0, 140, 255), (0, 220, 200), text("!", 320)), ((255, 110, 30), (255, 200, 60), text("%", 280)), ((40, 40, 46), (255, 40, 90), g_heart),
]
for i, (c0, c1, glyph) in enumerate(ICONS):
    im = gradient((S, S), c0, c1)
    d = ImageDraw.Draw(im)
    if glyph:
        glyph(d)
    else:  # the "light" icon gets a coloured ring so it is not blank
        d.ellipse((126, 126, 386, 386), outline=(255, 60, 80), width=44); d.ellipse((216, 216, 296, 296), fill=(60, 120, 255))
    # faint top sheen like a real icon
    sheen = Image.new("L", (S, S), 0)
    ImageDraw.Draw(sheen).ellipse((-200, -420, S + 200, 190), fill=38)
    im = Image.composite(Image.new("RGB", (S, S), W), im, sheen)
    im.resize((256, 256), Image.LANCZOS).save(f"{D}/icons/icon_{i:02d}.png")

# ---------------------------------------------------------------- badges
for i, t in enumerate(("1", "3", "7", "12", "47", "99+")):
    im = Image.new("RGB", (256, 256), (255, 48, 42))
    ImageDraw.Draw(im).text((128, 132), t, font=font(150 if len(t) < 3 else 104), fill=W, anchor="mm")
    im.save(f"{D}/badges/badge_{i}.png")

# ---------------------------------------------------------------- notification cards
NOTES = [
    ("Streak ending!", "Open now or lose your 212 day streak", 13), ("47 new likes", "People are reacting to your post", 0),
    ("You're missing out", "12 friends are live right now", 11), ("Flash sale", "Ends in 02:00 — don't miss this", 10),
    ("Someone mentioned you", "\"lol have you seen this??\"", 19), ("Up next", "Because you watched for 3 hours", 2),
    ("9 unread messages", "and 31 group chats", 4), ("Trending near you", "Everyone is talking about this", 20),
]


def card(title, body, icon_i, w=1240, h=320, alpha=255):
    im = Image.new("RGBA", (w, h), (236, 236, 240, alpha))
    d = ImageDraw.Draw(im)
    ic = Image.open(f"{D}/icons/icon_{icon_i:02d}.png").resize((200, 200), Image.LANCZOS)
    m = Image.new("L", (200, 200), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 199, 199), 46, fill=255)
    im.paste(ic, (60, 60), m)
    d.text((310, 78), title, font=font(72, "Bold"), fill=(16, 16, 18, 255))
    d.text((310, 176), body, font=font(60, "Regular"), fill=(60, 60, 66, 255))
    d.text((w - 60, 84), "now", font=font(50, "Regular"), fill=(120, 120, 128, 255), anchor="ra")
    return im


for i, (t, b, ic) in enumerate(NOTES):
    card(t, b, ic).convert("RGB").save(f"{D}/cards/card_{i}.png")

# ---------------------------------------------------------------- feed
FW, FH = 720, 1560  # one screen
srcs = sorted(glob.glob(f"{D}/feed_src/*"))
posts = []
CAPS = ["wait for it… #fyp #viral", "POV: it's 3am again", "you won't believe part 7", "no thoughts just scroll #foryou",
        "tag someone who needs this", "watch till the end!!"]
for i in range(max(6, len(srcs))):
    if srcs:
        im = Image.open(srcs[i % len(srcs)]).convert("RGB")
        s = max(FW / im.width, FH / im.height)
        im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
        x, y = (im.width - FW) // 2, (im.height - FH) // 2
        im = im.crop((x, y, x + FW, y + FH))
    else:
        im = gradient((FW, FH), ICONS[i][0], ICONS[i + 3][1], 90)
    # darken the bottom for the caption, like every short-video app does
    shade = Image.new("L", (FW, FH), 0)
    sd = ImageDraw.Draw(shade)
    for y in range(500):
        sd.line([(0, FH - 1 - y), (FW, FH - 1 - y)], fill=int(150 * (1 - y / 500) ** 1.5))
    im = Image.composite(Image.new("RGB", (FW, FH), (0, 0, 0)), im, shade)
    d = ImageDraw.Draw(im)
    d.text((36, FH - 250), f"@user_{random.randint(1000, 9999)}", font=font(38, "Bold"), fill=W)
    d.text((36, FH - 196), CAPS[i % len(CAPS)], font=font(34, "Regular"), fill=W)
    d.rectangle((0, FH - 8, int(FW * random.uniform(0.2, 0.9)), FH), fill=(255, 60, 90))
    for k, cnt in enumerate((f"{random.randint(80, 990)}K", f"{random.randint(2, 60)}K", f"{random.randint(1, 30)}K")):
        cy = FH - 700 + k * 160
        if k == 0:
            hd = Image.new("RGB", (512, 512), 0); g_heart(ImageDraw.Draw(hd))
            hd = hd.convert("L").resize((110, 110), Image.LANCZOS)
            im.paste(Image.new("RGB", (110, 110), (255, 50, 90)), (FW - 132, cy - 50), hd)
        else:
            d.ellipse((FW - 116, cy - 36, FW - 44, cy + 36), fill=W)
        d.text((FW - 80, cy + 66), cnt, font=font(28, "Bold"), fill=W, anchor="mm")
    posts.append(im)
feed = Image.new("RGB", (FW, FH * len(posts)))
for i, p in enumerate(posts):
    feed.paste(p, (0, i * FH))
feed.save(f"{D}/feed.png")
open(f"{D}/feed_count.txt", "w").write(str(len(posts)))

# ---------------------------------------------------------------- overlay + mask (10 px per mm, phone front 71.5 × 147 mm)
PW, PH = 715, 1470
B, RAD = 17, 100  # bezel px, screen corner radius
mask = Image.new("L", (PW, PH), 0)
ImageDraw.Draw(mask).rounded_rectangle((B, B, PW - B, PH - B), RAD, fill=255)
mask.save(f"{D}/mask.png")

ov = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
d.rounded_rectangle((PW / 2 - 105, 46, PW / 2 + 105, 106), 30, fill=(0, 0, 0, 255))  # island
d.text((92, 76), "2:47", font=font(34, "Bold"), fill=(255, 255, 255, 255), anchor="lm")
d.rounded_rectangle((PW - 150, 60, PW - 86, 92), 9, outline=(255, 255, 255, 255), width=3)
d.rectangle((PW - 146, 64, PW - 136, 88), fill=(255, 59, 48, 255))  # 9% battery, red
for i in range(4):  # stacked banners pushing the feed down
    c = card(*NOTES[i], alpha=232).resize((PW - 2 * B - 28, 172), Image.LANCZOS)
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, c.width - 1, c.height - 1), 44, fill=232)
    ov.paste(c, (B + 14, 132 + i * 186), m)
ov.save(f"{D}/overlay.png")
print("assets ok:", len(ICONS), "icons,", len(posts), "feed posts")

# ---------------------------------------------------------------- animated overlay (seamless 48-frame loop)
# A new banner slams in every 8 frames and shoves the stack down; 6 banners = one full cycle.
LOOP, STEP = 48, 186
os.makedirs(f"{D}/overlay_seq", exist_ok=True)
banners = []
for i in range(6):
    c = card(*NOTES[i], alpha=236).resize((PW - 2 * B - 28, 172), Image.LANCZOS)
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, c.width - 1, c.height - 1), 44, fill=236)
    banners.append((c, m))
for f in range(LOOP):
    n, fr = f // 8, 1 - (1 - min(1, (f % 8) / 8 * 2.2)) ** 3
    fo = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    for j in range(5, -1, -1):  # slot 0 = newest
        c, m = banners[(n - j) % 6]
        y = int(132 + (j - 1 + fr) * STEP)
        if j == 5:
            m = m.point(lambda v: int(v * (1 - fr)))  # oldest fades as it is pushed out
        fo.paste(c, (B + 14, y), m)
    d = ImageDraw.Draw(fo)
    d.rectangle((0, 0, PW, 120), fill=(0, 0, 0, 0))  # banners enter from under the status bar
    d.rounded_rectangle((PW / 2 - 105, 46, PW / 2 + 105, 106), 30, fill=(0, 0, 0, 255))
    d.text((92, 76), "2:47", font=font(34, "Bold"), fill=(255, 255, 255, 255), anchor="lm")
    d.rounded_rectangle((PW - 150, 60, PW - 86, 92), 9, outline=(255, 255, 255, 255), width=3)
    d.rectangle((PW - 146, 64, PW - 136, 88), fill=(255, 59, 48, 255))
    fo.save(f"{D}/overlay_seq/ov_{f + 1:04d}.png")
print("overlay loop ok")
