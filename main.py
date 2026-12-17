# SPDX-License-Identifier: MIT
"""Ta-Da Loaf: a tiny flour-dusted kitchen robot proudly hoisting a
hilariously lopsided sourdough loaf bigger than itself.

Pure-stdlib procedural illustration. Renders at 2x supersampling with a
small scanline rasterizer, box-downsamples to 1024x1024, and writes a
deterministic PNG to /output/entry.png.
"""
import math
import os
import random
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS

# ---------------------------------------------------------------- canvas
rows = [bytearray(W * 3) for _ in range(H)]


def _span(y, x0, x1, col):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if x1 <= x0:
        return
    rows[y][x0 * 3:x1 * 3] = bytes(col) * (x1 - x0)


def _span_alpha(y, x0, x1, col, a):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if x1 <= x0:
        return
    r, g, b = col
    ia = 1.0 - a
    row = rows[y]
    for x in range(x0, x1):
        i = x * 3
        row[i] = int(row[i] * ia + r * a)
        row[i + 1] = int(row[i + 1] * ia + g * a)
        row[i + 2] = int(row[i + 2] * ia + b * a)


def S(v):
    return v * SS


def poly(pts, col, alpha=None):
    """Scanline polygon fill. pts in 1024-space."""
    p = [(S(x), S(y)) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            if alpha is None:
                _span(y, xs[i], xs[i + 1], col)
            else:
                _span_alpha(y, xs[i], xs[i + 1], col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=None, rot=0.0):
    if rot:
        pts = []
        for i in range(72):
            t = 2 * math.pi * i / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                        cy + ex * math.sin(rot) + ey * math.cos(rot)))
        poly(pts, col, alpha)
        return
    y0, y1 = int(S(cy - ry)), int(S(cy + ry))
    for y in range(y0, y1 + 1):
        dy = ((y + 0.5) / SS - cy) / ry
        if abs(dy) >= 1:
            continue
        dx = rx * math.sqrt(1 - dy * dy)
        if alpha is None:
            _span(y, S(cx - dx), S(cx + dx), col)
        else:
            _span_alpha(y, S(cx - dx), S(cx + dx), col, alpha)


def circle(cx, cy, r, col, alpha=None):
    ellipse(cx, cy, r, r, col, alpha)


def rect(x0, y0, x1, y1, col, alpha=None):
    poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], col, alpha)


def rrect(x0, y0, x1, y1, r, col, alpha=None):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(9):
            t = math.radians(a0 + 90 * i / 8)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    poly(pts, col, alpha)


def capsule(x0, y0, x1, y1, r, col, alpha=None):
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * r, dx / ln * r
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], col, alpha)
    circle(x0, y0, r, col, alpha)
    circle(x1, y1, r, col, alpha)


def bez(p0, p1, p2, p3, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def stroke(pts, r, col, alpha=None):
    for a, b in zip(pts, pts[1:]):
        capsule(a[0], a[1], b[0], b[1], r, col, alpha)


def shape_from_beziers(segs, col, alpha=None):
    pts = []
    for s in segs:
        pts.extend(bez(*s)[:-1])
    poly(pts, col, alpha)
    return pts


def lerp(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


# ---------------------------------------------------------------- palette
CREAM = (253, 238, 214)
WALL_TOP = (246, 196, 150)
WALL_BOT = (252, 228, 196)
GLOW = (255, 243, 205)
WOOD = (176, 116, 66)
WOOD_D = (140, 86, 46)
WOOD_L = (205, 150, 92)
METAL = (168, 205, 214)
METAL_L = (216, 240, 244)
METAL_D = (110, 156, 170)
FACE = (38, 62, 78)
EYE = (140, 240, 235)
RED = (214, 74, 62)
RED_D = (176, 52, 44)
APRON = (255, 250, 238)
CRUST = (196, 116, 44)
CRUST_L = (232, 160, 76)
CRUST_D = (150, 80, 30)
CRUMB = (250, 222, 168)
FLOUR = (255, 252, 246)
INK = (74, 48, 36)

rng = random.Random(20261217)


def speckles(cx, cy, rx, ry, n, rmin, rmax, col=FLOUR, alpha=0.85):
    for _ in range(n):
        t = rng.uniform(0, 2 * math.pi)
        d = math.sqrt(rng.uniform(0, 1))
        x, y = cx + rx * d * math.cos(t), cy + ry * d * math.sin(t)
        r = rng.uniform(rmin, rmax)
        ellipse(x, y, r, r * 0.7, col, alpha)


# ---------------------------------------------------------------- scene
def background():
    for y in range(H):
        t = y / H
        col = lerp(WALL_TOP, WALL_BOT, min(1.0, t * 1.25))
        rows[y][:] = bytes(col) * W
    # warm halo behind the hero (solid concentric steps, soft enough at 2x)
    for i in range(26, 0, -1):
        t = i / 26
        col = lerp(GLOW, (248, 216, 178), t)
        ellipse(512, 470, 140 + 17 * i, 132 + 16 * i, col)
    # arched window, upper left
    arch = [(86, 470), (86, 240)] + bez((86, 240), (86, 110), (150, 70), (212, 70))[1:] \
        + bez((212, 70), (274, 70), (338, 110), (338, 240))[1:] + [(338, 470)]
    poly(arch, (255, 244, 214))
    inner = [(108, 470), (108, 248)] + bez((108, 248), (108, 132), (158, 94), (212, 94))[1:] \
        + bez((212, 94), (266, 94), (316, 132), (316, 248))[1:] + [(316, 470)]
    poly(inner, (255, 226, 168))
    circle(262, 180, 42, (255, 246, 205))
    capsule(212, 96, 212, 470, 7, (196, 140, 96))
    capsule(110, 300, 314, 300, 7, (196, 140, 96))
    rect(72, 462, 352, 488, WOOD_L)
    rect(72, 482, 352, 490, WOOD_D)
    # shelf with jars, upper right (muted, stays in the back)
    rect(700, 300, 962, 318, WOOD)
    rect(700, 312, 962, 318, WOOD_D)
    for jx, jw, jh, jc in ((724, 58, 86, (222, 168, 110)),
                           (800, 48, 64, (196, 150, 104)),
                           (866, 66, 96, (230, 182, 122))):
        rrect(jx, 300 - jh, jx + jw, 300, 12, jc)
        rrect(jx + 6, 300 - jh - 14, jx + jw - 6, 300 - jh + 4, 6, WOOD_D)
        ellipse(jx + jw / 2, 300 - jh / 2, jw * 0.3, jh * 0.26, (255, 240, 210), 0.5)


def counter():
    # tabletop the tiny robot stands on
    rect(0, 806, 1024, 1024, WOOD)
    rect(0, 806, 1024, 838, WOOD_L)
    rect(0, 834, 1024, 842, WOOD_D)
    for x in (128, 384, 640, 896):
        rect(x, 842, x + 6, 1024, WOOD_D)
    for i in range(26):  # grain streaks
        gx = rng.uniform(10, 990)
        gy = rng.uniform(856, 1006)
        capsule(gx, gy, gx + rng.uniform(40, 130), gy, 2.2, (158, 100, 56), 0.55)
    # cabinet doors + knobs on the counter front
    for dx in (70, 330, 590):
        rrect(dx, 876, dx + 220, 990, 14, (164, 104, 58))
        rrect(dx + 16, 892, dx + 204, 974, 10, (176, 116, 66))
        circle(dx + 196, 933, 9, (120, 72, 40))
    # checked towel hanging at the right
    poly([(884, 842), (952, 842), (946, 962), (890, 962)], (250, 244, 230))
    for tx in (900, 918, 936):
        capsule(tx, 848, tx - 3, 956, 4, (226, 150, 130), 0.8)
    capsule(886, 892, 950, 892, 4, (226, 150, 130), 0.8)
    capsule(888, 932, 948, 932, 4, (226, 150, 130), 0.8)
    rect(880, 838, 956, 850, WOOD_D)
    # soft contact shadow under hero
    ellipse(478, 838, 250, 30, (120, 72, 40), 0.35)
    ellipse(478, 834, 180, 22, (110, 64, 36), 0.30)


def flour_sack():
    # right prop: sack with a wheat stalk, small and clear
    ellipse(842, 838, 104, 18, (120, 72, 40), 0.35)
    shape_from_beziers([
        ((772, 838), (758, 760), (776, 706), (806, 688)),
        ((806, 688), (824, 672), (862, 672), (880, 688)),
        ((880, 688), (910, 706), (926, 762), (912, 838)),
        ((912, 838), (868, 852), (816, 852), (772, 838)),
    ], (238, 220, 188))
    shape_from_beziers([
        ((806, 688), (824, 672), (862, 672), (880, 688)),
        ((880, 688), (872, 706), (814, 706), (806, 688)),
    ], FLOUR)
    ellipse(843, 690, 34, 12, (255, 255, 252))
    # label heart
    shape_from_beziers([
        ((843, 792), (812, 762), (818, 728), (843, 744)),
        ((843, 744), (868, 728), (874, 762), (843, 792)),
    ], RED)
    # folded cuff + a scoop resting in the flour
    rrect(788, 676, 898, 706, 14, (228, 206, 172))
    ellipse(843, 682, 40, 13, (255, 255, 252))
    capsule(872, 678, 906, 646, 7, WOOD_D)
    ellipse(866, 682, 20, 11, (206, 160, 104))
    speckles(842, 760, 62, 66, 26, 2, 5, FLOUR, 0.7)


def rolling_pin():
    ellipse(168, 846, 128, 15, (120, 72, 40), 0.30)
    capsule(92, 826, 122, 826, 10, (196, 140, 90))
    capsule(230, 826, 262, 826, 10, (196, 140, 90))
    rrect(118, 802, 236, 850, 22, (222, 172, 112))
    rrect(118, 802, 236, 820, 16, (240, 198, 140))
    speckles(168, 826, 56, 16, 18, 2, 5, FLOUR, 0.8)


def loaf():
    """The comic star: huge, lopsided, drooping tip, held overhead.
    Tall proud bulge on the left; the right end sags like it is melting."""
    body = shape_from_beziers([
        ((246, 300), (230, 190), (310, 104), (440, 94)),    # left flank up
        ((440, 94), (540, 88), (620, 118), (694, 176)),     # crown
        ((694, 176), (796, 232), (852, 316), (838, 392)),   # drooping tip
        ((838, 392), (826, 438), (758, 446), (690, 420)),   # tip underside
        ((690, 420), (566, 428), (424, 426), (340, 398)),   # belly
        ((340, 398), (282, 382), (252, 348), (246, 300)),
    ], CRUST)
    # shaded underside (thin, so it never swallows the hat)
    shape_from_beziers([
        ((340, 398), (424, 426), (566, 424), (688, 398)),
        ((690, 420), (758, 446), (826, 438), (838, 392)),
        ((838, 392), (800, 466), (640, 464), (492, 456)),
        ((492, 456), (398, 452), (348, 432), (340, 398)),
    ], CRUST_D)
    # golden crown light
    shape_from_beziers([
        ((294, 232), (310, 150), (388, 112), (484, 108)),
        ((484, 108), (576, 106), (648, 140), (696, 186)),
        ((696, 186), (602, 158), (468, 152), (390, 174)),
        ((390, 174), (334, 190), (302, 210), (294, 232)),
    ], CRUST_L)
    # the proud "ear": a scored flap peeling up on the tall side
    shape_from_beziers([
        ((344, 172), (400, 104), (490, 82), (566, 102)),
        ((566, 102), (500, 132), (428, 160), (384, 196)),
        ((384, 196), (364, 192), (348, 186), (344, 172)),
    ], (240, 178, 96))
    shape_from_beziers([
        ((384, 196), (428, 160), (500, 132), (566, 102)),
        ((566, 102), (518, 160), (450, 196), (400, 208)),
        ((400, 208), (388, 204), (382, 202), (384, 196)),
    ], CRUMB)
    # score slashes down the drooping snout (thin, angled with the sag)
    for sx, sy, ln in ((606, 208, 70), (682, 254, 62), (744, 310, 48)):
        stroke(bez((sx, sy), (sx + ln * 0.4, sy - 12),
                   (sx + ln * 0.8, sy - 2), (sx + ln, sy + 16)), 6, CRUMB)
        stroke(bez((sx, sy + 7), (sx + ln * 0.4, sy - 4),
                   (sx + ln * 0.8, sy + 6), (sx + ln, sy + 23)), 3, CRUST_D)
    speckles(520, 246, 240, 104, 90, 2, 6, CRUST_D, 0.35)
    speckles(466, 152, 190, 48, 70, 2, 7, FLOUR, 0.75)
    speckles(728, 300, 80, 44, 26, 2, 5, FLOUR, 0.6)
    # a drip of dough escaping the tip: the "trying" tell
    shape_from_beziers([
        ((802, 424), (820, 424), (826, 456), (816, 478)),
        ((816, 478), (808, 494), (794, 486), (794, 468)),
        ((794, 468), (794, 444), (796, 430), (802, 424)),
    ], CRUMB)
    circle(806, 506, 9, CRUMB)
    circle(752, 500, 6, CRUMB)
    # steam: soft drifting puffs above the crust
    for sx, sy in ((398, 62), (556, 52), (700, 104)):
        for dx, dy, r, a in ((0, 0, 14, 0.38), (12, -20, 11, 0.3),
                             (-7, -38, 8, 0.22), (7, -54, 6, 0.16)):
            circle(sx + dx, sy + dy, r, (255, 255, 255), a)
    for sx, sy, r in ((196, 190, 20), (880, 220, 16), (800, 96, 13), (262, 70, 12)):
        poly([(sx, sy - r), (sx + r * 0.28, sy - r * 0.28), (sx + r, sy),
              (sx + r * 0.28, sy + r * 0.28), (sx, sy + r),
              (sx - r * 0.28, sy + r * 0.28), (sx - r, sy),
              (sx - r * 0.28, sy - r * 0.28)], (255, 196, 64))


def robot():
    cx = 472
    # ---- legs & boots (one foot slipping in flour) ----
    capsule(cx - 52, 764, cx - 64, 796, 21, METAL_D)
    capsule(cx + 54, 764, cx + 92, 792, 21, METAL_D)
    # planted boot
    shape_from_beziers([
        ((cx - 98, 812), (cx - 100, 792), (cx - 78, 780), (cx - 52, 784)),
        ((cx - 52, 784), (cx - 30, 788), (cx - 24, 800), (cx - 26, 812)),
        ((cx - 26, 812), (cx - 60, 820), (cx - 92, 820), (cx - 98, 812)),
    ], RED_D)
    # slipping boot, toe up
    shape_from_beziers([
        ((cx + 74, 818), (cx + 78, 794), (cx + 104, 778), (cx + 130, 786)),
        ((cx + 130, 786), (cx + 154, 794), (cx + 156, 808), (cx + 140, 816)),
        ((cx + 140, 816), (cx + 108, 824), (cx + 80, 826), (cx + 74, 818)),
    ], RED)
    # flour puddle + skid marks under slipping foot
    ellipse(cx + 168, 836, 74, 12, FLOUR, 0.65)
    ellipse(cx + 104, 832, 48, 9, FLOUR, 0.65)
    ellipse(cx + 220, 830, 34, 8, FLOUR, 0.7)
    for i in range(3):
        capsule(cx + 118 + i * 8, 826 + i * 6, cx + 196 + i * 10, 830 + i * 6,
                3, (226, 204, 172), 0.8)
    speckles(cx + 130, 828, 90, 12, 30, 2, 5, FLOUR, 0.95)

    # ---- arms raised, straining under the loaf ----
    # left arm (viewer left): shoulder to hand under loaf belly
    capsule(cx - 92, 676, cx - 150, 560, 24, METAL_D)
    capsule(cx - 150, 560, cx - 124, 424, 22, METAL)
    # right arm reaching higher to the drooping side
    capsule(cx + 92, 676, cx + 168, 566, 24, METAL_D)
    capsule(cx + 168, 566, cx + 204, 414, 22, METAL)
    # elbow rivets
    circle(cx - 150, 560, 13, METAL_L)
    circle(cx + 168, 566, 13, METAL_L)
    # ---- body: little rounded barrel ----
    shape_from_beziers([
        ((cx - 104, 668), (cx - 112, 740), (cx - 88, 792), (cx - 40, 802)),
        ((cx - 40, 802), (cx + 40, 810), (cx + 88, 792), (cx + 104, 740)),
        ((cx + 104, 740), (cx + 112, 668), (cx + 70, 632), (cx, 630)),
        ((cx, 630), (cx - 70, 632), (cx - 104, 668), (cx - 104, 668)),
    ], METAL)
    shape_from_beziers([  # side shade
        ((cx + 104, 740), (cx + 112, 668), (cx + 70, 632), (cx + 30, 630)),
        ((cx + 30, 630), (cx + 66, 700), (cx + 66, 762), (cx + 40, 802)),
        ((cx + 40, 802), (cx + 88, 792), (cx + 104, 740), (cx + 104, 740)),
    ], METAL_D)
    # apron
    shape_from_beziers([
        ((cx - 70, 668), (cx + 70, 668), (cx + 80, 742), (cx + 62, 796)),
        ((cx + 62, 796), (cx, 806), (cx - 62, 796), (cx - 80, 742)),
        ((cx - 80, 742), (cx - 76, 700), (cx - 70, 668), (cx - 70, 668)),
    ], APRON)
    # apron pocket with a tiny wheat sprig + heart stitch
    rrect(cx - 34, 736, cx + 34, 788, 12, (250, 240, 218))
    stroke([(cx - 34, 748), (cx + 34, 748)], 3, (226, 204, 172))
    shape_from_beziers([
        ((cx, 782), (cx - 20, 762), (cx - 14, 744), (cx, 754)),
        ((cx, 754), (cx + 14, 744), (cx + 20, 762), (cx, 782)),
    ], RED)
    speckles(cx, 726, 66, 58, 46, 2, 6, FLOUR, 0.9)
    # neckerchief
    poly([(cx - 48, 632), (cx + 48, 632), (cx, 682)], RED)
    poly([(cx - 48, 632), (cx, 682), (cx - 12, 632)], RED_D)
    circle(cx, 638, 13, RED_D)

    # ---- head: big, round, earnest ----
    hy = 522
    ellipse(cx, hy, 138, 122, METAL)
    ellipse(cx + 52, hy + 30, 92, 92, METAL_D, 0.45)
    ellipse(cx - 46, hy - 52, 76, 52, METAL_L, 0.8)
    # ear caps / antenna
    circle(cx - 138, hy + 6, 26, RED)
    circle(cx - 138, hy + 6, 13, (255, 190, 170))
    circle(cx + 138, hy + 6, 26, RED)
    circle(cx + 138, hy + 6, 13, (255, 190, 170))
    capsule(cx + 96, hy - 104, cx + 128, hy - 150, 6, METAL_D)
    circle(cx + 132, hy - 156, 13, (255, 196, 64))
    # face screen
    ellipse(cx, hy + 8, 108, 94, FACE)
    ellipse(cx - 34, hy - 34, 58, 34, (84, 122, 140), 0.55)
    # eyes: huge, glossy, gazing UP at the loaf in pride
    for ex in (cx - 46, cx + 46):
        ellipse(ex, hy - 6, 27, 34, (255, 255, 255))
        ellipse(ex + 4, hy - 18, 17, 22, (24, 44, 58))
        circle(ex + 10, hy - 30, 7, (255, 255, 255))
        circle(ex - 4, hy - 8, 3.5, EYE)
    # raised proud brows
    stroke(bez((cx - 76, hy - 52), (cx - 52, hy - 68), (cx - 26, hy - 66),
               (cx - 14, hy - 52)), 5, (255, 255, 255))
    stroke(bez((cx + 14, hy - 52), (cx + 26, hy - 66), (cx + 52, hy - 68),
               (cx + 76, hy - 52)), 5, (255, 255, 255))
    # open delighted smile with tongue
    shape_from_beziers([
        ((cx - 42, hy + 34), (cx - 20, hy + 74), (cx + 20, hy + 74), (cx + 42, hy + 34)),
        ((cx + 42, hy + 34), (cx + 14, hy + 48), (cx - 14, hy + 48), (cx - 42, hy + 34)),
    ], (120, 40, 44))
    ellipse(cx, hy + 58, 22, 12, (244, 130, 130))
    # rosy cheeks + flour handprint smudge on one cheek
    ellipse(cx - 82, hy + 36, 24, 15, (248, 140, 128), 0.75)
    ellipse(cx + 82, hy + 36, 24, 15, (248, 140, 128), 0.75)
    speckles(cx - 82, hy + 30, 22, 14, 16, 2, 5, FLOUR, 0.9)
    speckles(cx, hy - 84, 104, 30, 40, 2, 6, FLOUR, 0.85)
    speckles(cx - 110, hy + 60, 30, 44, 22, 2, 5, FLOUR, 0.8)

    # ---- chef hat, flopped sideways off the head by the effort ----
    # puffy top cascading down the left side
    for px, py, pr in ((cx - 132, hy - 104, 42), (cx - 166, hy - 62, 38),
                       (cx - 170, hy - 14, 32), (cx - 86, hy - 128, 44),
                       (cx - 32, hy - 132, 38)):
        circle(px, py, pr, (255, 253, 248))
    for px, py, pr in ((cx - 128, hy - 96, 44), (cx - 84, hy - 122, 46)):
        ellipse(px + 12, py + 18, pr * 0.7, pr * 0.52, (240, 228, 208), 0.7)
    # tilted band across the top-left of the head
    poly([(cx - 128, hy - 70), (cx + 58, hy - 120), (cx + 72, hy - 94),
          (cx - 110, hy - 42)], APRON)
    stroke([(cx - 110, hy - 42), (cx + 72, hy - 94)], 5, (232, 214, 188))
    speckles(cx - 96, hy - 92, 84, 40, 30, 2, 6, (244, 230, 206), 0.9)
    # one brave sweat drop of effort
    shape_from_beziers([
        ((cx + 168, hy - 92), (cx + 184, hy - 64), (cx + 182, hy - 42), (cx + 168, hy - 38)),
        ((cx + 168, hy - 38), (cx + 154, hy - 42), (cx + 152, hy - 64), (cx + 168, hy - 92)),
    ], (140, 214, 240))
    circle(cx + 162, hy - 56, 4, (255, 255, 255))


def mitts():
    """Red oven mitts ON TOP of the crust edge: the grip must read."""
    cx = 472
    for hx, hy, flip in ((cx - 124, 402, -1), (cx + 204, 392, 1)):
        ellipse(hx, hy, 36, 32, RED)
        ellipse(hx + flip * 28, hy + 14, 16, 13, RED_D)   # thumb
        for f in range(3):                                  # finger bumps
            circle(hx + flip * (6 + f * 15), hy - 26 + f * 4, 11, RED)
        stroke(bez((hx - 24, hy - 12), (hx, hy - 24), (hx + 24, hy - 12),
                   (hx + 26, hy + 6)), 5, (255, 220, 200), 0.85)
        speckles(hx, hy, 28, 24, 16, 2, 5, FLOUR, 0.85)



def airborne_flour():
    for _ in range(120):
        x = rng.gauss(512, 250)
        y = rng.gauss(500, 240)
        if 0 < x < 1024 and 0 < y < 800:
            r = rng.uniform(1.6, 4.6)
            ellipse(x, y, r, r * 0.75, FLOUR, rng.uniform(0.35, 0.8))
    # two soft puffs near the mitts
    for px, py in ((292, 478), (714, 470)):
        for dx, dy, r in ((-20, 5, 15), (0, -6, 19), (21, 6, 14)):
            circle(px + dx, py + dy, r, FLOUR, 0.42)


def vignette():
    for i in range(10):
        a = 0.028 * (10 - i)
        # frame bands
        rect(0, i * 7, 1024, i * 7 + 7, (120, 70, 44), a)
        rect(0, 1024 - i * 7 - 7, 1024, 1024 - i * 7, (120, 70, 44), a)
        rect(i * 7, 0, i * 7 + 7, 1024, (120, 70, 44), a)
        rect(1024 - i * 7 - 7, 0, 1024 - i * 7, 1024, (120, 70, 44), a)


def render():
    background()
    counter()
    rolling_pin()
    flour_sack()
    robot()          # arms/mitts first pass under loaf? loaf drawn after
    loaf()
    mitts()          # mitts over the crust = gripping read
    airborne_flour()
    vignette()


def downsample():
    out = []
    for y in range(1024):
        r0, r1 = rows[2 * y], rows[2 * y + 1]
        line = bytearray(1024 * 3)
        for x in range(1024):
            i, j = 6 * x, 3 * x
            line[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3] + 2) >> 2
            line[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4] + 2) >> 2
            line[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5] + 2) >> 2
        out.append(bytes(line))
    return out


def write_png(path, lines):
    raw = b"".join(b"\x00" + ln for ln in lines)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    render()
    lines = downsample()
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = os.path.join(os.getcwd(), "output")
        os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, lines)
    print(f"wrote {path} 1024x1024 {size} bytes")


if __name__ == "__main__":
    main()
