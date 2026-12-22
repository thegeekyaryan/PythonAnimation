"""
Animated ASCII Christmas tree in a window.

  pip install numpy pillow opencv-python
  python christmas_tree.py          R = grow again, Q = quit
"""
import math, os, time
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1190
TAU = math.tau
rng = np.random.default_rng(25)

CW, CH = 10, 14
COLS, ROWS = W // CW, 1190 // CH
TAU = math.tau
rng = np.random.default_rng(25)

CHARS = " .:-=+*#%@&o$^'|/\\~"
IDX = {c: i for i, c in enumerate(CHARS)}


def font(size, mono=True):
    for p in ["/System/Library/Fonts/Menlo.ttc", "C:/Windows/Fonts/consolab.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def make_atlas():
    f = font(14)
    out = []
    for c in CHARS:
        im = Image.new("L", (CW, CH))
        ImageDraw.Draw(im).text((CW / 2, CH / 2), c, font=f, fill=255, anchor="mm")
        out.append(np.asarray(im, np.float32) / 255)
    return np.stack(out)


ATLAS = make_atlas()


# ------------------------------------------------------------------ the tree
def build_tree(n=26000):
    """Needles on a tiered cone. h: 0 = bottom, 1 = top."""
    h = 1 - np.sqrt(rng.random(n))
    tier = (h * 7) % 1
    radius = (1 - h) * (0.62 + 0.38 * (1 - tier)) + 0.02
    r = radius * (0.55 + 0.45 * rng.random(n) ** 0.35)
    return h, r, rng.random(n) * TAU, rng.random(n)


def spiral(n, turns, offset):
    h = np.linspace(0.03, 0.93, n)
    return h, (1 - h) * 0.93 + 0.04, h * turns * TAU + offset


def baubles(n=34):
    h = 0.05 + 0.8 * (1 - np.sqrt(rng.random(n)))
    return h, (1 - h) * 0.9, (np.arange(n) * 2.39996) % TAU, rng.integers(0, 3, n)


NEEDLES, LIGHTS, BALLS = build_tree(), spiral(150, 6.5, 0), baubles()
SNOW = rng.random((520, 3))          # x, y, depth
BALL_RGB = np.array([[235, 40, 60], [255, 180, 40], [120, 190, 255]], np.float32)
LIGHT_RGB = np.array([[255, 225, 150], [255, 90, 90], [110, 210, 255], [255, 130, 220]], np.float32)
BASE, TALL, WIDE = 76, 56, 34        # ground row, tree height and half width in cells


def project(h, r, a, spin):
    x, z = r * np.cos(a + spin), r * np.sin(a + spin)
    col = np.round(COLS / 2 + x * WIDE * (1 + 0.12 * z)).astype(int)
    row = np.round(BASE - 5 - h * TALL + z * 2.2).astype(int)
    return col, row, z


class Grid:
    def __init__(self):
        self.ch = np.zeros((ROWS, COLS), np.int16)
        self.rgb = np.zeros((ROWS, COLS, 3), np.float32)
        self.lamp = np.zeros((ROWS, COLS, 3), np.float32)

    def put(self, col, row, ch, rgb, glow=0.0):
        col, row = np.atleast_1d(col), np.atleast_1d(row)
        ok = (col >= 0) & (col < COLS) & (row >= 0) & (row < ROWS)
        ch = np.broadcast_to(ch, col.shape)[ok]
        rgb = np.broadcast_to(rgb, col.shape + (3,))[ok]
        self.ch[row[ok], col[ok]] = ch
        self.rgb[row[ok], col[ok]] = rgb
        if glow:
            self.lamp[row[ok], col[ok]] = rgb * glow


def ramp(x):
    return np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))


def snow(grid, t):
    x, y, d = SNOW.T
    col = ((x * COLS + np.sin(t * 0.9 + d * 40) * 2) % COLS).astype(int)
    row = ((y * ROWS + t * (3 + 9 * d)) % ROWS).astype(int)
    for lo, hi, c, shade in [(0, .6, ".", 90), (.6, .9, "+", 150), (.9, 1, "*", 235)]:
        m = (d >= lo) & (d < hi)
        grid.put(col[m], row[m], IDX[c], np.array([shade * .9, shade * .95, shade], np.float32))


def christmas_tree(grid, t):
    spin = t * 0.55
    grown = ramp((t - 0.2) / 5.0) * 1.05

    # trunk and snowy ground
    for dy in range(-5, 2):
        cols = np.arange(-3, 4) + COLS // 2
        grid.put(cols, np.full(7, BASE + dy), IDX["|"], np.array([150, 85, 40], np.float32))
    cols = np.arange(COLS)
    drift = (np.sin(cols * 0.13) * 1.5 + np.sin(cols * 0.31)).astype(int)
    for k in range(3):
        grid.put(cols, BASE + 2 + k + drift, IDX["~:."[k]],
                 np.array([210, 225, 255], np.float32) * (0.8 - 0.22 * k))

    # needles, painted back to front so near branches win
    h, r, a, seed = NEEDLES
    m = h <= grown
    col, row, z = project(h[m], r[m], a[m], spin)
    order = np.argsort(z)
    col, row, z, s, hm = col[order], row[order], z[order], seed[m][order], h[m][order]
    light = np.clip(0.55 + 0.5 * z + 0.3 * (s - 0.5), 0.12, 1)
    glyph = np.array([IDX[c] for c in ":+*#%&"])[(light * 5.4).astype(int)]
    rgb = np.stack([22 + 35 * s, 70 + 170 * light, 45 + 55 * light * s], 1)
    tip = (grown - hm < 0.05) & (grown < 1.0)          # frost on the growing edge
    rgb[tip] = [225, 240, 255]
    grid.put(col, row, glyph, rgb.astype(np.float32))

    # lights switch on from the bottom up
    lh, lr, la = LIGHTS
    on = (lh <= ramp((t - 5.0) / 2.2)) & (t > 5.0)
    col, row, z = project(lh, lr, la, spin)
    on &= z > -0.25
    pulse = 0.65 + 0.35 * np.sin(t * 6 + np.arange(len(lh)) * 1.7)
    colour = LIGHT_RGB[(np.arange(len(lh)) + int(t * 2)) % 4] * pulse[:, None]
    grid.put(col[on], row[on], IDX["o"], colour[on], glow=1.0)

    # baubles pop in one by one
    bh, br, ba, kind = BALLS
    col, row, z = project(bh, br, ba, spin)
    for i in np.nonzero((z > -0.15) & (t > 7.0 + np.arange(len(bh)) * 0.055))[0]:
        for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
            shine = 1.5 if (dx, dy) == (0, -1) else 1.0
            grid.put(col[i] + dx, row[i] + dy, IDX["@"],
                     np.minimum(BALL_RGB[kind[i]] * shine, 255), glow=0.35)

    # the star ignites
    if t > 9.2:
        k = ramp((t - 9.2) / 0.5)
        cx, cy = COLS // 2, BASE - 5 - TALL - 3
        gold = np.array([255, 215, 90], np.float32)
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = (6.5 if i % 2 == 0 else 2.6) * k
            for s in np.linspace(0, rad, 12):
                grid.put(int(round(cx + math.cos(ang) * s * 1.25)),
                         int(round(cy + math.sin(ang) * s * 0.9)), IDX["*"], gold, glow=0.9)
        for i in range(36):                            # shockwave
            d = (t - 9.2) * 40
            if d < 60:
                grid.put(int(cx + math.cos(i * TAU / 36) * d * 1.3),
                         int(cy + math.sin(i * TAU / 36) * d), IDX["+"], gold * (1 - d / 60), glow=0.8)

    for i, (dx, c) in enumerate([(-24, 1), (-16, 2), (15, 0), (23, 1)]):
        if t > 8.0 + i * 0.25:                         # presents
            for y in range(6):
                xs = np.arange(-3, 4) + COLS // 2 + dx
                colour = np.tile(BALL_RGB[c], (7, 1))
                colour[3] = [255, 240, 200]
                if y == 2:
                    colour[:] = [255, 240, 200]
                grid.put(xs, np.full(7, BASE - 4 + y), IDX["#"], colour)


# ------------------------------------------------------------------ window
def render(t):
    grid = Grid()
    snow(grid, t)
    christmas_tree(grid, t)
    img = ATLAS[grid.ch][..., None] * grid.rgb[:, :, None, None, :]
    img = img.transpose(0, 2, 1, 3, 4).reshape(ROWS * CH, COLS * CW, 3)
    lamp = Image.fromarray(np.clip(grid.lamp, 0, 255).astype(np.uint8))
    for small, gain in [((COLS, ROWS), 0.55), ((COLS // 3, ROWS // 3), 0.9)]:
        halo = lamp.resize(small, Image.BILINEAR).resize((COLS * CW, ROWS * CH), Image.BICUBIC)
        img = img + np.asarray(halo, np.float32) * gain
    img += (3, 7, 14)
    return np.clip(img, 0, 255).astype(np.uint8)[:, :, ::-1]      # RGB to BGR


def main():
    title = "Christmas Tree"
    cv2.namedWindow(title, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)
    cv2.resizeWindow(title, 720, 793)
    start = time.monotonic()
    while True:
        cv2.imshow(title, render(time.monotonic() - start))
        key = cv2.waitKey(15) & 0xFF
        if key in (ord("q"), 27):
            break
        if key == ord("r"):
            start = time.monotonic()
        if cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1:
            break
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
