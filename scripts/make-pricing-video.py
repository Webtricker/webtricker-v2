"""Renders the /pricing hero loop: drifting brand-colour light with floating plan cards.

Run from the repository root (needs numpy, Pillow and ffmpeg):
    python scripts/make-pricing-video.py
Writes public/videos/pages/pricing.mp4 and pricing.webp. Every motion is periodic, so the loop is seamless.
"""
import math
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS, SECONDS = 1280, 720, 24, 8
FRAMES = FPS * SECONDS
OUT = "public/videos/pages/pricing"
BASE = np.array([11, 11, 14], dtype=np.float32)

CRIMSON, BLUE, SKY, GREEN, GOLD, VIOLET = (
    (177, 26, 60), (4, 117, 173), (92, 187, 232), (149, 186, 60), (239, 178, 31), (122, 92, 220))

# colour, centre x/y, drift x/y, radius (all as fractions of the frame), phase, strength
BLOBS = [
    (BLUE, .72, .30, .10, .08, .34, 0.0, .80),
    (CRIMSON, .92, .72, .08, .10, .30, 1.7, .70),
    (VIOLET, .52, .80, .12, .06, .30, 3.1, .55),
    (GREEN, .40, .08, .08, .06, .22, 4.4, .35),
    (GOLD, .88, .08, .07, .07, .18, 5.3, .40),
]
# accent, centre x/y, width, height, tilt in degrees, phase
CARDS = [
    (SKY, .54, .33, 196, 256, -8, 0.0),
    (GOLD, .72, .37, 220, 288, 3, 2.1),
    (GREEN, .895, .32, 184, 242, 9, 4.2),
    (CRIMSON, .36, .27, 150, 194, -5, 1.0),
]

yy, xx = np.mgrid[0:180, 0:320].astype(np.float32)
xx /= 320
yy /= 180


def background(t):
    img = np.tile(BASE, (180, 320, 1))
    for colour, x, y, dx, dy, radius, phase, strength in BLOBS:
        cx = x + dx * math.sin(t + phase)
        cy = y + dy * math.cos(t + phase)
        d2 = ((xx - cx) * 16 / 9) ** 2 + (yy - cy) ** 2
        glow = np.exp(-d2 / (radius ** 2))[..., None] * strength
        img += (np.array(colour, dtype=np.float32) - img) * glow
    frame = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return frame.convert("RGBA")


def card(accent, w, h):
    s = 2  # draw at double size, then shrink for smooth edges
    layer = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    box = lambda x0, y0, x1, y1, r, **kw: d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], r * s, **kw)
    box(1, 1, w - 2, h - 2, 24, fill=(255, 255, 255, 24), outline=(255, 255, 255, 80), width=s)
    box(22, 22, 66, 66, 14, fill=accent + (230,))
    box(80, 30, w - 40, 40, 5, fill=(255, 255, 255, 150))
    box(80, 50, w - 70, 57, 4, fill=(255, 255, 255, 70))
    box(22, 88, w * .66, 108, 8, fill=(255, 255, 255, 215))
    y = 132
    while y < h - 76:
        d.ellipse([22 * s, y * s, 34 * s, (y + 12) * s], fill=accent + (240,))
        box(44, y + 2, w - 26 - (y % 3) * 12, y + 10, 4, fill=(255, 255, 255, 80))
        y += 26
    box(22, h - 56, w - 22, h - 22, 17, fill=accent + (200,))
    box(w * .34, h - 43, w * .66, h - 35, 4, fill=(255, 255, 255, 220))
    return layer.resize((w, h), Image.LANCZOS)


sprites = [card(c[0], c[3], c[4]) for c in CARDS]


def render(i):
    t = 2 * math.pi * i / FRAMES
    frame = background(t)
    for (accent, x, y, w, h, tilt, phase), sprite in zip(CARDS, sprites):
        turned = sprite.rotate(tilt + 2.2 * math.sin(t + phase), Image.BICUBIC, expand=True)
        px = int(x * W + 12 * math.cos(t + phase) - turned.width / 2)
        py = int(y * H + 22 * math.sin(t + phase) - turned.height / 2)
        shadow = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        shadow.paste((0, 0, 0, 110), (px, py + 22), turned.getchannel("A").point(lambda a: 255 if a else 0))
        frame.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(24)))
        layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        layer.paste(turned, (px, py))
        frame.alpha_composite(layer)
    return frame.convert("RGB")


ffmpeg = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
     "-i", "-", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p",
     "-movflags", "+faststart", f"{OUT}.mp4"],
    stdin=subprocess.PIPE)
for i in range(FRAMES):
    frame = render(i)
    if i == 0:
        frame.save(f"{OUT}.webp", "WEBP", quality=72)
    ffmpeg.stdin.write(frame.tobytes())
ffmpeg.stdin.close()
raise SystemExit(ffmpeg.wait())
