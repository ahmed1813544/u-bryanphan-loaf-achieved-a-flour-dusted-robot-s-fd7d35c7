#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its lopsided sourdough.

Pure-stdlib program: draws the whole picture into a pixel buffer and writes
a deterministic PNG to /output/entry.png. No network, no files read, no
randomness beyond a fixed seed, so two runs are byte-identical.
"""

import math
import os
import random
import struct
import sys
import zlib

W = 1024
H = 1024
OUT = "/output/entry.png"
SEED = 20261214

# ---------------------------------------------------------------- buffer

rows = [bytearray(W * 3) for _ in range(H)]


def _px(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        o = x * 3
        rows[y][o] = rgb[0]
        rows[y][o + 1] = rgb[1]
        rows[y][o + 2] = rgb[2]


def _blend(x, y, rgb, a):
    """Blend rgb over the pixel at (x, y) with opacity a in [0, 1]."""
    if 0 <= x < W and 0 <= y < H and a > 0.0:
        o = x * 3
        r = rows[y]
        if a >= 1.0:
            r[o] = rgb[0]
            r[o + 1] = rgb[1]
            r[o + 2] = rgb[2]
        else:
            b = 1.0 - a
            r[o] = int(rgb[0] * a + r[o] * b + 0.5)
            r[o + 1] = int(rgb[1] * a + r[o + 1] * b + 0.5)
            r[o + 2] = int(rgb[2] * a + r[o + 2] * b + 0.5)


def hline(x0, x1, y, rgb, a=1.0):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(W - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    if a >= 1.0:
        r = rows[y]
        for x in range(x0, x1 + 1):
            o = x * 3
            r[o] = rgb[0]
            r[o + 1] = rgb[1]
            r[o + 2] = rgb[2]
    else:
        for x in range(x0, x1 + 1):
            _blend(x, y, rgb, a)


def fill_rect(x0, y0, x1, y1, rgb, a=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1) + 1)):
        hline(x0, x1, y, rgb, a)


def ellipse(cx, cy, rx, ry, rgb, a=1.0):
    rx = float(rx)
    ry = float(ry)
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        hline(cx - dx, cx + dx, y, rgb, a)


def circle(cx, cy, r, rgb, a=1.0):
    ellipse(cx, cy, r, r, rgb, a)


def rounded_rect(x0, y0, x1, y1, r, rgb, a=1.0):
    fill_rect(x0 + r, y0, x1 - r, y1, rgb, a)
    fill_rect(x0, y0 + r, x1, y1 - r, rgb, a)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, rgb, a)


def poly(points, rgb, a=1.0):
    """Scanline-fill a polygon given as [(x, y), ...]."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(math.ceil(min(ys))))
    y1 = min(H - 1, int(math.floor(max(ys))))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, yy0 = points[i]
            x1, yy1 = points[(i + 1) % n]
            if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                t = (y - yy0) / (yy1 - yy0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            hline(xs[i], xs[i + 1], y, rgb, a)


def thick_line(x0, y0, x1, y1, w, rgb, a=1.0):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2.0, rgb, a)


def arc(cx, cy, r, a0, a1, w, rgb, a=1.0):
    steps = max(8, int(abs(a1 - a0) * r / 6.0))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(t), cy + r * math.sin(t), w / 2.0, rgb, a)


def rot_ellipse_points(cx, cy, rx, ry, deg, n=48):
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    pts = []
    for i in range(n):
        a = 2.0 * math.pi * i / n
        x = rx * math.cos(a)
        y = ry * math.sin(a)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return pts


def rot_point(cx, cy, x, y, deg):
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    dx, dy = x - cx, y - cy
    return (cx + dx * c - dy * s, cy + dx * s + dy * c)


def lerp(c0, c1, t):
    return tuple(int(c0[i] + (c1[i] - c0[i]) * t + 0.5) for i in range(3))


# ---------------------------------------------------------------- 5x7 font

FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(text, cx, y, scale, rgb):
    """Draw centred 5x7 block text; returns total width."""
    widths = [6 * scale] * len(text)
    total = sum(widths) - scale
    x = cx - total // 2
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    fill_rect(x + gx * scale, y + gy * scale,
                              x + (gx + 1) * scale - 1,
                              y + (gy + 1) * scale - 1, rgb)
        x += 6 * scale
    return total


# ---------------------------------------------------------------- scene

def draw_scene():
    rng = random.Random(SEED)

    # --- warm kitchen wall: vertical gradient
    top = (255, 233, 194)
    mid = (251, 217, 160)
    bot = (245, 201, 138)
    for y in range(0, 790):
        if y < 420:
            c = lerp(top, mid, y / 420.0)
        else:
            c = lerp(mid, bot, (y - 420) / 370.0)
        hline(0, W - 1, y, c)

    # --- soft sunny glow behind the robot
    for i in range(26, 0, -1):
        a = 0.028 + 0.002 * (26 - i)
        ellipse(512, 480, 300 + i * 6, 330 + i * 6, (255, 214, 130), a)

    # --- shelf with jars, top left
    fill_rect(64, 168, 296, 182, (146, 90, 44))
    rounded_rect(92, 96, 152, 168, 12, (214, 138, 84))
    rounded_rect(96, 96, 148, 118, 10, (244, 196, 130))
    rounded_rect(176, 108, 236, 168, 12, (120, 150, 96))
    rounded_rect(180, 108, 232, 128, 10, (190, 220, 170))
    # tiny plant on the shelf
    thick_line(262, 168, 262, 132, 5, (84, 130, 70))
    ellipse(250, 128, 16, 10, (110, 165, 95))
    ellipse(274, 124, 15, 10, (96, 150, 84))

    # --- wooden counter
    fill_rect(0, 790, W - 1, H - 1, (176, 112, 58))
    fill_rect(0, 790, W - 1, 800, (201, 138, 82))
    fill_rect(0, 886, W - 1, 890, (138, 82, 39))
    fill_rect(0, 962, W - 1, 966, (138, 82, 39))

    # --- rolling pin, counter left
    rounded_rect(76, 918, 96, 936, 8, (170, 120, 70))
    rounded_rect(244, 918, 264, 936, 8, (170, 120, 70))
    rounded_rect(92, 908, 248, 946, 19, (214, 164, 104))
    rounded_rect(92, 908, 248, 922, 12, (232, 188, 128))

    # --- tipped flour bag + spill, counter right
    bag = [(806, 838), (948, 862), (930, 952), (788, 928)]
    poly(bag, (238, 226, 205))
    poly([(806, 838), (948, 862), (940, 892), (800, 870)], (250, 242, 226))
    thick_line(812, 844, 940, 866, 4, (200, 182, 150))
    draw_text("FLOUR", 872, 884, 2, (150, 110, 70))
    ellipse(880, 962, 96, 20, (255, 253, 245))
    ellipse(836, 952, 52, 13, (255, 253, 245))
    ellipse(936, 956, 44, 11, (255, 253, 245))

    # --- robot shadow on the counter
    ellipse(512, 806, 190, 26, (120, 70, 30), 0.35)

    # --- feet
    rounded_rect(436, 736, 496, 792, 14, (46, 107, 100))
    rounded_rect(528, 736, 588, 792, 14, (46, 107, 100))
    rounded_rect(440, 736, 492, 752, 12, (88, 176, 166))
    rounded_rect(532, 736, 584, 752, 12, (88, 176, 166))

    # --- body (outline then fill for a clean edge)
    rounded_rect(404, 476, 620, 748, 42, (46, 107, 100))
    rounded_rect(412, 484, 612, 740, 36, (88, 176, 166))
    # belly panel
    rounded_rect(448, 540, 576, 700, 26, (142, 208, 198))
    # side rivets
    for yy in (520, 580, 640, 700):
        circle(428, yy, 5, (46, 107, 100))
        circle(596, yy, 5, (46, 107, 100))

    # --- apron, dusted with flour
    rounded_rect(438, 500, 586, 716, 22, (255, 248, 234))
    thick_line(452, 500, 470, 486, 12, (232, 217, 184))
    thick_line(572, 500, 554, 486, 12, (232, 217, 184))
    rounded_rect(478, 620, 546, 690, 10, (245, 232, 208))
    thick_line(478, 620, 546, 620, 3, (214, 196, 164))
    # little heart on the apron pocket
    circle(503, 648, 9, (224, 92, 92))
    circle(521, 648, 9, (224, 92, 92))
    poly([(494, 650), (530, 650), (512, 672)], (224, 92, 92))
    # flour dust on the apron: smears and speckles
    ellipse(470, 560, 34, 16, (255, 255, 255), 0.55)
    ellipse(545, 590, 26, 12, (255, 255, 255), 0.5)
    ellipse(505, 700, 30, 10, (255, 255, 255), 0.45)

    # --- arms reaching up to the board (drawn before the head)
    thick_line(424, 545, 402, 432, 36, (46, 107, 100))
    thick_line(424, 545, 402, 432, 26, (88, 176, 166))
    thick_line(402, 432, 366, 264, 36, (46, 107, 100))
    thick_line(402, 432, 366, 264, 26, (88, 176, 166))
    thick_line(600, 545, 624, 432, 36, (46, 107, 100))
    thick_line(600, 545, 624, 432, 26, (88, 176, 166))
    thick_line(624, 432, 664, 316, 36, (46, 107, 100))
    thick_line(624, 432, 664, 316, 26, (88, 176, 166))
    circle(402, 432, 20, (88, 176, 166))
    circle(624, 432, 20, (88, 176, 166))

    # --- head (outline then fill)
    rounded_rect(396, 296, 628, 490, 44, (46, 107, 100))
    rounded_rect(404, 304, 620, 482, 38, (88, 176, 166))
    # top highlight
    rounded_rect(420, 312, 604, 340, 16, (142, 208, 198))
    # ears / side bolts
    circle(400, 392, 14, (46, 107, 100))
    circle(624, 392, 14, (46, 107, 100))
    circle(400, 392, 7, (255, 201, 60))
    circle(624, 392, 7, (255, 201, 60))

    # --- the proud squinting eye (big, glowing, half-lidded)
    circle(472, 386, 44, (74, 46, 10))
    circle(472, 386, 38, (255, 201, 60))
    circle(472, 386, 38, (255, 232, 130), 0.35)
    circle(472, 390, 20, (74, 46, 10))
    circle(466, 380, 7, (255, 255, 255))
    # lid sweeping down over the top of the eye: the squint
    ellipse(472, 336, 46, 34, (88, 176, 166))
    ellipse(472, 330, 46, 30, (142, 208, 198))
    # lid line
    arc(472, 386, 40, math.radians(200), math.radians(340), 6, (46, 107, 100))
    # happy closed other eye
    arc(566, 388, 26, math.radians(200), math.radians(340), 7, (46, 107, 100))
    # raised proud eyebrow over the squint
    arc(472, 330, 34, math.radians(205), math.radians(335), 6, (46, 107, 100))

    # --- blush + big proud smile
    ellipse(430, 440, 20, 12, (244, 140, 130), 0.55)
    ellipse(600, 440, 20, 12, (244, 140, 130), 0.55)
    arc(512, 420, 46, math.radians(25), math.radians(155), 8, (46, 46, 40))
    # open smile: dark mouth with a tooth
    poly([(478, 452), (546, 452), (512, 470)], (74, 46, 40))
    fill_rect(484, 450, 540, 456, (255, 255, 255))

    # --- flour dust on the face
    ellipse(420, 330, 26, 14, (255, 255, 255), 0.6)
    ellipse(600, 470, 22, 10, (255, 255, 255), 0.5)
    ellipse(512, 478, 30, 9, (255, 255, 255), 0.45)

    # --- little tilted chef hat peeking from the head's top-left
    hat = rot_ellipse_points(428, 306, 62, 30, -25)
    poly(hat, (255, 250, 238))
    poly(rot_ellipse_points(428, 312, 54, 22, -25), (245, 236, 214))
    circle(392, 288, 15, (255, 250, 238))
    circle(428, 276, 17, (255, 250, 238))
    circle(460, 288, 14, (255, 250, 238))

    # --- the board, tilted, loaf sliding off its low right end
    bcx, bcy, bang = 516, 292, 10
    board = [rot_point(bcx, bcy, x, y, bang)
             for x, y in ((346, 280), (686, 280), (686, 304), (346, 304))]
    poly(board, (150, 96, 52))
    poly([rot_point(bcx, bcy, x, y, bang)
          for x, y in ((346, 280), (686, 280), (686, 288), (346, 288))],
         (190, 132, 76))

    # --- the lopsided loaf, drooping toward its low right end
    lcx, lcy, lang = 540, 205, 22
    # crust shadow edge, then crust, then golden top
    poly(rot_ellipse_points(lcx, lcy + 8, 158, 92, lang), (150, 92, 26))
    poly(rot_ellipse_points(lcx, lcy, 152, 86, lang), (217, 154, 47))
    poly(rot_ellipse_points(lcx, lcy - 12, 138, 66, lang), (242, 192, 99))
    # slashes on the crust: steep diagonal cuts
    for dx, dy in ((-72, -30), (-6, -42), (58, -30)):
        px, py = rot_point(lcx, lcy, lcx + dx, lcy + dy, lang)
        ex, ey = rot_point(lcx, lcy, lcx + dx + 16, lcy + dy + 34, lang)
        thick_line(px, py, ex, ey, 9, (138, 90, 23))
    # flour dust on the loaf + a puff bursting off its low end
    ellipse(500, 168, 46, 16, (255, 253, 245), 0.75)
    circle(700, 300, 26, (255, 253, 245), 0.85)
    circle(718, 282, 18, (255, 253, 245), 0.8)
    circle(682, 282, 16, (255, 253, 245), 0.8)
    # crumbs tumbling off the board
    for (cx, cy, r) in ((690, 330, 6), (706, 350, 5), (668, 356, 4),
                        (716, 376, 5), (646, 372, 4)):
        circle(cx, cy, r, (190, 132, 60))

    # --- hands gripping the board ends
    circle(366, 264, 24, (46, 107, 100))
    circle(366, 264, 18, (88, 176, 166))
    circle(664, 316, 24, (46, 107, 100))
    circle(664, 316, 18, (88, 176, 166))
    circle(360, 258, 6, (255, 255, 255), 0.8)
    circle(658, 310, 6, (255, 255, 255), 0.8)

    # --- flour puffs drifting around the robot
    for (cx, cy, r, a) in ((330, 330, 22, 0.7), (352, 306, 15, 0.65),
                           (700, 380, 20, 0.6), (716, 404, 13, 0.55),
                           (300, 560, 18, 0.5), (726, 560, 16, 0.5)):
        circle(cx, cy, r, (255, 253, 245), a)

    # --- flour speckles everywhere (deterministic)
    for _ in range(420):
        x = rng.randint(60, 964)
        y = rng.randint(120, 980)
        r = rng.choice((1, 1, 2, 2, 3))
        circle(x, y, r, (255, 255, 255), rng.uniform(0.35, 0.9))
    # denser dust on the head and apron
    for _ in range(160):
        if rng.random() < 0.5:
            x = rng.randint(410, 614)
            y = rng.randint(310, 480)
        else:
            x = rng.randint(444, 580)
            y = rng.randint(510, 710)
        circle(x, y, rng.choice((1, 1, 2)), (255, 255, 255),
               rng.uniform(0.5, 0.95))

    # --- caption: the punchline, big and readable
    draw_text("LOAF ACHIEVED!", 512, 44, 7, (255, 248, 230))
    draw_text("LOAF ACHIEVED!", 512, 40, 7, (107, 62, 30))

    # --- gentle vignette so the centre pops
    for i in range(1, 40):
        a = 0.004 * i
        t = i / 40.0
        x0 = int(60 * t)
        y0 = int(60 * t)
        fill_rect(0, 0, W - 1, y0, (90, 50, 20), a * 0.22)
        fill_rect(0, H - 1 - y0, W - 1, H - 1, (90, 50, 20), a * 0.35)


# ---------------------------------------------------------------- PNG out

def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw.extend(rows[y])
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        c += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return c

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_scene()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    size = write_png(OUT)
    print("wrote %s (%d bytes, %dx%d)" % (OUT, size, W, H))


if __name__ == "__main__":
    main()
