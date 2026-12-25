#!/usr/bin/env python3
"""Geometry and preview of the ATtiny85 screen: pill-shaped progress frame and
1-pixel-resolution digits, drawn to scale inside the enclosure window.

    python3 tools/preview_ui85.py      -> docs/img/attiny85-podglad.svg

gen_ui85.py turns the same geometry into the tables used by the firmware."""
import math, os

W, H, PITCH = 128, 32, 0.175          # px, px, mm per px (typical 0.91" panel)
WIN_W, WIN_H = 25.6, 10.6             # window in the enclosure, build_wedge7.py (glass + 0.3 mm)
T = 2                                 # frame thickness, px
R = (H - T) / 2                       # radius of the frame's centre line
# half length of the straight parts: the same as in the window, so the frame is
# the window outline moved inwards by one constant margin
SX = round((WIN_W - WIN_H) / 2 / PITCH)
PERIM = 4 * SX + 2 * math.pi * R
BAR_STEPS = 800                       # frame positions, 4 x 200 so that a quarter fits in a byte


def frame_pixels():
    """{(x, y): s}: s = position clockwise from 12 o'clock, 0..PERIM."""
    out = {}
    for y in range(H):
        for x in range(W):
            dx, dy = x + .5 - W / 2, y + .5 - H / 2
            cx = max(-SX, min(SX, dx))
            if abs(math.hypot(dx - cx, dy) - R) > T / 2:
                continue
            if abs(dx) <= SX:
                s = dx if dy < 0 else 2 * SX + math.pi * R - dx
            elif dx > 0:
                s = SX + R * math.atan2(dx - SX, -dy)
            else:
                s = 3 * SX + math.pi * R + R * math.atan2(-dx - SX, dy)
            out[x, y] = s % PERIM
    return out


# digits as strokes in a 13 x 21 px box: ("a", cx, cy, rx, ry, from, to) arcs
# (degrees, clockwise from 12 o'clock) and ("l", x0, y0, x1, y1) lines
GW, GH, PEN = 13, 21, 1.5
L, Rr, C, TOP, BOT = 1.5, 11.5, 6.5, 1.5, 19.5
GLYPHS = {
    "0": [("a", C, 6.5, 5, 5, -90, 90), ("l", L, 6.5, L, 14.5), ("l", Rr, 6.5, Rr, 14.5), ("a", C, 14.5, 5, 5, 90, 270)],
    "1": [("l", 7.5, TOP, 7.5, BOT), ("l", 7.5, TOP, 3, 5.5)],
    "2": [("a", C, 6.5, 5, 5, -90, 125), ("l", 10.6, 9.4, L, BOT), ("l", L, BOT, Rr, BOT)],
    "3": [("a", C, 6, 4.6, 4.5, -75, 180), ("a", C, 15, 5, 4.5, 0, 255)],
    "4": [("l", 8.5, 0, 8.5, 21), ("l", 8, TOP, L, 14.5), ("l", L, 14.5, Rr, 14.5)],
    "5": [("l", Rr - .5, TOP, L, TOP), ("l", L, TOP, L, 9.5), ("a", C, 14, 5, 5.5, -65, 245)],
    "6": [("a", C, 14.2, 5, 5.3, 0, 360), ("l", L, 14.2, L, 10), ("a", 9.5, 10, 8, 8.5, -90, 0)],
    "7": [("l", L, TOP, Rr, TOP), ("l", Rr, TOP, 5, 21)],
    "8": [("a", C, 5.8, 4.3, 4.3, 0, 360), ("a", C, 14.8, 5, 4.7, 0, 360)],
}


def glyph(ch):
    if ch == "9":                     # a 6 turned upside down
        return {(GW - 1 - x, GH - 1 - y) for x, y in glyph("6")}
    pts = []
    for st in GLYPHS[ch]:
        for i in range(201):
            t = i / 200
            if st[0] == "l":
                pts.append((st[1] + (st[3] - st[1]) * t, st[2] + (st[4] - st[2]) * t))
            else:
                a = math.radians(st[5] + (st[6] - st[5]) * t)
                pts.append((st[1] + st[3] * math.sin(a), st[2] - st[4] * math.cos(a)))
    return {(x, y) for x in range(GW) for y in range(GH)
            if min(math.hypot(px - x - .5, py - y - .5) for px, py in pts) <= PEN}


def text_pixels(txt, colon=True, hide=()):
    cells = [3 if c == ":" else GW for c in txt]
    x = (W - sum(cells) - 3 * (len(txt) - 1)) // 2
    out = set()
    for i, c in enumerate(txt):
        if c == ":":
            if colon:
                out |= {(x + a, y + b + 5) for a in range(3) for b in range(3) for y in (5, 13)}
        elif i not in hide:
            out |= {(x + a, b + 5) for a, b in glyph(c)}
        x += cells[i] + 3
    return out


def quarter_steps():
    """{(c, y): q} for the upper right quarter: c = column right of the middle,
    q = 0..199 from 12 o'clock. The other quarters are mirror images."""
    n = BAR_STEPS // 4
    return {(x - W // 2, y): min(n - 1, int(s / (PERIM / 4) * n))
            for (x, y), s in frame_pixels().items() if x >= W // 2 and y < H // 2}


def lit_frame(erased):
    """Pixels still lit when `erased` of BAR_STEPS positions are gone."""
    n, out = BAR_STEPS // 4, set()
    for (c, y), q in quarter_steps().items():
        r, l, b = W // 2 + c, W // 2 - 1 - c, H - 1 - y
        for p, k in (((r, y), q), ((r, b), 2 * n - 1 - q), ((l, b), 2 * n + q), ((l, y), 4 * n - 1 - q)):
            if k >= erased:
                out.add(p)
    return out


def main():
    frame = frame_pixels()
    screens = [
        ("Zegar (dwukropek miga co sekundę)", text_pixels("12:34"), None),
        ("Ustawianie: miga godzina", text_pixels("12:34", hide=(0, 1)), None),
        ("Minutnik gotowy, pełna ramka", text_pixels("2:00"), 1.0),
        ("Odliczanie, zostało 1:18 z 2:00", text_pixels("1:18"), 78 / 120),
        ("Odliczanie, zostało 9:56 z 60:00", text_pixels("9:56"), 596 / 3600),
        ("Sygnał: 0:00, ramka pusta", text_pixels("0:00"), 0.0),
    ]
    z, cw, ch = 14, 25.6 * 14 + 40, 10.6 * 14 + 50     # px per mm
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g" font-family="Helvetica,Arial,sans-serif" font-size="14">' % (2 * cw, 3 * ch + 10),
         '<rect width="100%" height="100%" fill="#e9e7e2"/>']
    for k, (label, text, left) in enumerate(screens):
        x0, y0 = 20 + (k % 2) * cw, 30 + (k // 2) * ch
        o.append('<text x="%g" y="%g" fill="#333">%s</text>' % (x0, y0 - 8, label))
        o.append('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="#0b0d12"/>' % (x0, y0, WIN_W * z, WIN_H * z, WIN_H * z / 2))
        px = set(text)
        if left is not None:
            px |= lit_frame(round(BAR_STEPS * (1 - left)))
        ax, ay, s = x0 + (WIN_W - W * PITCH) / 2 * z, y0 + (WIN_H - H * PITCH) / 2 * z, PITCH * z
        o.append('<path fill="#d9f1ff" d="%s"/>' % "".join("M%.2f %.2fh%.2fv%.2fh-%.2fz" % (ax + x * s, ay + y * s, s * .92, s * .92, s * .92) for x, y in sorted(px)))
    o.append("</svg>")
    path = os.path.join(os.path.dirname(__file__), "..", "docs", "img", "attiny85-podglad.svg")
    open(path, "w").write("\n".join(o) + "\n")
    assert not set(frame) & set().union(*(t for _, t, _ in screens)), "text touches the frame"
    print("frame: %d px, %d px along the path" % (len(frame), round(PERIM)))
    # distance from the outermost lit pixel corner to the window edge
    gap = min(WIN_H / 2 - math.hypot(max(0, abs((x + a - W / 2) * PITCH) - (WIN_W - WIN_H) / 2), (y + b - H / 2) * PITCH)
              for x, y in frame for a in (0, 1) for b in (0, 1))
    print("frame width: %d px (columns %d..%d)" % (2 * SX + H, min(x for x, _ in frame), max(x for x, _ in frame)))
    print("gap frame - window edge: %.2f mm top/bottom, %.2f mm left/right, %.2f mm smallest (panel centred)" % (
        (WIN_H - H * PITCH) / 2, (WIN_W - (2 * SX + H) * PITCH) / 2, gap))
    print("full 128x32 rectangle corner - window edge: %.2f mm" % (WIN_H / 2 - math.hypot(W * PITCH / 2 - (WIN_W - WIN_H) / 2, H * PITCH / 2)))


if __name__ == "__main__":
    main()
