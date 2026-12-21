"""Soft fabric curtain as an LDraw part (vertical sheet with folds), 60 x 320 LDU, hangs from y=0 down."""
import math, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ldraw', 'parts', 'xcurtain.dat')
W, H, NX, NY = 60.0, 320.0, 48, 40
def z(x, y):
    return 4.5 * math.sin(2 * math.pi * x / 13.0) + 1.6 * math.sin(2 * math.pi * x / 5.3 + 1.1) + 0.8 * math.sin(y / 37.0 + x / 9.0)
lines = []
for i in range(NX):
    for j in range(NY):
        x0, x1 = -W / 2 + W * i / NX, -W / 2 + W * (i + 1) / NX
        y0, y1 = H * j / NY, H * (j + 1) / NY
        P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        q = ' '.join('%.3f %.3f %.3f' % (x, y, z(x, y)) for x, y in P)
        lines.append('4 16 ' + q)
open(OUT, 'w').write('0 Curtain with folds (generated)\n0 Name: xcurtain.dat\n0 BFC NOCERTIFY\n\n' + '\n'.join(lines) + '\n')
print('curtain written')
