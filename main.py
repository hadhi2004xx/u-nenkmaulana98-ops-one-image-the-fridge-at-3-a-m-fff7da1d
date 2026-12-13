#!/usr/bin/env python3
"""The Fridge at 3 A.M. — one image, pure stdlib rasterizer.

Story: a chocolate cake wakes to find one wedge gone. The crumb trail
leads to a fork tiptoeing away with frosting still on its tines, while
the milk-carton guard sleeps through it all. Slice count on the sticky
note has been corrected from 12 to 11.
"""
import math
import os
import struct
import sys
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def px(x, y, c, a=255):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i], buf[i + 1], buf[i + 2] = c
        else:
            t = a / 255.0
            buf[i] = int(buf[i] * (1 - t) + c[0] * t)
            buf[i + 1] = int(buf[i + 1] * (1 - t) + c[1] * t)
            buf[i + 2] = int(buf[i + 2] * (1 - t) + c[2] * t)


def rect(x0, y0, x1, y1, c, a=255):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            px(x, y, c, a)


def rrect(x0, y0, x1, y1, r, c, a=255):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            dx = max(x0 + r - x, 0, x - (x1 - r - 1))
            dy = max(y0 + r - y, 0, y - (y1 - r - 1))
            if dx * dx + dy * dy <= r * r:
                px(x, y, c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        for x in range(max(0, cx - rx), min(W, cx + rx + 1)):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                px(x, y, c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def poly(points, c, a=255):
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                px(x, y, c, a)


def line(x1, y1, x2, y2, w, c, a=255):
    r = w / 2.0
    for y in range(max(0, int(min(y1, y2) - r - 1)), min(H, int(max(y1, y2) + r + 2))):
        for x in range(max(0, int(min(x1, x2) - r - 1)), min(W, int(max(x1, x2) + r + 2))):
            dx, dy = x2 - x1, y2 - y1
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1)))
            if (x - (x1 + t * dx)) ** 2 + (y - (y1 + t * dy)) ** 2 <= r * r:
                px(x, y, c, a)


def arc(cx, cy, r, a0, a1, w, c, alpha=255):
    steps = max(8, int(abs(a1 - a0) * r / 3))
    prev = None
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(t), cy + r * math.sin(t))
        if prev:
            line(int(prev[0]), int(prev[1]), int(p[0]), int(p[1]), w, c, alpha)
        prev = p


def glow(cx, cy, r, c, peak):
    for y in range(max(0, cy - r), min(H, cy + r)):
        for x in range(max(0, cx - r), min(W, cx + r)):
            d = math.hypot(x - cx, y - cy) / r
            if d < 1.0:
                px(x, y, c, int(peak * (1 - d) ** 2))


FONT = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "-": ["00000", "00000", "00000", "01110", "00000", "00000", "00000"],
}


def text(x, y, s, scale, c, a=255):
    cx = x
    for ch in s:
        glyph = FONT.get(ch)
        if glyph:
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        rect(cx + col * scale, y + row * scale,
                             cx + (col + 1) * scale, y + (row + 1) * scale, c, a)
        cx += 6 * scale
    return cx


# palette
INK = (24, 30, 40)
DARK = (6, 9, 15)
STEEL = (38, 48, 62)
STEEL_HI = (72, 88, 108)
WALL_T = (164, 202, 216)
WALL_B = (92, 136, 160)
SHELF = (220, 240, 244)
SHELF_EDGE = (90, 128, 146)
CHOC = (74, 42, 28)
CHOC_D = (52, 29, 19)
FROST = (255, 214, 224)
CREAM = (255, 240, 214)
CHERRY = (205, 32, 58)
SILVER = (198, 210, 220)
SILVER_D = (128, 144, 160)
NOTE = (255, 224, 92)
WHITE = (250, 252, 252)


def eyes(cx, cy, gap, r, look_x, look_y, lid=0.0):
    for s in (-1, 1):
        ex = cx + s * gap
        ellipse(ex, cy, r, int(r * 1.25), WHITE)
        circle(ex + look_x, cy + look_y, max(3, r // 2), INK)
        circle(ex + look_x + 2, cy + look_y - 3, max(2, r // 5), WHITE)
        if lid > 0:
            rect(ex - r, cy - int(r * 1.25), ex + r, cy - int(r * 1.25) + int(2.5 * r * lid), WALL_B)


def fridge():
    rect(0, 0, W, H, DARK)
    # faint kitchen silhouettes in the dark
    rect(0, 880, W, H, (10, 14, 22))
    glow(512, 500, 560, (70, 110, 140), 46)
    # body + open door slab on the right
    rrect(96, 44, 812, 986, 26, STEEL)
    rrect(96, 44, 812, 986, 26, STEEL_HI)
    rrect(104, 52, 804, 978, 22, STEEL)
    poly([(812, 70), (952, 130), (952, 930), (812, 978)], (30, 40, 54))
    poly([(830, 120), (934, 166), (934, 884), (830, 930)], (52, 68, 86))
    # door racks with bottles, dim
    for i, ry in enumerate((300, 520, 740)):
        poly([(838, ry), (928, ry - 34), (928, ry + 26), (838, ry + 44)], (66, 84, 104))
        for j in range(3):
            bx = 852 + j * 26
            rrect(bx, ry - 66 + j * 4, bx + 18, ry + 6, 6, (86, 116, 120) if j != 1 else (120, 92, 66))
    # interior walls, cold gradient
    for y in range(84, 946):
        t = (y - 84) / 862.0
        c = tuple(int(WALL_T[i] * (1 - t) + WALL_B[i] * t) for i in range(3))
        rect(136, y, 776, y + 1, c)
    # inner side shadows
    for i in range(34):
        a = int(120 * (1 - i / 34))
        rect(136 + i, 84, 137 + i, 946, (40, 66, 84), a // 3)
        rect(775 - i, 84, 776 - i, 946, (40, 66, 84), a // 3)
    # bulb + glow
    glow(456, 128, 430, (255, 246, 200), 90)
    rrect(408, 92, 504, 122, 14, (255, 250, 220))
    rect(436, 84, 476, 96, STEEL_HI)
    # temperature / clock display
    rrect(612, 100, 748, 152, 10, (16, 34, 44))
    text(626, 112, "03:00", 4, (120, 255, 210))
    # shelves
    for sy in (356, 668, 908):
        rect(140, sy, 772, sy + 10, SHELF, 210)
        rect(140, sy + 10, 772, sy + 16, SHELF_EDGE, 200)
        ellipse(456, sy + 26, 300, 16, (30, 56, 72), 46)


def milk_guard():
    # carton asleep on duty, top-left shelf (shelf y=356)
    x, base = 196, 356
    ellipse(x + 52, base + 4, 66, 10, (30, 56, 72), 70)
    poly([(x, base - 150), (x + 26, base - 196), (x + 78, base - 196), (x + 104, base - 150)], (240, 246, 248))
    rrect(x, base - 150, x + 104, base, 8, (246, 250, 250))
    rect(x, base - 96, x + 104, base - 62, (64, 132, 210))
    circle(x + 52, base - 79, 13, WHITE)
    # nightcap drooping
    poly([(x + 18, base - 192), (x + 60, base - 238), (x + 96, base - 204), (x + 86, base - 188)], (70, 96, 190))
    circle(x + 62, base - 240, 13, NOTE)
    # closed eyes, small snore mouth
    arc(x + 34, base - 126, 11, 0.15 * math.pi, 0.85 * math.pi, 5, INK)
    arc(x + 70, base - 126, 11, 0.15 * math.pi, 0.85 * math.pi, 5, INK)
    circle(x + 52, base - 104, 6, INK)
    text(x + 108, base - 232, "Z", 4, (190, 226, 255))
    text(x + 132, base - 262, "Z", 6, (190, 226, 255))
    # tiny arms slumped
    line(x + 4, base - 70, x - 22, base - 34, 11, (246, 250, 250))
    line(x + 100, base - 70, x + 124, base - 40, 11, (246, 250, 250))


def pickle_witnesses():
    # jar on top-right shelf, pickles peeking at the crime
    x, base = 618, 356
    ellipse(x + 62, base + 4, 72, 10, (30, 56, 72), 70)
    rrect(x, base - 168, x + 124, base, 18, (168, 214, 196), 150)
    rrect(x - 4, base - 196, x + 128, base - 164, 10, (196, 64, 52))
    for i, (pxx, ph) in enumerate(((x + 30, 128), (x + 64, 148), (x + 96, 118))):
        rrect(pxx - 15, base - ph, pxx + 15, base - 8, 15, (74, 142, 66))
        circle(pxx - 5, base - ph + 34, 3, (110, 176, 96))
        circle(pxx + 6, base - ph + 66, 3, (110, 176, 96))
        eyes(pxx, base - ph + 26, 8, 7, -3, 2)
    rect(x + 10, base - 150, x + 22, base - 30, WHITE, 70)


def eggs_asleep():
    # egg carton center top shelf
    x, base = 380, 356
    ellipse(x + 84, base + 4, 96, 10, (30, 56, 72), 70)
    for i in range(4):
        ex = x + 24 + i * 42
        ellipse(ex, base - 58, 19, 26, (250, 238, 220))
        line(ex - 11, base - 58, ex - 4, base - 58, 4, INK)
        line(ex + 4, base - 58, ex + 11, base - 58, 4, INK)
    poly([(x - 6, base - 44), (x + 174, base - 44), (x + 160, base), (x + 8, base)], (196, 168, 132))
    rect(x - 6, base - 52, x + 174, base - 40, (214, 188, 152))


def cake():
    cx, shelf = 392, 668
    ellipse(cx, shelf + 8, 212, 20, (30, 56, 72), 80)
    # plate
    ellipse(cx, shelf - 6, 206, 30, (232, 240, 244))
    ellipse(cx, shelf - 12, 206, 28, WHITE)
    ellipse(cx, shelf - 14, 168, 20, (214, 228, 234))
    # body
    rect(cx - 162, 508, cx + 162, shelf - 18, CHOC)
    ellipse(cx, shelf - 18, 162, 30, CHOC)
    # frosting drips down the side
    for i, dx in enumerate(range(-150, 160, 34)):
        drip = 34 + (26 if i % 2 else 0)
        rrect(cx + dx, 496, cx + dx + 26, 496 + drip, 12, FROST)
    # top
    ellipse(cx, 504, 162, 46, FROST)
    ellipse(cx, 498, 146, 38, (255, 228, 236))
    # missing wedge: two sponge cut faces meeting at the cake centre
    apex = (cx + 34, 500)
    poly([apex, (cx + 162, 478), (cx + 162, shelf - 26), (cx + 34, shelf - 34)], (248, 220, 172))
    poly([apex, (cx + 108, 540), (cx + 108, shelf - 16), (cx + 34, shelf - 34)], (236, 192, 136))
    for ly in (552, 596):
        line(cx + 40, ly, cx + 158, ly - 18, 13, FROST)
        line(cx + 40, ly + 4, cx + 104, ly + 22, 13, (255, 196, 210))
    line(cx + 34, 500, cx + 34, shelf - 34, 6, (214, 164, 110))
    line(cx + 108, 540, cx + 108, shelf - 16, 6, (214, 164, 110))
    line(cx + 34, 500, cx + 162, 478, 7, CHOC_D)
    line(cx + 162, 478, cx + 162, shelf - 26, 7, CHOC_D)
    line(cx + 34, 500, cx + 108, 540, 7, CHOC_D)
    # cherries, one teetering at the cut
    for chx, chy in ((cx - 118, 478), (cx - 52, 462), (cx + 22, 466), (cx - 86, 500)):
        circle(chx, chy, 17, CHERRY)
        circle(chx - 6, chy - 6, 5, (255, 170, 180))
        arc(chx + 4, chy - 14, 12, -1.4, -0.2, 4, (70, 120, 60))
    circle(cx + 78, 472, 16, CHERRY)
    circle(cx + 72, 466, 5, (255, 170, 180))
    # guilty face looking right, toward the fork
    eyes(cx - 66, 572, 34, 17, 9, -2)
    line(cx - 116, 536, cx - 88, 526, 7, INK)
    line(cx - 44, 526, cx - 16, 538, 7, INK)
    # wavy mouth
    pts = [(cx - 92 + i * 12, 618 + (7 if i % 2 else -7)) for i in range(6)]
    for p, q in zip(pts, pts[1:]):
        line(p[0], p[1], q[0], q[1], 6, INK)
    # sweat drop
    poly([(cx - 148, 528), (cx - 132, 556), (cx - 164, 556)], (140, 210, 255))
    circle(cx - 148, 556, 15, (140, 210, 255))
    # little arms, one pointing at the fork
    line(cx - 158, 596, cx - 196, 640, 13, CHOC_D)
    line(cx + 162, 626, cx + 196, 608, 13, CHOC_D)
    circle(cx + 200, 607, 10, CHOC_D)


def fork():
    x, shelf = 668, 668
    ellipse(x + 6, shelf + 6, 58, 11, (30, 56, 72), 80)
    # legs mid-tiptoe, one raised
    line(x - 4, shelf - 58, x - 26, shelf - 6, 13, SILVER_D)
    ellipse(x - 34, shelf - 4, 20, 8, INK)
    line(x + 12, shelf - 58, x + 48, shelf - 44, 13, SILVER_D)
    ellipse(x + 62, shelf - 42, 20, 8, INK)
    # handle body leaning away
    poly([(x - 20, shelf - 150), (x + 26, shelf - 156), (x + 20, shelf - 52),
          (x - 14, shelf - 52)], SILVER)
    poly([(x + 8, shelf - 154), (x + 26, shelf - 156), (x + 20, shelf - 52),
          (x + 4, shelf - 52)], SILVER_D)
    # neck + four tines
    rect(x - 36, shelf - 198, x + 42, shelf - 148, SILVER)
    for i in range(4):
        tx = x - 36 + i * 21
        rrect(tx, shelf - 272, tx + 12, shelf - 192, 6, SILVER)
    # the stolen slice speared on the tines
    poly([(x - 58, shelf - 286), (x + 52, shelf - 318), (x + 58, shelf - 252),
          (x - 40, shelf - 238)], CHOC)
    poly([(x - 58, shelf - 286), (x + 52, shelf - 318), (x + 54, shelf - 298),
          (x - 52, shelf - 268)], FROST)
    line(x - 46, shelf - 258, x + 54, shelf - 282, 9, (248, 220, 172))
    circle(x + 34, shelf - 322, 14, CHERRY)
    circle(x + 29, shelf - 327, 4, (255, 170, 180))
    circle(x - 44, shelf - 240, 7, CHOC)
    # face looking back at the cake
    eyes(x + 2, shelf - 116, 17, 12, -7, -3)
    arc(x + 2, shelf - 80, 13, 1.15 * math.pi, 1.85 * math.pi, 5, INK)
    # arms pumping
    line(x - 16, shelf - 92, x - 54, shelf - 134, 11, SILVER_D)
    line(x + 20, shelf - 92, x + 56, shelf - 58, 11, SILVER_D)
    # motion ticks
    for my in (shelf - 250, shelf - 205, shelf - 160):
        line(x + 62, my, x + 94, my - 8, 7, (220, 240, 248), 200)


def sticky_note():
    # slice count corrected 12 -> 11, stuck on the wall left of the cake
    poly([(150, 404), (248, 394), (254, 492), (156, 502)], NOTE)
    poly([(150, 404), (248, 394), (250, 416), (152, 426)], (255, 236, 150))
    circle(200, 408, 7, CHERRY)
    text(172, 424, "12", 5, INK)
    line(168, 452, 226, 420, 7, CHERRY)
    text(182, 458, "11", 5, CHERRY)


def crumbs():
    for cx, cy, r in ((574, 652, 8), (600, 660, 6), (622, 648, 7),
                      (588, 636, 5), (636, 660, 5), (560, 640, 5)):
        circle(cx, cy, r, CHOC)
    circle(612, 630, 6, FROST)


def bottom_shelf():
    shelf = 908
    # cheese wedge snoring
    ellipse(268, shelf + 4, 92, 12, (30, 56, 72), 70)
    poly([(186, shelf), (356, shelf), (356, shelf - 104)], (250, 196, 64))
    poly([(186, shelf), (356, shelf), (356, shelf - 26)], (238, 176, 44))
    for hx, hy, hr in ((300, shelf - 36, 15), (332, shelf - 70, 11), (262, shelf - 18, 9)):
        circle(hx, hy, hr, (222, 158, 36))
    arc(306, shelf - 52, 10, 0.15 * math.pi, 0.85 * math.pi, 5, INK)
    text(366, shelf - 128, "Z", 4, (190, 226, 255))
    # leftover tub, lid ajar, one eye open
    x = 486
    ellipse(x + 84, shelf + 4, 100, 12, (30, 56, 72), 70)
    poly([(x, shelf - 108), (x + 168, shelf - 108), (x + 154, shelf), (x + 14, shelf)], (120, 190, 170))
    poly([(x - 8, shelf - 108), (x + 150, shelf - 150), (x + 176, shelf - 122), (x + 20, shelf - 92)], (86, 150, 134))
    eyes(x + 84, shelf - 58, 26, 13, 6, -2, lid=0.45)
    # carrot leaning, unimpressed
    poly([(700, shelf - 150), (736, shelf - 150), (722, shelf - 8)], (240, 124, 44))
    for dx in (-14, 0, 14):
        line(718, shelf - 148, 718 + dx, shelf - 192, 9, (74, 160, 76))
    eyes(718, shelf - 104, 11, 8, -4, 0)
    line(706, shelf - 76, 730, shelf - 76, 5, INK)


def vignette():
    for y in range(H):
        for x in range(0, W, 4):
            d = math.hypot(x - 456, y - 470) / 760.0
            if d > 0.62:
                a = int(min(150, (d - 0.62) * 260))
                rect(x, y, x + 4, y + 1, (2, 4, 8), a)


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    fridge()
    milk_guard()
    eggs_asleep()
    pickle_witnesses()
    sticky_note()
    cake()
    crumbs()
    fork()
    bottom_shelf()
    vignette()
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        size = write_png(out)
    except OSError:
        out = "entry.png"
        size = write_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
