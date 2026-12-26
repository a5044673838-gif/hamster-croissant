#!/usr/bin/env python3
"""Wordless comedy: a tiny hamster drags an enormous croissant.

Pure standard library. A small supersampling rasterizer (ellipses,
capsules, polygons, rounded rects) paints a cozy kitchen scene at
2x and box-downsamples to a 1024x1024 PNG. No text anywhere.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S           # internal canvas
buf = bytearray(W * H * 3)


def put(x, y, c, a=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = c
        else:
            buf[i] = int(buf[i] * (1 - a) + c[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def vgrad(y0, y1, top, bot):
    """Vertical gradient band across the full width (1024-space y)."""
    for yy in range(int(y0 * S), int(y1 * S)):
        t = (yy / S - y0) / max(1.0, y1 - y0)
        c = tuple(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
        row = yy * W * 3
        buf[row:row + W * 3] = bytes(c) * W


def ellipse(cx, cy, rx, ry, ang, c, a=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    ext = math.hypot(rx, ry) + 2
    x0, x1 = int((cx - ext) * S), int((cx + ext) * S)
    y0, y1 = int((cy - ext) * S), int((cy + ext) * S)
    for yy in range(y0, y1):
        dy = yy / S - cy
        for xx in range(x0, x1):
            dx = xx / S - cx
            u = (dx * ca + dy * sa) / rx
            v = (-dx * sa + dy * ca) / ry
            if u * u + v * v <= 1.0:
                put(xx, yy, c, a)


def circle(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, 0.0, c, a)


def capsule(x1, y1, x2, y2, r, c, a=1.0):
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy or 1.0
    x0 = int((min(x1, x2) - r - 2) * S); x1b = int((max(x1, x2) + r + 2) * S)
    y0 = int((min(y1, y2) - r - 2) * S); y1b = int((max(y1, y2) + r + 2) * S)
    for yy in range(y0, y1b):
        py = yy / S
        for xx in range(x0, x1b):
            px = xx / S
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
            ex, ey = px - (x1 + t * dx), py - (y1 + t * dy)
            if ex * ex + ey * ey <= r * r:
                put(xx, yy, c, a)


def polyline(pts, r, c, a=1.0):
    for i in range(len(pts) - 1):
        capsule(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], r, c, a)


def polygon(pts, c, a=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        py = yy / S
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                nodes.append(x1 + (py - y1) / (y2 - y1) * (x2 - x1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for xx in range(int(nodes[i] * S), int(nodes[i + 1] * S) + 1):
                put(xx, yy, c, a)


def rrect(x, y, w, h, r, c, a=1.0):
    for yy in range(int(y * S), int((y + h) * S)):
        py = yy / S
        for xx in range(int(x * S), int((x + w) * S)):
            px = xx / S
            qx = max(x + r - px, 0, px - (x + w - r))
            qy = max(y + r - py, 0, py - (y + h - r))
            if qx * qx + qy * qy <= r * r:
                put(xx, yy, c, a)


def arc(cx, cy, rx, ry, a0, a1, r, c, alpha=1.0, rot=0.0):
    steps = max(8, int(abs(a1 - a0) * 40))
    pts = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        lx, ly = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + lx * math.cos(rot) - ly * math.sin(rot),
                    cy + lx * math.sin(rot) + ly * math.cos(rot)))
    polyline(pts, r, c, alpha)


def outlined_ellipse(cx, cy, rx, ry, ang, fill, line, lw=5):
    ellipse(cx, cy, rx + lw, ry + lw, ang, line)
    ellipse(cx, cy, rx, ry, ang, fill)


# palette
INK = (74, 44, 28)
WALL_T, WALL_B = (252, 231, 196), (246, 205, 158)
TILE = (238, 196, 150)
WOOD_T, WOOD_B = (196, 132, 78), (150, 94, 52)
WOOD_LINE = (128, 78, 42)
GOLD = (232, 164, 74)
GOLD_L = (250, 198, 110)
GOLD_D = (196, 122, 46)
CRUST = (150, 86, 34)
CREAM = (255, 243, 220)
FUR = (244, 172, 96)
FUR_L = (252, 214, 164)
FUR_D = (206, 128, 62)
PINK = (248, 158, 158)
TEAL = (46, 128, 128)
RED = (214, 64, 56)
BLUE = (110, 190, 230)


def kitchen():
    vgrad(0, 712, WALL_T, WALL_B)
    # wall tiles
    for x in range(0, 1025, 128):
        capsule(x, 0, x, 712, 2.5, TILE, 0.55)
    for y in range(0, 713, 118):
        capsule(0, y, 1024, y, 2.5, TILE, 0.55)
    # window, top right, with sun and hills (no letters, just shapes)
    rrect(688, 52, 288, 300, 26, (122, 82, 52))
    rrect(706, 70, 252, 264, 18, (186, 228, 246))
    circle(884, 140, 40, (255, 214, 92))
    circle(884, 140, 56, (255, 228, 150), 0.35)
    # hills clipped inside the window rect by construction
    for (hcx, hrx, hry, col) in [(790, 120, 58, (150, 205, 140)),
                                 (920, 96, 72, (118, 190, 122))]:
        pts = [(max(706, hcx - hrx), 334)]
        for i in range(25):
            t = math.pi + math.pi * i / 24
            pts.append((min(958, max(706, hcx + hrx * math.cos(t))),
                        334 + hry * math.sin(t)))
        pts.append((min(958, hcx + hrx), 334))
        polygon(pts, col)
    capsule(832, 70, 832, 334, 7, (122, 82, 52))
    capsule(706, 202, 958, 202, 7, (122, 82, 52))
    # light shaft from window
    polygon([(706, 334), (958, 334), (1024, 712), (560, 712)],
            (255, 240, 190), 0.20)
    # hanging rail + utensils, top left silhouettes
    capsule(56, 92, 470, 92, 6, (110, 74, 48))
    for x in (110, 205, 300, 398):
        circle(x, 92, 9, (90, 58, 36))
    # ladle
    capsule(110, 100, 110, 210, 6, (150, 150, 158))
    outlined_ellipse(110, 238, 34, 40, 0, (196, 200, 208), (120, 122, 132), 4)
    ellipse(100, 228, 18, 22, 0, (226, 230, 238))
    # spatula
    capsule(205, 100, 205, 196, 7, (168, 104, 58))
    rrect(172, 196, 66, 88, 14, (84, 84, 92))
    for dx in (-18, 0, 18):
        capsule(205 + dx, 216, 205 + dx, 264, 5, (150, 150, 160))
    # whisk
    capsule(300, 100, 300, 168, 8, (168, 104, 58))
    for k in (-1, -0.5, 0, 0.5, 1):
        arc(300, 222, 12 + 30 * abs(k), 56, math.pi, 2 * math.pi, 3.5,
            (170, 172, 182))
        capsule(300 + 42 * k, 222, 300, 278, 3.5, (170, 172, 182))
    # small pan
    capsule(398, 100, 398, 160, 7, (70, 70, 78))
    outlined_ellipse(398, 212, 56, 52, 0, (92, 92, 102), (58, 58, 66), 4)
    ellipse(398, 206, 42, 38, 0, (120, 120, 132))
    # shelf with jars, mid left background
    rrect(48, 438, 300, 18, 6, (150, 98, 58))
    for (jx, jw, jh, col) in [(70, 74, 104, (244, 214, 170)),
                              (162, 62, 84, (250, 226, 190)),
                              (242, 82, 116, (238, 204, 158))]:
        rrect(jx, 438 - jh, jw, jh, 14, col, 0.92)
        rrect(jx - 4, 438 - jh - 18, jw + 8, 22, 8, (168, 104, 58))
        for (ox, oy) in [(0.3, 0.35), (0.65, 0.55), (0.4, 0.75)]:
            circle(jx + jw * ox, 438 - jh + jh * oy, 13, (206, 150, 92), 0.8)
    # counter
    vgrad(712, 1024, WOOD_T, WOOD_B)
    capsule(0, 712, 1024, 712, 6, (222, 164, 104))
    for i, y in enumerate((782, 862, 948)):
        capsule(0, y, 1024, y + 14, 3.5, WOOD_LINE, 0.6)
    for x in (140, 430, 720, 950):
        capsule(x, 720, x - 90, 1024, 3, WOOD_LINE, 0.35)
    for (gx, gy, gl) in [(90, 830, 180), (520, 900, 240), (760, 800, 160),
                         (240, 968, 220), (640, 972, 200)]:
        capsule(gx, gy, gx + gl, gy + 8, 3, (172, 112, 64), 0.55)


def shadow(cx, cy, rx, ry, a=0.28):
    ellipse(cx, cy, rx, ry, 0, (90, 52, 26), a)


def croissant():
    shadow(680, 732, 320, 34, 0.26)
    # segments along a shallow crescent arc, fat middle, tapered horns;
    # wider than tall and resting on the counter (y=712)
    segs = [
        # cx, cy, rx, ry, angle
        (432, 684, 68, 52, 0.8),
        (502, 640, 102, 82, 0.48),
        (592, 606, 128, 104, 0.24),
        (692, 592, 144, 116, 0.0),
        (792, 606, 128, 104, -0.24),
        (876, 644, 100, 80, -0.48),
        (936, 688, 62, 48, -0.8),
    ]
    # draw horns first, fat centre last so layers overlap like pastry
    order = [0, 6, 1, 5, 2, 4, 3]
    for idx in order:
        cx, cy, rx, ry, ang = segs[idx]
        outlined_ellipse(cx, cy, rx, ry, ang, GOLD, CRUST, 6)
        # baked gradient: darker base, golden top light
        ellipse(cx, cy + ry * 0.34, rx * 0.86, ry * 0.62, ang, GOLD_D, 0.55)
        ellipse(cx - rx * 0.18, cy - ry * 0.34, rx * 0.62, ry * 0.46, ang,
                GOLD_L, 0.85)
        ellipse(cx - rx * 0.30, cy - ry * 0.48, rx * 0.34, ry * 0.24, ang,
                (255, 226, 160), 0.9)
        # flaky score marks
        for f in (-0.42, 0.0, 0.42):
            arc(cx, cy, rx * (0.72 - abs(f) * 0.3), ry * 0.72,
                math.pi * (1.08 + f), math.pi * (1.42 + f), 4.5,
                CRUST, 0.55, rot=ang)
    # crease shadows between segments (short, so segments don't read
    # as separate balls)
    for (cx, cy, rx, ry, ang) in segs[1:-1]:
        arc(cx, cy, rx * 0.98, ry * 0.98, math.pi * 0.78, math.pi * 1.22,
            5, CRUST, 0.45, rot=ang)
    # long baked sheen sweeping across the whole pastry
    arc(692, 668, 280, 142, math.pi * 1.2, math.pi * 1.58, 10,
        (255, 228, 168), 0.18)
    # spiral tip detail on both horns
    for (cx, cy) in [(428, 692), (940, 696)]:
        arc(cx, cy, 30, 24, 0, math.pi * 1.7, 5, CRUST, 0.7)
        arc(cx, cy, 15, 11, 0, math.pi * 1.7, 4, CRUST, 0.7)
    # crumbs scattered under and trailing right
    crumbs = [(470, 748, 12), (560, 768, 9), (650, 754, 14), (760, 774, 10),
              (860, 752, 12), (940, 782, 9), (520, 728, 8), (720, 730, 8),
              (980, 734, 8), (610, 796, 8), (820, 804, 9)]
    for (cx, cy, r) in crumbs:
        outlined_ellipse(cx, cy, r, r * 0.72, 0.4, GOLD_L, CRUST, 3)
    # conquered-mountain flag planted on top, tilted by the drag
    capsule(706, 486, 748, 362, 6, (110, 74, 48))
    polygon([(748, 362), (836, 386), (752, 418)], RED)
    polygon([(748, 362), (836, 386), (786, 394), (750, 390)], (236, 96, 84))
    circle(706, 490, 16, GOLD_D)
    for (cx, cy, r) in [(682, 496, 9), (730, 498, 8), (706, 508, 7)]:
        circle(cx, cy, r, GOLD_L)


def rope_and_hamster():
    # skid marks + dust where tiny feet dig in
    for (y, x0, x1) in [(806, 250, 430), (838, 220, 400)]:
        capsule(x0, y, x1, y + 6, 7, (96, 58, 30), 0.45)
        capsule(x0, y, x1, y + 6, 3, (70, 40, 20), 0.5)
    shadow(272, 824, 150, 30, 0.3)
    for (cx, cy, r, a) in [(396, 800, 30, 0.5), (438, 782, 22, 0.42),
                           (366, 826, 24, 0.45), (472, 806, 16, 0.35)]:
        circle(cx, cy, r, (246, 226, 196), a)
    # taut rope: croissant horn -> over hamster shoulder (double strand,
    # dark underlay so it reads against both pastry and fur)
    for off in (-8, 8):
        polyline([(442, 656 + off), (376, 616 + off), (318, 588 + off)],
                 8, (110, 76, 40))
        polyline([(442, 656 + off), (376, 616 + off), (318, 588 + off)],
                 5, (196, 150, 96))
    # rope wrap around the horn
    arc(436, 676, 60, 50, math.pi * 0.7, math.pi * 1.75, 8, (150, 108, 62))
    arc(436, 676, 47, 39, math.pi * 0.7, math.pi * 1.75, 7, (196, 150, 96))
    # ---- hamster, leaning hard into the pull (facing left) ----
    # braced back legs first
    capsule(318, 732, 374, 798, 24, FUR_D)
    capsule(286, 746, 324, 808, 23, FUR)
    outlined_ellipse(390, 806, 36, 16, 0.15, PINK, INK, 4)
    outlined_ellipse(340, 818, 36, 16, 0.1, PINK, INK, 4)
    # tail puff
    outlined_ellipse(372, 692, 30, 28, 0, CREAM, INK, 4)
    # body, tilted forward
    outlined_ellipse(278, 686, 104, 92, -0.42, FUR, INK, 6)
    ellipse(252, 720, 44, 38, -0.42, FUR_L)
    ellipse(300, 622, 62, 40, -0.42, (250, 196, 128), 0.8)   # back highlight
    arc(278, 686, 96, 84, math.pi * 1.15, math.pi * 1.75, 9, FUR_D, 0.65,
        rot=-0.42)                                            # back stripe
    # harness: diagonal chest strap + belly strap, so it reads as gear
    polyline([(322, 592), (288, 672), (332, 750)], 14, TEAL)
    polyline([(322, 592), (288, 672), (332, 750)], 5, (84, 172, 172))
    circle(292, 674, 13, (240, 200, 90))                      # buckle
    circle(292, 674, 7, TEAL)
    # arms reaching up-back, gripping the rope
    capsule(258, 642, 346, 602, 17, FUR)
    capsule(240, 672, 324, 622, 16, FUR_D)
    # rope redrawn OVER the shoulder so the pull reads at a glance
    for off in (-8, 8):
        polyline([(446, 664 + off), (382, 628 + off), (330, 600 + off)],
                 8, (110, 76, 40))
        polyline([(446, 664 + off), (382, 628 + off), (330, 600 + off)],
                 5, (206, 160, 102))
    outlined_ellipse(350, 600, 19, 16, 0, PINK, INK, 4)
    outlined_ellipse(326, 620, 18, 15, 0, PINK, INK, 4)
    # head: big cheek pouch, straining face
    outlined_ellipse(196, 612, 88, 80, -0.15, FUR, INK, 6)
    ellipse(168, 648, 58, 46, -0.1, FUR_L)                    # cheek pouch
    ellipse(214, 566, 52, 34, -0.15, (250, 196, 128), 0.85)
    # ear
    outlined_ellipse(238, 540, 30, 32, 0.3, FUR_D, INK, 5)
    ellipse(238, 542, 17, 19, 0.3, PINK)
    # squeezed-shut eye (strained > shape) + angled brow
    polyline([(152, 598), (180, 612), (152, 628)], 7, INK)
    capsule(140, 566, 188, 582, 7, INK)
    # nose + grimacing mouth with buck teeth
    polygon([(112, 630), (134, 622), (134, 644)], PINK)
    arc(146, 656, 30, 20, math.pi * 0.05, math.pi * 0.95, 6, INK)
    rrect(128, 662, 34, 26, 6, (255, 255, 255))
    capsule(145, 664, 145, 686, 3, (200, 200, 200))
    capsule(128, 662, 162, 662, 4, INK)
    # whiskers swept back by effort
    for (y0, y1) in [(632, 618), (644, 642), (656, 664)]:
        capsule(122, y0, 62, y1, 3, (120, 84, 54), 0.8)
    circle(196, 664, 17, PINK, 0.55)                          # blush
    # sweat drops flying off
    for (cx, cy, r) in [(128, 520, 17), (196, 486, 14), (272, 500, 12),
                        (92, 578, 12)]:
        polygon([(cx, cy - r * 1.7), (cx - r * 0.8, cy + r * 0.5),
                 (cx + r * 0.8, cy + r * 0.5)], BLUE)
        circle(cx, cy + r * 0.35, r * 0.78, BLUE)
        circle(cx - r * 0.3, cy + r * 0.15, r * 0.28, (220, 244, 255))
    # motion lines: everything strains leftward
    for (x0, y, ln) in [(416, 448, 84), (448, 498, 62), (58, 452, 58)]:
        capsule(x0, y, x0 + ln, y, 6, (196, 140, 92), 0.65)
        capsule(x0 + 14, y + 26, x0 + ln - 8, y + 26, 5, (196, 140, 92), 0.45)


def props():
    # destination: a modest cheese wedge, far left foreground
    shadow(116, 926, 104, 22, 0.3)
    polygon([(22, 920), (214, 920), (214, 792)], (250, 200, 72))
    polygon([(22, 920), (214, 920), (214, 884), (64, 884)], (232, 172, 48))
    polyline([(22, 920), (214, 792), (214, 920), (22, 920)], 6, (186, 132, 36))
    for (cx, cy, r) in [(158, 886, 18), (108, 902, 13), (188, 840, 12)]:
        circle(cx, cy, r, (226, 166, 44))
        arc(cx, cy, r, r, math.pi, math.pi * 1.8, 4, (196, 140, 36))
    # mug at right foreground: ordinary size, croissant dwarfs it
    shadow(934, 928, 82, 20, 0.3)
    arc(986, 862, 34, 40, -math.pi * 0.45, math.pi * 0.45, 11, TEAL)
    rrect(862, 796, 116, 124, 18, TEAL)
    rrect(862, 796, 116, 30, 14, (84, 172, 172))
    ellipse(920, 812, 48, 13, 0, (110, 66, 38))               # coffee
    ellipse(906, 808, 22, 6, 0, (150, 96, 58))
    circle(920, 872, 24, CREAM, 0.9)                          # plain dot motif
    circle(920, 872, 13, (250, 200, 110))
    # soft steam puffs (blobs, deliberately not letter-like curls)
    for (cx, cy, r) in [(902, 768, 13), (916, 744, 10), (942, 762, 11),
                        (950, 740, 8)]:
        circle(cx, cy, r, (255, 255, 255), 0.45)
    # a few heroic crumbs near the hamster's feet
    for (cx, cy, r) in [(452, 864, 10), (512, 846, 8), (428, 900, 8)]:
        outlined_ellipse(cx, cy, r, r * 0.72, 0.4, GOLD_L, CRUST, 3)
    # warm vignette
    for i in range(26):
        a = 0.012 * (26 - i)
        capsule(0, i * 2, 1024, i * 2, 2, (120, 70, 30), a)
        capsule(0, 1024 - i * 2, 1024, 1024 - i * 2, 2, (120, 70, 30), a)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * 3072:(y + 1) * 3072] for y in range(1024))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def main():
    kitchen()
    croissant()
    rope_and_hamster()
    props()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    write_png(out, downsample())


if __name__ == "__main__":
    main()
