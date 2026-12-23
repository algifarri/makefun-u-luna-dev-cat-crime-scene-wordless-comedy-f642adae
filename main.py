# SPDX-License-Identifier: MIT
"""Cat Crime Scene: Wordless Comedy.

Deterministic, stdlib-only illustration. A proud orange cat sits with its
chin lifted and eyes rolled skyward beside an overturned flowerpot, while
a trail of muddy pawprints leads straight from the spilled soil to its
one still-raised, soil-caked paw. No words anywhere: the pawprints tell
the story the cat is pretending not to know.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersampling factor for anti-aliased edges
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)


def C(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (0, 2, 4))


# palette
CREAM = C("f6ead2"); WALL = C("f3e3c2"); WALL_D = C("e8d3ac")
TEAL = C("2e7d74"); TEAL_D = C("25665f")
FLOOR = C("b07a4a"); FLOOR_D = C("96633a"); PLANK = C("8a5732")
RUG = C("b8433a"); RUG_D = C("9c352f"); RUG_RING = C("e0a458")
ORANGE = C("f09a3e"); ORANGE_D = C("d97e28"); STRIPE = C("c96a1e")
CAT_CREAM = C("fff1dc"); PINK = C("f2a0a8"); NOSE = C("d96a76")
INK = C("33302b"); WHITE = C("ffffff")
TERRA = C("c45f3d"); TERRA_D = C("a34c2f"); TERRA_L = C("d97a52")
SOIL = C("5b4030"); SOIL_D = C("46301f"); SOIL_L = C("75563f")
LEAF = C("4d9a4d"); LEAF_D = C("3a7d3c"); LEAF_L = C("67b563")
FLOWER = C("e84f6a"); FLOWER_C = C("f7c948")
YELLOW = C("f7c948"); SHADOW = C("000000")


def _span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    r, g, b = col
    base = (y * SW + x0) * 3
    if alpha == 255:
        buf[base:base + (x1 - x0 + 1) * 3] = bytes((r, g, b)) * (x1 - x0 + 1)
    else:
        a = alpha / 255.0; ia = 1.0 - a
        for x in range(x0, x1 + 1):
            i = (y * SW + x) * 3
            buf[i] = int(buf[i] * ia + r * a)
            buf[i + 1] = int(buf[i + 1] * ia + g * a)
            buf[i + 2] = int(buf[i + 2] * ia + b * a)


def rect(x0, y0, x1, y1, col, alpha=255):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, x0 * SS, x1 * SS, col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255, rot=0.0):
    if rot == 0.0:
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            dy = (yy / SS - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            _span(yy, (cx - dx) * SS, (cx + dx) * SS, col, alpha)
    else:
        cr, sr = math.cos(rot), math.sin(rot)
        R = max(rx, ry)
        for yy in range(int((cy - R) * SS), int((cy + R) * SS) + 1):
            for xx in range(int((cx - R) * SS), int((cx + R) * SS) + 1):
                px, py = xx / SS - cx, yy / SS - cy
                u = (px * cr + py * sr) / rx
                v = (-px * sr + py * cr) / ry
                if u * u + v * v <= 1:
                    _span(yy, xx, xx, col, alpha)


def circle(cx, cy, r, col, alpha=255):
    ellipse(cx, cy, r, r, col, alpha)


def poly(pts, col, alpha=255):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(yy, nodes[i] * SS, nodes[i + 1] * SS, col, alpha)


def line(x1, y1, x2, y2, w, col, alpha=255):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, alpha)


def bez(p0, p1, p2, p3, w, col, alpha=255, taper=1.0):
    steps = 90
    for i in range(steps + 1):
        t = i / steps; u = 1 - t
        x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
        circle(x, y, (w / 2) * (1 - (1 - taper) * t), col, alpha)


def outline_ellipse(cx, cy, rx, ry, w, col, a0=0.0, a1=2 * math.pi, alpha=255):
    steps = 420
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t), w / 2, col, alpha)


def leaf(cx, cy, length, width, ang, col):
    pts = []
    for i in range(21):
        t = i / 20
        wdt = width * math.sin(math.pi * t)
        pts.append((cx + math.cos(ang) * length * (t - 0.5) - math.sin(ang) * wdt,
                    cy + math.sin(ang) * length * (t - 0.5) + math.cos(ang) * wdt))
    for i in range(20, -1, -1):
        t = i / 20
        wdt = width * math.sin(math.pi * t)
        pts.append((cx + math.cos(ang) * length * (t - 0.5) + math.sin(ang) * wdt,
                    cy + math.sin(ang) * length * (t - 0.5) - math.cos(ang) * wdt))
    poly(pts, col)


def pawprint(cx, cy, s, ang, col, alpha=200):
    ellipse(cx, cy, 13 * s, 10 * s, col, alpha, rot=ang)
    for da, dist in ((-0.65, 17), (-0.22, 20), (0.22, 20), (0.65, 17)):
        a = ang - math.pi / 2 + da
        ellipse(cx + math.cos(a) * dist * s, cy + math.sin(a) * dist * s,
                5.2 * s, 6.5 * s, col, alpha, rot=a)


def draw():
    # ---- room: cream wall, teal wainscot, wooden floor ----
    rect(0, 0, W, 660, WALL)
    rect(0, 560, W, 660, TEAL)
    rect(0, 552, W, 564, TEAL_D)
    for x in range(60, W, 128):
        rect(x, 584, x + 76, 640, TEAL_D)
        rect(x + 6, 590, x + 70, 634, TEAL)
    rect(0, 660, W, H, FLOOR)
    for i, y in enumerate(range(660, H, 58)):
        rect(0, y, W, y + 4, PLANK)
        for x in range((i * 173) % 340, W, 340):
            rect(x, y, x + 4, y + 58, PLANK)
    rect(0, 654, W, 664, FLOOR_D)

    # crooked picture frame on the wall (collateral damage)
    cx, cy, ang = 812, 196, 0.14
    cr, sr = math.cos(ang), math.sin(ang)
    def rotp(x, y):
        return (cx + x * cr - y * sr, cy + x * sr + y * cr)
    poly([rotp(-118, -88), rotp(118, -88), rotp(118, 88), rotp(-118, 88)], C("8a5a34"))
    poly([rotp(-100, -70), rotp(100, -70), rotp(100, 70), rotp(-100, 70)], C("cfe4e2"))
    # tiny landscape in frame: sun + hills + a very small, very innocent cat silhouette
    sx, sy = rotp(52, -34); circle(sx, sy, 20, FLOWER_C)
    poly([rotp(-100, 70), rotp(-40, 6), rotp(20, 70)], LEAF)
    poly([rotp(-6, 70), rotp(56, 16), rotp(100, 70)], LEAF_D)
    kx, ky = rotp(-52, 44)
    ellipse(kx, ky, 15, 12, INK); circle(kx + 11, ky - 13, 9, INK)
    poly([(kx + 4, ky - 19), (kx + 8, ky - 29), (kx + 12, ky - 19)], INK)
    poly([(kx + 13, ky - 19), (kx + 18, ky - 29), (kx + 21, ky - 18)], INK)

    # window light patch
    poly([(70, 660), (330, 660), (470, 1024), (120, 1024)], WHITE, alpha=26)

    # ---- rug ----
    ellipse(512, 884, 452, 118, RUG_D)
    ellipse(512, 876, 452, 118, RUG)
    outline_ellipse(512, 876, 408, 98, 7, RUG_RING)
    outline_ellipse(512, 876, 356, 80, 4, RUG_RING)

    # soft shadows
    ellipse(372, 906, 215, 40, SHADOW, alpha=52)
    ellipse(748, 892, 205, 38, SHADOW, alpha=52)

    # ================= THE MESS (right) =================
    # spilled soil fan spreading left toward the cat
    poly([(700, 812), (560, 884), (600, 924), (760, 930), (884, 900), (880, 830)], SOIL)
    ellipse(742, 872, 168, 52, SOIL)
    ellipse(640, 896, 96, 30, SOIL)
    ellipse(820, 846, 92, 34, SOIL_D)
    for (x, y, r, col) in [(612, 884, 13, SOIL_D), (668, 908, 16, SOIL_L), (726, 884, 12, SOIL_D),
                           (788, 902, 15, SOIL_L), (848, 878, 11, SOIL_D), (584, 902, 9, SOIL_L),
                           (700, 852, 10, SOIL_L), (902, 902, 9, SOIL), (540, 922, 8, SOIL),
                           (880, 928, 10, SOIL_D), (640, 856, 8, SOIL_D)]:
        circle(x, y, r, col)
    # stray soil dots flung wide
    for (x, y, r) in [(505, 938, 6), (930, 846, 6), (952, 910, 5), (560, 838, 5), (918, 788, 5)]:
        circle(x, y, r, SOIL, alpha=220)

    # plant sprawled out of the pot mouth, stems bent, flower face-down
    bez((726, 776), (640, 730), (566, 748), (520, 806), 11, LEAF_D, taper=0.45)
    bez((730, 790), (660, 792), (600, 828), (566, 878), 10, LEAF_D, taper=0.45)
    bez((734, 762), (680, 694), (620, 676), (566, 700), 10, LEAF_D, taper=0.45)
    leaf(548, 796, 92, 26, 2.65, LEAF); leaf(596, 742, 84, 24, 2.2, LEAF_L)
    leaf(590, 862, 88, 25, 2.95, LEAF_D); leaf(640, 812, 76, 22, 2.5, LEAF)
    leaf(576, 692, 82, 23, 2.85, LEAF_L); leaf(650, 706, 70, 20, 2.35, LEAF)
    leaf(700, 760, 66, 19, 2.7, LEAF_L)
    # face-down flower: petals splayed on the floor
    for a in range(6):
        ang = a * math.pi / 3 + 0.4
        ellipse(578 + 30 * math.cos(ang), 812 + 17 * math.sin(ang), 27, 15, FLOWER, rot=ang)
    ellipse(578, 812, 17, 12, FLOWER_C)
    # one brave upright leaf still in the pot
    bez((748, 752), (742, 690), (764, 650), (800, 626), 10, LEAF_D, taper=0.5)
    leaf(806, 618, 84, 24, -0.7, LEAF_L)

    # overturned terracotta pot on its side, mouth facing the cat
    poly([(724, 726), (884, 758), (872, 862), (716, 838)], TERRA)          # body
    poly([(724, 726), (884, 758), (878, 800), (720, 778)], TERRA_L)        # lit top
    poly([(716, 838), (872, 862), (868, 836), (718, 812)], TERRA_D)        # shaded base
    ellipse(884, 810, 26, 54, TERRA_D)                                      # pot bottom
    ellipse(884, 810, 15, 38, TERRA)
    # rim ring at the mouth
    ellipse(722, 782, 34, 66, TERRA_L)
    ellipse(722, 782, 24, 54, TERRA_D)
    ellipse(720, 782, 17, 45, SOIL_D)                                       # dark soil inside
    circle(712, 752, 9, SOIL_L); circle(726, 806, 8, SOIL_L); circle(716, 782, 7, SOIL)
    # crack on the pot
    line(800, 762, 818, 792, 5, TERRA_D); line(818, 792, 806, 820, 5, TERRA_D)
    line(818, 792, 842, 806, 4, TERRA_D)
    # a shard that flew off
    poly([(628, 934), (678, 922), (690, 946), (646, 958)], TERRA)
    poly([(628, 934), (678, 922), (682, 934), (640, 944)], TERRA_L)

    # chalk outline around the fallen pot, like a crime scene
    outline_ellipse(792, 838, 176, 92, 6, WHITE, a0=0.25, a1=2 * math.pi - 0.5, alpha=170)

    # muddy pawprint trail: from the soil, straight to the cat
    pawprint(668, 936, 1.05, 2.55, SOIL_D, alpha=225)
    pawprint(600, 962, 1.05, 2.8, SOIL_D, alpha=225)
    pawprint(540, 934, 1.05, 2.5, SOIL_D, alpha=235)

    # ================= THE CAT (left, centre stage) =================
    # haunches + proud upright body, chest puffed out
    ellipse(372, 806, 168, 128, ORANGE)
    poly([(268, 880), (282, 600), (330, 520), (430, 520), (478, 610), (486, 880)], ORANGE)
    ellipse(380, 690, 118, 178, ORANGE)
    ellipse(408, 716, 66, 140, CAT_CREAM)           # cream chest bib
    ellipse(408, 640, 52, 74, CAT_CREAM)
    # tabby stripes on the flanks
    for (x, y, a) in [(272, 660, 0.5), (266, 726, 0.35), (278, 792, 0.2),
                      (486, 668, -0.5), (492, 734, -0.35)]:
        ellipse(x, y, 34, 11, STRIPE, alpha=170, rot=a)
    # hind paws splayed at the base
    ellipse(272, 902, 58, 26, ORANGE)
    ellipse(492, 902, 58, 26, ORANGE)
    for x in (248, 272, 296, 468, 492, 516):
        line(x, 890, x, 908, 5, ORANGE_D)

    # tail curling around the front, tip pointing accusingly at the mess
    bez((252, 856), (196, 910), (300, 946), (430, 930), 46, ORANGE)
    bez((430, 930), (486, 922), (512, 900), (522, 872), 40, ORANGE, taper=0.55)
    for (x, y) in [(268, 912), (340, 934), (416, 928)]:
        circle(x, y, 15, STRIPE, alpha=160)
    ellipse(528, 866, 26, 17, CAT_CREAM, rot=-0.5)  # cream tail tip


    # left front leg: planted, clean, dignified
    poly([(318, 700), (356, 700), (354, 884), (320, 884)], ORANGE)
    ellipse(337, 892, 30, 18, CAT_CREAM)
    for x in (326, 337, 348):
        line(x, 884, x, 898, 4, ORANGE_D)

    # right front leg: STILL RAISED mid-gesture, paw caked in soil
    bez((452, 676), (512, 660), (540, 616), (548, 566), 52, ORANGE)
    circle(550, 552, 36, ORANGE)
    ellipse(550, 552, 30, 30, CAT_CREAM)            # paw pad side
    ellipse(550, 560, 15, 12, PINK)                 # main pad
    for (x, y) in [(528, 534), (544, 526), (561, 526), (574, 536)]:
        ellipse(x, y, 7, 9, PINK)
    # soil caked on the raised paw + a clump about to drop
    circle(532, 566, 12, SOIL_D); circle(564, 570, 10, SOIL); circle(548, 580, 9, SOIL_D)
    circle(556, 618, 8, SOIL_D); circle(562, 652, 6, SOIL, alpha=220)
    circle(568, 690, 5, SOIL, alpha=180)

    # ---- head held HIGH, chin lifted ----
    # ears, tall and unbothered
    poly([(292, 372), (282, 252), (368, 320)], ORANGE)
    poly([(468, 372), (478, 252), (392, 320)], ORANGE)
    poly([(304, 348), (300, 282), (348, 322)], PINK)
    poly([(456, 348), (460, 282), (412, 322)], PINK)
    ellipse(380, 408, 128, 112, ORANGE)
    ellipse(380, 452, 92, 66, CAT_CREAM)            # muzzle / chin, thrust forward
    # forehead tabby stripes
    for (x, y, a) in [(340, 322, 0.25), (380, 314, 0.0), (420, 322, -0.25)]:
        ellipse(x, y, 10, 26, STRIPE, alpha=180, rot=a)
    ellipse(272, 420, 26, 10, STRIPE, alpha=150, rot=0.3)
    ellipse(488, 420, 26, 10, STRIPE, alpha=150, rot=-0.3)
    # a leaf stuck on its head, unnoticed
    leaf(452, 300, 74, 20, -0.55, LEAF_L)
    line(424, 316, 478, 284, 4, LEAF_D)
    # soil smudge on one cheek
    circle(468, 452, 13, SOIL, alpha=200); circle(482, 466, 8, SOIL_D, alpha=200)

    # eyes rolled UP and AWAY from the mess: the innocent stare
    ellipse(332, 398, 27, 31, WHITE)
    ellipse(428, 398, 27, 31, WHITE)
    circle(319, 390, 13, INK)                        # pupils high-left, away from pot
    circle(415, 390, 13, INK)
    circle(324, 384, 4.5, WHITE); circle(420, 384, 4.5, WHITE)
    # heavy, serene eyelids lowered halfway: total nonchalance
    poly([(302, 380), (362, 380), (358, 362), (306, 362)], ORANGE)
    poly([(398, 380), (458, 380), (454, 362), (402, 362)], ORANGE)
    line(304, 382, 360, 382, 6, INK); line(400, 382, 456, 382, 6, INK)
    # raised innocent brows
    bez((306, 344), (330, 330), (352, 330), (360, 340), 7, STRIPE)
    bez((402, 340), (412, 330), (434, 330), (456, 344), 7, STRIPE)
    # nose + tiny smug mouth, chin up
    poly([(366, 440), (394, 440), (380, 456)], NOSE)
    bez((380, 456), (380, 468), (366, 474), (352, 468), 6, INK)
    bez((380, 456), (380, 468), (394, 474), (408, 468), 6, INK)
    # whiskers, immaculate
    for (x1, y1, x2, y2) in [(318, 446, 226, 428), (318, 460, 232, 462), (320, 474, 244, 496),
                             (442, 446, 534, 428), (442, 460, 528, 462), (440, 474, 516, 496)]:
        line(x1, y1, x2, y2, 4, WHITE, alpha=235)
    # blush of pure innocence
    ellipse(300, 462, 22, 12, PINK, alpha=110)
    ellipse(460, 462, 22, 12, PINK, alpha=110)


def write_png(path):
    # downsample SSxSS -> 1024x1024 (box filter)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    draw()
    write_png("/output/entry.png")
