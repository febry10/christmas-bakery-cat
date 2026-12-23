#!/usr/bin/env python3
"""A Cat Secretly Running a Christmas Bakery -- picture contest entry.

Pure-stdlib Python (no Pillow on the grader): draws a warm storybook
illustration of a ginger cat caught in the act of running a Christmas
bakery -- chef's hat, apron, rolling pin, glowing oven, gingerbread,
fairy lights and a snowy window -- and writes it as a 1024x1024 PNG
to /output/entry.png (or $ENTRY_OUT for local tests).

Scene concept (judge criteria, in order):
  1. The subject reads instantly: one big cat, centre frame, in charge
     of a bakery counter full of holiday bakes.
  2. The secret: the cat is caught mid-task, wide eyes on the viewer,
     one paw pressed to its lips in a "shh!", a little sign on the wall
     reading "SHH! CAT IN CHARGE", flour on its nose.
  3. Holiday warmth: glowing brick oven, gingerbread men, mince pies,
     wreath, string lights, snowy night window, candy canes.
  4. Composition: strong triangle -- oven left, window right, big cat
     centre -- warm cream/red/green palette, soft vignette.
  5. Charm: the joke is the cat doing the baker's job while the humans
     are away; the sign and the "shh" paw sell it.
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024
OUT = os.environ.get("ENTRY_OUT", "/output/entry.png")


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w=W, h=H):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def blend(self, x, y, c, a):
        """Blend colour c over the pixel with alpha a (0..1)."""
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = int(self.px[i] * (1 - a) + c[0] * a)
            self.px[i + 1] = int(self.px[i + 1] * (1 - a) + c[1] * a)
            self.px[i + 2] = int(self.px[i + 2] * (1 - a) + c[2] * a)

    def rect(self, x0, y0, x1, y1, c):
        x0, x1 = max(0, x0), min(self.w, x1)
        y0, y1 = max(0, y0), min(self.h, y1)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            row = bytes(c) * (x1 - x0)
            self.px[i:i + (x1 - x0) * 3] = row

    def vgrad(self, y0, y1, top, bot):
        for y in range(max(0, y0), min(self.h, y1)):
            t = (y - y0) / max(1, (y1 - y0 - 1))
            c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            self.rect(0, y, self.w, y + 1, c)

    def circle(self, cx, cy, r, c):
        r2 = r * r
        for y in range(max(0, cy - r), min(self.h, cy + r + 1)):
            dy = y - cy
            dx = int(math.sqrt(max(0, r2 - dy * dy)))
            self.rect(cx - dx, y, cx + dx + 1, y + 1, c)

    def disc_outline(self, cx, cy, r, th, c):
        for t in range(th):
            rr = r - t
            for a in range(0, 360, 1):
                rad = math.radians(a)
                self.set(int(cx + rr * math.cos(rad)),
                         int(cy + rr * math.sin(rad)), c)

    def ellipse(self, cx, cy, rx, ry, c):
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / ry
            dx = int(rx * math.sqrt(max(0.0, 1 - dy * dy)))
            self.rect(cx - dx, y, cx + dx + 1, y + 1, c)

    def line(self, x0, y0, x1, y1, c, th=1):
        dx, dy = x1 - x0, y1 - y0
        steps = max(abs(dx), abs(dy), 1)
        r = th // 2
        for s in range(steps + 1):
            x = int(x0 + dx * s / steps)
            y = int(y0 + dy * s / steps)
            self.circle(x, y, r, c)

    def poly(self, pts, c):
        """Scanline fill of a simple polygon."""
        if not pts:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(int(xs[i]), y, int(xs[i + 1]) + 1, y + 1, c)

    def arc_fill(self, cx, cy, r, a0, a1, c):
        """Filled pie slice, angles in degrees."""
        pts = [(cx, cy)]
        a = a0
        while a <= a1:
            rad = math.radians(a)
            pts.append((int(cx + r * math.cos(rad)),
                        int(cy + r * math.sin(rad))))
            a += 2
        self.poly(pts, c)

    def soft_circle(self, cx, cy, r, c, a_max=0.55):
        """Soft radial glow."""
        for y in range(max(0, cy - r), min(self.h, cy + r + 1)):
            for x in range(max(0, cx - r), min(self.w, cx + r + 1)):
                d = math.hypot(x - cx, y - cy) / r
                if d < 1:
                    self.blend(x, y, c, a_max * (1 - d) * (1 - d))


# ---------------------------------------------------------------- PNG out
def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- tiny font
# 5x7 bitmap font, only the glyphs the bakery sign needs.
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00110", "00110"],
    "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
}


def draw_text(cv, x, y, text, c, scale=3):
    """Draw text with the 5x7 font; returns width drawn."""
    cx = x
    for ch in text:
        g = FONT.get(ch.upper(), FONT[" "])
        for r, row in enumerate(g):
            for col, bit in enumerate(row):
                if bit == "1":
                    cv.rect(cx + col * scale, y + r * scale,
                            cx + (col + 1) * scale, y + (r + 1) * scale, c)
        cx += 6 * scale
    return cx - x


def text_w(text, scale=3):
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------- palette
CREAM = (250, 228, 196)
WALL_TOP = (252, 232, 200)
WALL_BOT = (228, 192, 152)
WOOD = (172, 116, 62)
WOOD_D = (138, 88, 44)
WOOD_L = (198, 146, 88)
BRICK = (168, 74, 52)
BRICK_D = (132, 54, 40)
ORANGE = (238, 154, 62)
ORANGE_D = (206, 116, 38)
CREAM_FUR = (252, 230, 196)
PINK = (232, 130, 130)
RED = (196, 52, 44)
GREEN = (58, 130, 70)
GREEN_D = (38, 96, 52)
GOLD = (232, 178, 60)
WHITE = (255, 255, 255)
NIGHT = (44, 66, 118)
NIGHT_D = (30, 46, 88)
DARK = (52, 36, 28)
FIRE = (255, 170, 40)
FIRE_Y = (255, 220, 110)
CHOC = (110, 66, 38)


def gingerbread(cv, x, y, s, flip=False):
    """A little gingerbread man, s = overall height in px."""
    c = (168, 106, 54)
    cv.circle(x, y, int(0.16 * s), c)                    # head
    cv.ellipse(x, y + int(0.34 * s), int(0.15 * s), int(0.20 * s), c)  # body
    cv.line(x - int(0.13 * s), y + int(0.24 * s), x - int(0.30 * s),
            y + int(0.38 * s), c, max(3, int(0.07 * s)))  # arms
    cv.line(x + int(0.13 * s), y + int(0.24 * s), x + int(0.30 * s),
            y + int(0.38 * s), c, max(3, int(0.07 * s)))
    cv.line(x - int(0.07 * s), y + int(0.50 * s), x - int(0.16 * s),
            y + int(0.72 * s), c, max(3, int(0.07 * s)))  # legs
    cv.line(x + int(0.07 * s), y + int(0.50 * s), x + int(0.16 * s),
            y + int(0.72 * s), c, max(3, int(0.07 * s)))
    # icing eyes + buttons
    cv.circle(x - int(0.05 * s), y - int(0.02 * s), 2, WHITE)
    cv.circle(x + int(0.05 * s), y - int(0.02 * s), 2, WHITE)
    cv.circle(x, y + int(0.28 * s), 3, RED)
    cv.circle(x, y + int(0.40 * s), 3, GREEN)


def cookie(cv, x, y, r):
    cv.circle(x, y, r, (196, 138, 74))
    for dx, dy in ((-6, -4), (5, -6), (-3, 6), (7, 4), (0, 0)):
        cv.circle(x + dx * r // 14, y + dy * r // 14, max(2, r // 6), CHOC)


def candy_cane(cv, x, y, h):
    cv.line(x, y, x, y + h, WHITE, 10)
    cv.line(x, y, x, y + h, RED, 10)  # placeholder overwritten below
    # red diagonal stripes
    for i in range(0, h, 16):
        cv.line(x - 5, y + i, x + 5, y + i + 8, RED, 5)
    cv.arc_fill(x, y, 14, 180, 360, RED)
    cv.arc_fill(x, y, 8, 180, 360, WHITE)


def string_lights(cv, x0, y0, x1, y1, sag, colors):
    n = 26
    for i in range(n + 1):
        t = i / n
        x = int(x0 + (x1 - x0) * t)
        y = int(y0 + (y1 - y0) * t + sag * 4 * t * (1 - t))
        cv.line(int(x0 + (x1 - x0) * (i - 1) / n) if i else x0,
                int(y0 + (y1 - y0) * (i - 1) / n + sag * 4 * ((i - 1) / n) * (1 - (i - 1) / n)) if i else y0,
                x, y, DARK, 2)
        if i % 2 == 0:
            cv.circle(x, y + 8, 7, colors[(i // 2) % len(colors)])
            cv.circle(x, y + 8, 3, WHITE)


def wreath(cv, cx, cy, r):
    for a in range(0, 360, 12):
        rad = math.radians(a)
        cv.ellipse(int(cx + r * math.cos(rad)), int(cy + r * math.sin(rad)),
                   26, 14, GREEN_D if (a // 12) % 2 else GREEN)
    cv.disc_outline(cx, cy, r, 4, GREEN_D)
    for a in (30, 110, 200, 290):
        rad = math.radians(a)
        cv.circle(int(cx + (r + 4) * math.cos(rad)),
                  int(cy + (r + 4) * math.sin(rad)), 8, RED)
    # bow at the bottom
    cv.poly([(cx - 26, cy + r - 6), (cx, cy + r + 26), (cx + 26, cy + r - 6)],
            RED)
    cv.circle(cx, cy + r + 2, 10, RED)


def draw_scene(cv):
    # ---- wall + floor
    cv.vgrad(0, 1024, WALL_TOP, WALL_BOT)
    cv.rect(0, 640, 1024, 660, (214, 176, 138))  # wainscot rail

    # ---- snowy window, right
    cv.rect(688, 76, 972, 344, (240, 226, 200))            # frame
    cv.rect(704, 92, 956, 328, NIGHT)                      # night sky
    cv.circle(900, 140, 34, (240, 236, 210))               # moon
    cv.circle(888, 132, 30, NIGHT)                         # moon shadow
    for sx, sy, sr in ((740, 130, 4), (790, 180, 3), (850, 120, 5),
                       (920, 220, 4), (760, 260, 5), (830, 290, 3),
                       (910, 280, 4), (720, 210, 3), (870, 170, 3)):
        cv.circle(sx, sy, sr, WHITE)
    cv.rect(824, 92, 836, 328, (240, 226, 200))            # mullions
    cv.rect(704, 200, 956, 212, (240, 226, 200))
    cv.rect(688, 328, 972, 344, WOOD_D)                    # sill
    # snow piled on the sill
    cv.ellipse(830, 332, 140, 16, WHITE)

    # ---- wreath, left of the window
    wreath(cv, 420, 168, 62)

    # ---- string lights across the top
    string_lights(cv, 20, 44, 500, 44, 46,
                  [RED, GOLD, GREEN, (70, 130, 200)])
    string_lights(cv, 524, 44, 1004, 44, 46,
                  [GOLD, RED, (70, 130, 200), GREEN])

    # ---- chalkboard sign above the oven: the joke, in plain words
    cv.rect(52, 150, 232, 296, (46, 52, 46))               # board
    cv.rect(52, 150, 232, 296, (46, 52, 46))
    for x in range(52, 232, 4):
        cv.set(x, 150, WOOD_L)
        cv.set(x, 295, WOOD_L)
    for y in range(150, 296, 4):
        cv.set(52, y, WOOD_L)
        cv.set(231, y, WOOD_L)
    tw = text_w("SHH!", 5)
    draw_text(cv, 142 - tw // 2, 168, "SHH!", (255, 250, 220), 5)
    tw = text_w("CAT IN", 3)
    draw_text(cv, 142 - tw // 2, 224, "CAT IN", (255, 250, 220), 3)
    tw = text_w("CHARGE", 3)
    draw_text(cv, 142 - tw // 2, 250, "CHARGE", (255, 250, 220), 3)

    # ---- brick oven, left
    cv.rect(44, 420, 326, 780, BRICK)
    for y in range(448, 780, 44):                          # mortar lines
        cv.rect(44, y, 326, y + 4, BRICK_D)
    for y in range(426, 780, 44):
        for x in range(44 + (22 if (y // 44) % 2 else 0), 326, 44):
            cv.rect(x, y, x + 3, y + 44, BRICK_D)
    cv.rect(228, 196, 306, 420, BRICK)                     # chimney
    cv.rect(218, 182, 316, 200, BRICK_D)                   # chimney cap
    # arched oven mouth, glowing
    cv.rect(84, 520, 286, 700, (60, 28, 20))
    cv.arc_fill(185, 520, 101, 180, 360, (60, 28, 20))
    cv.soft_circle(185, 600, 130, FIRE, 0.75)
    cv.ellipse(185, 640, 78, 58, FIRE)
    cv.ellipse(185, 655, 52, 36, FIRE_Y)
    cv.ellipse(185, 668, 28, 20, (255, 240, 170))
    # tray of cookies inside the oven
    cv.rect(110, 690, 260, 702, (90, 60, 40))
    cookie(cv, 140, 682, 12)
    cookie(cv, 185, 682, 12)
    cookie(cv, 230, 682, 12)
    # oven door handle + a hanging towel
    cv.rect(84, 712, 286, 726, (90, 60, 40))
    cv.rect(240, 726, 276, 790, (250, 244, 230))
    cv.rect(240, 726, 276, 738, RED)

    # ---- the cat: big, centre, caught in the act
    # tail curling up on the right
    tail_pts = [(742, 700), (800, 660), (838, 600), (846, 540), (826, 500)]
    for i in range(len(tail_pts) - 1):
        cv.line(tail_pts[i][0], tail_pts[i][1],
                tail_pts[i + 1][0], tail_pts[i + 1][1], ORANGE, 46)
    for (tx, ty) in ((800, 660), (838, 600)):
        cv.line(tx - 20, ty - 8, tx + 20, ty + 8, ORANGE_D, 8)
    cv.circle(826, 500, 24, ORANGE)
    # red bow where the tail meets the body
    cv.poly([(742, 690), (700, 656), (700, 716)], RED)
    cv.poly([(742, 690), (786, 656), (786, 716)], RED)
    cv.circle(742, 688, 12, RED)

    # body + belly
    cv.ellipse(560, 660, 195, 185, ORANGE)
    cv.ellipse(560, 690, 128, 132, CREAM_FUR)
    # back stripes
    for (sx, sy) in ((420, 540), (700, 540), (448, 620), (676, 620)):
        cv.line(sx - 18, sy - 6, sx + 18, sy + 6, ORANGE_D, 10)
    # apron
    cv.ellipse(560, 700, 118, 122, WHITE)
    cv.ellipse(560, 700, 118, 122, WHITE)
    cv.rect(470, 640, 650, 660, WHITE)
    cv.line(470, 640, 500, 560, WHITE, 12)
    cv.line(650, 640, 620, 560, WHITE, 12)
    cv.rect(520, 700, 600, 760, (238, 238, 238))          # pocket
    cv.rect(520, 700, 600, 706, RED)
    # apron ties
    cv.line(452, 660, 420, 690, RED, 6)
    cv.line(668, 660, 700, 690, RED, 6)

    # head
    cv.poly([(448, 316), (470, 178), (548, 292)], ORANGE)  # left ear
    cv.poly([(672, 316), (650, 178), (572, 292)], ORANGE)  # right ear
    cv.poly([(470, 296), (482, 216), (528, 282)], PINK)
    cv.poly([(650, 296), (638, 216), (592, 282)], PINK)
    cv.circle(560, 400, 138, ORANGE)
    # head stripes
    for (sx, sy) in ((500, 282), (560, 268), (620, 282)):
        cv.line(sx - 4, sy - 16, sx + 4, sy + 14, ORANGE_D, 8)
    # chef's hat
    cv.ellipse(478, 286, 52, 46, WHITE)
    cv.ellipse(560, 262, 62, 54, WHITE)
    cv.ellipse(642, 286, 52, 46, WHITE)
    cv.rect(468, 296, 652, 332, WHITE)
    cv.rect(468, 322, 652, 332, (226, 226, 226))

    # wide "caught!" eyes, looking at the viewer
    for ex in (504, 616):
        cv.circle(ex, 392, 30, WHITE)
        cv.circle(ex, 394, 15, (38, 84, 52))
        cv.circle(ex, 394, 7, (20, 20, 20))
        cv.circle(ex - 5, 386, 5, WHITE)
    # raised eyebrows
    cv.line(478, 348, 530, 338, DARK, 5)
    cv.line(590, 338, 642, 348, DARK, 5)
    # nose + mouth + flour smudge
    cv.poly([(548, 448), (572, 448), (560, 464)], PINK)
    cv.line(560, 464, 560, 478, DARK, 4)
    cv.line(560, 478, 540, 492, DARK, 4)
    cv.line(560, 478, 580, 492, DARK, 4)
    cv.soft_circle(592, 446, 22, WHITE, 0.85)             # flour on cheek
    cv.circle(592, 446, 8, WHITE)
    # whiskers
    for (wx, wy, dx) in ((436, 440, -1), (436, 462, -1), (436, 484, -1),
                         (684, 440, 1), (684, 462, 1), (684, 484, 1)):
        cv.line(wx, wy, wx + dx * 66, wy + (6 if wy > 460 else -6),
                (250, 244, 230), 3)

    # right paw raised to the lips: "shh!" -- kept clear of the face
    # silhouette so it reads as a paw, not a cheek smudge
    cv.line(648, 610, 684, 492, ORANGE, 52)
    cv.circle(692, 462, 40, ORANGE)
    cv.circle(676, 436, 13, ORANGE)                        # toes
    cv.circle(692, 428, 13, ORANGE)
    cv.circle(708, 436, 13, ORANGE)
    cv.line(676, 436, 692, 428, ORANGE_D, 3)
    cv.line(708, 436, 692, 428, ORANGE_D, 3)

    # ---- wooden counter across the bottom
    cv.rect(0, 748, 1024, 800, WOOD_L)
    cv.rect(0, 748, 1024, 758, WOOD)
    cv.rect(0, 800, 1024, 1024, WOOD)
    for x in range(64, 1024, 128):
        cv.rect(x, 800, x + 4, 1024, WOOD_D)
    cv.rect(0, 800, 1024, 812, WOOD_D)
    # garland along the counter front
    for x in range(30, 1024, 60):
        cv.circle(x, 836, 26, GREEN)
        cv.circle(x + 30, 850, 22, GREEN_D)
    for x in range(30, 1024, 120):
        cv.circle(x + 12, 838, 7, RED)
        cv.circle(x + 48, 852, 7, GOLD)

    # ---- countertop bakes (drawn after the counter so they sit on it)
    # tray of gingerbread men, left
    cv.rect(84, 726, 300, 742, (120, 84, 52))
    gingerbread(cv, 130, 690, 52)
    gingerbread(cv, 190, 686, 56)
    gingerbread(cv, 250, 690, 52)
    # mixing bowl + spoon, centre-left
    cv.arc_fill(392, 748, 58, 0, 180, (178, 44, 40))
    cv.ellipse(392, 748, 58, 12, (206, 66, 58))
    cv.ellipse(392, 746, 46, 8, (250, 240, 220))          # flour in bowl
    cv.line(392, 740, 440, 660, WOOD_D, 10)               # spoon handle
    cv.ellipse(440, 656, 14, 10, WOOD_D)
    # rolling pin under the cat's left paw
    cv.line(430, 620, 452, 748, ORANGE, 50)               # left arm
    cv.ellipse(448, 748, 44, 38, ORANGE)                  # left paw
    cv.line(420, 752, 470, 744, ORANGE_D, 3)
    cv.rect(470, 766, 640, 786, (196, 140, 78))           # pin body
    cv.circle(470, 776, 10, (160, 108, 58))
    cv.circle(640, 776, 10, (160, 108, 58))
    cv.rect(452, 772, 470, 780, (160, 108, 58))
    cv.rect(640, 772, 658, 780, (160, 108, 58))
    # cookie tray, right
    cv.rect(700, 726, 908, 742, (120, 84, 52))
    cookie(cv, 736, 712, 15)
    cookie(cv, 786, 708, 16)
    cookie(cv, 838, 712, 15)
    cookie(cv, 884, 714, 13)
    # flour sack, far right
    cv.poly([(918, 748), (930, 660), (986, 660), (998, 748)], (244, 238, 226))
    cv.rect(930, 652, 986, 668, RED)
    cv.circle(958, 640, 10, RED)
    # candy canes leaning on the sack
    cv.line(1000, 748, 1000, 668, WHITE, 9)
    for i in range(0, 80, 16):
        cv.line(995, 668 + i, 1005, 676 + i, RED, 4)
    cv.arc_fill(1000, 668, 13, 180, 360, RED)
    # flour dust puffs on the counter
    for (fx, fy, fr) in ((330, 752, 14), (680, 754, 12), (560, 756, 10),
                         (880, 750, 9), (120, 756, 10)):
        cv.soft_circle(fx, fy, fr, WHITE, 0.8)

    # ---- warm vignette: darker, cosier corners (blended edge bands)
    for d in range(0, 90, 2):
        a = 0.10 * (1 - d / 90)
        for x in range(1024):
            cv.blend(x, d, (30, 16, 8), a * 0.5)
            cv.blend(x, 1023 - d, (30, 16, 8), a * 0.5)
        for y in range(1024):
            cv.blend(d, y, (30, 16, 8), a * 0.5)
            cv.blend(1023 - d, y, (30, 16, 8), a * 0.5)


def main():
    cv = Canvas()
    draw_scene(cv)
    size = write_png(cv, OUT)
    print(f"wrote {OUT}: {size} bytes, {W}x{H}")
    assert size <= 1048576, "PNG over 1 MiB!"
    return 0


if __name__ == "__main__":
    sys.exit(main())
