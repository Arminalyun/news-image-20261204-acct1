"""Build the news-image-20261204 entry (account 1, @arminalyunan).

Draws a flat-vector front page, "THE WORLD IN ONE DAY — FRIDAY, 4 DECEMBER
2026", with 31 verified stories of Friday 4 December 2026:
  3 hero scenes + 5 medium scenes + 5 small scenes = 13 illustrated cards,
  18 more in the ALSO ON list, a world map with 13 pins, a UTC timeline,
  a numbers strip and a date check.

Deterministic: no randomness, no clock, no network. Pillow only.
Run:  python3 build.py            (writes entry.png next to this file)
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from land import LAND  # noqa: E402  (world land polygons, Natural Earth 110m)

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (246, 239, 224)
PAPER_DK = (238, 229, 206)
INK = (26, 26, 26)
NAVY = (27, 42, 74)
NAVY_LT = (46, 64, 104)
RED = (178, 39, 30)
RED_DK = (146, 43, 33)
GOLD = (201, 162, 39)
GOLD_BG = (245, 233, 196)
GREEN = (30, 122, 52)
AMBER = (183, 121, 31)
CARD = (255, 255, 255)
BORDER = (201, 191, 165)
MUTED = (84, 76, 60)
LAND_FILL = (216, 200, 154)
LAND_EDGE = (160, 140, 100)
OCEAN = (239, 231, 211)
MAP_OCEAN = (30, 55, 92)          # dark navy map so red pins stand out
MAP_GRAT = (58, 88, 138)

# ---------------------------------------------------------------- fonts
FD = "/usr/share/fonts/truetype/dejavu"
FL = "/usr/share/fonts/truetype/liberation"


def F(path, size):
    return ImageFont.truetype(path, size)


SERIF_B = lambda s: F(f"{FD}/DejaVuSerif-Bold.ttf", s)      # noqa: E731
SERIF = lambda s: F(f"{FD}/DejaVuSerif.ttf", s)             # noqa: E731
SANS = lambda s: F(f"{FL}/LiberationSans-Regular.ttf", s)   # noqa: E731
SANS_B = lambda s: F(f"{FL}/LiberationSans-Bold.ttf", s)    # noqa: E731
SANS_I = lambda s: F(f"{FL}/LiberationSans-Italic.ttf", s)  # noqa: E731


class HiDPI:
    """Draw wrapper: shapes go to the 1024 canvas, TEXT is drawn 2x on a
    transparent overlay and downscaled with LANCZOS, so glyph edges stay
    crisp without changing any layout. textlength() still reports 1x
    metrics, so wrapping is unchanged. Deterministic."""

    def __init__(self, base, overlay_draw, scale=2):
        self._base = base
        self._od = overlay_draw
        self._s = scale
        self._fonts = {}

    def __getattr__(self, name):
        return getattr(self._base, name)

    def text(self, xy, text, font=None, fill=None, **kw):
        f2 = self._big(font)
        self._od.text((xy[0] * self._s, xy[1] * self._s), text,
                      font=f2, fill=fill, **kw)

    def _big(self, font):
        if font is None:
            return None
        key = (font.path, font.size)
        f = self._fonts.get(key)
        if f is None:
            f = ImageFont.truetype(font.path, font.size * self._s)
            self._fonts[key] = f
        return f


# ---------------------------------------------------------------- helpers
def wrap(d, text, font, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_ls(d, cx, y, text, font, fill, spacing=3):
    """Letter-spaced text centred on cx."""
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=font, fill=fill)
        x += w + spacing


def chip(d, x, y, text, font, bg, fg=(255, 255, 255), pad=4, h=13):
    """Small rounded label; returns its right edge."""
    w = int(d.textlength(text, font=font)) + pad * 2
    d.rounded_rectangle([x, y, x + w, y + h], radius=2, fill=bg)
    d.text((x + pad, y + 1), text, font=font, fill=fg)
    return x + w


REGION_COLOR = {
    "E. EUROPE": (108, 52, 131),
    "MIDDLE EAST": (146, 43, 33),
    "SE ASIA": (147, 81, 22),
    "OCEANIA": (17, 120, 100),
    "E. ASIA": (26, 82, 118),
    "N. AMERICA": (46, 64, 83),
    "S. ASIA": (126, 81, 9),
    "W. EUROPE": (93, 109, 126),
    "GLOBAL": (97, 106, 107),
    "AFRICA": (120, 66, 18),
    "S. AMERICA": (20, 90, 50),
}


def footer_row(d, x, y, w, region, status, source, font_size=8):
    """Region chip + CONFIRMED/REPORTED chip + source, right aligned."""
    f = SANS_B(font_size)
    fx = x
    fx = chip(d, fx, y, region, f, REGION_COLOR[region]) + 3
    st_bg = GREEN if status == "CONFIRMED" else AMBER
    fx = chip(d, fx, y, status, f, st_bg) + 3
    sf = SANS(font_size)
    sw = d.textlength(source, font=sf)
    d.text((x + w - sw, y + 1), source, font=sf, fill=MUTED)


def num_badge(d, cx, cy, n, r=12):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=RED, outline=(255, 255, 255), width=2)
    f = SANS_B(13 if r >= 12 else 10)
    tw = d.textlength(str(n), font=f)
    d.text((cx - tw / 2, cy - 7 if r >= 12 else cy - 6), str(n), font=f, fill=(255, 255, 255))


# ---------------------------------------------------------------- scenes
# Each scene draws in a 100 x 60 design space mapped onto (x, y, w, h).
class Sc:
    def __init__(self, d, x, y, w, h):
        self.d = d
        self.x, self.y, self.w, self.h = x, y, w, h
        self.u, self.v = w / 100.0, h / 60.0

    def X(self, fx):
        return self.x + fx * self.u

    def Y(self, fy):
        return self.y + fy * self.v

    def rect(self, x0, y0, x1, y1, **kw):
        self.d.rectangle([self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)], **kw)

    def ell(self, x0, y0, x1, y1, **kw):
        self.d.ellipse([self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)], **kw)

    def poly(self, pts, **kw):
        self.d.polygon([(self.X(a), self.Y(b)) for a, b in pts], **kw)

    def line(self, pts, **kw):
        self.d.line([(self.X(a), self.Y(b)) for a, b in pts], **kw)

    def text(self, fx, fy, s, font, fill):
        self.d.text((self.X(fx), self.Y(fy)), s, font=font, fill=fill)


def scene_kyiv(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    # night sky: gradient bands + horizon glow
    s.rect(0, 0, 100, 16, fill=(34, 48, 74))
    s.rect(0, 16, 100, 32, fill=(44, 62, 90))
    s.rect(0, 32, 100, 38, fill=(56, 74, 104))
    s.rect(0, 38, 100, 60, fill=(28, 40, 62))         # ground
    # crescent moon + stars
    s.ell(86, 4, 95, 13, fill=(240, 232, 200))
    s.ell(89, 3, 96, 12, fill=(34, 48, 74))
    for sx, sy in ((10, 6), (22, 4), (34, 9), (48, 5), (62, 7), (76, 4),
                   (16, 14), (40, 13), (70, 12), (96, 18), (6, 22), (28, 18)):
        s.ell(sx, sy, sx + 1.4, sy + 1.4, fill=(255, 255, 255))
    # skyline: varied towers with lit windows in two tones
    for bx, bw, bh in ((2, 12, 20), (15, 9, 28), (25, 14, 16), (40, 8, 24),
                       (64, 10, 22), (76, 12, 18)):
        s.rect(bx, 38 - bh, bx + bw, 38, fill=(21, 30, 48))
        for wy in range(38 - bh + 3, 35, 5):
            for wx in range(int(bx) + 2, int(bx + bw) - 2, 4):
                col = (232, 196, 90) if (wx + wy) % 8 < 5 else (170, 195, 225)
                s.rect(wx, wy, wx + 1.6, wy + 2.6, fill=col)
    # antenna tower with red beacon
    s.line([(19, 10), (19, 38)], fill=(21, 30, 48), width=2)
    s.ell(18, 8, 20, 10, fill=(230, 60, 40))
    # domed church, right, with gold dome + cross
    s.rect(80, 26, 94, 38, fill=(26, 36, 56))
    s.ell(81, 18, 93, 28, fill=(201, 162, 39))
    s.line([(87, 12), (87, 18)], fill=(201, 162, 39), width=1)
    s.line([(84, 15), (90, 15)], fill=(201, 162, 39), width=1)
    s.rect(84, 30, 86, 34, fill=(232, 196, 90))
    s.rect(88, 30, 90, 34, fill=(232, 196, 90))
    # candle glow on the ground
    s.ell(42, 44, 58, 50, fill=(72, 82, 112))
    s.ell(33, 45, 43, 49, fill=(66, 76, 106))
    # memorial candles: tall centre (wax drip, teardrop flame) + 2 more
    s.rect(46, 22, 54, 46, fill=(245, 241, 228))
    s.rect(46, 22, 54, 25, fill=(214, 205, 182))
    s.rect(47, 30, 48, 44, fill=(228, 220, 200))
    s.ell(47, 10, 53, 20, fill=(255, 196, 80))
    s.poly([(50, 11), (48.2, 17), (50, 20), (51.8, 17)], fill=(255, 176, 32))
    s.ell(49.2, 15, 50.8, 20, fill=(255, 226, 120))
    s.rect(36, 30, 40, 46, fill=(245, 241, 228))
    s.ell(35, 22, 41, 30, fill=(255, 196, 80))
    s.poly([(38, 23), (36.8, 27), (38, 30), (39.2, 27)], fill=(255, 176, 32))
    s.ell(37.4, 26, 38.6, 29, fill=(255, 226, 120))
    s.rect(58, 36, 61, 46, fill=(245, 241, 228))
    s.ell(57, 32, 62, 38, fill=(255, 196, 80))
    s.poly([(59.5, 32.5), (58.6, 35.5), (59.5, 37.5), (60.4, 35.5)], fill=(255, 176, 32))
    # flowers at the foot of the candles
    for fx, fy, col in ((43, 47, (200, 60, 60)), (45, 48, (240, 240, 240)),
                        (55, 47, (200, 60, 60)), (57, 48, (240, 240, 240)),
                        (41, 48, (200, 60, 60))):
        s.ell(fx, fy, fx + 1.6, fy + 1.6, fill=col)
    # Ukrainian flag at half-mast, wavy fold
    s.line([(64, 8), (64, 38)], fill=(200, 200, 200), width=2)
    s.ell(63, 6, 65, 8, fill=(220, 220, 220))
    s.poly([(64, 15), (74, 16), (74, 19), (64, 18)], fill=(0, 87, 183))
    s.poly([(64, 18), (74, 19), (74, 23), (64, 22)], fill=(255, 215, 0))


def scene_hormuz(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    # dramatic sky: gradient bands, sun with rays, clouds, birds
    s.rect(0, 0, 100, 14, fill=(150, 195, 220))
    s.rect(0, 14, 100, 30, fill=(126, 178, 205))
    s.ell(78, 4, 92, 18, fill=(255, 214, 90))         # sun
    import math as _m
    for ang in range(0, 360, 45):
        r = _m.radians(ang)
        s.line([(85 + 9 * _m.cos(r), 11 + 9 * _m.sin(r)),
                (85 + 13 * _m.cos(r), 11 + 13 * _m.sin(r))],
               fill=(255, 214, 90), width=2)
    for cx, cy in ((12, 8), (30, 5), (58, 9)):
        s.ell(cx, cy, cx + 14, cy + 5, fill=(240, 246, 250))
        s.ell(cx + 4, cy - 2, cx + 12, cy + 3, fill=(250, 252, 254))
    for bx, by in ((44, 8), (50, 12), (38, 14)):
        s.line([(bx, by), (bx + 2, by - 2), (bx + 4, by)], fill=(60, 60, 60), width=1)
    # sea: layered waves, whitecaps, deep band
    s.rect(0, 30, 100, 60, fill=(38, 98, 140))
    s.rect(0, 52, 100, 60, fill=(28, 80, 120))
    for wy in (36, 44, 52):
        s.line([(0, wy), (100, wy)], fill=(120, 180, 210), width=2)
    for wx in (6, 26, 46, 66, 86):
        s.ell(wx, 46, wx + 8, 49, fill=(180, 215, 235))
    # tanker: hull + waterline stripe, stacked containers, bridge, funnel
    s.rect(14, 34, 66, 46, fill=(40, 40, 44))
    s.rect(14, 44, 66, 46, fill=(24, 24, 28))
    s.rect(14, 42, 66, 44, fill=(178, 39, 30))
    s.ell(8, 44, 16, 50, fill=(220, 235, 245))        # bow wave
    s.ell(66, 45, 74, 49, fill=(200, 225, 240))       # wake foam
    s.line([(0, 48), (12, 47)], fill=(180, 215, 235), width=2)
    cont_cols = [(178, 39, 30), (26, 82, 118), (30, 122, 52), (220, 120, 30)]
    for i, cx in enumerate((18, 28, 38, 48)):
        s.rect(cx, 28, cx + 9, 34, fill=cont_cols[i])
        s.rect(cx, 23, cx + 9, 28, fill=cont_cols[(i + 2) % 4])
        s.line([(cx, 28), (cx + 9, 28)], fill=(20, 20, 20), width=1)
    s.rect(58, 24, 70, 34, fill=(240, 240, 240))      # bridge tower
    for wy in (26, 30):
        for wx in (60, 64, 67):
            s.rect(wx, wy, wx + 2.4, wy + 2, fill=(30, 90, 140))
    s.rect(60, 20, 64, 24, fill=(60, 60, 60))         # radar mast
    s.ell(61, 18, 63, 20, fill=(230, 60, 40))
    s.rect(70, 26, 74, 34, fill=(90, 30, 30))         # funnel
    s.ell(70, 20, 78, 26, fill=(120, 120, 120))       # funnel smoke
    s.ell(73, 15, 81, 21, fill=(140, 140, 140))
    s.line([(15, 30), (15, 26)], fill=(200, 200, 200), width=1)  # stern flag
    s.poly([(15, 26), (20, 27.5), (15, 29)], fill=(178, 39, 30))
    # explosion burst with sparks + smoke column + fire glow on water
    s.ell(76, 38, 94, 46, fill=(255, 120, 20))
    s.poly([(72, 14), (76, 22), (84, 16), (82, 25), (90, 24), (84, 30),
            (88, 38), (79, 34), (76, 42), (71, 34), (63, 38), (68, 29),
            (60, 28), (68, 24)], fill=(255, 140, 0))
    s.poly([(73, 21), (77, 25), (82, 22), (80, 28), (84, 30), (77, 31),
            (76, 36), (72, 31), (67, 33), (70, 27)], fill=(255, 210, 60))
    for sx, sy in ((66, 18), (92, 20), (88, 42), (70, 40), (94, 30)):
        s.ell(sx, sy, sx + 2, sy + 2, fill=(255, 180, 40))
    s.ell(86, 28, 97, 37, fill=(90, 90, 90))
    s.ell(90, 22, 99, 31, fill=(120, 120, 120))
    s.ell(84, 14, 93, 22, fill=(150, 150, 150))
    # naval mines (spiked) + bubbles + buoy
    for mx, my in ((10, 50), (76, 52), (58, 55)):
        for dx, dy in ((0, -5), (4, -4), (5, 0), (4, 4), (0, 5),
                       (-4, 4), (-5, 0), (-4, -4)):
            s.line([(mx, my), (mx + dx, my + dy)], fill=(20, 20, 20), width=2)
        s.ell(mx - 3, my - 3, mx + 3, my + 3, fill=(30, 30, 30))
        s.ell(mx - 1, my - 1, mx + 1, my + 1, fill=(90, 90, 90))
    for bx, by in ((8, 44), (12, 42), (74, 46), (78, 44)):
        s.ell(bx, by, bx + 1.4, by + 1.4, fill=(200, 230, 245))
    s.ell(92, 48, 97, 53, fill=(220, 120, 30))        # buoy
    s.rect(94, 44, 95, 48, fill=(60, 60, 60))


def scene_papua(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    # hazy sky + pale sun + birds
    s.rect(0, 0, 100, 60, fill=(238, 202, 138))
    s.ell(82, 3, 96, 17, fill=(250, 226, 160))
    s.ell(85, 6, 93, 14, fill=(255, 240, 190))
    for bx, by in ((12, 8), (18, 12), (60, 6)):
        s.line([(bx, by), (bx + 2, by - 2), (bx + 4, by)], fill=(90, 70, 50), width=1)
    # far ridge (pale) + snow-capped peak
    s.poly([(0, 60), (0, 40), (22, 22), (44, 40), (68, 26), (100, 42), (100, 60)],
           fill=(110, 150, 105))
    s.poly([(22, 22), (30, 32), (14, 32)], fill=(250, 248, 240))
    # mid ridge (main hills)
    s.poly([(0, 60), (0, 34), (28, 14), (52, 34), (74, 18), (100, 36), (100, 60)],
           fill=(46, 110, 62))
    s.poly([(28, 14), (40, 26), (18, 26)], fill=(30, 80, 44))
    # mist bands across the slopes
    s.ell(4, 30, 34, 35, fill=(215, 228, 208))
    s.ell(58, 26, 96, 31, fill=(215, 228, 208))
    # near ridge (dark foreground)
    s.poly([(0, 60), (0, 52), (30, 46), (62, 52), (100, 48), (100, 60)],
           fill=(30, 80, 44))
    # pine trees on the slopes
    for tx, ty in ((2, 44), (34, 42), (96, 44)):
        s.poly([(tx, ty - 8), (tx + 3, ty), (tx - 3, ty)], fill=(24, 66, 38))
        s.poly([(tx, ty - 12), (tx + 2.4, ty - 5), (tx - 2.4, ty - 5)], fill=(30, 80, 44))
        s.rect(tx - 0.6, ty, tx + 0.6, ty + 3, fill=(90, 60, 30))
    # houses with lit windows
    for hx in (8, 26, 80):
        s.rect(hx, 44, hx + 12, 54, fill=(120, 72, 40))
        s.poly([(hx - 1, 44), (hx + 6, 37), (hx + 13, 44)], fill=(90, 40, 30))
        s.rect(hx + 3, 47, hx + 5, 50, fill=(255, 220, 120))
        s.rect(hx + 8, 47, hx + 10, 50, fill=(255, 220, 120))
    # small church between the flames
    s.rect(62, 42, 70, 50, fill=(245, 245, 240))
    s.poly([(61, 42), (66, 37), (71, 42)], fill=(120, 40, 40))
    s.line([(66, 32), (66, 37)], fill=(90, 60, 30), width=1)
    s.line([(64, 34), (68, 34)], fill=(90, 60, 30), width=1)
    s.rect(65, 45, 67, 48, fill=(255, 220, 120))
    # flames + campfire logs + rising smoke column + embers
    for fx, fh in ((44, 16), (54, 20), (72, 14)):
        s.poly([(fx, 54), (fx + 3, 54 - fh), (fx + 6, 54)], fill=(230, 90, 20))
        s.poly([(fx + 1.5, 54), (fx + 3, 54 - fh * 0.6), (fx + 4.5, 54)], fill=(255, 200, 60))
    s.rect(42, 53, 50, 55, fill=(90, 60, 30))
    s.rect(52, 53, 60, 55, fill=(90, 60, 30))
    s.ell(46, 18, 56, 26, fill=(140, 140, 140))
    s.ell(52, 12, 62, 20, fill=(160, 160, 160))
    s.ell(56, 6, 64, 12, fill=(180, 180, 180))
    for ex, ey in ((48, 30), (56, 34), (74, 40)):
        s.ell(ex, ey, ex + 1.6, ey + 1.6, fill=(255, 160, 40))
    # refugee tents (3) + aid flag + crates
    for tx, ty in ((4, 36), (86, 38), (20, 40)):
        s.poly([(tx, ty), (tx + 4, ty - 8), (tx + 8, ty)], fill=(245, 245, 240))
        s.line([(tx, ty), (tx + 4, ty - 8), (tx + 8, ty)], fill=(120, 120, 120), width=1)
        s.line([(tx + 4, ty - 8), (tx + 4, ty)], fill=(160, 160, 160), width=1)
    s.line([(90, 30), (90, 20)], fill=(90, 90, 90), width=1)
    s.rect(90, 20, 96, 25, fill=(255, 255, 255))
    s.line([(93, 20), (93, 25)], fill=(200, 30, 30), width=1)
    s.line([(90, 22.5), (96, 22.5)], fill=(200, 30, 30), width=1)
    for cx, cy in ((30, 50), (36, 51), (33, 47)):
        s.rect(cx, cy, cx + 5, cy + 3, fill=(150, 110, 60))


def scene_woolworths(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(18, 84, 52))          # grocer green
    s.rect(0, 0, 100, 12, fill=(13, 66, 40))
    # database cylinders
    for cx in (8, 30, 52):
        s.ell(cx, 16, cx + 16, 24, fill=(210, 225, 215))
        s.rect(cx, 20, cx + 16, 46, fill=(160, 190, 170))
        s.ell(cx, 42, cx + 16, 50, fill=(120, 150, 130))
        s.line([(cx + 2, 30), (cx + 14, 30)], fill=(90, 120, 100), width=2)
        s.line([(cx + 2, 38), (cx + 14, 38)], fill=(90, 120, 100), width=2)
    # shopping cart
    s.poly([(72, 18), (94, 18), (90, 40), (76, 40)], outline=(255, 255, 255), width=3)
    s.line([(72, 18), (68, 12), (62, 12)], fill=(255, 255, 255), width=3)
    for lx in (76, 82, 88):
        s.line([(lx, 24), (lx - 2, 36)], fill=(255, 255, 255), width=2)
    s.ell(76, 44, 81, 49, fill=(255, 255, 255))
    s.ell(86, 44, 91, 49, fill=(255, 255, 255))
    # shield with crack
    s.poly([(52, 8), (60, 12), (60, 22), (56, 28), (52, 22)], fill=(255, 210, 60))
    s.line([(56, 13), (54, 18), (58, 21)], fill=(18, 84, 52), width=2)


def scene_kospi(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(250, 244, 232))
    for gy in (12, 24, 36, 48):
        s.line([(4, gy), (96, gy)], fill=(225, 214, 190), width=1)
    # descending candlesticks
    candles = [(8, 10, 16, 20), (22, 16, 28, 28), (36, 24, 42, 34),
               (50, 30, 56, 42), (64, 38, 70, 48), (78, 44, 84, 54)]
    for cx0, top, cx1, bot in candles:
        s.line([(cx0 + 3, top - 4), (cx0 + 3, bot + 4)], fill=(178, 39, 30), width=2)
        s.rect(cx0, top, cx1, bot, fill=(178, 39, 30))
    s.line([(6, 8), (94, 56)], fill=(146, 43, 33), width=3)
    s.poly([(94, 56), (86, 52), (88, 58)], fill=(146, 43, 33))
    s.text(58, 2, "-5.01%", SANS_B(max(9, int(11 * s.v))), (146, 43, 33))


def scene_usjobs(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(31, 58, 95))          # navy
    # office block
    s.rect(8, 14, 44, 52, fill=(70, 96, 140))
    for ry in (20, 28, 36, 44):
        for rx in (13, 21, 29, 37):
            s.rect(rx, ry, rx + 5, ry + 4, fill=(255, 220, 120))
    s.rect(48, 30, 66, 52, fill=(52, 76, 116))
    for ry in (34, 42):
        for rx in (52, 59):
            s.rect(rx, ry, rx + 4, ry + 4, fill=(200, 215, 235))
    # briefcase + down arrow
    s.rect(70, 34, 94, 50, fill=(178, 130, 39))
    s.rect(77, 30, 87, 34, fill=(120, 86, 22))
    s.line([(82, 38), (82, 46)], fill=(90, 60, 10), width=2)
    s.poly([(76, 12), (82, 22), (88, 12)], fill=(230, 60, 40))
    s.line([(82, 8), (82, 16)], fill=(230, 60, 40), width=3)


def scene_rbi(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(250, 242, 220))
    # bank: pediment + columns + steps
    s.poly([(18, 20), (50, 6), (82, 20)], fill=(126, 81, 9))
    s.ell(46, 10, 54, 18, fill=(255, 255, 255))
    s.text(47.5, 10.5, "%", SANS_B(max(8, int(9 * s.v))), (126, 81, 9))
    for cx in (24, 38, 52, 66):
        s.rect(cx, 22, cx + 6, 46, fill=(200, 178, 130))
        s.rect(cx - 1, 20, cx + 7, 22, fill=(170, 146, 100))
    s.rect(16, 46, 84, 49, fill=(170, 146, 100))
    s.rect(12, 49, 88, 52, fill=(150, 126, 84))
    s.rect(8, 52, 92, 55, fill=(130, 108, 70))
    # flag strip
    s.rect(0, 56, 100, 58, fill=(255, 153, 51))
    s.rect(0, 58, 100, 60, fill=(19, 136, 8))


def scene_sarov(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(38, 38, 44))          # dark
    # atom orbits
    cx, cy = 50, 30
    for ang in (0, 60, 120):
        import math
        pts = []
        for t in range(0, 361, 12):
            r = math.radians(t)
            a = math.radians(ang)
            ex = 22 * math.cos(r)
            ey = 9 * math.sin(r)
            px = cx + ex * math.cos(a) - ey * math.sin(a)
            py = cy + ex * math.sin(a) + ey * math.cos(a)
            pts.append((s.X(px), s.Y(py)))
        d.line(pts, fill=(120, 180, 220), width=2)
    s.ell(45, 25, 55, 35, fill=(255, 210, 60))
    # flame at base
    s.poly([(38, 58), (42, 44), (46, 58)], fill=(230, 90, 20))
    s.poly([(52, 58), (56, 46), (60, 58)], fill=(255, 160, 40))
    s.ell(66, 12, 76, 22, fill=(255, 80, 60))


def scene_kim(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(214, 228, 240))       # sky
    s.poly([(0, 60), (0, 44), (30, 30), (60, 42), (100, 32), (100, 60)],
           fill=(90, 130, 80))                         # hills
    # train
    s.rect(10, 30, 78, 46, fill=(30, 90, 60))
    s.rect(10, 30, 78, 34, fill=(20, 70, 46))
    for wx in (16, 28, 40, 52, 64):
        s.rect(wx, 36, wx + 8, 42, fill=(190, 225, 240))
    s.ell(20, 48, 26, 54, fill=(20, 20, 20))
    s.ell(34, 48, 40, 54, fill=(20, 20, 20))
    s.ell(60, 48, 66, 54, fill=(20, 20, 20))
    s.line([(4, 56), (96, 56)], fill=(60, 60, 60), width=3)
    # flags
    s.line([(84, 14), (84, 30)], fill=(60, 60, 60), width=2)
    s.poly([(84, 14), (96, 18), (84, 22)], fill=(178, 39, 30))
    s.ell(88, 16, 91, 19, fill=(255, 220, 60))


def scene_italy(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(252, 240, 214))       # warm sky
    # Colosseum arches
    s.rect(6, 26, 58, 52, fill=(190, 150, 100))
    for ax in (12, 26, 40):
        s.ell(ax, 30, ax + 10, 44, fill=(252, 240, 214))
        s.rect(ax, 37, ax + 10, 44, fill=(252, 240, 214))
    for ax in (12, 26, 40):
        s.ell(ax + 1, 46, ax + 9, 52, fill=(140, 100, 60))
    s.rect(6, 22, 58, 26, fill=(160, 120, 76))
    # strike placard
    s.rect(64, 18, 96, 40, fill=(255, 255, 255), outline=(178, 39, 30), width=2)
    s.line([(80, 40), (80, 52)], fill=(120, 90, 60), width=3)
    s.text(68, 22, "24H", SANS_B(max(9, int(11 * s.v))), (178, 39, 30))
    s.text(68, 32, "STOP", SANS_B(max(8, int(9 * s.v))), (26, 26, 26))
    # flag strip
    s.rect(0, 56, 34, 60, fill=(0, 146, 70))
    s.rect(34, 56, 67, 60, fill=(255, 255, 255))
    s.rect(67, 56, 100, 60, fill=(206, 43, 55))


def scene_sydney(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(140, 200, 235))       # sky
    s.ell(74, 4, 94, 24, fill=(255, 190, 40))         # big sun
    s.ell(78, 8, 90, 20, fill=(255, 220, 90))
    s.rect(0, 40, 100, 60, fill=(40, 120, 180))       # harbour
    # Opera House sails
    s.poly([(10, 44), (22, 18), (34, 44)], fill=(255, 255, 255))
    s.poly([(30, 44), (44, 12), (58, 44)], fill=(240, 240, 235))
    s.poly([(54, 44), (66, 22), (78, 44)], fill=(255, 255, 255))
    s.rect(8, 44, 80, 48, fill=(220, 210, 190))
    # thermometer
    s.rect(86, 26, 90, 44, fill=(255, 255, 255), outline=(178, 39, 30), width=1)
    s.rect(87, 32, 89, 43, fill=(220, 50, 40))
    s.ell(84, 42, 92, 50, fill=(220, 50, 40))


def scene_elnino(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(255, 214, 130))       # hot sky
    s.ell(70, 2, 94, 26, fill=(255, 120, 30))         # hot sun
    s.ell(74, 6, 90, 22, fill=(255, 170, 60))
    # ocean waves
    for wy, col in ((30, (30, 110, 170)), (40, (24, 90, 150)), (50, (18, 70, 130))):
        s.poly([(0, wy + 6), (12, wy), (25, wy + 6), (38, wy), (50, wy + 6),
                (62, wy), (75, wy + 6), (88, wy), (100, wy + 6), (100, 60),
                (0, 60)], fill=col)
    s.text(28, 4, "+3.7\u00b0C", SANS_B(max(10, int(13 * s.v))), (146, 43, 33))
    # thermometer
    s.rect(56, 34, 60, 52, fill=(255, 255, 255), outline=(146, 43, 33), width=1)
    s.rect(57, 40, 59, 51, fill=(220, 50, 40))
    s.ell(54, 50, 62, 58, fill=(220, 50, 40))


def scene_gonzalez(d, x, y, w, h):
    s = Sc(d, x, y, w, h)
    s.rect(0, 0, 100, 60, fill=(206, 224, 238))       # sky
    s.ell(80, 4, 94, 18, fill=(255, 214, 90))         # sun
    s.poly([(0, 60), (0, 46), (34, 38), (66, 46), (100, 40), (100, 60)],
           fill=(96, 138, 86))                         # green hills
    # Venezuelan flag on pole
    s.line([(8, 10), (8, 44)], fill=(90, 90, 90), width=2)
    s.rect(8, 12, 24, 16, fill=(252, 196, 0))         # yellow
    s.rect(8, 16, 24, 20, fill=(0, 51, 160))          # blue
    s.rect(8, 20, 24, 24, fill=(207, 20, 43))         # red
    # landing plane
    s.rect(30, 30, 78, 38, fill=(245, 245, 245))      # fuselage
    s.poly([(78, 30), (88, 33), (78, 38)], fill=(220, 220, 220))  # nose
    s.rect(30, 34, 78, 36, fill=(27, 42, 74))         # cheatline
    for wx in (36, 44, 52, 60, 68):
        s.rect(wx, 31, wx + 4, 33, fill=(120, 170, 210))
    s.poly([(36, 30), (44, 18), (50, 30)], fill=(27, 42, 74))  # tail fin
    s.poly([(52, 30), (66, 24), (72, 30)], fill=(200, 200, 200))  # wing
    s.ell(40, 40, 45, 45, fill=(20, 20, 20))          # wheels
    s.ell(68, 40, 73, 45, fill=(20, 20, 20))
    s.line([(0, 46), (100, 46)], fill=(70, 70, 70), width=3)  # runway


SCENES = {
    1: scene_kyiv, 2: scene_hormuz, 3: scene_papua, 4: scene_woolworths,
    5: scene_kospi, 6: scene_usjobs, 7: scene_rbi, 8: scene_sarov,
    9: scene_kim, 10: scene_italy, 11: scene_sydney, 12: scene_elnino,
    13: scene_gonzalez,
}

# ---------------------------------------------------------------- stories
# (num, region, status, source, title, summary, scene_tag)
HEROES = [
    (1, "E. EUROPE", "CONFIRMED", "Ukrainska Pravda / UN",
     "Kyiv mourns its dead after three days of strikes",
     "Kyiv marks a day of mourning for the victims of Russia's 2\u20133 Dec strikes. "
     "Mayor Klitschko: 13 dead.",
     "WHY IT MATTERS: UN monitors count 33 civilians killed and 217 hurt in three days \u2014 63% more than in 2025.",
     "TOP STORY"),
    (2, "MIDDLE EAST", "REPORTED", "Reuters / IRNA",
     "Iran claims three tankers hit mines in Hormuz",
     "Iran's Revolutionary Guard claims three tankers hit sea mines in the Strait of Hormuz, "
     "exploding and catching fire.",
     "WHY IT MATTERS: A US official called a similar claim on Tuesday false; UKMTO issued no alert. Brent fell to $90.73.",
     "CLAIM \u2014 UNVERIFIED"),
    (3, "SE ASIA", "CONFIRMED", "AFP / The Hindu",
     "Papua independence riots kill 62, thousands displaced",
     "Independence-linked riots in Indonesia's Papua kill 62 people, police say, and displace "
     "thousands.",
     "WHY IT MATTERS: Police count 62 dead; thousands have fled their homes. The Hindu reported 64.",
     "62 DEAD"),
]

MEDIUM = [
    (4, "OCEANIA", "CONFIRMED", "Reuters / ACCC",
     "Woolworths hack exposes 14M customer records",
     "Hack exposes ~14M records; no payment or password data taken. Also Friday, the court "
     "rules all 12 \u201cPrices Dropped\u201d tickets misled shoppers."),
    (5, "E. ASIA", "CONFIRMED", "Yonhap",
     "KOSPI plunges 5.01% on OpenAI revenue shock",
     "Seoul's KOSPI falls 276.72 points (\u22125.01%) to 5,241.55, ending a six-day rally after "
     "OpenAI's revenue reportedly missed its internal target by ~20%."),
    (6, "N. AMERICA", "CONFIRMED", "Reuters / BLS",
     "US sheds 6,000 jobs; unemployment 4.0%",
     "US payrolls fall 6,000 in November, missing a +90,000 forecast, while unemployment drops "
     "to 4.0% as 178,000 people leave the workforce."),
    (7, "S. ASIA", "CONFIRMED", "The Hindu",
     "India hikes repo rate 50 bps to 6.00%",
     "India's central bank raises its repo rate by 50 basis points to 6.00% on Friday, "
     "moving to rein in inflation."),
    (8, "E. EUROPE", "CONFIRMED", "Reuters",
     "Fire at Russia's Sarov nuclear centre kills five",
     "A fire during an incident at Russia's Sarov federal nuclear centre kills five staff. "
     "Authorities say radiation levels are normal and there is no public threat."),
]

SMALL = [
    (9, "E. ASIA", "CONFIRMED", "AFP",
     "Kim Jong Un returns after China trip",
     "Kim Jong Un returns home after his China trip \u2014 his first state visit there in 44 years."),
    (10, "W. EUROPE", "CONFIRMED", "Live From Europe",
     "Italy grinds to halt in 24-hour general strike",
     "A 24-hour general strike halts trains, flights and schools across 11 cities."),
    (11, "OCEANIA", "CONFIRMED", "Reuters / BoM",
     "Sydney bakes at 41.7\u00b0C in first summer heatwave",
     "Sydney hits 41.7\u00b0C at the airport in its first summer heatwave; fire bans in force."),
    (12, "GLOBAL", "CONFIRMED", "WMO",
     "El Ni\u00f1o strongest ever recorded, UN says",
     "The UN says this El Ni\u00f1o is the strongest since modern records began in 1950."),
    (13, "S. AMERICA", "CONFIRMED", "BBC",
     "Gonz\u00e1lez returns to Venezuela from exile",
     "Exiled opposition leader Gonz\u00e1lez returns to Venezuela from exile."),
]

ALSO = [
    (14, "Trump signs 63 pardons in one day"),
    (15, "Israel signs Gaza stabilisation force deal"),
    (16, "Winter storms flood Gaza displacement camps"),
    (17, "UNRWA fires 70 Gaza staff over safety fears"),
    (18, "Houthis hit Saudi base; Syria navy chief killed"),
    (19, "India passes women's quota + delimitation bills"),
    (20, "Amarinder Singh quits BJP, rejoins Congress"),
    (21, "Nepal's first DNA matches of flood victims"),
    (22, "Myanmar strikes kill 32 children since 26 Nov"),
    (23, "Duterte blasts allies at impeachment trial"),
    (24, "200+ migrants missing off Senegal coast"),
    (25, "US firms sue for $31B in tariff refunds"),
    (26, "Trump defends Nvidia's Huang after grilling"),
    (27, "UK, France dismiss fake Burnham\u2013Macron call"),
    (28, "Russia claims 1,336 drones shot down overnight"),
    (29, "Germany summons Russian ambassador"),
    (30, "FTSE 100 breaks 11,000 for the first time"),
    (31, "Bitcoin slides to $50,001, a two-year low"),
]

NUMBERS = [
    ("13", "DEAD MOURNED IN KYIV"),
    ("62", "KILLED IN PAPUA RIOTS"),
    ("14M", "WOOLWORTHS RECORDS HACKED"),
    ("\u22125.01%", "KOSPI"),
    ("\u22126,000", "US PAYROLLS"),
    ("41.7\u00b0C", "SYDNEY HEAT"),
]

TIMELINE = [
    ("02:00", "Kyiv mourns 13"),
    ("04:30", "Hormuz claim"),
    ("06:30", "KOSPI \u22125.01%"),
    ("08:00", "Papua toll 62"),
    ("10:00", "RBI 6.00%"),
    ("13:30", "US jobs \u22126,000"),
    ("15:00", "Italy strike"),
    ("18:00", "FTSE 11,000"),
]

# (num, lon, lat, badge dx, badge dy) — badge offset for the Sydney pair
PINS = [
    (1, 30.5, 50.45, 0, 0),
    (2, 56.5, 26.5, 0, 0),
    (3, 141.0, -4.0, 0, 0),
    (4, 151.2, -33.9, -16, -12),
    (5, 127.0, 37.5, 0, 0),
    (6, -77.0, 38.9, 0, 0),
    (7, 77.2, 28.6, 0, 0),
    (8, 43.3, 54.9, 0, 0),
    (9, 125.75, 39.0, 0, 0),
    (10, 12.5, 41.9, 0, 0),
    (11, 151.2, -33.9, 15, 11),
    (12, -150.0, 0.0, 0, 0),
    (13, -66.9, 10.5, 0, 0),
]

REGION_INDEX = [
    ("E. Europe", 3), ("Middle East", 5), ("S. Asia", 4), ("SE Asia", 3),
    ("Oceania", 2), ("N. America", 4), ("W. Europe", 4), ("E. Asia", 2),
    ("Global", 2), ("Africa", 1), ("S. America", 1),
]

DATE_CHECK = ("DATE CHECK \u2014 Left out: Oasis mall \u201c4 dead\u201d (3 Dec) \u00b7 Myanmar wedding "
              "strike, 21 dead (28 Nov) \u00b7 US jobless claims 181,000 (28 Nov) \u00b7 November "
              "+2.05\u00b0C (3 Dec) \u00b7 Kim's China trip began 1 Dec \u00b7 Michael Caine died 1 Dec "
              "\u00b7 Mexico M6.8 quake (30 Nov). Every story here happened or was first reported "
              "on 4 December 2026.")

FOOTER = ("Every story happened or was first reported on Friday 4 December 2026.  Sources: Reuters, "
          "AP, AFP, BBC, The Hindu, Arab News, Yonhap, BLS, WMO, UN HRMMU, UKMTO, The Guardian, "
          "Irrawaddy, Crypto Briefing.")


# ---------------------------------------------------------------- cards
def draw_card(d, x, y, w, h, num, region, status, source, title, summary,
              scene_h, title_size, sum_size, sum_lines, tag=None, why=None,
              foot_size=8):
    d.rectangle([x, y, x + w, y + h], fill=CARD, outline=BORDER, width=1)
    # scene
    SCENES[num](d, x + 1, y + 1, w - 2, scene_h)
    d.line([x + 1, y + 1 + scene_h, x + w - 1, y + 1 + scene_h], fill=BORDER, width=1)
    num_badge(d, x + 16, y + 16, num)
    if tag:
        tf = SANS_B(8)
        tw = int(d.textlength(tag, font=tf)) + 10
        d.rectangle([x + w - tw - 6, y + 6, x + w - 6, y + 20], fill=RED)
        d.text((x + w - tw - 1, y + 9), tag, font=tf, fill=(255, 255, 255))
    # title
    tx, tw = x + 8, w - 16
    ty = y + scene_h + 8
    for line in wrap(d, title, SERIF_B(title_size), tw):
        d.text((tx, ty), line, font=SERIF_B(title_size), fill=INK)
        ty += title_size + 3
    # summary
    ty += 2
    sf = SANS(sum_size)
    for line in wrap(d, summary, sf, tw)[:sum_lines]:
        d.text((tx, ty), line, font=sf, fill=(44, 40, 32))
        ty += sum_size + 4
    # why-it-matters box (heroes only)
    if why:
        by = y + h - 46
        d.rectangle([x + 6, by, x + w - 6, y + h - 20], fill=GOLD_BG,
                    outline=(216, 190, 130), width=1)
        wf = SANS_I(10)
        wty = by + 3
        for line in wrap(d, why, wf, w - 24)[:2]:
            d.text((x + 12, wty), line, font=wf, fill=(80, 58, 8))
            wty += 12
    footer_row(d, x + 8, y + h - 15, w - 16, region, status, source,
               font_size=foot_size)


def draw_map(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=MAP_OCEAN, outline=BORDER, width=1)
    # equirectangular: lon -180..180 -> x..x+w ; lat 90..-55 -> y..y+h
    # (clamp lat so Antarctica polygons cannot spill below the map panel)
    def proj(lon, lat):
        lat = max(lat, -55.0)
        px = x + (lon + 180.0) / 360.0 * w
        py = y + (90.0 - lat) / 145.0 * h
        return px, py
    for poly in LAND:
        pts = [proj(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND_FILL, outline=LAND_EDGE)
    # graticule
    for lon in range(-150, 181, 30):
        px, _ = proj(lon, 0)
        d.line([px, y, px, y + h], fill=MAP_GRAT, width=1)
    for lat in (60, 30, 0, -30):
        _, py = proj(0, lat)
        d.line([x, py, x + w, py], fill=MAP_GRAT, width=1)
    # pins
    for num, lon, lat, dx, dy in PINS:
        px, py = proj(lon, lat)
        bx, by = px + dx, py + dy
        if dx or dy:
            d.line([px, py, bx, by], fill=RED, width=1)
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=RED)
        d.ellipse([bx - 8, by - 8, bx + 8, by + 8], fill=RED,
                  outline=(255, 255, 255), width=1)
        f = SANS_B(8)
        tw = d.textlength(str(num), font=f)
        d.text((bx - tw / 2, by - 5), str(num), font=f, fill=(255, 255, 255))


# ---------------------------------------------------------------- build
def build():
    img = Image.new("RGB", (W, H), PAPER)
    base = ImageDraw.Draw(img)
    overlay = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    d = HiDPI(base, od)
    MX = 16  # side margin

    # --- masthead
    draw_ls(d, W // 2, 14, "THE WORLD IN ONE DAY", SANS_B(16), NAVY, spacing=4)
    d.text((W // 2 - d.textlength("FRIDAY, 4 DECEMBER 2026", font=SERIF_B(42)) / 2, 34),
           "FRIDAY, 4 DECEMBER 2026", font=SERIF_B(42), fill=INK)
    d.line([MX, 84, W - MX, 84], fill=INK, width=2)
    d.line([MX, 88, W - MX, 88], fill=INK, width=1)

    # --- timeline
    d.text((MX, 96), "THE DAY IN UTC", font=SANS_B(12), fill=NAVY)
    d.text((W - MX - d.textlength("ALL TIMES UTC", font=SANS(11)), 97),
           "ALL TIMES UTC", font=SANS(11), fill=MUTED)
    ty = 118
    d.line([MX, ty, W - MX, ty], fill=(150, 140, 115), width=2)
    seg = (W - 2 * MX) / len(TIMELINE)
    for i, (t, label) in enumerate(TIMELINE):
        cx = MX + seg * (i + 0.5)
        d.ellipse([cx - 4, ty - 4, cx + 4, ty + 4], fill=RED,
                  outline=(255, 255, 255), width=1)
        tf = SANS_B(10)
        tw = d.textlength(t, font=tf)
        d.text((cx - tw / 2, ty + 8), t, font=tf, fill=RED)
        lf = SANS(9)
        for j, line in enumerate(wrap(d, label, lf, seg - 8)):
            lw = d.textlength(line, font=lf)
            d.text((cx - lw / 2, ty + 20 + j * 10), line, font=lf, fill=INK)

    # --- numbers strip
    ny, nh = 152, 48
    d.rectangle([MX, ny, W - MX, ny + nh], fill=NAVY)
    lx = MX + 10
    d.text((lx, ny + 9), "THE DAY IN", font=SANS_B(12), fill=(255, 255, 255))
    d.text((lx, ny + 25), "NUMBERS", font=SANS_B(12), fill=GOLD)
    cell_w = (W - 2 * MX - 150) / 6
    for i, (num, label) in enumerate(NUMBERS):
        cx = MX + 150 + cell_w * i
        if i:
            d.line([cx, ny + 8, cx, ny + nh - 8], fill=(70, 90, 130), width=1)
        nf = SERIF_B(22)
        d.text((cx + 12, ny + 5), num, font=nf, fill=(255, 255, 255))
        lf = SANS_B(9)
        for j, line in enumerate(wrap(d, label, lf, cell_w - 22)):
            d.text((cx + 12, ny + 29 + j * 9), line, font=lf, fill=(190, 200, 220))

    # --- heroes: 3 across
    hy, hh = 206, 216
    hw = 325
    hx = [MX, MX + hw + 8, MX + 2 * (hw + 8)]
    for (num, region, status, source, title, summary, why, tag), x in zip(HEROES, hx):
        draw_card(d, x, hy, hw, hh, num, region, status, source, title, summary,
                  scene_h=92, title_size=16, sum_size=11, sum_lines=3,
                  tag=tag, why=why, foot_size=9)

    # --- medium: 5 across
    my, mh = 428, 158
    mw, mg = 193, 6
    mx = [17 + i * (mw + mg) for i in range(5)]
    for (num, region, status, source, title, summary), x in zip(MEDIUM, mx):
        draw_card(d, x, my, mw, mh, num, region, status, source, title, summary,
                  scene_h=50, title_size=12, sum_size=10, sum_lines=4)

    # --- small: 5 across
    sy, sh = 592, 116
    for (num, region, status, source, title, summary), x in zip(SMALL, mx):
        draw_card(d, x, sy, mw, sh, num, region, status, source, title, summary,
                  scene_h=34, title_size=12, sum_size=9, sum_lines=2)

    # --- bottom: map + also on
    by, bh = 714, 224
    # map panel
    map_w = 340
    d.rectangle([MX, by, MX + map_w, by + bh], fill=CARD, outline=BORDER, width=1)
    mt = "WHERE IT HAPPENED"
    d.text((MX + (map_w - d.textlength(mt, font=SERIF_B(13))) / 2, by + 6),
           mt, font=SERIF_B(13), fill=INK)
    map_x, map_y, map_h = MX + 8, by + 28, 116
    draw_map(d, map_x, map_y, map_w - 16, map_h)
    # region index (11 entries, 2 columns x 6 rows)
    iy = by + 28 + map_h + 6
    d.text((MX + 8, iy), "REGION INDEX", font=SANS_B(9), fill=NAVY)
    iy += 12
    half = (len(REGION_INDEX) + 1) // 2
    for col in range(2):
        cx = MX + 8 + col * 165
        for j, (name, cnt) in enumerate(REGION_INDEX[col * half:(col + 1) * half]):
            d.text((cx, iy + j * 10), f"{name} {cnt}", font=SANS(9), fill=(44, 40, 32))
    # also-on panel
    ax = MX + map_w + 8
    aw = W - MX - ax
    d.rectangle([ax, by, ax + aw, by + bh], fill=CARD, outline=BORDER, width=1)
    at = "ALSO ON 4 DECEMBER"
    d.text((ax + (aw - d.textlength(at, font=SERIF_B(13))) / 2, by + 6),
           at, font=SERIF_B(13), fill=INK)
    d.line([ax + 10, by + 26, ax + aw - 10, by + 26], fill=BORDER, width=1)
    col_w = (aw - 24) / 2
    af = SANS(10)
    left, right = ALSO[:10], ALSO[10:]
    for col, items in enumerate((left, right)):
        cx = ax + 12 + col * (col_w + 4)
        yy = by + 32
        for num, head in items:
            lines = wrap(d, head, af, col_w - 22)
            for j, line in enumerate(lines):
                if j == 0:
                    nf = SANS_B(10)
                    d.text((cx, yy), f"{num}.", font=nf, fill=RED)
                    d.text((cx + 22, yy), line, font=af, fill=INK)
                else:
                    d.text((cx + 22, yy), line, font=af, fill=INK)
                yy += 12
            yy += 6
    # --- date check strip
    dy, dh = 944, 34
    d.rectangle([MX, dy, W - MX, dy + dh], fill=(250, 232, 220),
                outline=(214, 170, 150), width=1)
    df = SANS(10)
    dty = dy + 4
    for line in wrap(d, DATE_CHECK, df, W - 2 * MX - 16):
        d.text((MX + 8, dty), line, font=df, fill=(90, 30, 20))
        dty += 13
    # --- footer
    ff = SANS(9)
    fty = dy + dh + 6
    for line in wrap(d, FOOTER, ff, W - 2 * MX):
        lw = d.textlength(line, font=ff)
        d.text(((W - lw) / 2, fty), line, font=ff, fill=MUTED)
        fty += 12
    d.line([MX, 1012, W - MX, 1012], fill=INK, width=1)
    overlay = overlay.resize((W, H), Image.LANCZOS)
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return img


def main():
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img = build()
    img.save(out, format="PNG", optimize=True)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
