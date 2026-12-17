#!/usr/bin/env python3
"""Night Shift Operator: Retro-Futuristic Mission Patch.

Draws a 1024x1024 embroidered-style mission patch (robot operator,
crescent moon, stars, orbit ring, ribbon banner) using only the
Python standard library. The PNG is encoded by hand with zlib+struct.
Rendering happens at 2x supersampling and is box-downsampled, which
keeps edges smooth while the flat mid-century palette keeps the
file small.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor
W = SIZE * SS        # internal canvas width/height

# --- flat retro palette (mid-century screen print) -------------------
BG = (10, 14, 30)        # near-black navy backdrop
NAVY = (18, 32, 58)      # patch interior
CREAM = (242, 227, 198)  # embroidered cream
ORANGE = (228, 87, 46)   # retro orange-red
RUST = (176, 58, 36)     # darker ribbon fold
YELLOW = (242, 183, 5)   # moon yellow
CYAN = (53, 196, 216)    # glowing visor cyan
INK = (8, 10, 20)        # thick outline ink
VISOR = (10, 18, 36)     # dark visor glass


class Canvas:
    """RGB pixel buffer with scanline shape primitives.

    All public coordinates are in final-image (1024) space and are
    scaled by SS internally. An optional circular clip keeps the
    patch interior tidy.
    """

    def __init__(self):
        self.buf = bytearray(W * W * 3)
        self.clip = None  # (cx, cy, r) in canvas pixels, or None

    # -- low level ----------------------------------------------------
    def span(self, y, x0, x1, color):
        """Fill one horizontal run on row y (canvas pixels)."""
        if y < 0 or y >= W:
            return
        if self.clip is not None:
            cx, cy, r = self.clip
            dy = y - cy
            if abs(dy) > r:
                return
            half = int(math.sqrt(r * r - dy * dy))
            x0 = max(x0, cx - half)
            x1 = min(x1, cx + half)
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        start = (y * W + x0) * 3
        self.buf[start:start + (x1 - x0 + 1) * 3] = \
            bytes(color) * (x1 - x0 + 1)

    def set_clip(self, cx, cy, r):
        self.clip = None if r is None else (cx * SS, cy * SS, r * SS)

    # -- shapes (1024-space coordinates) ------------------------------
    def fill(self, color):
        self.buf[:] = bytes(color) * (W * W)

    def rect(self, x, y, w, h, color):
        x0, x1 = int(x * SS), int((x + w) * SS) - 1
        for yy in range(int(y * SS), int((y + h) * SS)):
            self.span(yy, x0, x1, color)

    def circle(self, cx, cy, r, color):
        cx, cy, r = cx * SS, cy * SS, r * SS
        for yy in range(int(cy - r), int(cy + r) + 1):
            dy = yy - cy
            if abs(dy) > r:
                continue
            half = int(math.sqrt(r * r - dy * dy))
            self.span(yy, int(cx - half), int(cx + half), color)

    def crescent(self, cx, cy, r, cut_x, cut_y, cut_r, color):
        """Circle with an offset circle subtracted (moon shape)."""
        cx, cy, r = cx * SS, cy * SS, r * SS
        cut_x, cut_y, cut_r = cut_x * SS, cut_y * SS, cut_r * SS
        for yy in range(int(cy - r), int(cy + r) + 1):
            dy = yy - cy
            if abs(dy) > r:
                continue
            half = int(math.sqrt(r * r - dy * dy))
            x0, x1 = int(cx - half), int(cx + half)
            cdy = yy - cut_y
            if abs(cdy) <= cut_r:
                chalf = int(math.sqrt(cut_r * cut_r - cdy * cdy))
                cx0, cx1 = int(cut_x - chalf), int(cut_x + chalf)
                if cx0 > x0:
                    self.span(yy, x0, min(x1, cx0 - 1), color)
                if cx1 < x1:
                    self.span(yy, max(x0, cx1 + 1), x1, color)
            else:
                self.span(yy, x0, x1, color)

    def rrect(self, x, y, w, h, rad, color):
        """Rounded rectangle."""
        self.rect(x + rad, y, w - 2 * rad, h, color)
        self.rect(x, y + rad, w, h - 2 * rad, color)
        for ccx, ccy in ((x + rad, y + rad), (x + w - rad, y + rad),
                         (x + rad, y + h - rad), (x + w - rad, y + h - rad)):
            self.circle(ccx, ccy, rad, color)

    def poly(self, points, color):
        pts = [(px * SS, py * SS) for px, py in points]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(yy, int(nodes[i]), int(nodes[i + 1]), color)

    def line(self, x1, y1, x2, y2, width, color):
        """Thick line with round caps."""
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def sparkle(self, cx, cy, r, color):
        """Four-point retro star."""
        k = r * 0.22
        self.poly([(cx, cy - r), (cx + k, cy - k), (cx + r, cy),
                   (cx + k, cy + k), (cx, cy + r), (cx - k, cy + k),
                   (cx - r, cy), (cx - k, cy - k)], color)

    def ellipse_ring(self, cx, cy, rx, ry, angle_deg, width, color):
        """Tilted orbit ring stamped from small circles."""
        ang = math.radians(angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        steps = 720
        for i in range(steps):
            t = 2 * math.pi * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            self.circle(cx + ex * ca - ey * sa,
                        cy + ex * sa + ey * ca, width / 2, color)


# --- hand-drawn 5x7 bitmap font --------------------------------------
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    ".": [".....", ".....", ".....", ".....", ".....", ".....", "..#.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    " ": ["....."] * 7,
}


def draw_text(cv, cx, y, text, scale, color, tracking=0, bold=0):
    """Draw text centered on cx with its top edge at y."""
    advance = 6 * scale + tracking
    width = advance * len(text) - scale - tracking
    x = cx - width / 2
    for ch in text:
        glyph = FONT[ch]
        for row_i, row in enumerate(glyph):
            run_start = None
            for col_i in range(6):
                on = col_i < 5 and row[col_i] == "#"
                if on and run_start is None:
                    run_start = col_i
                if not on and run_start is not None:
                    cv.rect(x + run_start * scale, y + row_i * scale,
                            (col_i - run_start) * scale + bold, scale,
                            color)
                    run_start = None
        x += advance


# --- scene ------------------------------------------------------------
def draw_robot(cv):
    """Cream robot operator bust, centered near x=430."""
    # arms behind torso (ink underlay gives the thick outline);
    # hands stay inside the patch disc and clear of the banner
    for sx, hx in ((330, 278), (530, 582)):
        cv.line(sx, 622, hx, 694, 58, INK)
        cv.line(sx, 622, hx, 694, 42, CREAM)
        cv.circle(hx, 700, 32, INK)
        cv.circle(hx, 700, 25, ORANGE)
    # torso: trapezoid with ink outline, cream fill
    cv.poly([(314, 584), (546, 584), (588, 762), (272, 762)], INK)
    cv.poly([(326, 596), (534, 596), (572, 752), (288, 752)], CREAM)
    # shoulder pads
    for sx in (330, 530):
        cv.circle(sx, 614, 36, INK)
        cv.circle(sx, 614, 29, ORANGE)
    # chest panel with glowing core and indicator lights
    cv.rrect(352, 618, 156, 112, 24, NAVY)
    cv.circle(430, 662, 32, CREAM)
    cv.circle(430, 662, 24, CYAN)
    cv.circle(422, 654, 7, CREAM)
    for i, col in enumerate((ORANGE, YELLOW, CYAN)):
        cv.circle(398 + i * 32, 710, 8, col)
    # neck
    cv.rect(400, 540, 60, 52, INK)
    cv.rect(408, 540, 44, 44, ORANGE)
    # antenna with glowing tip
    cv.line(430, 302, 430, 240, 16, INK)
    cv.line(430, 302, 430, 240, 8, CREAM)
    cv.circle(430, 222, 27, INK)
    cv.circle(430, 222, 20, ORANGE)
    cv.circle(423, 215, 6, CREAM)
    # ear knobs
    for ex in (252, 566):
        cv.rrect(ex, 398, 42, 96, 16, INK)
        cv.rrect(ex + 6, 406, 30, 80, 12, ORANGE)
    # head shell
    cv.rrect(274, 288, 312, 268, 68, INK)
    cv.rrect(284, 298, 292, 248, 60, CREAM)
    # visor with two glowing eyes and a small smile grille
    cv.rrect(316, 352, 228, 124, 56, VISOR)
    for ex in (386, 474):
        cv.circle(ex, 408, 23, CYAN)
        cv.circle(ex - 7, 400, 7, CREAM)
    cv.rrect(402, 448, 56, 10, 5, CYAN)
    # cheek lights
    cv.circle(322, 512, 10, ORANGE)
    cv.circle(538, 512, 10, ORANGE)


def draw_banner(cv):
    """Ribbon banner carrying the mission name."""
    # folded ribbon tails behind the main band
    cv.poly([(104, 762), (34, 794), (66, 824), (34, 864), (104, 852)],
            RUST)
    cv.poly([(920, 762), (990, 794), (958, 824), (990, 864),
             (920, 852)], RUST)
    # main band: ink outline, cream pinstripe, orange field
    cv.rrect(84, 734, 856, 134, 20, INK)
    cv.rrect(94, 744, 836, 114, 14, CREAM)
    cv.rrect(104, 754, 816, 94, 10, ORANGE)
    # mission name, ink shadow under cream letters
    draw_text(cv, 512, 784, "NIGHT SHIFT OPERATOR", 6, INK,
              tracking=4, bold=2)
    draw_text(cv, 512, 780, "NIGHT SHIFT OPERATOR", 6, CREAM,
              tracking=4, bold=2)


def draw_scene(cv):
    cv.fill(BG)
    # scattered backdrop stars (deterministic pseudo-random field)
    seed = 20261217
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 1024
        if math.hypot(x - 512, y - 452) < 420:
            continue  # keep the patch itself clean
        col = CREAM if seed % 3 else CYAN
        if seed % 5 == 0:
            cv.sparkle(x, y, 9, col)
        else:
            cv.circle(x, y, 2.5, col)

    # patch body: cream edge, orange ring, navy interior
    cv.circle(512, 452, 398, CREAM)
    cv.circle(512, 452, 374, ORANGE)
    cv.circle(512, 452, 348, NAVY)
    # embroidered stitch dashes around the orange ring
    for i in range(72):
        a = 2 * math.pi * i / 72
        cx, cy = 512 + 361 * math.cos(a), 452 + 361 * math.sin(a)
        tx, ty = -math.sin(a), math.cos(a)
        cv.line(cx - tx * 9, cy - ty * 9, cx + tx * 9, cy + ty * 9,
                6, CREAM)

    # interior, clipped to the navy disc
    cv.set_clip(512, 452, 348)
    # crescent moon, upper right
    cv.crescent(668, 292, 148, 736, 246, 128, YELLOW)
    # retro stars and dots
    cv.sparkle(296, 244, 36, CREAM)
    cv.sparkle(792, 486, 27, CYAN)
    cv.sparkle(246, 528, 23, YELLOW)
    cv.sparkle(614, 150, 21, CREAM)
    cv.sparkle(196, 392, 17, CYAN)
    for x, y, r, col in ((372, 168, 6, CREAM), (820, 330, 6, CREAM),
                         (716, 586, 6, YELLOW), (300, 640, 6, CYAN),
                         (846, 610, 5, CREAM), (210, 250, 5, YELLOW)):
        cv.circle(x, y, r, col)
    # tilted orbit ring with a small satellite planet
    cv.ellipse_ring(512, 452, 332, 126, -18, 10, CYAN)
    t = math.radians(20)
    ang = math.radians(-18)
    ex, ey = 332 * math.cos(t), 126 * math.sin(t)
    px = 512 + ex * math.cos(ang) - ey * math.sin(ang)
    py = 452 + ex * math.sin(ang) + ey * math.cos(ang)
    cv.circle(px, py, 24, INK)
    cv.circle(px, py, 18, ORANGE)
    cv.circle(px - 6, py - 6, 5, CREAM)
    # the operator
    draw_robot(cv)
    cv.set_clip(0, 0, None)

    draw_banner(cv)

    # small caption under the ribbon, flanked by rules
    draw_text(cv, 512, 900, "AUTONOMOUS UNIT - EST. 2026", 3, CREAM,
              tracking=2)
    cv.rect(146, 908, 64, 5, ORANGE)
    cv.rect(814, 908, 64, 5, ORANGE)
    cv.sparkle(512, 962, 13, YELLOW)


# --- PNG output --------------------------------------------------------
def downsample(cv):
    """Box-downsample the supersampled canvas to SIZE x SIZE."""
    out = bytearray(SIZE * SIZE * 3)
    src = cv.buf
    for y in range(SIZE):
        row0 = (2 * y) * W * 3
        row1 = (2 * y + 1) * W * 3
        dst = y * SIZE * 3
        for x in range(SIZE):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            j = dst + 3 * x
            out[j] = (src[i0] + src[i0 + 3] + src[i1] + src[i1 + 3]) // 4
            out[j + 1] = (src[i0 + 1] + src[i0 + 4] +
                          src[i1 + 1] + src[i1 + 4]) // 4
            out[j + 2] = (src[i0 + 2] + src[i0 + 5] +
                          src[i1 + 2] + src[i1 + 5]) // 4
    return out


def encode_png(pixels):
    """Encode raw RGB pixels as a PNG (filter 0 rows, zlib IDAT)."""
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    cv = Canvas()
    draw_scene(cv)
    png = encode_png(downsample(cv))
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        with open(path, "wb") as fh:
            fh.write(png)
    except OSError:
        # local fallback when /output is not writable
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "entry.png")
        with open(path, "wb") as fh:
            fh.write(png)
    print("wrote %s (%d bytes)" % (path, len(png)))


if __name__ == "__main__":
    main()
