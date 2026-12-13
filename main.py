"""One Image: The Cat Is Innocent.

A perfectly composed orange tabby sits politely next to an empty fishbowl.
Wet paw prints lead from the puddle straight to its paws, and a bright
goldfish tail is sticking out of the corner of its mouth.

Pure Python standard library: a tiny scanline rasterizer (2x supersampled)
plus a zlib/struct PNG writer. Deterministic output, no randomness.
"""

import math
import os
import struct
import zlib

W = H = 1024
S = 2                      # supersampling factor
CW = W * S                 # canvas size in pixels

# ---------------------------------------------------------------- palette
def rgb(r, g, b):
    return bytes((r, g, b))

WALL = rgb(247, 236, 212)
FLOOR = rgb(236, 214, 170)
FLOOR_D = rgb(219, 192, 145)
INK = rgb(43, 33, 52)
ORANGE = rgb(242, 160, 58)
ORANGE_D = rgb(196, 100, 30)
CREAM = rgb(255, 247, 228)
PINK = rgb(236, 128, 140)
GLASS = rgb(212, 236, 240)
GLASS_D = rgb(178, 214, 224)
WATER = rgb(110, 182, 214)
WATER_D = rgb(72, 140, 184)
FISH = rgb(238, 66, 36)
FISH_L = rgb(255, 196, 70)
WHITE = rgb(255, 255, 255)

T = 7  # outline thickness (design units)

buf = bytearray(WALL * (CW * CW))
CLIP = None  # optional callable: y -> (x0, x1) or None


# ------------------------------------------------------------- rasterizer
def hspan(py, x0, x1, c):
    """Fill canvas row py between design x-coordinates x0..x1."""
    if CLIP is not None:
        r = CLIP((py + 0.5) / S)
        if r is None:
            return
        x0 = max(x0, r[0])
        x1 = min(x1, r[1])
    a = max(math.ceil(x0 * S - 0.5), 0)
    b = min(math.floor(x1 * S - 0.5) + 1, CW)
    if b <= a or py < 0 or py >= CW:
        return
    i = (py * CW + a) * 3
    buf[i:i + (b - a) * 3] = c * (b - a)


def rows(y0, y1):
    return range(max(math.floor(y0 * S), 0), min(math.ceil(y1 * S) + 1, CW))


def rect(x0, y0, x1, y1, c):
    for py in rows(y0, y1):
        y = (py + 0.5) / S
        if y0 <= y <= y1:
            hspan(py, x0, x1, c)


def ellipse_range(cx, cy, rx, ry, ang, y):
    co, si = math.cos(ang), math.sin(ang)
    dy = y - cy
    a = co * co / (rx * rx) + si * si / (ry * ry)
    b = 2 * dy * co * si * (1 / (rx * rx) - 1 / (ry * ry))
    c0 = dy * dy * (si * si / (rx * rx) + co * co / (ry * ry)) - 1
    d = b * b - 4 * a * c0
    if d < 0:
        return None
    sq = math.sqrt(d)
    return cx + (-b - sq) / (2 * a), cx + (-b + sq) / (2 * a)


def ellipse(cx, cy, rx, ry, c, ang=0.0, ylo=-1e9, yhi=1e9):
    co, si = math.cos(ang), math.sin(ang)
    hh = math.sqrt((rx * si) ** 2 + (ry * co) ** 2)
    for py in rows(cy - hh, cy + hh):
        y = (py + 0.5) / S
        if y < ylo or y > yhi:
            continue
        r = ellipse_range(cx, cy, rx, ry, ang, y)
        if r:
            hspan(py, r[0], r[1], c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def oellipse(cx, cy, rx, ry, c, ang=0.0, t=T):
    ellipse(cx, cy, rx + t, ry + t, INK, ang)
    ellipse(cx, cy, rx, ry, c, ang)


def poly(pts, c):
    ys = [p[1] for p in pts]
    n = len(pts)
    for py in rows(min(ys), max(ys)):
        y = (py + 0.5) / S
        xs = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            hspan(py, xs[k], xs[k + 1], c)


def line(p, q, w, c):
    (x0, y0), (x1, y1) = p, q
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c)
    circle(x0, y0, w / 2, c)
    circle(x1, y1, w / 2, c)


def polyline(pts, w, c, closed=False):
    seq = list(pts) + ([pts[0]] if closed else [])
    for i in range(len(seq) - 1):
        line(seq[i], seq[i + 1], w, c)


def opoly(pts, c, t=T):
    polyline(pts, 2 * t, INK, closed=True)
    poly(pts, c)


def quad(p0, p1, p2, n=20):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def cubic(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                    + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                    + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def brush(pts, r0, r1, c, t0=0.0, t1=1.0):
    """Stamp circles along a polyline with a linearly tapering radius."""
    n = len(pts) - 1
    for i, (x, y) in enumerate(pts):
        t = i / n
        if t0 <= t <= t1:
            circle(x, y, r0 + (r1 - r0) * t, c)


def set_clip(fn):
    global CLIP
    CLIP = fn


def clip_ellipse(cx, cy, rx, ry, ang=0.0):
    return lambda y: ellipse_range(cx, cy, rx, ry, ang, y)


# ------------------------------------------------------------------ scene
def background():
    rect(0, 600, W, H, FLOOR)
    rect(0, 588, W, 604, INK)          # skirting line
    rect(0, 560, W, 590, CREAM)        # skirting board


def puddle():
    blobs = [(250, 712, 215, 34), (130, 728, 90, 22), (390, 726, 90, 20)]
    for cx, cy, rx, ry in blobs:
        ellipse(cx, cy, rx + 6, ry + 6, INK)
    for cx, cy, rx, ry in blobs:
        ellipse(cx, cy, rx, ry, WATER)
    ellipse(205, 728, 70, 8, GLASS)
    ellipse(360, 724, 30, 5, GLASS)


def fishbowl():
    cx, cy, r = 235, 530, 165
    top = 392
    ellipse(cx, cy, r + T, r + T, INK, ylo=top)
    ellipse(cx, cy, r, r, GLASS, ylo=top)
    # sad low water
    ellipse(cx, cy, r, r, WATER, ylo=620)
    ellipse(cx, 620, 150, 12, GLASS_D)
    # pebbles
    for px, py_, pr in [(180, 680, 14), (212, 686, 12), (245, 682, 15),
                        (280, 687, 11), (305, 678, 12), (155, 670, 10)]:
        oellipse(px, py_, pr, pr * 0.75, ORANGE_D if px % 2 else CREAM, t=4)
    # rim
    ellipse(cx, top, 100, 24, INK)
    ellipse(cx, top, 90, 15, GLASS_D)
    # glass shine
    polyline(quad((120, 470), (110, 540), (140, 600)), 14, WHITE)
    circle(128, 445, 8, WHITE)


def paw(x, y, ang, c, k=1.2):
    fx, fy = math.cos(ang), math.sin(ang)
    lx, ly = -fy, fx
    # wide heel pad (across the direction of travel) + four separate toes
    ellipse(x, y, 12 * k, 17 * k, c, ang)
    for side, fwd in [(-17, 16), (-6, 23), (6, 23), (17, 16)]:
        side, fwd = side * k, fwd * k
        ellipse(x + fx * fwd + lx * side, y + fy * fwd + ly * side,
                6.5 * k, 5.5 * k, c, ang)


def footprints():
    x0, y0, x1, y1 = 445, 765, 600, 950
    ang = math.atan2(y1 - y0, x1 - x0)
    n = 6
    for i in range(n):
        t = i / (n - 1)
        side = 19 if i % 2 else -19
        x = x0 + (x1 - x0) * t - math.sin(ang) * side
        y = y0 + (y1 - y0) * t + math.cos(ang) * side
        paw(x, y, ang, WATER_D)


def cat_body():
    body = (790, 705, 175, 200)
    haunches = [(668, 830, 85, 78), (912, 830, 85, 78)]
    # shadow
    ellipse(790, 918, 230, 30, FLOOR_D)
    for cx, cy, rx, ry in [body] + haunches:
        ellipse(cx, cy, rx + T, ry + T, INK)
    for cx, cy, rx, ry in [body] + haunches:
        ellipse(cx, cy, rx, ry, ORANGE)
    # tabby stripes on the flanks
    set_clip(clip_ellipse(*body))
    for y in (600, 665, 730):
        line((600, y), (665, y + 14), 18, ORANGE_D)
        line((980, y), (915, y + 14), 18, ORANGE_D)
    set_clip(None)
    # haunch creases
    polyline(quad((610, 790), (690, 770), (715, 880)), 6, INK)
    polyline(quad((970, 790), (890, 770), (865, 880)), 6, INK)
    # front legs (tops hidden under the fluffy chest) and neat paws
    for x in (745, 835):
        opoly([(x - 34, 660), (x + 34, 660), (x + 34, 895), (x - 34, 895)],
              ORANGE)
    set_clip(clip_ellipse(*body))
    ellipse(790, 630, 92, 112, CREAM)
    set_clip(None)
    for x in (745, 835):
        oellipse(x, 902, 46, 25, CREAM)
        line((x - 13, 890), (x - 13, 912), 4, INK)
        line((x + 13, 890), (x + 13, 912), 4, INK)


def cat_tail():
    pts = cubic((955, 860), (1015, 965), (870, 985), (700, 958), 60)
    brush(pts, 32 + T, 22 + T, INK)
    brush(pts, 32, 22, ORANGE)
    for a in (0.3, 0.5, 0.7):
        brush(pts, 32, 22, ORANGE_D, a, a + 0.05)
    brush(pts, 32, 22, ORANGE_D, 0.9, 1.0)


HC = (790, 385)
HA = -0.12  # head tilt: chin up, nose in the air


def hp(x, y):
    co, si = math.cos(HA), math.sin(HA)
    return (HC[0] + x * co - y * si, HC[1] + x * si + y * co)


def cat_head():
    hrx, hry = 168, 148
    # ears
    for s in (-1, 1):
        ear = [hp(s * 145, -55), hp(s * 120, -205), hp(s * 35, -128)]
        opoly(ear, ORANGE)
        poly([hp(s * 123, -75), hp(s * 115, -175), hp(s * 60, -120)], PINK)
    # cheek tufts + head silhouette
    tufts = [[hp(s * 140, 0), hp(s * 192, 40), hp(s * 158, 55),
              hp(s * 182, 88), hp(s * 120, 95)] for s in (-1, 1)]
    for tf in tufts:
        polyline(tf, 2 * T, INK, closed=True)
    ellipse(HC[0], HC[1], hrx + T, hry + T, INK, HA)
    for tf in tufts:
        poly(tf, ORANGE)
    ellipse(HC[0], HC[1], hrx, hry, ORANGE, HA)
    # forehead + cheek stripes
    set_clip(clip_ellipse(HC[0], HC[1], hrx, hry, HA))
    for x in (-34, 0, 34):
        poly([hp(x - 12, -150), hp(x, -85 - abs(x)), hp(x + 12, -150)],
             ORANGE_D)
    for s in (-1, 1):
        for y in (-5, 30):
            line(hp(s * 175, y), hp(s * 125, y + 6), 13, ORANGE_D)
    set_clip(None)
    # wide innocent eyes looking up and away
    for s in (-1, 1):
        ex, ey = hp(s * 62, -18)
        oellipse(ex, ey, 38, 40, CREAM, HA)
        circle(ex + 13, ey - 15, 20, INK)
        circle(ex + 6, ey - 23, 7, WHITE)
        # raised eyebrows
        polyline(quad(hp(s * 88, -78), hp(s * 62, -96), hp(s * 36, -80)),
                 7, INK)
    # muzzle
    for s in (-1, 1):
        mx, my = hp(s * 28, 58)
        ellipse(mx, my, 40, 30, CREAM, HA)
    cx_, cy_ = hp(0, 88)
    ellipse(cx_, cy_, 26, 14, CREAM, HA)
    # whiskers (left first so the fish covers them)
    for s in (-1, 1):
        for dy, ey in [(48, 15), (58, 55), (68, 95)]:
            line(hp(s * 55, dy), hp(s * 185, ey), 4, INK)


def cat_face_front():
    # nose and closed little mouth
    opoly([hp(-16, 28), hp(16, 28), hp(0, 44)], PINK, t=4)
    polyline([hp(0, 44), hp(0, 58)], 5, INK)
    polyline(quad(hp(0, 58), hp(12, 72), hp(26, 64)), 5, INK)
    polyline(quad(hp(0, 58), hp(-12, 72), hp(-26, 64)), 5, INK)


def fish_tail():
    base = hp(-28, 66)
    ang = math.pi - 0.42 + HA   # out of the mouth corner, down and away
    k = 1.15                     # big, bright, impossible to miss

    def f(x, y):
        co, si = math.cos(ang), math.sin(ang)
        x, y = x * k, y * k
        return (base[0] + x * co - y * si, base[1] + x * si + y * co)

    outline = ([(0, -12), (60, -16)]
               + quad((60, -16), (95, -60), (175, -88), 12)[1:]
               + quad((175, -88), (128, -30), (138, 0), 10)[1:]
               + quad((138, 0), (128, 30), (175, 88), 10)[1:]
               + quad((175, 88), (95, 60), (60, 16), 12)[1:]
               + [(0, 12)])
    pts = [f(x, y) for x, y in outline]
    opoly(pts, FISH)
    for tip in [(150, -62), (140, -28), (140, 28), (150, 62)]:
        line(f(70, 0), f(*tip), 7, FISH_L)
    return f


def whisker_scale():
    x, y = hp(185, 15)
    oellipse(x + 8, y - 5, 17, 13, FISH, 0.5, t=5)
    circle(x + 3, y - 9, 4.5, FISH_L)


def sweat_drop():
    x, y = hp(150, -120)
    pts = quad((x, y - 34), (x + 4, y - 10), (x + 15, y + 4), 8) + \
        [(x + 15 * math.cos(a), y + 6 + 15 * math.sin(a))
         for a in [i * math.pi / 8 for i in range(9)]] + \
        quad((x - 15, y + 4), (x - 4, y - 10), (x, y - 34), 8)
    opoly(pts, GLASS, t=5)
    circle(x - 5, y + 4, 4, WHITE)


def render():
    background()
    puddle()
    fishbowl()
    footprints()
    cat_body()
    cat_tail()
    cat_head()
    fish_tail()
    cat_face_front()
    whisker_scale()
    sweat_drop()


# -------------------------------------------------------------- PNG output
def downsample():
    rowlen = CW * 3
    idx = [6 * (j // 3) + j % 3 for j in range(W * 3)]
    out = bytearray()
    for y in range(H):
        r0 = buf[2 * y * rowlen:(2 * y + 1) * rowlen]
        r1 = buf[(2 * y + 1) * rowlen:(2 * y + 2) * rowlen]
        s = [a + b for a, b in zip(r0, r1)]
        out += b"\x00" + bytes((s[i] + s[i + 3] + 2) >> 2 for i in idx)
    return bytes(out)


def png_bytes(raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    path = os.environ.get("OUTPUT_PATH") or "/output/entry.png"
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    render()
    data = png_bytes(downsample())
    with open(path, "wb") as fh:
        fh.write(data)
    print(f"wrote {path} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
