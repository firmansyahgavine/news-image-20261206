#!/usr/bin/env python3
"""THE WORLD TODAY -- front page for Sunday 6 December 2026.

A pure-stdlib Python 3 program that draws a newspaper front page
summing up the day's world news and writes it as a 1024x1024 PNG.

Layout: masthead, one lead story (the F-16 that went down near the
Strait of Hormuz, its pilot rescued by a drone boat), three story
panels (Reko Diq, the Fort Hood execution, the Fujian tunnel fire),
and a red ticker of further headlines. Everything is drawn by hand
with rectangles, lines, circles and a home-made 5x7 bitmap font. The
page is painted on a 2x supersampled canvas and averaged down, and
the PNG is encoded with stdlib zlib only. No network, no randomness,
no clock: two runs write byte-identical files.

Run:  python3 main.py
  (or MAKEFUN_OUTPUT_DIR=out python3 main.py)
Writes entry.png into $MAKEFUN_OUTPUT_DIR (default /output).
"""

import math
import os
import struct
import zlib
from binascii import crc32

# ---------------------------------------------------------------- canvas
W, H = 1024, 1024          # final size in pixels
SS = 2                     # supersample factor
CW, CH = W * SS, H * SS    # working canvas size

PAPER = (246, 241, 229)    # newsprint cream
INK = (25, 23, 19)         # near-black ink
RED = (163, 22, 33)        # headline red
DARKRED = (125, 20, 32)    # ticker band
BLUE = (29, 78, 137)       # steel blue
NAVY = (18, 52, 96)        # deep navy
GOLD = (201, 162, 39)      # coin gold
GREY = (118, 110, 94)      # muted grey
SKY = (213, 227, 237)      # pale sky
SAND = (222, 200, 150)     # desert sand
SEA = (52, 110, 138)       # gulf blue
ORANGE = (214, 96, 24)     # flame orange
FLAME = (232, 176, 32)     # flame yellow


class Canvas:
    """An RGB canvas kept as one flat bytearray."""

    def __init__(self, w, h, colour):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        r, g, b = colour
        self.px[0::3] = bytes([r]) * (w * h)
        self.px[1::3] = bytes([g]) * (w * h)
        self.px[2::3] = bytes([b]) * (w * h)

    def dot(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = colour

    def rect(self, x0, y0, x1, y1, colour):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w - 1, x1)
        y1 = min(self.h - 1, y1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.px[i:i + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

    def hline(self, x0, x1, y, colour):
        self.rect(x0, y, x1, y, colour)

    def vline(self, x, y0, y1, colour):
        self.rect(x, y0, x, y1, colour)

    def line(self, x0, y0, x1, y1, colour):
        """Bresenham line, any slope."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.dot(x0, y0, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, colour):
        """Midpoint circle outline."""
        x, y, d = 0, r, 1 - r
        while x <= y:
            for px, py in ((cx + x, cy + y), (cx - x, cy + y),
                           (cx + x, cy - y), (cx - x, cy - y),
                           (cx + y, cy + x), (cx - y, cy + x),
                           (cx + y, cy - x), (cx - y, cy - x)):
                self.dot(px, py, colour)
            x += 1
            if d < 0:
                d += 2 * x + 1
            else:
                y -= 1
                d += 2 * (x - y) + 1

    def disc(self, cx, cy, r, colour):
        """Filled circle."""
        for y in range(cy - r, cy + r + 1):
            half = int(math.sqrt(max(0, r * r - (y - cy) ** 2)))
            self.hline(cx - half, cx + half, y, colour)

    def ellipse(self, cx, cy, rx, ry, colour):
        steps = 64
        pts = []
        for i in range(steps + 1):
            a = 2.0 * math.pi * i / steps
            pts.append((cx + int(rx * math.cos(a)),
                        cy + int(ry * math.sin(a))))
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            self.line(ax, ay, bx, by, colour)

    def triangle(self, ax, ay, bx, by, cx, cy, colour):
        """Filled triangle, scanline fill."""
        pts = sorted(((ax, ay), (bx, by), (cx, cy)), key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        for y in range(y0, y2 + 1):
            xa = x0 + (x2 - x0) * (y - y0) / (y2 - y0) if y2 != y0 else x0
            if y < y1:
                xb = x0 + (x1 - x0) * (y - y0) / (y1 - y0) if y1 != y0 else x0
            else:
                xb = x1 + (x2 - x1) * (y - y1) / (y2 - y1) if y2 != y1 else x1
            lo, hi = sorted((int(round(xa)), int(round(xb))))
            self.hline(lo, hi, y, colour)

    def frame(self, x0, y0, x1, y1, colour, t=3):
        self.rect(x0, y0, x1, y0 + t - 1, colour)
        self.rect(x0, y1 - t + 1, x1, y1, colour)
        self.rect(x0, y0, x0 + t - 1, y1, colour)
        self.rect(x1 - t + 1, y0, x1, y1, colour)


# ------------------------------------------------------------------- font
# Home-made 5x7 bitmap font. '1' is ink, '0' is blank. Only the glyphs
# the page needs: capitals, digits and common punctuation.
FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'J': ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'Q': ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'V': ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    'W': ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    'X': ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    'Z': ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ',': ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ':': ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ';': ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    '?': ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '-': ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': ("01010", "01010", "01010", "00000", "00000", "00000", "00000"),
    '(': ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ')': ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    '/': ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    '&': ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    '%': ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    '$': ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '+': ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    '=': ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '<': ("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    '>': ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    '_': ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '\u2022': ("00000", "00000", "01100", "01100", "01100", "00000", "00000"),
    '\u00b7': ("00000", "00000", "00000", "01100", "01100", "00000", "00000"),
}

CHAR_W, CHAR_H, CHAR_GAP = 5, 7, 1


def text_width(text, scale):
    """Width in canvas pixels of text drawn at this scale."""
    if not text:
        return 0
    return len(text) * (CHAR_W + CHAR_GAP) * scale - CHAR_GAP * scale


def draw_text(cv, x, y, text, scale, colour):
    """Draw text left-aligned at (x, y); returns the width drawn."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(CHAR_H):
            bits = glyph[row]
            for col in range(CHAR_W):
                if bits[col] == '1':
                    cv.rect(cx + col * scale, y + row * scale,
                            cx + (col + 1) * scale - 1,
                            y + (row + 1) * scale - 1, colour)
        cx += (CHAR_W + CHAR_GAP) * scale
    return cx - x - CHAR_GAP * scale


def draw_centred(cv, cx, y, text, scale, colour):
    draw_text(cv, cx - text_width(text, scale) // 2, y, text, scale, colour)


def wrap_text(text, max_w, scale):
    """Greedy word wrap; returns a list of lines fitting max_w pixels."""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word) if cur else word
        if text_width(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ------------------------------------------------------------------ icons
# Every picture on the page is drawn from the same few primitives, so
# the whole front page stays deterministic and self-contained.

def rule(cv, x0, x1, y, colour=INK, thick=1):
    for t in range(thick):
        cv.hline(x0, x1, y + t, colour)


def draw_lead_scene(cv, x0, y0, x1, y1):
    """The strait at dusk: a jet diving toward the sea, a parachute
    above the water, and the small unmanned boat that picked the
    pilot up. All coordinates are canvas pixels; nothing leaves the
    box, whose ground (the sea) sits 46 final px from the bottom.
    """
    sea_y = y1 - 92
    cv.rect(x0, y0, x1, y1, SKY)
    # low sun, left
    cv.disc(x0 + 130, y0 + 52, 26, (240, 214, 130))
    cv.circle(x0 + 130, y0 + 52, 26, GOLD)
    # distant headland, right
    cv.triangle(x1 - 560, sea_y, x1 - 300, y0 + 96, x1, sea_y,
                (178, 158, 118))
    cv.triangle(x1 - 300, sea_y, x1 - 150, y0 + 130, x1, sea_y,
                (196, 178, 138))
    # sea
    cv.rect(x0, sea_y, x1, y1, SEA)
    cv.rect(x0, sea_y, x1, sea_y + 4, (40, 88, 116))
    for wx in range(x0 + 60, x1 - 40, 220):
        cv.hline(wx, wx + 120, sea_y + 34, (120, 178, 200))
        cv.hline(wx + 40, wx + 150, sea_y + 62, (120, 178, 200))
    # the F-16, diving down to the right, high in the sky
    jx, jy = x0 + 480, y0 + 70
    cv.triangle(jx, jy, jx + 330, jy + 58, jx + 330, jy + 112, (70, 76, 84))
    cv.triangle(jx + 330, jy + 58, jx + 420, jy + 96, jx + 330, jy + 112,
                (70, 76, 84))
    cv.triangle(jx + 170, jy + 22, jx + 235, jy + 58, jx + 235, jy + 76,
                (70, 76, 84))
    cv.triangle(jx + 170, jy + 112, jx + 235, jy + 92, jx + 235, jy + 112,
                (70, 76, 84))
    cv.triangle(jx + 296, jy + 66, jx + 322, jy + 78, jx + 296, jy + 90,
                (198, 204, 210))   # cockpit canopy
    cv.line(jx, jy, jx + 420, jy + 96, INK)
    cv.line(jx + 330, jy + 58, jx + 330, jy + 112, INK)
    # smoke trail behind the jet
    cv.disc(jx - 40, jy - 8, 12, (168, 166, 160))
    cv.disc(jx - 110, jy - 26, 16, (186, 184, 178))
    cv.disc(jx - 190, jy - 40, 12, (200, 198, 192))
    # parachute canopy over the sea, centre-right; kept fully inside
    # the box: canopy top sits just below the box top, the pilot
    # hangs just above the waterline.
    px, py = x0 + 1150, sea_y - 70
    cv.triangle(px - 120, py + 30, px, py - 45, px + 120, py + 30, RED)
    cv.line(px - 120, py + 30, px, py - 45, INK)
    cv.line(px + 120, py + 30, px, py - 45, INK)
    cv.line(px - 120, py + 30, px, py + 64, INK)
    cv.line(px + 120, py + 30, px, py + 64, INK)
    cv.line(px, py - 45, px, py + 64, INK)
    cv.disc(px, py + 74, 13, INK)          # the pilot, small and dark
    # the drone boat, low and grey, cutting a wake
    bx, by = x0 + 1420, y1 - 34
    cv.rect(bx, by - 26, bx + 260, by, (96, 102, 110))
    cv.line(bx, by - 26, bx + 260, by - 26, INK)
    cv.line(bx, by, bx + 260, by, INK)
    cv.triangle(bx + 200, by - 26, bx + 260, by - 26, bx + 240, by - 52,
                (96, 102, 110))
    cv.rect(bx + 60, by - 46, bx + 130, by - 26, (140, 146, 154))
    cv.vline(bx + 40, by - 58, by - 26, INK)
    cv.disc(bx + 40, by - 62, 6, RED)
    cv.line(bx - 10, by + 6, bx - 90, by + 14, (226, 236, 242))
    cv.line(bx - 10, by + 12, bx - 70, by + 20, (226, 236, 242))
    cv.frame(x0, y0, x1, y1, INK)


def draw_mine_icon(cv, x0, y0, x1, y1):
    """Reko Diq: a mine headframe over desert hills, a small flag."""
    cv.rect(x0, y0, x1, y1, (232, 224, 198))
    gy = y1 - 30
    cv.triangle(x0, gy, x0 + 260, y0 + 60, x0 + 520, gy, (196, 178, 138))
    cv.triangle(x0 + 380, gy, x0 + 560, y0 + 90, x1, gy, (178, 158, 118))
    cv.rect(x0, gy, x1, y1, SAND)
    # headframe tower, left of centre
    bx = x0 + 150
    cv.line(bx, gy, bx + 80, gy - 130, INK)
    cv.line(bx + 2, gy, bx + 82, gy - 130, INK)
    cv.line(bx + 180, gy, bx + 100, gy - 130, INK)
    cv.line(bx + 182, gy, bx + 102, gy - 130, INK)
    cv.line(bx + 20, gy - 56, bx + 160, gy - 56, INK)
    cv.line(bx + 40, gy - 100, bx + 140, gy - 100, INK)
    cv.line(bx + 80, gy - 130, bx + 100, gy - 130, INK)
    cv.circle(bx + 90, gy - 146, 15, INK)
    cv.circle(bx + 90, gy - 146, 6, INK)
    cv.line(bx + 90, gy - 146, bx + 280, gy - 70, INK)
    # tents, right
    for tx, tw, th in ((x1 - 230, 150, 52), (x1 - 120, 110, 40)):
        cv.triangle(tx, gy, tx + tw // 2, gy - th, tx + tw, gy,
                    (236, 228, 205))
        cv.line(tx, gy, tx + tw // 2, gy - th, INK)
        cv.line(tx + tw, gy, tx + tw // 2, gy - th, INK)
    # small flag on a pole
    fx = x1 - 60
    cv.vline(fx, y0 + 30, gy, INK)
    cv.rect(fx + 2, y0 + 30, fx + 52, y0 + 40, (20, 90, 50))
    cv.rect(fx + 2, y0 + 41, fx + 52, y0 + 51, (250, 246, 238))
    cv.frame(x0, y0, x1, y1, INK)


def draw_flag_icon(cv, x0, y0, x1, y1):
    """Fort Hood: a US flag on a pole, three rifles crossed below it."""
    cv.rect(x0, y0, x1, y1, (226, 232, 238))
    # flag, top centre
    fx, fy = (x0 + x1) // 2 - 130, y0 + 26
    cv.vline(fx - 4, fy, fy + 108, INK)
    for i in range(7):
        col = RED if i % 2 == 0 else (250, 246, 238)
        cv.rect(fx, fy + i * 12, fx + 260, fy + i * 12 + 11, col)
    cv.rect(fx, fy, fx + 110, fy + 47, NAVY)
    for sx in range(fx + 12, fx + 100, 22):
        for sy in range(fy + 8, fy + 42, 14):
            cv.disc(sx, sy, 3, (250, 246, 238))
    # three rifles, crossed, lower half -- drawn double-thick
    ry = y1 - 60
    for dx, tilt in ((-90, -1), (0, 0), (90, 1)):
        cx = (x0 + x1) // 2 + dx
        cv.line(cx - 34 * tilt - 10, ry - 52, cx + 34 * tilt + 10, ry + 8,
                INK)
        cv.line(cx - 34 * tilt - 10, ry - 50, cx + 34 * tilt + 10, ry + 10,
                INK)
        cv.line(cx - 34 * tilt - 8, ry - 54, cx + 34 * tilt + 12, ry + 6,
                (60, 52, 44))
        cv.rect(cx - 6, ry - 66, cx + 6, ry - 52, (90, 70, 50))
    cv.hline(x0 + 60, x1 - 60, ry + 14, INK)
    cv.frame(x0, y0, x1, y1, INK)


def draw_tunnel_icon(cv, x0, y0, x1, y1):
    """Fujian: a tunnel mouth with fire and smoke, a truck inside."""
    cv.rect(x0, y0, x1, y1, (30, 28, 26))
    # tunnel mouth: dark interior framed by a stone arch (upper half
    # of an ellipse only, so the arch never cuts through the road)
    cx = (x0 + x1) // 2
    steps = 48
    pts = []
    for i in range(steps + 1):
        a = math.pi + math.pi * i / steps
        pts.append((cx + int(250 * math.cos(a)),
                    y1 - 20 + int(150 * math.sin(a))))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        cv.line(ax, ay, bx, by, (150, 146, 140))
        cv.line(ax, ay + 2, bx, by + 2, (150, 146, 140))
    cv.rect(x0 + 40, y1 - 24, x1 - 40, y1, (120, 116, 110))
    # road through the mouth
    cv.rect(cx - 200, y1 - 60, cx + 200, y1, (70, 68, 64))
    for wx in range(cx - 180, cx + 180, 60):
        cv.rect(wx, y1 - 32, wx + 30, y1 - 26, GOLD)
    # truck silhouette in the mouth, light grey so it reads
    tx, ty = cx - 130, y1 - 100
    cv.rect(tx, ty, tx + 170, ty + 56, (150, 148, 144))
    cv.rect(tx + 170, ty + 14, tx + 220, ty + 56, (150, 148, 144))
    cv.rect(tx, ty, tx + 170, ty + 6, (110, 108, 104))
    cv.disc(tx + 40, ty + 60, 12, INK)
    cv.disc(tx + 130, ty + 60, 12, INK)
    cv.disc(tx + 195, ty + 60, 12, INK)
    # flames licking from the truck bed
    cv.triangle(tx + 20, ty, tx + 60, ty - 72, tx + 100, ty, ORANGE)
    cv.triangle(tx + 70, ty, tx + 115, ty - 96, tx + 160, ty, FLAME)
    cv.triangle(tx + 130, ty, tx + 170, ty - 60, tx + 205, ty, ORANGE)
    # smoke curling up out of the arch
    cv.disc(cx - 60, y0 + 44, 16, (150, 148, 142))
    cv.disc(cx + 10, y0 + 26, 20, (168, 166, 160))
    cv.disc(cx + 80, y0 + 46, 14, (186, 184, 178))
    cv.frame(x0, y0, x1, y1, INK)

# ------------------------------------------------------------------ layout
S = SS  # every layout number below is in final-page pixels; scale by S


def _r(v):
    return v * S


def draw_masthead(cv):
    draw_centred(cv, _r(W // 2), _r(34), "THE WORLD TODAY", 8 * S, INK)
    rule(cv, _r(36), _r(W - 36), _r(102), INK, 2 * S)
    rule(cv, _r(36), _r(W - 36), _r(108), RED, 1 * S)
    draw_centred(cv, _r(W // 2), _r(122), "SUNDAY - 6 DECEMBER 2026",
                 3 * S, RED)
    rule(cv, _r(36), _r(W - 36), _r(152), INK, 2 * S)


def draw_lead(cv):
    x0, x1 = 36, W - 36
    draw_text(cv, _r(x0), _r(168), "STRAIT OF HORMUZ - F-16 DOWN", 3 * S, RED)
    draw_text(cv, _r(x0), _r(196), "F-16 GOES DOWN NEAR HORMUZ", 6 * S, INK)
    draw_text(cv, _r(x0), _r(244), "DRONE BOAT SAVES PILOT", 6 * S, INK)
    deck = ("U.S. JET CRASHES FRIDAY IN THE STRAIT. THE PILOT "
            "EJECTS AND IS PICKED UP BY AN UNMANNED BOAT. "
            "WASHINGTON PROBES FRIENDLY FIRE.")
    y = 302
    for line in wrap_text(deck, x1 - x0, 3):
        draw_text(cv, _r(x0), _r(y), line, 3 * S, INK)
        y += 26
    draw_lead_scene(cv, _r(x0), _r(392), _r(x1), _r(500))


def draw_panel(cv, x0, icon_fn, kicker, headline, deck):
    x1 = x0 + 300
    icon_fn(cv, _r(x0), _r(528), _r(x1), _r(636))
    draw_text(cv, _r(x0), _r(648), kicker, 2 * S, RED)
    y = 668
    for line in wrap_text(headline, 300, 3):
        draw_text(cv, _r(x0), _r(y), line, 3 * S, INK)
        y += 22
    y = 738
    for line in wrap_text(deck, 300, 2):
        draw_text(cv, _r(x0), _r(y), line, 2 * S, (52, 48, 42))
        y += 17


TICKER_ITEMS = [
    "HOUTHI MISSILE HITS FARASAN PIER",
    "MI6: 600,000+ RUSSIANS KILLED; AI RISKS WARNED",
    "UN CHIEF: HORMUZ DEAL IF U.S. ACCEPTS IRAN RIGHTS",
    "TRUMP DEFENDS IRAN WAR AT REAGAN FORUM",
    "CHESS: GAME 10 TODAY; SINDAROV LEADS 5.5-3.5",
    "GONZALEZ BACK IN VENEZUELA AFTER 2 YEARS IN EXILE",
    "KIM HOME AFTER CHINA STATE VISIT IN 44 YEARS",
]


def draw_ticker(cv):
    cv.rect(_r(36), _r(876), _r(W - 36), _r(976), DARKRED)
    joined = ("   " + "\u2022" + "   ").join(TICKER_ITEMS)
    y = 888
    for line in wrap_text(joined, W - 72 - 24, 2):
        draw_text(cv, _r(48), _r(y), line, 2 * S, (250, 244, 232))
        y += 17


def draw_footer(cv):
    draw_centred(cv, _r(W // 2), _r(990),
                 "SOURCES: CNN, WSJ, REUTERS, AP, CENTCOM - "
                 "ALL STORIES REPORTED 5-6 DECEMBER 2026",
                 2 * S, GREY)


def build_page():
    cv = Canvas(CW, CH, PAPER)
    # double outer border
    cv.rect(_r(8), _r(8), _r(W - 8), _r(10), INK)
    cv.rect(_r(8), _r(H - 10), _r(W - 8), _r(H - 8), INK)
    cv.rect(_r(8), _r(8), _r(10), _r(H - 8), INK)
    cv.rect(_r(W - 10), _r(8), _r(W - 8), _r(H - 8), INK)
    cv.rect(_r(14), _r(14), _r(W - 14), _r(15), INK)
    cv.rect(_r(14), _r(H - 15), _r(W - 14), _r(H - 14), INK)
    cv.rect(_r(14), _r(14), _r(15), _r(H - 14), INK)
    cv.rect(_r(W - 15), _r(14), _r(W - 14), _r(H - 14), INK)
    draw_masthead(cv)
    draw_lead(cv)
    rule(cv, _r(36), _r(W - 36), _r(514), INK, 2 * S)
    draw_panel(cv, 36, draw_mine_icon, "PAKISTAN",
               "REKO DIQ: 8 HOSTAGES KILLED",
               "THREE FOREIGNERS AMONG THE DEAD. "
               "ALL SEVEN GUNMEN KILLED.")
    draw_panel(cv, 354, draw_flag_icon, "U.S.A.",
               "FORT HOOD SHOOTER EXECUTED",
               "FIRING SQUAD ENDS 65-YEAR WAIT. "
               "FIRST SINCE 1961.")
    draw_panel(cv, 672, draw_tunnel_icon, "CHINA",
               "TUNNEL FIRE KILLS 26 IN FUJIAN",
               "TRUCK BLAZE TRAPS BUS IN JIKENG TUNNEL. "
               "DRIVER HELD.")
    cv.vline(_r(336), _r(528), _r(856), GREY)
    cv.vline(_r(654), _r(528), _r(856), GREY)
    rule(cv, _r(36), _r(W - 36), _r(866), INK, 2 * S)
    draw_ticker(cv)
    draw_footer(cv)
    return cv.px


# --------------------------------------------------------------------- png
_ABS = bytes(min(b, 256 - b) for b in range(256))


def downsample(src):
    """Average each 2x2 block of the supersampled canvas to one pixel."""
    out = bytearray()
    row_len = CW * 3
    for y in range(H):
        base = y * 2 * row_len
        r0 = src[base:base + row_len]
        r1 = src[base + row_len:base + 2 * row_len]
        row = bytearray(W * 3)
        for x in range(W):
            i = x * 6
            row[x * 3] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) // 4
            row[x * 3 + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) // 4
            row[x * 3 + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) // 4
        out += row
    return bytes(out)


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", crc32(tag + data) & 0xFFFFFFFF))


def encode_png(rgb, w, h):
    """RGB PNG, filter 0 or 2 chosen per row by smallest residual."""
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = bytearray()
    prev = bytes(w * 3)
    for y in range(h):
        row = rgb[y * w * 3:(y + 1) * w * 3]
        up = bytes((a - b) & 0xFF for a, b in zip(row, prev))
        plain = b"\x00" + row
        filtered = b"\x02" + up
        if sum(plain.translate(_ABS)) <= sum(filtered.translate(_ABS)):
            raw += plain
        else:
            raw += filtered
        prev = row
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) +
            _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            _chunk(b"IEND", b""))


def main():
    import hashlib
    rgb = downsample(build_page())
    data = encode_png(rgb, W, H)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("wrote %s (%d bytes, sha256 %s)"
          % (path, len(data), hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
