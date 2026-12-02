"""Renders the /pricing hero video: a website assembling across laptop, tablet and phone, price cards with
BDT counters, then "Transparent pricing. Built for growth." and a "Get a Custom Quote" end card.

Run from the repository root (needs numpy, Pillow and ffmpeg):
    python scripts/make-pricing-video.py                      # both served files
    python scripts/make-pricing-video.py --orient portrait
    python scripts/make-pricing-video.py --still 6.8 --out preview.png
    python scripts/make-pricing-video.py --master D:/masters  # also write 4K masters there

Served files: public/videos/pages/pricing.mp4 (1920x1080), pricing-portrait.mp4 (1080x1920) and pricing.webp.
Frames are drawn at twice the served size (4K) and reduced, which gives smooth edges; --master keeps the 4K frames.
The background only uses whole cycles over the 8 seconds and the video starts and ends on it, so the loop is seamless.
Prices on the cards come from src/lib/pricing.ts (lowest Build and Monthly Care prices); keep them in step.
"""
import argparse
import functools
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

FPS, SECONDS = 24, 8
FRAMES = FPS * SECONDS
SS = 2  # supersampling factor
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "assets", "inter-tight-latin.woff2")
LOGO = "public/logo.png"
OUT_DIR = "public/videos/pages"

NAVY = (6, 10, 24)
NAVY2 = (12, 24, 58)
BLUE = (47, 123, 255)
TEAL = (25, 224, 200)
VIOLET = (139, 108, 255)
WHITE = (255, 255, 255)

# label, caption, price (None = text instead of a counter), accent, icon
CARDS = [
    ("Build", "Starting at", 25000, BLUE, "code"),
    ("Monthly Care", "Per month, from", 20000, TEAL, "check"),
    ("Custom Quote", "For larger builds", None, VIOLET, "spark"),
]

# Design units: 1920x1080 (landscape) or 1080x1920 (portrait). The page's own heading sits over the bottom
# of the hero, so everything here stays in the upper part of the frame and away from the side crop.
LAYOUTS = {
    "landscape": dict(
        size=(1920, 1080),
        devices=dict(laptop=(950, 150, 580, 362), tablet=(830, 315, 205, 280), phone=(1475, 335, 128, 262)),
        cards=[(250, 172, 540, 112), (250, 300, 540, 112), (250, 428, 540, 112)],
        card_dir=(-80, 0), exit_dy=-30,
        end=dict(cx=960, logo_y=172, logo_h=58, line1_y=262, line_h=98, size=88, sub_y=474, sub_size=26,
                 btn_y=540, btn=(410, 74), btn_size=27),
    ),
    "portrait": dict(
        size=(1080, 1920),
        devices=dict(laptop=(250, 240, 580, 362), tablet=(140, 430, 200, 274), phone=(790, 450, 128, 260)),
        cards=[(110, 780, 272, 190), (404, 780, 272, 190), (698, 780, 272, 190)],
        card_dir=(0, 60), exit_dy=-30,
        end=dict(cx=540, logo_y=370, logo_h=56, line1_y=470, line_h=90, size=74, sub_y=676, sub_size=25,
                 btn_y=760, btn=(430, 80), btn_size=27),
    ),
}


# ---------- small helpers ----------

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def prog(t, a, b):
    return clamp((t - a) / (b - a))


def ease_out_cubic(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_out_expo(x):
    x = clamp(x)
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def ease_in_out(x):
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def ease_out_back(x, s=1.7):
    x = clamp(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


@functools.lru_cache(None)
def font(px, weight):
    f = ImageFont.truetype(FONT, max(1, int(round(px))))
    f.set_variation_by_axes([weight])
    return f


def rgba(c, a=255):
    return (c[0], c[1], c[2], int(a))


def with_alpha(img, f):
    if f >= .997:
        return img
    out = img.copy()
    out.putalpha(out.getchannel("A").point(lambda v: int(v * f)))
    return out


def paste(dst, src, x, y, alpha=1.0):
    """Alpha-composites src onto dst at (x, y), clipped to dst."""
    if alpha <= .003:
        return
    src = with_alpha(src, alpha)
    x, y = int(round(x)), int(round(y))
    W, H = dst.size
    w, h = src.size
    l, t = max(0, -x), max(0, -y)
    r, b = min(w, W - x), min(h, H - y)
    if r > l and b > t:
        dst.alpha_composite(src, (x + l, y + t), (l, t, r, b))


def grad(w, h, stops, angle=0.0):
    """RGBA gradient image. stops: [(pos 0..1, rgba)], angle 0 = left to right, 90 = top to bottom."""
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    proj = xx * math.cos(a) + yy * math.sin(a)
    proj = (proj - proj.min()) / max(1e-6, float(proj.max() - proj.min()))
    out = np.zeros((h, w, 4), np.float32)
    pos = [s[0] for s in stops]
    for c in range(4):
        out[..., c] = np.interp(proj, pos, [s[1][c] for s in stops])
    return Image.fromarray(out.clip(0, 255).astype(np.uint8), "RGBA")


def rmask(w, h, r):
    w, h = max(1, int(round(w))), max(1, int(round(h)))
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(min(r, w / 2, h / 2)), fill=255)
    return m


def shaped(img, mask):
    img = img.copy()
    img.putalpha(ImageChops.multiply(img.getchannel("A"), mask))
    return img


def grad_rrect(w, h, r, stops, angle=0.0):
    return shaped(grad(w, h, stops, angle), rmask(w, h, r))


def text_img(text, px, weight, color, tracking=0.0, tabular=False):
    """Text on a transparent image whose height is the font's ascent + descent (so lines share a baseline)."""
    f = font(px, weight)
    asc, desc = f.getmetrics()
    digit_w = max(f.getlength(d) for d in "0123456789")
    adv = []
    for ch in text:
        a = digit_w if (tabular and ch.isdigit()) else f.getlength(ch)
        adv.append(a + tracking)
    w = int(math.ceil(sum(adv) - tracking)) + 4
    img = Image.new("RGBA", (max(1, w), asc + desc + 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if not tracking and not tabular:
        d.text((2, asc), text, font=f, fill=color, anchor="ls")
    else:
        x = 2.0
        for ch, a in zip(text, adv):
            off = (digit_w - f.getlength(ch)) / 2 if (tabular and ch.isdigit()) else 0
            d.text((x + off, asc), ch, font=f, fill=color, anchor="ls")
            x += a
    return img


def glow_of(img, radius, color, strength=1.0, pad=None):
    """A soft coloured glow from img's alpha, padded so the blur is not clipped. Returns (glow, pad)."""
    pad = int(pad if pad is not None else radius * 3)
    a = Image.new("L", (img.width + 2 * pad, img.height + 2 * pad), 0)
    a.paste(img.getchannel("A"), (pad, pad))
    a = a.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(min(255, v * strength)))
    g = Image.new("RGBA", a.size, rgba(color))
    g.putalpha(a)
    return g, pad


# ---------- background ----------

class Background:
    def __init__(self, W, H, k):
        self.W, self.H, self.k = W, H, k
        q = 4
        self.qw, self.qh = W // q, H // q
        yy, xx = np.mgrid[0:self.qh, 0:self.qw].astype(np.float32)
        self.xx, self.yy = xx / self.qw, yy / self.qh
        self.aspect = W / H
        g = np.clip(self.xx * .55 + (1 - self.yy) * .75 - .25, 0, 1)[..., None]
        base = np.array(NAVY, np.float32) + (np.array(NAVY2, np.float32) - np.array(NAVY, np.float32)) * g
        vig = 1 - .5 * np.clip(((self.xx - .5) * 1.2) ** 2 + ((self.yy - .42) * 1.4) ** 2, 0, 1)
        self.base = base * vig[..., None]
        # colour, x, y, drift x, drift y, radius, phase, strength
        self.blobs = [
            (BLUE, .74, .22, .05, .04, .36, 0.0, .30),
            (TEAL, .18, .78, .05, .05, .34, 2.1, .16),
            (VIOLET, .46, .02, .06, .03, .28, 4.0, .14),
        ]
        rng = np.random.default_rng(7)
        self.streaks = []
        for i in range(9):
            self.streaks.append(dict(
                off=-.55 + 1.1 * i / 8 + rng.uniform(-.05, .05),
                color=TEAL if i % 3 == 1 else BLUE,
                cycles=int(rng.integers(1, 3)),
                phase=float(rng.uniform(0, 1)),
                length=float(rng.uniform(.14, .26)),
                bright=float(rng.uniform(.45, .95)),
            ))
        # faint interface grid, strongest near the upper centre
        grid = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(grid)
        step = int(64 * k)
        for x in range(step // 2, W, step):
            d.line([(x, 0), (x, H)], fill=255, width=max(1, int(k)))
        for y in range(step // 2, H, step):
            d.line([(0, y), (W, y)], fill=255, width=max(1, int(k)))
        yy2, xx2 = np.mgrid[0:H, 0:W].astype(np.float32)
        fade = np.clip(1 - (((xx2 / W - .5) * 1.5) ** 2 + ((yy2 / H - .3) * 1.8) ** 2), 0, 1) ** 1.5
        a = (np.asarray(grid, np.float32) / 255 * fade * 16).astype(np.uint8)
        self.grid = Image.new("RGBA", (W, H), (140, 175, 255, 0))
        self.grid.putalpha(Image.fromarray(a, "L"))

    def frame(self, t):
        ang = 2 * math.pi * t / SECONDS
        img = self.base.copy()
        for colour, x, y, dx, dy, r, ph, s in self.blobs:
            cx, cy = x + dx * math.sin(ang + ph), y + dy * math.cos(ang + ph)
            d2 = ((self.xx - cx) * self.aspect) ** 2 + (self.yy - cy) ** 2
            glow = np.exp(-d2 / (r * r))[..., None] * s
            img += (np.array(colour, np.float32) - img) * glow
        # light streaks: bright core plus a blurred halo
        core = Image.new("RGB", (self.qw, self.qh), (0, 0, 0))
        halo = Image.new("RGB", (self.qw, self.qh), (0, 0, 0))
        dc, dh = ImageDraw.Draw(core), ImageDraw.Draw(halo)
        th = math.radians(-24)
        dvec, nvec = (math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))
        L = math.hypot(self.qw, self.qh)
        cx, cy = self.qw / 2, self.qh / 2
        for s in self.streaks:
            head = -.75 + 1.5 * ((s["phase"] + s["cycles"] * t / SECONDS) % 1.0)
            tail = head - s["length"]
            ox, oy = cx + nvec[0] * s["off"] * L * .5, cy + nvec[1] * s["off"] * L * .5
            n = 16
            for j in range(n):
                a0, a1 = tail + (head - tail) * j / n, tail + (head - tail) * (j + 1) / n
                f = ((j + 1) / n) ** 2 * s["bright"]
                p0 = (ox + dvec[0] * a0 * L, oy + dvec[1] * a0 * L)
                p1 = (ox + dvec[0] * a1 * L, oy + dvec[1] * a1 * L)
                col = tuple(int(c * f) for c in s["color"])
                dc.line([p0, p1], fill=col, width=1)
                dh.line([p0, p1], fill=col, width=3)
        halo = halo.filter(ImageFilter.GaussianBlur(5))
        img += np.asarray(core, np.float32) * .55 + np.asarray(halo, np.float32) * .9
        frame = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((self.W, self.H), Image.BICUBIC)
        frame = frame.convert("RGBA")
        frame.alpha_composite(self.grid)
        return frame


# ---------- devices ----------

def site_blocks(kind, w, h):
    """Wireframe blocks of one responsive website, laid out for a laptop, tablet or phone screen."""
    B = []

    def add(t, x, y, bw, bh, r=None, i=0):
        B.append((t, x, y, bw, bh, min(bw, bh) / 2 if r is None else r, i))

    p = w * .06
    ny = h * (.07 if kind == "phone" else .05)
    nh = h * (.032 if kind == "phone" else .045)
    add("logo", p, ny, nh * 1.2, nh * 1.2)
    if kind == "laptop":
        for j in range(3):
            add("nav", w * .46 + j * w * .085, ny + nh * .4, w * .06, nh * .42)
        add("btn", w - p - w * .12, ny, w * .12, nh * 1.2)
        hy = h * .19
        add("title", p, hy, w * .38, h * .06, h * .014)
        add("title", p, hy + h * .085, w * .29, h * .06, h * .014)
        add("text", p, hy + h * .18, w * .36, h * .022)
        add("text", p, hy + h * .22, w * .30, h * .022)
        add("btn", p, hy + h * .285, w * .14, h * .065)
        add("img", w * .52, hy - h * .01, w * .42, h * .38, h * .03)
        gap = w * .025
        cw = (w - 2 * p - 2 * gap) / 3
        for j in range(3):
            add("card", p + j * (cw + gap), h * .65, cw, h * .28, h * .025, j)
    elif kind == "tablet":
        add("nav", w - p - w * .1, ny + nh * .35, w * .1, nh * .5)
        add("img", p, h * .12, w - 2 * p, h * .24, h * .025)
        add("title", p, h * .40, w * .70, h * .045, h * .012)
        add("title", p, h * .465, w * .50, h * .045, h * .012)
        add("text", p, h * .535, w * .75, h * .018)
        add("btn", p, h * .575, w * .32, h * .05)
        gap = w * .04
        cw = (w - 2 * p - gap) / 2
        for j in range(2):
            add("card", p + j * (cw + gap), h * .66, cw, h * .28, h * .02, j)
    else:
        add("nav", w - p - w * .14, ny + nh * .3, w * .14, nh * .55)
        add("img", p, h * .13, w - 2 * p, h * .21, w * .05)
        add("title", p, h * .37, w * .80, h * .035, h * .01)
        add("title", p, h * .42, w * .60, h * .035, h * .01)
        add("text", p, h * .475, w * .78, h * .015)
        add("text", p, h * .50, w * .60, h * .015)
        add("btn", p, h * .54, w * .45, h * .045)
        add("card", p, h * .62, w - 2 * p, h * .15, w * .05, 0)
        add("card", p, h * .79, w - 2 * p, h * .15, w * .05, 1)
    return B


ACCENTS = [BLUE, TEAL, VIOLET]


def draw_polished_site(kind, w, h, k):
    """The finished website on a screen (w, h in design units), drawn at scale k."""
    W, H = int(round(w * k)), int(round(h * k))
    img = grad(W, H, [(0, (14, 24, 50, 255)), (1, (7, 12, 28, 255))], 90)
    for t, x, y, bw, bh, r, i in site_blocks(kind, w, h):
        X, Y, BW, BH, R = x * k, y * k, bw * k, bh * k, r * k
        if t == "logo":
            el = grad_rrect(BW, BH, R, [(0, rgba(TEAL)), (1, rgba(BLUE))], 45)
        elif t == "nav":
            el = shaped(Image.new("RGBA", (int(BW), int(BH)), (255, 255, 255, 110)), rmask(BW, BH, R))
        elif t == "btn":
            el = grad_rrect(BW, BH, R, [(0, rgba(BLUE)), (1, rgba(TEAL))], 0)
        elif t == "title":
            el = shaped(Image.new("RGBA", (int(BW), int(BH)), (255, 255, 255, 238)), rmask(BW, BH, R))
        elif t == "text":
            el = shaped(Image.new("RGBA", (int(BW), int(BH)), (255, 255, 255, 95)), rmask(BW, BH, R))
        elif t == "img":
            el = grad(BW, BH, [(0, rgba(BLUE)), (.55, rgba(VIOLET)), (1, rgba(TEAL))], 35)
            d = ImageDraw.Draw(el, "RGBA")
            s = min(BW, BH)
            d.ellipse([BW * .70, BH * .14, BW * .70 + s * .2, BH * .14 + s * .2], fill=(255, 255, 255, 215))
            d.polygon([(0, BH), (BW * .28, BH * .52), (BW * .52, BH * .8), (BW * .72, BH * .45), (BW, BH * .85), (BW, BH)],
                      fill=(8, 14, 34, 150))
            el = shaped(el, rmask(BW, BH, R))
        else:  # card
            el = Image.new("RGBA", (int(BW), int(BH)), (255, 255, 255, 0))
            d = ImageDraw.Draw(el, "RGBA")
            d.rounded_rectangle([0, 0, BW - 1, BH - 1], int(R), fill=(255, 255, 255, 18), outline=(255, 255, 255, 40),
                                width=max(1, int(k)))
            acc = ACCENTS[i % 3]
            d.rounded_rectangle([BW * .1, BH * .14, BW * .1 + BH * .22, BH * .36], int(BH * .05), fill=rgba(acc, 235))
            d.rounded_rectangle([BW * .1, BH * .5, BW * .8, BH * .58], int(BH * .04), fill=(255, 255, 255, 150))
            d.rounded_rectangle([BW * .1, BH * .68, BW * .6, BH * .75], int(BH * .035), fill=(255, 255, 255, 70))
        paste(img, el, X, Y)
    # a faint diagonal reflection across the glass
    sheen = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sheen).polygon([(W * .55, 0), (W * .78, 0), (W * .38, H), (W * .15, H)], fill=(255, 255, 255, 9))
    img.alpha_composite(sheen)
    return img


class Device:
    M = 90  # margin around the body (design units) for the shadow and laptop base

    def __init__(self, kind, box, k, start, polish):
        self.kind, self.k, self.start, self.polish = kind, k, start, polish
        x, y, w, h = box
        self.x, self.y, self.w, self.h = x, y, w, h
        M = self.M
        self.CW, self.CH = int((w + 2 * M) * k), int((h + 2 * M) * k)
        inset = {"laptop": (12, 14, 12, 12), "tablet": (13, 13, 13, 13), "phone": (8, 9, 8, 9)}[kind]
        self.radius = {"laptop": 18, "tablet": 26, "phone": 28}[kind]
        self.screen = (inset[0], inset[1], w - inset[0] - inset[2], h - inset[1] - inset[3])
        self.blocks = site_blocks(kind, self.screen[2], self.screen[3])
        self.site = draw_polished_site(kind, self.screen[2], self.screen[3], k)
        self.full = self._chassis(polished=True)
        self.wire = self._chassis(polished=False)
        sil = Image.new("RGBA", self.full.size, (0, 0, 0, 0))
        sil.putalpha(self.full.getchannel("A").point(lambda v: 150 if v else 0))
        self.shadow = sil.filter(ImageFilter.GaussianBlur(26 * k))
        glow_line = np.exp(-((np.arange(int(60 * k)) - 30 * k) / (9 * k)) ** 2)
        a = (np.tile(glow_line[:, None], (1, int(self.screen[2] * k))) * 170).astype(np.uint8)
        self.scan = Image.new("RGBA", (a.shape[1], a.shape[0]), rgba(TEAL))
        self.scan.putalpha(Image.fromarray(a, "L"))

    def _chassis(self, polished):
        k, M = self.k, self.M
        img = Image.new("RGBA", (self.CW, self.CH), (0, 0, 0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        bx0, by0 = M * k, M * k
        bx1, by1 = (M + self.w) * k, (M + self.h) * k
        sx, sy, sw, sh = self.screen
        lw = max(1, int(1.6 * k))
        if self.kind == "laptop":
            base = [bx0 - 52 * k, by1, bx1 + 52 * k, by1 + 18 * k]
            if polished:
                b = grad_rrect(base[2] - base[0], base[3] - base[1], 9 * k,
                               [(0, (88, 102, 132, 255)), (1, (34, 42, 62, 255))], 90)
                paste(img, b, base[0], base[1])
                d.rounded_rectangle([(bx0 + bx1) / 2 - 64 * k, by1, (bx0 + bx1) / 2 + 64 * k, by1 + 7 * k], int(4 * k),
                                    fill=(20, 26, 40, 255))
            else:
                d.rounded_rectangle(base, int(9 * k), outline=rgba(TEAL, 170), width=lw)
        if polished:
            body = grad_rrect(bx1 - bx0, by1 - by0, self.radius * k, [(0, (40, 50, 74, 255)), (1, (18, 24, 40, 255))], 90)
            paste(img, body, bx0, by0)
            d.rounded_rectangle([bx0, by0, bx1, by1], int(self.radius * k), outline=(255, 255, 255, 60), width=lw)
            d.rounded_rectangle([bx0 + sx * k, by0 + sy * k, bx0 + (sx + sw) * k, by0 + (sy + sh) * k],
                                int(max(4, self.radius - 10) * k), fill=(5, 8, 18, 255))
        else:
            d.rounded_rectangle([bx0, by0, bx1, by1], int(self.radius * k), fill=(6, 12, 28, 235),
                                outline=rgba(TEAL, 190), width=lw)
            d.rounded_rectangle([bx0 + sx * k, by0 + sy * k, bx0 + (sx + sw) * k, by0 + (sy + sh) * k],
                                int(max(4, self.radius - 10) * k), outline=rgba(TEAL, 90), width=lw)
        return img

    def render(self, t):
        """Returns (image, x, y) in frame pixels, or None before the device appears."""
        k, M = self.k, self.M
        a = ease_out_cubic(prog(t, self.start, self.start + .45))
        if a <= 0:
            return None
        p = ease_in_out(prog(t, self.polish, self.polish + .7))
        canvas = Image.new("RGBA", (self.CW, self.CH), (0, 0, 0, 0))
        paste(canvas, self.shadow, 0, 24 * k, p)
        paste(canvas, self.wire, 0, 0, 1 - p)
        paste(canvas, self.full, 0, 0, p)
        sx, sy, sw, sh = self.screen
        ox, oy = (M + sx) * k, (M + sy) * k
        lw = max(1, int(1.5 * k))
        if p < 1:  # wireframe blocks pop in one after another
            layer = Image.new("RGBA", (int(sw * k), int(sh * k)), (0, 0, 0, 0))
            d = ImageDraw.Draw(layer, "RGBA")
            for n, (typ, x, y, bw, bh, r, i) in enumerate(self.blocks):
                q = ease_out_back(prog(t, self.start + .28 + n * .045, self.start + .52 + n * .045), 1.3)
                if q <= 0:
                    continue
                s = .6 + .4 * q
                cx, cy = (x + bw / 2) * k, (y + bh / 2) * k
                hw, hh = bw * k * s / 2, bh * k * s / 2
                al = clamp(q)
                box = [cx - hw, cy - hh, cx + hw, cy + hh]
                d.rounded_rectangle(box, int(max(1, r * k * s)), fill=rgba(TEAL, 16 * al), outline=rgba(TEAL, 210 * al),
                                    width=lw)
                if typ == "img":
                    d.line([box[0], box[1], box[2], box[3]], fill=rgba(TEAL, 110 * al), width=lw)
                    d.line([box[0], box[3], box[2], box[1]], fill=rgba(TEAL, 110 * al), width=lw)
            paste(canvas, layer, ox, oy)
        if p > 0:  # the finished site is revealed top-down behind a scan line
            ys = int(sh * k * p)
            if ys > 0:
                canvas.alpha_composite(self.site.crop((0, 0, self.site.width, ys)), (int(ox), int(oy)))
            if p < 1:
                paste(canvas, self.scan, ox, oy + ys - self.scan.height / 2, math.sin(math.pi * p) ** .5)
        rise = (1 - a) * 26 * k
        return with_alpha(canvas, a), (self.x - M) * k, (self.y - M) * k + rise


# ---------- price cards ----------

def icon(kind, size, color, k):
    img = Image.new("RGBA", (int(size), int(size)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size
    w = max(2, int(3 * k))
    if kind == "code":
        d.line([(s * .36, s * .32), (s * .2, s * .5), (s * .36, s * .68)], fill=color, width=w, joint="curve")
        d.line([(s * .64, s * .32), (s * .8, s * .5), (s * .64, s * .68)], fill=color, width=w, joint="curve")
        d.line([(s * .55, s * .28), (s * .45, s * .72)], fill=color, width=w)
    elif kind == "check":
        d.line([(s * .27, s * .52), (s * .43, s * .67), (s * .74, s * .34)], fill=color, width=w + 1, joint="curve")
    else:
        c, r1, r2 = s / 2, s * .3, s * .08
        pts = []
        for j in range(8):
            ang = -math.pi / 2 + j * math.pi / 4
            r = r1 if j % 2 == 0 else r2
            pts.append((c + r * math.cos(ang), c + r * math.sin(ang)))
        d.polygon(pts, fill=color)
    return img


class PriceCard:
    PAD = 50

    def __init__(self, i, box, portrait, k, direction):
        self.i, self.k, self.portrait, self.dir = i, k, portrait, direction
        self.label, self.caption, self.value, self.accent, ic = CARDS[i]
        x, y, w, h = box
        self.x, self.y, self.w, self.h = x, y, w, h
        P = self.PAD
        img = Image.new("RGBA", (int((w + 2 * P) * k), int((h + 2 * P) * k)), (0, 0, 0, 0))
        chip = 48 if portrait else 56
        cx, cy = (22, 22) if portrait else (22, (h - chip) / 2)
        self.chip_pos = (cx, cy, chip)
        # accent glow behind the chip
        blob = Image.new("RGBA", (int(chip * 2.6 * k), int(chip * 2.6 * k)), (0, 0, 0, 0))
        ImageDraw.Draw(blob).ellipse([chip * .5 * k, chip * .5 * k, chip * 2.1 * k, chip * 2.1 * k], fill=rgba(self.accent, 70))
        blob = blob.filter(ImageFilter.GaussianBlur(20 * k))
        paste(img, blob, (P + cx - chip * .8) * k, (P + cy - chip * .8) * k)
        glass = grad_rrect(w * k, h * k, 22 * k, [(0, (255, 255, 255, 30)), (.5, (255, 255, 255, 13)),
                                                  (1, (255, 255, 255, 8))], 30)
        paste(img, glass, P * k, P * k)
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle([P * k, P * k, (P + w) * k - 1, (P + h) * k - 1], int(22 * k), outline=(255, 255, 255, 46),
                            width=max(1, int(1.4 * k)))
        lighter = tuple(min(255, int(c + (255 - c) * .35)) for c in self.accent)
        paste(img, grad_rrect(chip * k, chip * k, 15 * k, [(0, rgba(lighter)), (1, rgba(self.accent))], 45),
              (P + cx) * k, (P + cy) * k)
        paste(img, icon(ic, chip * k, (8, 14, 32, 255), k), (P + cx) * k, (P + cy) * k)
        ls, cs = (23, 15) if portrait else (26, 17)
        lab = text_img(self.label, ls * k, 620, (255, 255, 255, 240))
        cap = text_img(self.caption, cs * k, 420, (255, 255, 255, 150))
        if portrait:
            paste(img, lab, (P + 22) * k, (P + 84) * k)
            paste(img, cap, (P + 22) * k, (P + 116) * k)
        else:
            tx = cx + chip + 18
            paste(img, lab, (P + tx) * k, (P + h / 2 - 34) * k)
            paste(img, cap, (P + tx) * k, (P + h / 2 + 2) * k)
        self.base = img
        hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(hl).rounded_rectangle([P * k, P * k, (P + w) * k - 1, (P + h) * k - 1], int(22 * k),
                                             outline=rgba(self.accent, 230), width=max(2, int(2 * k)))
        self.highlight = hl
        self.price_px = (31 if portrait else 36) * k
        self.start = 2.35 + i * .14

    def render(self, frame, t, alpha, dy):
        k, P = self.k, self.PAD
        a = ease_out_expo(prog(t, self.start, self.start + .65))
        if a <= 0:
            return
        ox = (self.x - P + self.dir[0] * (1 - a)) * k
        oy = (self.y - P + self.dir[1] * (1 - a)) * k + dy
        f = alpha * clamp(a * 1.4)
        paste(frame, self.base, ox, oy, f)
        flash = prog(t, self.start + 1.05, self.start + 1.6)
        if 0 < flash < 1:
            paste(frame, self.highlight, ox, oy, f * math.sin(math.pi * flash) * .9)
        if self.value is not None:
            v = self.value * ease_out_cubic(prog(t, self.start + .15, self.start + 1.05))
            s = f"BDT {int(round(v / 10) * 10):,}"
            pa = f
        else:
            s = "On request"
            pa = f * ease_out_cubic(prog(t, self.start + .5, self.start + 1.0))
        img = text_img(s, self.price_px, 720, (255, 255, 255, 255), tabular=True)
        if self.portrait:
            px, py = ox + (P + 22) * k, oy + (P + 142) * k
        else:
            px, py = ox + (P + self.w - 24) * k - img.width, oy + (P + self.h / 2) * k - img.height / 2
        paste(frame, img, px, py, pa)


# ---------- end card ----------

class EndCard:
    def __init__(self, E, k):
        self.E, self.k = E, k
        cx = E["cx"] * k
        logo = Image.open(LOGO).convert("RGBA")
        logo = logo.crop(logo.getchannel("A").getbbox())
        lh = E["logo_h"] * k
        self.mark = logo.resize((int(logo.width * lh / logo.height), int(lh)), Image.LANCZOS)
        self.word = text_img("Webtricker", E["logo_h"] * .74 * k, 700, (255, 255, 255, 255))
        gap = 16 * k
        gw = self.mark.width + gap + self.word.width
        self.mark_pos = (cx - gw / 2, E["logo_y"] * k)
        self.word_pos = (cx - gw / 2 + self.mark.width + gap, E["logo_y"] * k + (lh - self.word.height) / 2)
        # tagline, word by word; the second line carries a blue-to-teal gradient
        px = E["size"] * k
        f = font(px, 720)
        self.words = []
        lines = ["Transparent pricing.", "Built for growth."]
        for li, line in enumerate(lines):
            full = text_img(line, px, 720, (255, 255, 255, 255))
            if li == 1:
                g = grad(full.width, full.height, [(0, rgba(BLUE)), (1, rgba(TEAL))], 0)
                g.putalpha(full.getchannel("A"))
                full = g
            lx = cx - full.width / 2
            ly = (E["line1_y"] + li * E["line_h"]) * k
            x = 0.0
            for word in line.split(" "):
                ww = f.getlength(word)
                piece = full.crop((int(x), 0, int(math.ceil(x + ww)) + 4, full.height))
                self.words.append((piece, lx + int(x), ly))
                x += ww + f.getlength(" ")
        # services line
        parts = ["Websites", "Stores", "Web Apps", "Care Plans"]
        sp = E["sub_size"] * k
        imgs = []
        for j, p in enumerate(parts):
            if j:
                imgs.append(text_img("  •  ", sp, 600, rgba(TEAL), tracking=1.2 * k))
            imgs.append(text_img(p, sp, 460, (255, 255, 255, 200), tracking=1.2 * k))
        sw = sum(i.width for i in imgs)
        sub = Image.new("RGBA", (sw, max(i.height for i in imgs)), (0, 0, 0, 0))
        x = 0
        for i in imgs:
            sub.alpha_composite(i, (x, 0))
            x += i.width
        self.sub = sub
        self.sub_pos = (cx - sw / 2, E["sub_y"] * k)
        # button
        bw, bh = E["btn"][0] * k, E["btn"][1] * k
        btn = grad_rrect(bw, bh, bh / 2, [(0, rgba(BLUE)), (1, rgba(TEAL))], 0)
        label = text_img("Get a Custom Quote", E["btn_size"] * k, 720, (6, 10, 24, 255))
        arrow_w = 22 * k
        total = label.width + 14 * k + arrow_w
        lx = (bw - total) / 2
        paste(btn, label, lx, (bh - label.height) / 2 + 1 * k)
        d = ImageDraw.Draw(btn)
        ax0, ay = lx + label.width + 14 * k, bh / 2
        lw = max(2, int(3 * k))
        d.line([(ax0, ay), (ax0 + arrow_w, ay)], fill=(6, 10, 24, 255), width=lw)
        d.line([(ax0 + arrow_w - 9 * k, ay - 8 * k), (ax0 + arrow_w, ay), (ax0 + arrow_w - 9 * k, ay + 8 * k)],
               fill=(6, 10, 24, 255), width=lw, joint="curve")
        self.btn = btn
        self.btn_mask = rmask(bw, bh, bh / 2)
        self.btn_pos = (cx - bw / 2, E["btn_y"] * k)
        self.glow, self.glow_pad = glow_of(btn, 22 * k, (40, 170, 255), 1.6)

    def render(self, frame, t):
        k = self.k
        out = 1 - ease_in_out(prog(t, 7.4, 7.95))
        if out <= 0:
            return
        lift = (1 - out) * -14 * k
        a = ease_out_cubic(prog(t, 4.75, 5.3)) * out
        if a > 0:
            dy = (1 - ease_out_cubic(prog(t, 4.75, 5.3))) * 18 * k
            paste(frame, self.mark, self.mark_pos[0], self.mark_pos[1] + dy + lift, a)
            paste(frame, self.word, self.word_pos[0], self.word_pos[1] + dy + lift, a)
        for j, (piece, x, y) in enumerate(self.words):  # words rise out of their line
            q = ease_out_expo(prog(t, 4.95 + j * .08, 5.6 + j * .08))
            if q <= 0:
                continue
            off = int((1 - q) * piece.height * .9)
            vis = piece.crop((0, 0, piece.width, piece.height - off))
            paste(frame, vis, x, y + off + lift, out * clamp(q * 1.5))
        a = ease_out_cubic(prog(t, 5.55, 6.05)) * out
        paste(frame, self.sub, self.sub_pos[0], self.sub_pos[1] + (1 - a) * 10 * k + lift, a)
        q = prog(t, 5.8, 6.35)
        if q > 0:
            s = .82 + .18 * ease_out_back(q)
            al = clamp(q * 2) * out
            pulse = .55 + .3 * math.sin(2 * math.pi * (t - 5.8) / 1.5)
            btn, glow = self.btn, self.glow
            if s < .999:
                btn = btn.resize((max(1, int(btn.width * s)), max(1, int(btn.height * s))), Image.BICUBIC)
                glow = glow.resize((max(1, int(glow.width * s)), max(1, int(glow.height * s))), Image.BICUBIC)
            bx = self.btn_pos[0] + self.btn.width * (1 - s) / 2
            by = self.btn_pos[1] + self.btn.height * (1 - s) / 2 + lift
            paste(frame, glow, bx - self.glow_pad * s, by - self.glow_pad * s, al * pulse * ease_out_cubic(q))
            sh = prog(t, 6.55, 7.15)
            if 0 < sh < 1 and s >= .999:  # light sweeps across the button
                btn = btn.copy()
                band = Image.new("RGBA", btn.size, (0, 0, 0, 0))
                bw, bh = btn.size
                x0 = -bw * .3 + sh * bw * 1.5
                ImageDraw.Draw(band).polygon([(x0, 0), (x0 + bw * .12, 0), (x0 + bw * .02, bh), (x0 - bw * .1, bh)],
                                             fill=(255, 255, 255, 55))
                btn.alpha_composite(shaped(band, self.btn_mask))
            paste(frame, btn, bx, by, al)


# ---------- assembly ----------

class Scene:
    def __init__(self, orient):
        L = LAYOUTS[orient]
        self.L = L
        dw, dh = L["size"]
        self.k = k = SS
        self.W, self.H = dw * k, dh * k
        self.bg = Background(self.W, self.H, k)
        times = dict(laptop=(.30, 1.45), tablet=(.45, 1.60), phone=(.58, 1.72))
        self.devices = [Device(n, L["devices"][n], k, *times[n]) for n in ("laptop", "tablet", "phone")]
        self.cards = [PriceCard(i, b, orient == "portrait", k, L["card_dir"]) for i, b in enumerate(L["cards"])]
        self.end = EndCard(L["end"], k)

    def render(self, t):
        frame = self.bg.frame(t)
        ex = 1 - ease_in_out(prog(t, 4.25, 4.8))
        if ex > 0:
            dy = self.L["exit_dy"] * (1 - ex) * self.k
            for dev in self.devices:
                r = dev.render(t)
                if r:
                    img, x, y = r
                    paste(frame, img, x, y + dy, ex)
            for c in self.cards:
                c.render(frame, t, ex, dy)
        if t >= 4.7:
            self.end.render(frame, t)
        return frame.convert("RGB")


def encoder(path, w, h, crf, preset):
    return subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS),
         "-i", "-", "-an", "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", path],
        stdin=subprocess.PIPE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orient", choices=["landscape", "portrait", "both"], default="both")
    ap.add_argument("--still", type=float, help="render one frame at this time (seconds) to --out")
    ap.add_argument("--out", default="preview.png")
    ap.add_argument("--master", help="directory for 4K master files")
    args = ap.parse_args()
    orients = ["landscape", "portrait"] if args.orient == "both" else [args.orient]
    for orient in orients:
        scene = Scene(orient)
        if args.still is not None:
            path = args.out if len(orients) == 1 else args.out.replace(".png", f"-{orient}.png")
            scene.render(args.still).reduce(SS).save(path)
            print("wrote", path)
            continue
        name = "pricing" if orient == "landscape" else "pricing-portrait"
        ow, oh = scene.W // SS, scene.H // SS
        served = encoder(f"{OUT_DIR}/{name}.mp4", ow, oh, 27 if orient == "landscape" else 28, "slow")
        master = None
        if args.master:
            os.makedirs(args.master, exist_ok=True)
            master = encoder(os.path.join(args.master, f"{name}-4k.mp4"), scene.W, scene.H, 18, "medium")
        for i in range(FRAMES):
            frame = scene.render(i / FPS)
            small = frame.reduce(SS)
            if i == 0 and orient == "landscape":
                small.save(f"{OUT_DIR}/pricing.webp", "WEBP", quality=72)
            served.stdin.write(small.tobytes())
            if master:
                master.stdin.write(frame.tobytes())
            if i % 24 == 0:
                print(orient, f"{i}/{FRAMES}", flush=True)
        for p in (served, master):
            if p:
                p.stdin.close()
                if p.wait():
                    raise SystemExit(f"ffmpeg failed for {orient}")
        print("done", orient)


if __name__ == "__main__":
    main()
