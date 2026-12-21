#!/usr/bin/env python3
"""Custom torso prints modelled on the reference clip (plain 973 torso + flat print polygons on its front face).

Front face of 973: plane z = -10, x from +-12 (top, y=0) to +-19 (y>=29), y from 0 (neck) to 32 (waist).
+X = viewer's right (figure's left). Writes ldraw/parts/xtorso_*.dat.
"""
import math, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ldraw', 'parts')

BLACK, LBG, DBG, WHITE, DGREEN = 0, 71, 72, 15, 288
SILVER = 135            # pearl light grey
TAN_SHIRT = '0x2A88A62'
DARK_LINE = '0x2253022'  # dark green-black print on the woman's blouse
RED, DRED = 4, 320


class Print:
    def __init__(self):
        self.lines = []
        self.layer = 0

    def z(self, layer):
        return -10.0 - 0.04 * (layer + 1)

    def poly(self, col, pts, layer=0):
        """convex polygon (triangle fan)"""
        z = self.z(layer)
        for i in range(1, len(pts) - 1):
            a, b, c = pts[0], pts[i], pts[i + 1]
            # winding chosen so the normal faces -Z (out of the torso front, towards the viewer)
            (b, c) = (b, c) if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0 else (c, b)
            self.lines.append(f"3 {col} {a[0]:.3f} {a[1]:.3f} {z:.3f} {b[0]:.3f} {b[1]:.3f} {z:.3f} {c[0]:.3f} {c[1]:.3f} {z:.3f}")

    def line(self, col, pts, w=0.35, layer=1):
        """polyline of width w"""
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L * w / 2, dx / L * w / 2
            self.poly(col, [(x1 + nx, y1 + ny), (x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], layer)
        for (x, y) in pts[1:-1]:                      # round joints
            self.circle(col, x, y, w / 2, layer, n=8)

    def circle(self, col, x, y, r, layer=2, n=12):
        self.poly(col, [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)], layer)

    def mirror(self, fn):
        fn(1); fn(-1)

    def save(self, name, title):
        with open(os.path.join(OUT, name), 'w') as f:
            f.write(f"0 {title}\n0 Name: {name}\n0 Author: generated (recreation)\n0 !LDRAW_ORG Unofficial_Part\n"
                    "0 BFC CERTIFY CCW\n\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 973.dat\n" + "\n".join(self.lines) + "\n")


# ------------------------------------------------------------------ the man: black suit
p = Print()
p.poly(LBG, [(-5.2, 0.0), (5.2, 0.0), (0.0, 13.5)], layer=0)                   # light grey shirt
p.poly(WHITE, [(-5.2, 0.0), (-3.6, 0.0), (-1.6, 3.2), (-2.6, 3.6)], layer=1)   # shirt collar tips
p.poly(WHITE, [(5.2, 0.0), (3.6, 0.0), (1.6, 3.2), (2.6, 3.6)], layer=1)
p.poly(BLACK, [(-1.4, 0.4), (1.4, 0.4), (1.0, 2.6), (-1.0, 2.6)], layer=2)     # tie knot
p.poly(BLACK, [(-1.0, 2.6), (1.0, 2.6), (1.7, 11.5), (0.0, 13.2), (-1.7, 11.5)], layer=2)
for (x, y) in [(-0.6, 4.5), (0.5, 6.0), (-0.4, 7.8), (0.7, 9.4), (-0.7, 10.6), (0.3, 12.0), (0.2, 3.4)]:
    p.circle(LBG, x, y, 0.22, layer=3, n=6)                                    # dotted tie
p.mirror(lambda s: p.line(DBG, [(s * 5.2, 0.2), (s * 9.6, 7.4), (s * 7.6, 8.9), (s * 0.4, 18.0)], w=0.32))  # lapels
p.line(DBG, [(0.4, 18.0), (2.6, 32.0)], w=0.3); p.line(DBG, [(-0.4, 18.0), (-2.6, 32.0)], w=0.3)
p.circle(DBG, 0.0, 20.5, 0.55, layer=2)                                         # button
p.poly(WHITE, [(9.2, 14.6), (13.2, 14.6), (12.7, 13.0), (11.6, 13.9), (10.8, 12.7), (9.9, 13.7)], layer=2)  # pocket square
p.line(DBG, [(8.6, 14.7), (13.8, 14.7)], w=0.3)
p.mirror(lambda s: p.line(DBG, [(s * 8.5, 24.5), (s * 15.0, 24.5)], w=0.3))     # side pockets
p.save('xtorso_man.dat', 'Minifig Torso with Black Suit, Grey Shirt, Dotted Tie and Pocket Square (recreation)')

# ------------------------------------------------------------------ the woman: sand-green military blouse
p = Print()
p.mirror(lambda s: p.poly(DARK_LINE, [(s * 1.0, 0.6), (s * 6.5, 0.4), (s * 7.2, 1.3), (s * 1.6, 1.6)], layer=0))  # collar band
p.mirror(lambda s: p.line(DARK_LINE, [(s * 1.2, 1.4), (s * 8.8, 1.6), (s * 5.8, 7.0), (s * 1.2, 1.4)], w=0.38))   # collar wings
p.line(DARK_LINE, [(0.6, 1.6), (0.9, 32.0)], w=0.34)                           # placket
for y in (9.5, 17.0, 24.5):
    p.circle(DARK_LINE, 2.3, y, 0.95, layer=2); p.circle('0x2687C66', 2.1, y - 0.2, 0.45, layer=3)   # buttons
p.mirror(lambda s: p.line(DARK_LINE, [(s * 5.5, 10.0), (s * 13.5, 10.0), (s * 13.2, 12.6), (s * 9.5, 13.6), (s * 5.8, 12.6), (s * 5.5, 10.0)], w=0.3))  # pocket flaps
p.mirror(lambda s: p.circle(DARK_LINE, s * 9.5, 12.4, 0.5, layer=2))
p.save('xtorso_woman.dat', 'Minifig Torso with Military Blouse, Collar, Pocket Flaps and Buttons (recreation)')

# ------------------------------------------------------------------ the officer: dark grey tunic
p = Print()
p.poly(TAN_SHIRT, [(-6.0, 0.0), (6.0, 0.0), (0.0, 11.5)], layer=0)             # tan shirt
p.poly(BLACK, [(-1.3, 0.4), (1.3, 0.4), (0.9, 2.4), (-0.9, 2.4)], layer=1)     # black tie
p.poly(BLACK, [(-0.9, 2.4), (0.9, 2.4), (1.2, 8.8), (0.0, 10.2), (-1.2, 8.8)], layer=1)
p.mirror(lambda s: p.poly(BLACK, [(s * 5.8, 0.3), (s * 11.8, 0.6), (s * 12.6, 6.0), (s * 8.0, 7.0)], layer=1))   # collar tabs
p.mirror(lambda s: p.line(SILVER, [(s * 5.8, 0.3), (s * 11.8, 0.6), (s * 12.6, 6.0), (s * 8.0, 7.0), (s * 5.8, 0.3)], w=0.32, layer=2))
p.mirror(lambda s: [p.circle(SILVER, s * x, y, 0.42, layer=3) for x, y in ((8.8, 2.6), (10.4, 4.2))])           # rank pips
p.mirror(lambda s: p.line(SILVER, [(s * 8.0, 7.0), (s * 13.2, 9.6), (s * 10.0, 11.0), (s * 0.4, 13.6)], w=0.3))   # lapel piping
p.line(BLACK, [(0.0, 13.2), (0.0, 32.0)], w=0.35)                               # front edge
for y in (16.0, 21.0, 26.0, 30.5):
    p.circle(SILVER, 1.7, y, 0.65, layer=2); p.circle(DBG, 1.5, y - 0.15, 0.3, layer=3)   # buttons
p.mirror(lambda s: p.line(BLACK, [(s * 5.2, 15.0), (s * 14.5, 15.0), (s * 14.2, 17.4), (s * 9.8, 18.4), (s * 5.4, 17.4), (s * 5.2, 15.0)], w=0.3))  # breast pocket flaps
# decorations (neutral): ribbon bar on the right chest, ribbon + cross on the left, two round badges
for i, c in enumerate([RED, WHITE, BLACK, '0x23C8A3C', RED, '0x2E0C050']):
    p.poly(c, [(6.6 + i * 1.15, 12.6), (7.7 + i * 1.15, 12.6), (7.7 + i * 1.15, 13.9), (6.6 + i * 1.15, 13.9)], layer=2)
p.poly(RED, [(-11.6, 12.4), (-9.8, 12.0), (-8.6, 16.0), (-10.4, 16.4)], layer=2)
p.poly(WHITE, [(-11.0, 12.3), (-10.4, 12.2), (-9.2, 16.2), (-9.8, 16.3)], layer=3)
cx, cy = -9.6, 20.0                                                            # cross pattee, black with silver rim
for a in range(4):
    ang = a * math.pi / 2
    def rot(x, y): return (cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang))
    p.poly(SILVER, [rot(-0.8, 0), rot(0.8, 0), rot(1.9, 2.6), rot(-1.9, 2.6)], layer=2)
    p.poly(BLACK, [rot(-0.5, 0.2), rot(0.5, 0.2), rot(1.5, 2.3), rot(-1.5, 2.3)], layer=3)
p.circle(SILVER, -13.6, 24.6, 1.5, layer=2); p.circle(BLACK, -13.6, 24.6, 1.05, layer=3)
p.circle('0x2B08D4A', -5.8, 24.6, 1.5, layer=2); p.circle(BLACK, -5.8, 24.6, 0.9, layer=3)
p.mirror(lambda s: p.line(BLACK, [(s * 7.0, 27.5), (s * 16.5, 27.5)], w=0.3))   # lower pockets
p.save('xtorso_officer.dat', 'Minifig Torso with Grey Officer Tunic, Collar Tabs, Tan Shirt and Decorations (recreation)')
print('written to', OUT)
