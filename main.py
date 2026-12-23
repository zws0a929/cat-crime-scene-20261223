#!/usr/bin/env python3
"""Cat Crime Scene: wordless comedy illustration.

Renders one 1024x1024 PNG to /output/entry.png using only the Python
standard library.  The scene: an orange tabby sits bolt upright beside
an overturned flowerpot, chin lifted, eyes slid innocently away from
the mess -- while a trail of muddy paw prints leads straight from the
spilled soil to its own muddy paw.  No caption, no lettering, no
speech bubbles: the evidence does the talking.
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024
SS = 2                      # supersampling factor for anti-aliasing
CW, CH = W * SS, H * SS     # canvas size in device pixels

# ---------------------------------------------------------------- palette
INK      = (58, 38, 32)      # warm dark brown outline
WALL_TOP = (250, 231, 199)
WALL_BOT = (243, 205, 160)
TRIM     = (255, 246, 226)
FLOOR_A  = (196, 138, 90)
FLOOR_B  = (178, 120, 76)
FLOOR_LN = (146, 96, 58)
RUG      = (94, 143, 138)
RUG_DK   = (72, 116, 112)
RUG_RING = (240, 214, 160)
TERRA    = (196, 96, 58)
TERRA_DK = (158, 70, 42)
TERRA_LT = (222, 128, 84)
SOIL     = (84, 56, 38)
SOIL_DK  = (62, 40, 26)
SOIL_LT  = (116, 82, 54)
LEAF     = (74, 150, 84)
LEAF_DK  = (52, 116, 62)
LEAF_LT  = (112, 184, 108)
FLOWER   = (238, 110, 150)
FLOWER_DK = (208, 76, 122)
CAT      = (240, 156, 66)    # orange tabby
CAT_DK   = (208, 114, 40)
CAT_LT   = (252, 190, 110)
CREAM    = (255, 238, 214)
PINK     = (244, 140, 150)
PINK_DK  = (222, 104, 120)
EYE_W    = (255, 255, 250)
GOLD     = (250, 204, 72)
GOLD_DK  = (226, 168, 36)
SHADOW   = (90, 58, 40)


class Canvas:
    """Tiny RGB rasteriser: scanline polygons, ellipses, thick strokes."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    # -- low level -----------------------------------------------------
    def _blend_row(self, y, x0, x1, colour, alpha):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        if x1 < x0:
            return
        r, g, b = colour
        base = (y * self.w + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 1.0:
            self.px[base:base + n * 3] = bytes((r, g, b)) * n
        else:
            inv = 1.0 - alpha
            px = self.px
            for i in range(base, base + n * 3, 3):
                px[i]     = int(px[i] * inv + r * alpha)
                px[i + 1] = int(px[i + 1] * inv + g * alpha)
                px[i + 2] = int(px[i + 2] * inv + b * alpha)

    # -- shapes (coordinates are in final-image space) -----------------
    def rect(self, x, y, w, h, colour, alpha=1.0):
        y0, y1 = int(y * SS), int((y + h) * SS) - 1
        x0, x1 = int(x * SS), int((x + w) * SS) - 1
        for yy in range(y0, y1 + 1):
            self._blend_row(yy, x0, x1, colour, alpha)

    def polygon(self, pts, colour, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        y_lo = max(0, int(math.floor(min(ys))))
        y_hi = min(self.h - 1, int(math.ceil(max(ys))))
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._blend_row(y, int(math.ceil(nodes[i] - 0.5)),
                                int(math.floor(nodes[i + 1] - 0.5)),
                                colour, alpha)

    def ellipse_pts(self, cx, cy, rx, ry, rot=0.0, steps=72):
        ca, sa = math.cos(rot), math.sin(rot)
        out = []
        for i in range(steps):
            t = 2.0 * math.pi * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            out.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        return out

    def ellipse(self, cx, cy, rx, ry, colour, rot=0.0, alpha=1.0):
        self.polygon(self.ellipse_pts(cx, cy, rx, ry, rot), colour, alpha)

    def disc(self, cx, cy, r, colour, alpha=1.0):
        self.ellipse(cx, cy, r, r, colour, alpha=alpha)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, rot=0.0, lw=5.0,
                         outline=INK, alpha=1.0):
        self.ellipse(cx, cy, rx, ry, outline, rot, alpha)
        self.ellipse(cx, cy, max(1.0, rx - lw), max(1.0, ry - lw),
                     fill, rot, alpha)

    def outlined_polygon(self, pts, fill, lw=5.0, outline=INK, alpha=1.0):
        self.polygon(pts, outline, alpha)
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        inner = []
        for x, y in pts:
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy) or 1.0
            s = max(0.0, d - lw) / d
            inner.append((cx + dx * s, cy + dy * s))
        self.polygon(inner, fill, alpha)

    # -- strokes -------------------------------------------------------
    def stroke(self, pts, width, colour, alpha=1.0):
        """Thick polyline with round joints/caps (discs along segments)."""
        r = width / 2.0
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(dist / max(1.0, r * 0.55)))
            for s in range(steps + 1):
                t = s / steps
                self.disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                          r, colour, alpha)
        if len(pts) == 1:
            self.disc(pts[0][0], pts[0][1], r, colour, alpha)

    def bezier(self, p0, p1, p2, p3, steps=48):
        pts = []
        for i in range(steps + 1):
            t = i / steps
            u = 1.0 - t
            x = (u**3 * p0[0] + 3 * u * u * t * p1[0]
                 + 3 * u * t * t * p2[0] + t**3 * p3[0])
            y = (u**3 * p0[1] + 3 * u * u * t * p1[1]
                 + 3 * u * t * t * p2[1] + t**3 * p3[1])
            pts.append((x, y))
        return pts

    def curve(self, p0, p1, p2, p3, width, colour, alpha=1.0):
        self.stroke(self.bezier(p0, p1, p2, p3), width, colour, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, colour, rot=0.0,
            alpha=1.0):
        steps = max(8, int(abs(a1 - a0) * 40))
        ca, sa = math.cos(rot), math.sin(rot)
        pts = []
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.stroke(pts, width, colour, alpha)

    def ring(self, cx, cy, rx, ry, width, colour, rot=0.0, alpha=1.0):
        self.arc(cx, cy, rx, ry, 0.0, 2.0 * math.pi, width, colour,
                 rot, alpha)

    # -- output --------------------------------------------------------
    def downsample(self):
        """Box-filter SSxSS blocks down to the final W x H image."""
        out = bytearray(W * H * 3)
        src, sw = self.px, self.w
        area = SS * SS
        for y in range(H):
            for x in range(W):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * sw + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += src[i]
                        g += src[i + 1]
                        b += src[i + 2]
                o = (y * W + x) * 3
                out[o] = r // area
                out[o + 1] = g // area
                out[o + 2] = b // area
        return out


def write_png(path, rgb, w, h):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


# ------------------------------------------------------------------- room
def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_room(c, rng):
    # wall with a soft vertical gradient
    for y in range(0, 648, 4):
        c.rect(0, y, W, 4, lerp(WALL_TOP, WALL_BOT, y / 648.0))
    # faint wallpaper dots
    for gy in range(48, 620, 72):
        for gx in range(40, W, 72):
            off = 36 if (gy // 72) % 2 else 0
            c.disc(gx + off, gy, 4, (255, 244, 218), alpha=0.55)
    # skirting board
    c.rect(0, 622, W, 26, TRIM)
    c.rect(0, 622, W, 5, (222, 196, 158))
    # floorboards, planks widening toward the viewer
    edges = [648, 700, 762, 838, 930, 1024]
    for i in range(len(edges) - 1):
        c.rect(0, edges[i], W, edges[i + 1] - edges[i],
               FLOOR_A if i % 2 == 0 else FLOOR_B)
        c.rect(0, edges[i], W, 4, FLOOR_LN)
        # board end joints, staggered per row
        for jx in range(120 + (i * 173) % 300, W, 340):
            c.rect(jx, edges[i] + 4, 4, edges[i + 1] - edges[i] - 4,
                   FLOOR_LN)
    # warm light pool from upper left
    c.ellipse(330, 300, 560, 420, (255, 246, 214), alpha=0.20)

    # crooked picture frame on the wall -- knocked askew, of course.
    # (a simple sun-over-hills print; deliberately no lettering)
    fx, fy, fw, fh, tilt = 118, 92, 252, 196, -0.10
    ca, sa = math.cos(tilt), math.sin(tilt)

    def rot(x, y):
        return (fx + x * ca - y * sa, fy + x * sa + y * ca)

    frame = [rot(0, 0), rot(fw, 0), rot(fw, fh), rot(0, fh)]
    c.polygon([(x + 8, y + 12) for x, y in frame], SHADOW, alpha=0.25)
    c.outlined_polygon(frame, (150, 96, 58), lw=7)
    inner = [rot(20, 20), rot(fw - 20, 20), rot(fw - 20, fh - 20),
             rot(20, fh - 20)]
    c.polygon(inner, (196, 228, 238))
    sun = rot(66, 62)
    c.disc(sun[0], sun[1], 26, GOLD)
    c.polygon([rot(20, fh - 20), rot(96, 96), rot(168, fh - 20)],
              (120, 178, 116))
    c.polygon([rot(110, fh - 20), rot(184, 110), rot(fw - 20, fh - 20)],
              (92, 156, 96))

    # oval rug under the whole crime scene
    c.ellipse(512, 884, 478, 118, SHADOW, alpha=0.18)
    c.outlined_ellipse(512, 876, 472, 116, RUG, lw=6)
    c.ring(512, 876, 424, 94, 9, RUG_RING)
    c.ring(512, 876, 356, 72, 6, RUG_DK)


# ------------------------------------------------------- pot, soil, plant
def draw_soil_spill(c, rng):
    """Soil poured from the pot mouth, fanning toward the cat."""
    # main fan: overlapping dark mounds, biggest at the pot mouth
    mounds = [
        (452, 822, 118, 52), (540, 842, 128, 48), (628, 862, 104, 38),
        (500, 790, 88, 40), (596, 812, 84, 34), (404, 856, 96, 40),
        (690, 884, 66, 26), (492, 892, 152, 46), (612, 906, 118, 36),
        (386, 902, 104, 36),
    ]
    for cx, cy, rx, ry in mounds:
        c.ellipse(cx, cy + 6, rx, ry, SOIL_DK)
    for cx, cy, rx, ry in mounds:
        c.ellipse(cx, cy, rx - 6, ry - 6, SOIL)
    for cx, cy, rx, ry in mounds[:4]:
        c.ellipse(cx - rx * 0.25, cy - ry * 0.35, rx * 0.45, ry * 0.4,
                  SOIL_LT, alpha=0.8)
    # scattered clods rolling away from the spill
    for _ in range(90):
        t = rng.random()
        cx = 380 + t * 430 + rng.uniform(-30, 30)
        cy = 800 + t * 96 + rng.uniform(-34, 44)
        r = rng.uniform(3, 11) * (1.15 - t * 0.55)
        col = rng.choice([SOIL, SOIL_DK, SOIL_LT])
        c.disc(cx, cy, r, col)
        c.disc(cx - r * 0.3, cy - r * 0.35, r * 0.45, SOIL_LT, alpha=0.7)
    # a few far-flung specks on the rug
    for _ in range(46):
        cx = rng.uniform(300, 860)
        cy = rng.uniform(812, 962)
        c.disc(cx, cy, rng.uniform(1.6, 4.2), SOIL_DK, alpha=0.75)


def draw_leaf(c, bx, by, angle, length, width, colour):
    """One pointed leaf from (bx, by) pointing along angle."""
    ca, sa = math.cos(angle), math.sin(angle)
    tip = (bx + length * ca, by + length * sa)
    mx, my = bx + length * 0.5 * ca, by + length * 0.5 * sa
    px, py = -sa * width, ca * width
    pts = []
    for i in range(13):
        t = i / 12.0
        bulge = math.sin(math.pi * t)
        pts.append((bx + (tip[0] - bx) * t + px * bulge,
                    by + (tip[1] - by) * t + py * bulge))
    for i in range(12, -1, -1):
        t = i / 12.0
        bulge = math.sin(math.pi * t)
        pts.append((bx + (tip[0] - bx) * t - px * bulge,
                    by + (tip[1] - by) * t - py * bulge))
    c.outlined_polygon(pts, colour, lw=4)
    c.stroke([(bx, by), (mx, my), tip], 4, LEAF_DK, alpha=0.65)


def draw_plant(c, rng):
    """The plant, flopped out of the pot mouth onto the floor."""
    mouth = (452, 758)
    # stems spilling right and drooping
    stems = [
        ((452, 758), (540, 700), (622, 716), (664, 782)),
        ((446, 776), (528, 748), (596, 772), (618, 836)),
        ((458, 742), (520, 664), (584, 648), (640, 690)),
        ((440, 792), (500, 800), (548, 842), (556, 892)),
    ]
    for s in stems:
        c.curve(s[0], s[1], s[2], s[3], 9, LEAF_DK)
        c.curve(s[0], s[1], s[2], s[3], 5, LEAF)
    # leaves along the stems, wilting at assorted angles
    leaves = [
        (540, 700, -0.7, 96, 30, LEAF), (606, 714, -0.15, 104, 32, LEAF_LT),
        (664, 782, 0.55, 92, 28, LEAF), (560, 762, 0.25, 88, 27, LEAF_LT),
        (618, 836, 0.95, 84, 26, LEAF_DK), (584, 652, -0.95, 92, 29, LEAF),
        (640, 690, -0.35, 86, 27, LEAF_LT), (520, 828, 0.7, 76, 24, LEAF),
        (492, 716, -1.25, 80, 25, LEAF_DK), (556, 892, 1.25, 70, 22, LEAF_LT),
        (596, 758, -0.5, 82, 26, LEAF), (528, 796, 0.15, 78, 24, LEAF_DK),
        (640, 742, 0.3, 80, 25, LEAF_LT), (500, 676, -1.5, 72, 23, LEAF),
    ]
    for bx, by, ang, ln, wd, col in leaves:
        draw_leaf(c, bx, by, ang, ln, wd, col)
    # one pink flower, face-down in the dirt, petals splayed
    fx, fy = 676, 856
    for i in range(6):
        a = i * math.pi / 3.0 + 0.4
        c.outlined_ellipse(fx + 30 * math.cos(a), fy + 17 * math.sin(a),
                            30, 17, FLOWER, rot=a, lw=4)
    c.outlined_ellipse(fx, fy, 17, 13, GOLD, lw=4)
    # a second flower still clinging near the mouth
    fx, fy = 512, 668
    for i in range(6):
        a = i * math.pi / 3.0
        c.outlined_ellipse(fx + 24 * math.cos(a), fy + 24 * math.sin(a),
                            24, 15, FLOWER, rot=a, lw=4)
    c.outlined_ellipse(fx, fy, 14, 14, GOLD, lw=4)
    # fallen petals
    for px, py, a in [(724, 902, 0.5), (606, 916, -0.4), (770, 866, 1.1),
                      (452, 928, 0.2)]:
        c.outlined_ellipse(px, py, 20, 11, FLOWER_DK, rot=a, lw=3)


def draw_pot(c, rng):
    """Terracotta flowerpot tipped on its side, mouth facing the cat."""
    # ground shadow
    c.ellipse(322, 884, 236, 40, SHADOW, alpha=0.30)
    # body: a tapered pot lying sideways, base at left, mouth at right.
    # top edge slopes down to the base, bottom edge rests on the floor.
    body = [(196, 688), (452, 640), (470, 876), (210, 862)]
    c.outlined_polygon(body, TERRA, lw=7)
    # shading: darker belly along the floor, light along the top
    c.polygon([(210, 862), (470, 876), (466, 812), (216, 796)],
              TERRA_DK, alpha=0.55)
    c.polygon([(196, 688), (452, 640), (456, 690), (204, 734)],
              TERRA_LT, alpha=0.75)
    # decorative bands following the taper
    for t, wdt in [(0.30, 16), (0.62, 13)]:
        x_top = 196 + (452 - 196) * t
        y_top = 688 + (640 - 688) * t
        x_bot = 210 + (470 - 210) * t
        y_bot = 862 + (876 - 862) * t
        c.stroke([(x_top, y_top + 8), (x_bot, y_bot - 8)], wdt, TERRA_DK,
                 alpha=0.8)
    # base disc (the pot's bottom, now facing left)
    c.outlined_ellipse(204, 775, 34, 92, TERRA_DK, rot=0.06, lw=7)
    c.ellipse(204, 775, 18, 62, TERRA, rot=0.06)
    c.disc(204, 775, 9, (96, 48, 32))          # drainage hole
    # rim: thick ellipse at the mouth, dark soil visible inside
    c.outlined_ellipse(462, 758, 52, 128, TERRA_LT, rot=0.05, lw=8)
    c.ellipse(464, 758, 38, 108, SOIL_DK, rot=0.05)
    c.ellipse(458, 736, 28, 76, SOIL, rot=0.05)
    for _ in range(26):                        # soil texture in mouth
        a = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.random())
        c.disc(462 + 30 * rr * math.cos(a), 758 + 94 * rr * math.sin(a),
               rng.uniform(2.5, 6.5), rng.choice([SOIL_LT, SOIL]))
    # rim highlight and a hairline crack from the fall
    c.arc(462, 758, 46, 120, -2.5, -1.15, 9, (240, 168, 120), rot=0.05)
    crack = [(430, 668), (402, 716), (418, 758), (388, 812), (404, 852)]
    c.stroke(crack, 5, (110, 54, 36))
    c.stroke([(402, 716), (364, 742)], 4, (110, 54, 36))
    # chipped shard beside the pot
    shard = [(150, 896), (212, 880), (226, 912), (168, 926)]
    c.outlined_polygon(shard, TERRA, lw=5)
    c.polygon([(168, 926), (226, 912), (220, 900), (172, 910)], TERRA_DK)


# -------------------------------------------------------------------- cat
def draw_tail(c):
    """Tail curled smugly around the front paws, tip flicked up."""
    path = (c.bezier((884, 800), (962, 820), (968, 902), (884, 928))
            + c.bezier((884, 928), (800, 950), (700, 946), (648, 918))[1:])
    c.stroke(path, 58, INK)
    c.stroke(path, 46, CAT)
    # tabby rings across the tail
    for i in range(4, len(path) - 6, 11):
        x, y = path[i]
        x2, y2 = path[i + 3]
        ang = math.atan2(y2 - y, x2 - x) + math.pi / 2.0
        c.stroke([(x - 20 * math.cos(ang), y - 20 * math.sin(ang)),
                  (x + 20 * math.cos(ang), y + 20 * math.sin(ang))],
                 13, CAT_DK, alpha=0.85)
    # cream tail tip
    tx, ty = path[-1]
    c.disc(tx, ty, 23, CREAM)
    c.arc(tx, ty, 23, 23, 2.4, 5.6, 6, INK)


def draw_cat_body(c):
    """Sitting bolt upright: proud chest, neat haunches, straight legs."""
    c.ellipse(778, 932, 196, 34, SHADOW, alpha=0.30)
    # haunches (the wide seated base)
    c.outlined_ellipse(690, 812, 104, 118, CAT, rot=0.28, lw=7)
    c.outlined_ellipse(876, 812, 100, 116, CAT, rot=-0.28, lw=7)
    # torso: a proud pear, chest pushed out
    torso = []
    for i in range(49):
        t = i / 48.0
        ang = math.pi * (0.5 + t)          # left side, top to bottom
        torso.append((782 + 138 * math.cos(ang), 648 + 238 * math.sin(ang)))
    for i in range(49):
        t = i / 48.0
        ang = math.pi * (1.5 + t)          # right side, bottom to top
        torso.append((782 + 138 * math.cos(ang), 648 + 238 * math.sin(ang)))
    c.outlined_polygon(torso, CAT, lw=7)
    # cream chest bib
    bib = []
    for i in range(41):
        t = i / 40.0
        ang = math.pi * (0.5 + t)
        bib.append((782 + 82 * math.cos(ang), 668 + 196 * math.sin(ang)))
    for i in range(41):
        t = i / 40.0
        ang = math.pi * (1.5 + t)
        bib.append((782 + 82 * math.cos(ang), 668 + 196 * math.sin(ang)))
    c.polygon(bib, CREAM)
    # tabby stripes on the flanks
    for sx, sy, ang in [(668, 600, 0.5), (660, 668, 0.35), (668, 736, 0.2),
                        (896, 600, -0.5), (904, 668, -0.35),
                        (896, 736, -0.2)]:
        ex = sx + 52 * math.cos(ang) * (1 if sx < 782 else -1)
        ey = sy + 30 * math.sin(ang)
        c.stroke([(sx, sy), ((sx + ex) / 2, (sy + ey) / 2 + 8), (ex, ey)],
                 15, CAT_DK, alpha=0.8)
    # haunch stripes
    for sx, sy in [(640, 764), (632, 824), (924, 764), (932, 824)]:
        c.arc(sx, sy, 44, 30, -0.6, 1.1, 13, CAT_DK, alpha=0.75)
    # front legs: two straight columns, paws together, very proper.
    # The left leg (nearer the soil) ends in a muddy paw -- the tell.
    for lx, muddy in [(726, True), (818, False)]:
        leg = [(lx - 27, 696), (lx + 27, 696), (lx + 36, 892),
               (lx - 36, 892)]
        c.outlined_polygon(leg, CAT, lw=7)
        c.ellipse(lx, 700, 27, 20, CAT)
        c.polygon([(lx - 15, 716), (lx + 15, 716), (lx + 21, 880),
                   (lx - 21, 880)], CAT_LT, alpha=0.55)
        # paw
        paw_col = SOIL if muddy else CREAM
        c.outlined_ellipse(lx, 902, 46, 30, paw_col, lw=7)
        # toe beans / toe separations
        for tx in (-22, 0, 22):
            c.stroke([(lx + tx, 884), (lx + tx, 906)], 5,
                      SOIL_DK if muddy else CAT_DK, alpha=0.9)
        if muddy:
            # mud splattered up the leg
            for mx, my, mr in [(lx - 18, 856, 13), (lx + 16, 838, 10),
                               (lx - 4, 818, 8), (lx + 22, 868, 9)]:
                c.disc(mx, my, mr, SOIL, alpha=0.9)
                c.disc(mx - 3, my - 3, mr * 0.45, SOIL_LT, alpha=0.8)
        else:
            c.ellipse(lx, 896, 30, 16, (255, 248, 232))
    # hind paws peeking out at the sides
    c.outlined_ellipse(624, 916, 56, 28, CREAM, rot=0.12, lw=7)
    c.outlined_ellipse(942, 916, 54, 28, CREAM, rot=-0.12, lw=7)
    for hx in (606, 632, 924, 950):
        c.stroke([(hx, 900), (hx, 922)], 5, CAT_DK, alpha=0.8)


def draw_cat_head(c):
    """Big round head, chin lifted high -- nothing to see here."""
    hx, hy = 782, 332
    # ears first, tall and alert
    for side in (-1, 1):
        ex = hx + side * 104
        ear = [(ex - side * 66, hy - 88), (ex + side * 30, hy - 216),
               (ex + side * 78, hy - 66)]
        c.outlined_polygon(ear, CAT, lw=7)
        inner = [(ex - side * 34, hy - 96), (ex + side * 26, hy - 178),
                 (ex + side * 52, hy - 84)]
        c.polygon(inner, PINK)
        c.polygon([(ex - side * 12, hy - 104), (ex + side * 24, hy - 152),
                   (ex + side * 36, hy - 96)], PINK_DK, alpha=0.7)
    # head
    c.outlined_ellipse(hx, hy, 162, 142, CAT, lw=8)
    # forehead tabby 'M' stripes
    for dx, ln in [(-58, 52), (-20, 66), (20, 66), (58, 52)]:
        c.stroke([(hx + dx, hy - 128), (hx + dx * 0.92, hy - 128 + ln)],
                 15, CAT_DK, alpha=0.85)
    # cheek stripes
    for side in (-1, 1):
        for i, dy in enumerate((-6, 34, 72)):
            x0 = hx + side * 156
            c.stroke([(x0, hy + dy),
                      (hx + side * (104 - i * 8), hy + dy + 14)],
                     13, CAT_DK, alpha=0.8)
    # cream muzzle
    c.ellipse(hx, hy + 74, 92, 62, CREAM)
    c.ellipse(hx - 44, hy + 58, 48, 40, CREAM)
    c.ellipse(hx + 44, hy + 58, 48, 40, CREAM)
    # soil smudge on the left cheek -- more evidence
    for mx, my, mr in [(hx - 118, hy + 52, 17), (hx - 96, hy + 70, 12),
                       (hx - 132, hy + 78, 10), (hx - 106, hy + 34, 8)]:
        c.disc(mx, my, mr, SOIL, alpha=0.88)
        c.disc(mx - 4, my - 4, mr * 0.45, SOIL_LT, alpha=0.8)
    # a leaf stuck to the right ear, unnoticed
    draw_leaf(c, hx + 128, hy - 150, -0.55, 84, 26, LEAF_LT)


def draw_cat_face(c):
    """The innocent look: wide eyes slid away from the mess, chin up,
    brows raised, tiny smug smile.  Butter would not melt."""
    hx, hy = 782, 332
    # blush
    c.ellipse(hx - 112, hy + 44, 30, 17, PINK, alpha=0.45)
    c.ellipse(hx + 112, hy + 44, 30, 17, PINK, alpha=0.45)
    # eyes: big and round, pupils parked up-and-away (to the right,
    # as far from the flowerpot as they can get)
    for side in (-1, 1):
        ex, ey = hx + side * 64, hy - 6
        c.outlined_ellipse(ex, ey, 36, 44, EYE_W, lw=6)
        ix, iy = ex + 15, ey - 13               # the guilty glance away
        c.outlined_ellipse(ix, iy, 19, 25, (84, 160, 96), lw=4)
        c.ellipse(ix, iy, 9, 17, (34, 30, 30))
        c.disc(ix - 6, iy - 11, 6, EYE_W)       # highlights
        c.disc(ix + 7, iy + 9, 3.5, EYE_W, alpha=0.9)
        # upper lid line + two lashes
        c.arc(ex, ey - 4, 37, 44, math.pi * 1.08, math.pi * 1.92, 8, INK)
        for la in (1.18, 1.42):
            lx = ex + 38 * math.cos(math.pi * la)
            ly = ey - 4 + 45 * math.sin(math.pi * la)
            c.stroke([(lx, ly), (lx + side * 12, ly - 12)], 6, INK)
    # raised brows -- who, me?
    c.arc(hx - 64, hy - 66, 40, 24, math.pi * 1.12, math.pi * 1.88,
          9, CAT_DK)
    c.arc(hx + 64, hy - 74, 40, 24, math.pi * 1.12, math.pi * 1.88,
          9, CAT_DK)
    # nose: small pink triangle, tilted up with the chin
    nose = [(hx - 19, hy + 44), (hx + 19, hy + 44), (hx, hy + 66)]
    c.outlined_polygon(nose, PINK_DK, lw=4)
    c.disc(hx - 7, hy + 50, 4.5, (255, 205, 214))
    # mouth: a demure little 'w' that curls into a smug smirk
    c.curve((hx, hy + 66), (hx - 4, hy + 82), (hx - 26, hy + 86),
            (hx - 38, hy + 76), 7, INK)
    c.curve((hx, hy + 66), (hx + 6, hy + 84), (hx + 34, hy + 88),
            (hx + 52, hy + 70), 7, INK)
    # whiskers, fanned with dignity
    for side in (-1, 1):
        for i, (dy, lift) in enumerate([(-8, -26), (12, -2), (32, 24)]):
            x0 = hx + side * 58
            y0 = hy + 52 + dy
            c.curve((x0, y0),
                    (hx + side * 128, y0 + lift * 0.5),
                    (hx + side * 178, y0 + lift),
                    (hx + side * 216, y0 + lift * 1.25),
                    5, (120, 92, 76), alpha=0.85)


def draw_halo(c):
    """A halo, slightly askew.  Totally innocent.  Obviously."""
    c.ring(786, 78, 102, 26, 17, GOLD_DK, rot=-0.10)
    c.ring(786, 74, 102, 26, 12, GOLD, rot=-0.10)
    c.arc(786, 74, 102, 26, math.pi * 1.15, math.pi * 1.7, 6,
          (255, 238, 170), rot=-0.10)
    # sparkles
    for sx, sy, sr in [(636, 66, 17), (936, 52, 14), (902, 128, 11),
                       (664, 140, 10)]:
        pts = []
        for i in range(8):
            a = i * math.pi / 4.0
            rr = sr if i % 2 == 0 else sr * 0.34
            pts.append((sx + rr * math.cos(a), sy + rr * math.sin(a)))
        c.polygon(pts, GOLD)


def draw_paw_print(c, cx, cy, angle, scale=1.0, alpha=0.92):
    """One muddy paw print: main pad plus four toes."""
    ca, sa = math.cos(angle), math.sin(angle)

    def place(dx, dy):
        return (cx + (dx * ca - dy * sa) * scale,
                cy + (dx * sa + dy * ca) * scale)

    px, py = place(0, 9)
    c.ellipse(px, py, 15 * scale, 12 * scale, SOIL_DK, rot=angle,
              alpha=alpha)
    for dx, dy in [(-21, -7), (-7, -16), (7, -16), (21, -7)]:
        tx, ty = place(dx, dy)
        c.ellipse(tx, ty, 8.5 * scale, 11 * scale, SOIL_DK, rot=angle,
                  alpha=alpha)


def draw_evidence(c, rng):
    """The paw-print trail: from the spilled soil, step by muddy step,
    straight to the cat.  Case closed."""
    trail = [
        (272, 944, 0.30, 1.15), (368, 964, 0.42, 1.2),
        (464, 942, 0.34, 1.25), (556, 962, 0.46, 1.3),
    ]
    for cx, cy, ang, sc in trail:
        draw_paw_print(c, cx, cy, ang, sc)
    # a couple of soil crumbs on the cat-side rug edge
    for _ in range(18):
        c.disc(rng.uniform(640, 940), rng.uniform(930, 986),
               rng.uniform(2, 5), SOIL, alpha=0.8)


# ------------------------------------------------------------------- main
def draw_border(c):
    """A bold comic-panel frame to hold the single gag."""
    c.rect(0, 0, W, 16, INK)
    c.rect(0, H - 16, W, 16, INK)
    c.rect(0, 0, 16, H, INK)
    c.rect(W - 16, 0, 16, H, INK)
    c.rect(16, 16, W - 32, 4, (255, 240, 214), alpha=0.7)
    c.rect(16, H - 20, W - 32, 4, (255, 240, 214), alpha=0.7)


def render():
    rng = random.Random(20261223)
    c = Canvas(CW, CH)
    draw_room(c, rng)          # wall, floor, crooked frame, rug
    draw_soil_spill(c, rng)    # the mess, fanning toward the cat
    draw_pot(c, rng)           # overturned flowerpot, cracked
    draw_plant(c, rng)         # plant flopped out onto the floor
    draw_evidence(c, rng)      # muddy paw-print trail across the rug
    draw_cat_body(c)           # proud posture, one muddy paw
    draw_tail(c)               # tail curled smugly around the paws
    draw_cat_head(c)           # chin high, soil smudge, stuck leaf
    draw_cat_face(c)           # the innocent look, eyes averted
    draw_halo(c)               # askew halo: definitely not guilty
    draw_border(c)
    return c.downsample()


def main():
    rgb = render()
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path, rgb, W, H)
    except OSError:
        path = "entry.png"
        size = write_png(path, rgb, W, H)
    print(f"wrote {path}: {W}x{H} PNG, {size} bytes")


if __name__ == "__main__":
    main()
