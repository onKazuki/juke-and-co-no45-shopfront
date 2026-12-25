#!/usr/bin/env python3
"""JUKE & CO No.45 - a giant jukebox shopfront, drawn with the stdlib only.

600x800 portrait. One building (a jukebox) on a pavement, name on the
sign, number 45 at the door. Rendered at 2x and box-downscaled for
smooth edges, written as a PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

W, H, SS = 600, 800, 2
PW, PH = W * SS, H * SS
buf = bytearray(PW * PH * 3)


def put(x, y, c):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < PW and 0 <= y < PH:
        i = (y * PW + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * SS), int(y1 * SS)):
        for x in range(int(x0 * SS), int(x1 * SS)):
            put(x, y, c)


def rrect(x0, y0, x1, y1, r, c):
    for y in range(int(y0 * SS), int(y1 * SS)):
        for x in range(int(x0 * SS), int(x1 * SS)):
            lx, ly = x / SS, y / SS
            cx = min(max(lx, x0 + r), x1 - r)
            cy = min(max(ly, y0 + r), y1 - r)
            if (lx - cx) ** 2 + (ly - cy) ** 2 <= r * r:
                put(x, y, c)


def ellipse(cx, cy, rx, ry, c, alpha=1.0):
    for y in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        for x in range(int((cx - rx) * SS), int((cx + rx) * SS) + 1):
            lx, ly = x / SS, y / SS
            if ((lx - cx) / rx) ** 2 + ((ly - cy) / ry) ** 2 <= 1.0:
                if alpha >= 1.0:
                    put(x, y, c)
                else:
                    blend(x, y, c, alpha)


def circle(cx, cy, r, c, alpha=1.0):
    ellipse(cx, cy, r, r, c, alpha)


def ring(cx, cy, r_out, r_in, c):
    for y in range(int((cy - r_out) * SS), int((cy + r_out) * SS) + 1):
        for x in range(int((cx - r_out) * SS), int((cx + r_out) * SS) + 1):
            lx, ly = x / SS, y / SS
            d2 = (lx - cx) ** 2 + (ly - cy) ** 2
            if r_in * r_in <= d2 <= r_out * r_out:
                put(x, y, c)


def arch_body(x0, x1, cy, y_base, c):
    """Rectangle with a semicircular top: centre (mid, cy), radius half width."""
    cx = (x0 + x1) / 2
    r = (x1 - x0) / 2
    for y in range(int((cy - r) * SS), int(y_base * SS)):
        ly = y / SS
        if ly < cy:
            half = math.sqrt(max(0.0, r * r - (ly - cy) ** 2))
            xa, xb = cx - half, cx + half
        else:
            xa, xb = x0, x1
        for x in range(int(xa * SS), int(xb * SS)):
            put(x, y, c)


def thick_line(x0, y0, x1, y1, w, c):
    steps = int(max(abs(x1 - x0), abs(y1 - y0)) * SS) + 1
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w / 2, c)


FONT = {
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "&": ["01100", "10010", "10100", "01000", "10101", "10010", "01101"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    " ": ["00000"] * 7,
}


def text(s, cx, y_top, scale, c):
    cw = 6 * scale
    x = cx - (len(s) * cw - scale) / 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    rect(x + col * scale, y_top + row * scale,
                         x + (col + 1) * scale, y_top + (row + 1) * scale, c)
        x += cw


def note(cx, cy, s, c):
    ellipse(cx, cy, 11 * s, 8 * s, c)
    rect(cx + 8 * s, cy - 44 * s, cx + 12 * s, cy, c)
    for i in range(int(18 * s)):
        rect(cx + 8 * s, cy - 44 * s + i, cx + (26 - i * 0.6) * s,
             cy - 43 * s + i, c)


# palette
NAVY_T, NAVY_B = (16, 28, 66), (52, 30, 84)
CREAM = (255, 243, 214)
GOLD = (245, 183, 49)
DARK = (38, 18, 64)
SILVER = (214, 220, 232)
RED, ORANGE, YELLOW, TEAL = (232, 48, 74), (247, 127, 43), (250, 201, 40), (20, 184, 166)
CABINET = (43, 22, 80)
DOOR = (14, 116, 144)

# sky gradient + stars
for y in range(PH):
    t = y / PH
    c = tuple(int(NAVY_T[i] + (NAVY_B[i] - NAVY_T[i]) * t) for i in range(3))
    for x in range(PW):
        put(x, y, c)
seed = 45
for _ in range(90):
    seed = (seed * 1103515245 + 12345) % (2 ** 31)
    sx, sy = seed % W, (seed // 7) % 620
    if 60 < sx < 540 and sy > 40:
        continue
    circle(sx, sy, 1.6, (255, 255, 230))
note(42, 150, 0.9, GOLD)
note(556, 210, 0.75, CREAM)
note(548, 420, 0.6, GOLD)
note(46, 380, 0.6, (255, 170, 200))

# pavement
rect(0, 692, W, H, (128, 134, 150))
rect(0, 692, W, 706, (168, 174, 190))
for i in range(5):
    rect(i * 120, 706, i * 120 + 4, H, (104, 110, 126))
rect(0, 752, W, 756, (104, 110, 126))
ellipse(300, 700, 250, 22, (20, 16, 40), alpha=0.35)

# jukebox body: concentric neon arch layers running down the sides
arch_body(66, 534, 300, 694, (24, 16, 44))
arch_body(74, 526, 300, 694, SILVER)
arch_body(86, 514, 300, 694, RED)
arch_body(100, 500, 300, 694, ORANGE)
arch_body(114, 486, 300, 694, YELLOW)
arch_body(128, 472, 300, 694, TEAL)
arch_body(142, 458, 300, 694, CABINET)

# marquee bulbs along the outer arch
for i in range(13):
    ang = math.pi * (i / 12)
    bx = 300 + 221 * math.cos(ang)
    by = 300 - 221 * math.sin(ang)
    circle(bx, by, 6, CREAM)
    circle(bx, by, 3, GOLD)

# sign plaque, straight and large for legibility, text clear of the edges
rrect(150, 146, 450, 226, 18, GOLD)
rrect(158, 154, 442, 218, 14, CREAM)
text("JUKE & CO", 300, 170, 4.6, DARK)

# vinyl record window
circle(300, 338, 94, GOLD)
circle(300, 338, 88, (18, 18, 26))
for r in (78, 68, 58, 48):
    ring(300, 338, r, r - 2, (70, 72, 92))
circle(300, 338, 34, RED)
circle(300, 338, 30, (244, 84, 96))
circle(300, 338, 7, CREAM)
circle(388, 262, 11, SILVER)               # tonearm pivot
circle(388, 262, 5, DARK)
thick_line(388, 262, 338, 318, 6, SILVER)
circle(338, 318, 6, GOLD)                  # needle head on the record

# song-select buttons
for i, c in enumerate([RED, ORANGE, YELLOW, TEAL, (66, 135, 245), (255, 110, 190)]):
    bx = 205 + i * 38
    circle(bx, 458, 15, SILVER)
    circle(bx, 458, 12, c)
    circle(bx - 4, 453, 3.5, (255, 255, 255))

# speaker grilles
for gx0 in (162, 382):
    rrect(gx0, 492, gx0 + 56, 652, 10, (26, 14, 52))
    for i in range(4):
        rect(gx0 + 8 + i * 13, 504, gx0 + 13 + i * 13, 640, GOLD)

# arched door with the number, digits kept well inside the door
arch_body(226, 374, 548, 694, GOLD)
arch_body(234, 366, 548, 694, DOOR)
arch_body(246, 354, 548, 694, (18, 138, 168))
text("45", 300, 548, 10.5, CREAM)
circle(348, 648, 7, GOLD)

# chrome base + feet
rect(142, 668, 458, 694, SILVER)
rect(142, 668, 458, 674, (240, 244, 250))
rrect(120, 690, 176, 706, 6, (90, 96, 112))
rrect(424, 690, 480, 706, 6, (90, 96, 112))


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * PW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    write_png("/output/entry.png")
    print("wrote /output/entry.png", W, "x", H)
