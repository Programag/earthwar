"""Głębinowa Wiedźma v2 - krągła sylwetka (klepsydra), suknia syrenia, macki; tusz + szare markery + żółte akcenty."""
import math, random
import numpy as np
random.seed(4)
W, H = 1600, 1100
INK = '#151216'; SKIN = '#e6e1ea'; CLOTH = '#24202a'; CLOTH2 = '#3a343e'; CLOTH3 = '#5a5360'; YEL = '#f2c230'

def hem(x0, x1, y, amp, n, down=True):
    step = (x1 - x0) / n; s = ''
    for i in range(n):
        a = x0 + i * step; b = a + step
        s += f' Q{a + step / 2:.1f},{y + (amp if down else -amp):.1f} {b:.1f},{y:.1f}'
    return s

def smooth(pts, it=3):
    P = np.array(pts, float)
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]): Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q.append(P[-1]); P = np.array(Q)
    return P

def tentacle(pts, w0, w1, col=INK, suckers=True, sucker_col='#8f8794'):
    P = smooth(pts); n = len(P); L, R = [], []
    for i in range(n):
        d = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]; d = d / (np.linalg.norm(d) + 1e-9); nn = np.array([-d[1], d[0]])
        w = w0 + (w1 - w0) * (i / (n - 1)) ** 0.8
        L.append(P[i] + nn * w / 2); R.append(P[i] - nn * w / 2)
    path = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in L) + ' L' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in R[::-1]) + 'Z'
    s = f'<path d="{path}" fill="{col}"/>'
    if suckers:
        for i in range(2, n - 3, 3):
            x, y = R[i] * 0.72 + P[i] * 0.28; r = max(1.2, (w0 + (w1 - w0) * (i / (n - 1))) * 0.16)
            s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{sucker_col}"/>'
    return s

def lock(root, direction, length, curl, w0, w1, suck=False, turns=1.3):
    x, y = root; dx, dy = direction; n = 10; pts = [(x, y)]; sg = 1 if dx >= 0 else -1
    for i in range(1, n + 1):
        t = i / n; pts.append((x + dx * length * t + 18 * math.sin(t * 3.2) * sg, y + dy * length * t))
    ex, ey = pts[-1]; r = curl; a0 = math.atan2(dy, dx) - math.pi / 2 * sg
    cx, cy = ex - r * math.cos(a0), ey - r * math.sin(a0)
    for k in range(1, 16):
        a = a0 + sg * turns * 2 * math.pi * k / 15; rr = r * (1 - 0.75 * k / 15)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return tentacle(pts, w0, w1, suckers=suck)

def eye(cx, cy, flip=1, look=(2, 1), lid=0):
    lx, ly = look
    s = f'''<path d="M{cx-30*flip},{cy+2} Q{cx},{cy-40} {cx+28*flip},{cy-6} Q{cx+6*flip},{cy+38} {cx-30*flip},{cy+2}Z" fill="#fbf8f2"/>
    <circle cx="{cx+lx}" cy="{cy+ly+2}" r="21" fill="{INK}"/>
    <circle cx="{cx+lx}" cy="{cy+ly+2}" r="14.5" fill="none" stroke="{YEL}" stroke-width="5.5"/>
    <circle cx="{cx+lx}" cy="{cy+ly+2}" r="14.5" fill="none" stroke="#fff3a8" stroke-width="1.4" opacity=".8"/>
    <circle cx="{cx+lx}" cy="{cy+ly+2}" r="5" fill="{INK}"/>
    <circle cx="{cx+lx-8}" cy="{cy+ly-7}" r="5" fill="#fff"/><circle cx="{cx+lx+7}" cy="{cy+ly+10}" r="2" fill="#fff"/>'''
    if lid:   # heavy upper lid for the angry / sly look
        s += f'<path d="M{cx-32*flip},{cy-4} Q{cx},{cy-46} {cx+32*flip},{cy-10} L{cx+30*flip},{cy-6+lid} Q{cx},{cy-22+lid} {cx-30*flip},{cy+lid}Z" fill="{SKIN}"/>'
    s += f'''<path d="M{cx-34*flip},{cy+4+lid*.6} Q{cx-4*flip},{cy-44+lid} {cx+34*flip},{cy-10+lid*.4} L{cx+46*flip},{cy-20+lid*.3} Q{cx+38*flip},{cy-4} {cx+30*flip},{cy-2} Q{cx},{cy-33+lid} {cx-30*flip},{cy+6+lid*.6}Z" fill="{INK}"/>
    <path d="M{cx-24*flip},{cy+24} Q{cx},{cy+40} {cx+26*flip},{cy+16}" fill="none" stroke="#6d6670" stroke-width="3" opacity=".55"/>
    <path d="M{cx-20*flip},{cy+32} Q{cx},{cy+46} {cx+22*flip},{cy+26}" fill="none" stroke="#6d6670" stroke-width="2" opacity=".35"/>'''
    return s

def aeye(cx, cy, f=1, look=(0, 0), lid=0, iris=YEL):
    """almond anime eye: f=1 left eye (outer corner at -x), f=-1 right eye"""
    lx, ly = look
    o = -f   # outer direction
    g = f'<path d="M{cx+30*o},{cy+2} Q{cx+8*o},{cy-26} {cx-18*o},{cy-12} Q{cx-22*o},{cy+6} {cx-16*o},{cy+14} Q{cx+6*o},{cy+22} {cx+30*o},{cy+2}Z" fill="#fbf8f2"/>'
    g += f'<ellipse cx="{cx+lx}" cy="{cy+ly}" rx="15" ry="19" fill="{INK}"/>'
    g += f'<ellipse cx="{cx+lx}" cy="{cy+ly}" rx="10.5" ry="14" fill="none" stroke="{iris}" stroke-width="4.5"/>'
    g += f'<ellipse cx="{cx+lx}" cy="{cy+ly+5}" rx="9" ry="7" fill="{iris}" opacity=".35"/>'
    g += f'<ellipse cx="{cx+lx}" cy="{cy+ly}" rx="2.6" ry="8" fill="{INK}"/>'                     # slit pupil
    g += f'<circle cx="{cx+lx-5}" cy="{cy+ly-8}" r="4.2" fill="#fff"/><circle cx="{cx+lx+5}" cy="{cy+ly+8}" r="1.8" fill="#fff"/>'
    if lid: g += f'<path d="M{cx+36*o},{cy} Q{cx+8*o},{cy-30} {cx-28*o},{cy-14} L{cx-26*o},{cy-14+lid} Q{cx+8*o},{cy-22+lid} {cx+34*o},{cy+2+lid*.4}Z" fill="{SKIN}"/>'
    # heavy upper lash line with flicks at the outer corner, thin lower line
    g += f'<path d="M{cx-20*o},{cy-10+lid*.6} Q{cx+6*o},{cy-32+lid} {cx+34*o},{cy-2+lid*.3} L{cx+46*o},{cy-12} L{cx+36*o},{cy+2} L{cx+44*o},{cy+4} L{cx+30*o},{cy+6} Q{cx+6*o},{cy-24+lid} {cx-18*o},{cy-6+lid*.6}Z" fill="{INK}"/>'
    g += f'<path d="M{cx-14*o},{cy+15} Q{cx+6*o},{cy+24} {cx+28*o},{cy+6}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
    g += f'<path d="M{cx-18*o},{cy+24} Q{cx+4*o},{cy+32} {cx+26*o},{cy+18}" fill="none" stroke="#6d6670" stroke-width="2" opacity=".35"/>'
    return g

def head(expr='smirk', crown=True, backhair=False):
    g = ''
    if backhair:
        g += f'<path d="M-96,36 C-140,90 -150,150 -128,196 C-112,230 -136,250 -120,272 C-104,256 -96,240 -86,236 C-80,256 -60,262 -48,250 L48,250 C60,262 80,256 86,236 C96,240 104,256 120,272 C136,250 112,230 128,196 C150,150 140,90 96,36 C60,-24 -60,-24 -96,36Z" fill="{INK}"/>'
        g += f'<path d="M-120,120 q-14,60 4,110 M120,120 q14,60 -4,110" stroke="#fff" stroke-width="2" opacity=".3" fill="none"/>'
    # fin ears (monster) behind the face
    for f in (1, -1):
        g += f'<path d="M{-62*f},104 C{-96*f},84 {-112*f},96 {-118*f},120 C{-104*f},118 {-100*f},128 {-108*f},140 C{-92*f},136 {-82*f},146 {-64*f},134Z" fill="#cfc8d4" stroke="{INK}" stroke-width="2.5"/>'
        g += f'<path d="M{-70*f},110 L{-108*f},120 M{-70*f},120 L{-102*f},136" stroke="#8f8794" stroke-width="1.6"/>'
    # slimmer, softer face with a small pointed chin
    g += f'<path d="M-64,58 C-68,120 -42,166 0,186 C42,166 68,120 64,58 Z" fill="{SKIN}" stroke="{INK}" stroke-width="2.6"/>'
    g += f'<path d="M-58,116 C-48,146 -28,166 0,178" fill="none" stroke="#9c94a0" stroke-width="5" opacity=".3"/>'
    lid = 8 if expr == 'hiss' else 0; look = (4, 1) if expr == 'smirk' else (-3, 2)
    g += aeye(-34, 112, 1, look, lid) + aeye(34, 112, -1, look, lid)
    # thin arched brows
    if expr == 'hiss':
        g += f'<path d="M-52,80 Q-36,82 -16,92" stroke="{INK}" stroke-width="3" fill="none"/><path d="M52,80 Q36,82 16,92" stroke="{INK}" stroke-width="3" fill="none"/>'
    else:
        g += f'<path d="M-54,82 Q-38,70 -16,76" stroke="{INK}" stroke-width="2.6" fill="none"/><path d="M54,82 Q38,70 16,76" stroke="{INK}" stroke-width="2.6" fill="none"/>'
    g += f'<path d="M3,132 q-4,6 -1,9" stroke="#8a8290" stroke-width="2" fill="none"/>'                 # nose shadow
    g += f'<ellipse cx="-40" cy="138" rx="13" ry="6" fill="#e58aa0" opacity=".35"/><ellipse cx="40" cy="138" rx="13" ry="6" fill="#e58aa0" opacity=".35"/>'
    # scale freckles at the temples (monster detail)
    for x, y in ((-56, 96), (-58, 104), (-52, 101), (56, 96), (58, 104), (52, 101)):
        g += f'<path d="M{x-3},{y} q3,-4 6,0 q-3,3 -6,0Z" fill="#8f8794"/>'
    if expr == 'hiss':
        g += f'<path d="M-22,150 Q0,180 24,150 Q0,158 -22,150Z" fill="#3c0d20" stroke="{INK}" stroke-width="2.2"/>'
        g += f'<path d="M-16,152 l3,9 l3,-8 l3,8 l3,-8 l3,8 l3,-8 l3,8 l3,-9" fill="#fff" stroke="{INK}" stroke-width="1.2"/>'
    else:
        # full lips, dark plum lipstick, a sly smile with one fang
        g += f'<path d="M-15,154 Q-6,148 0,151 Q6,148 15,154 Q6,163 0,163 Q-6,163 -15,154Z" fill="#5a1f3c" stroke="{INK}" stroke-width="1.8"/>'
        g += f'<path d="M-15,154 Q0,158 15,154" stroke="{INK}" stroke-width="1.6" fill="none"/><path d="M15,154 q5,-1 7,-5" stroke="{INK}" stroke-width="1.6" fill="none"/>'
        g += f'<path d="M7,156 l2,7 l3,-7" fill="#fff" stroke="{INK}" stroke-width="1.2"/>'
        g += f'<path d="M-6,151 q3,-1 5,1" stroke="#c58aa6" stroke-width="1.6" fill="none"/>'
    # swept bangs (to her right), soft pointed strands
    g += f'<path d="M-84,96 C-98,20 -40,-30 6,-30 C52,-30 96,16 84,96 C80,74 74,60 66,96 C64,66 56,48 44,34 C46,58 42,76 30,92 C30,64 22,44 8,30 C8,54 0,70 -14,84 C-10,60 -18,42 -30,30 C-36,52 -48,64 -62,72 C-60,56 -64,46 -70,40 C-76,58 -80,74 -84,96Z" fill="{INK}"/>'
    # long side locks framing the face
    g += f'<path d="M-80,80 C-96,150 -86,210 -100,260 Q-82,246 -74,216 Q-70,190 -66,160 Z" fill="{INK}"/><path d="M80,80 C96,150 86,210 100,260 Q82,246 74,216 Q70,190 66,160 Z" fill="{INK}"/>'
    g += f'<path d="M-34,-18 q-24,40 -38,86 M14,-24 q16,30 34,68 M-6,-26 q-6,30 -12,54" stroke="#fff" stroke-width="2" opacity=".4" fill="none"/>'
    if crown:
        g += f'<path d="M-44,-20 L-36,-52 L-22,-28 L-10,-62 L0,-30 L12,-64 L22,-28 L36,-54 L44,-20 Q0,-8 -44,-20Z" fill="#b9b2bd" stroke="{INK}" stroke-width="3"/>'
        g += f'<circle cx="0" cy="-36" r="7" fill="#fff8d0" stroke="{INK}" stroke-width="2"/>'
        for x in (-30, -14, 18, 32): g += f'<circle cx="{x}" cy="-24" r="3.5" fill="#8f8794" stroke="{INK}" stroke-width="1.2"/>'
    return g

# hourglass gown contour (right half; mirrored for the left): shoulder, bust, waist, hip, thigh, knee, flare
RIGHT = [(46, 212), (70, 226), (78, 262), (76, 300), (60, 336), (44, 370), (66, 410), (104, 446), (122, 494),
         (118, 552), (102, 612), (80, 668), (72, 700), (100, 740), (152, 780), (204, 812)]

LEFT = [(46, 212), (68, 222), (74, 260), (72, 300), (58, 338), (46, 374), (58, 414), (86, 452), (100, 498),
        (98, 556), (88, 614), (74, 668), (70, 700), (100, 740), (152, 780), (204, 812)]
def gown(back=False):
    R = smooth([(x + 8 * max(0, min(1, (y - 380) / 80)) * max(0, min(1, (700 - y) / 120)), y) for x, y in RIGHT], 3)
    Lp = [(-x, y) for x, y in smooth(LEFT, 3)[::-1]]
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in Lp) + ' L' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in R)
    d += hem(200, -200, 812, -26, 10, False)[0:0]          # (closed below by the frill layers)
    g = f'<path d="{d} Z" fill="url(#gownShade)" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
    g += f'<path d="M74,262 C82,300 64,334 52,370 C70,404 118,446 128,494 C126,560 110,616 86,668" stroke="#fff" stroke-width="2.4" opacity=".55" fill="none" stroke-linecap="round"/>'
    # marker shading: side of the bodice, under the bust, along the hips/thighs -> shows the curves
    g += f'<path d="M58,232 C72,262 70,300 54,334 C46,352 44,366 50,380" stroke="#4d4652" stroke-width="10" opacity=".55" fill="none" stroke-linecap="round"/>'
    g += f'<path d="M62,392 C96,420 114,456 114,500 C112,560 98,616 76,666" stroke="#4d4652" stroke-width="12" opacity=".5" fill="none" stroke-linecap="round"/>'
    g += f'<path d="M-62,392 C-96,420 -114,456 -114,500" stroke="#4d4652" stroke-width="8" opacity=".35" fill="none" stroke-linecap="round"/>'
    g += f'<path d="M-104,470 C-90,490 -70,500 -40,500 M104,470 C90,490 70,500 40,500" stroke="#fff" stroke-width="2" opacity=".25" fill="none"/>'
    g += f'<path d="M-40,410 C-30,470 -14,540 -6,640" stroke="#4d4652" stroke-width="7" opacity=".4" fill="none"/>'
    if not back:
        g += f'<path d="M-66,268 Q-30,300 0,288 Q30,300 66,268" stroke="#4d4652" stroke-width="4" opacity=".7" fill="none"/>'      # bust line
        g += f'<path d="M-44,330 Q0,316 44,330 L36,378 Q0,366 -36,378Z" fill="#2f2a35" stroke="{INK}" stroke-width="2.5"/>'      # corset belt
        for k in range(4): g += f'<path d="M-10,{338 + k * 9} l20,6 M10,{338 + k * 9} l-20,6" stroke="#8d8592" stroke-width="1.8"/>'
        g += f'<path d="M-58,232 Q0,250 58,232" stroke="#8d8592" stroke-width="2" fill="none"/>'
        g += f'<path d="M2,380 C6,470 10,560 12,660" stroke="#5c5562" stroke-width="2" fill="none"/>'                          # front seam
    else:
        g += f'<path d="M0,226 L0,380" stroke="#8d8592" stroke-width="2"/>' + ''.join(f'<path d="M-8,{236 + k * 18} l16,8 M8,{236 + k * 18} l-16,8" stroke="#8d8592" stroke-width="1.8"/>' for k in range(8))
    # jellyfish frill layers from the knee flare
    g += f'<path d="M-204,812 L204,812 L214,896 L-214,896Z" fill="{CLOTH}"/>'
    g += f'<path d="M-202,806 {hem(-202, 202, 806, 30, 11)} L208,858 {hem(208, -208, 858, 22, 11, False)} Z" fill="{CLOTH2}" stroke="{INK}" stroke-width="2.5"/>'
    g += f'<path d="M-212,852 {hem(-212, 212, 852, 34, 12)} L216,900 {hem(216, -216, 900, 20, 12, False)} Z" fill="{CLOTH3}" stroke="{INK}" stroke-width="2.5"/>'
    for k in range(9):
        x = -170 + k * 42
        g += f'<path d="M{x * .32:.0f},{712} Q{x * .7:.0f},{760} {x:.0f},{806}" stroke="#4d4652" stroke-width="8" opacity=".5" fill="none" stroke-linecap="round"/>'
    g += f'<path d="M-200,812 Q0,826 200,812" stroke="#fff" stroke-width="2" opacity=".3" fill="none"/>'
    return g

def figure(ox, oy, sc=1.0, back=False):
    g = f'<g transform="translate({ox},{oy}) scale({sc})">'
    # back hair mass + curling locks, a few ending as tentacles with suckers
    g += f'<path d="M-92,40 C-140,110 -146,250 -120,360 L120,360 C146,250 140,110 92,40 C60,-20 -60,-20 -92,40Z" fill="{INK}"/>'
    for rx, ddx, L, c, w0, suck in [(-82, -0.6, 330, 36, 48, False), (-70, -0.28, 470, 40, 44, True), (-96, -0.95, 150, 28, 36, False),
                                    (-48, -0.12, 560, 30, 34, True),
                                    (82, 0.6, 330, 36, 48, False), (70, 0.28, 470, 40, 44, True), (96, 0.95, 150, 28, 36, False),
                                    (48, 0.12, 560, 30, 34, True)]:
        g += lock((rx, 130 + abs(rx) * 0.4), (ddx, 1.0), L, c, w0, 5, suck=suck)
    for k in range(7):
        x = -100 + k * 33
        g += f'<path d="M{x},{80 + abs(k - 3) * 10} q{8 + k},{100} {-6 + k * 3},{230}" fill="none" stroke="#fff" stroke-width="2" opacity=".3" stroke-linecap="round"/>'
    # tentacles from under the hem instead of feet
    for pts, w0 in (([(-90, 880), (-120, 930), (-90, 970), (-140, 1000)], 26), ([(-20, 892), (-30, 950), (10, 990), (-10, 1024)], 26),
                    ([(50, 890), (70, 946), (40, 990), (80, 1016)], 24), ([(120, 878), (160, 920), (140, 962), (190, 980)], 24)):
        g += tentacle(pts, w0, 4, col='#2c2730', sucker_col='#a59cab')
    # neck + gown
    g += f'<path d="M-14,184 L-16,220 L16,220 L14,184Z" fill="#d6d0d9" stroke="{INK}" stroke-width="2.5"/>'
    g += gown(back)
    # high frilled collar
    g += f'<path d="M-44,198 {hem(-44, 44, 198, -14, 6, False)} L40,226 {hem(40, -40, 226, 12, 6)} Z" fill="#2b262d" stroke="{INK}" stroke-width="2.5"/>'
    # left arm (image left): reaches out with the lantern; puffed shoulder
    g += f'<path d="M-62,222 C-90,206 -112,220 -110,250 C-130,276 -160,300 -186,318 L-166,344 C-134,318 -104,298 -84,280 C-72,262 -64,244 -62,222Z" fill="{CLOTH}" stroke="{INK}" stroke-width="3"/>'
    g += f'<path d="M-196,308 {hem(-196, -160, 308, -12, 3, False)} L-152,350 {hem(-152, -188, 350, 10, 3)}Z" fill="{CLOTH2}" stroke="{INK}" stroke-width="2"/>'
    # right arm (image right): hand on the hip
    g += f'<path d="M62,222 C90,206 112,220 112,250 C134,296 150,340 146,380 C142,408 130,428 118,440 L100,424 C112,410 122,394 122,374 C118,330 100,290 78,262Z" fill="{CLOTH}" stroke="{INK}" stroke-width="3"/>'
    if not back:
        g += f'<path d="M-190,338 q-20,6 -26,24 q10,0 10,6 q8,-4 12,4 q10,-10 18,-22Z" fill="{SKIN}" stroke="{INK}" stroke-width="2.5"/>'
        g += f'<path d="M118,440 q-4,16 -20,20 q-10,-2 -14,-10 q8,-6 6,-14 q12,-6 28,4Z" fill="{SKIN}" stroke="{INK}" stroke-width="2.5"/>'
        g += f'<path d="M-200,362 l-6,10 M-192,366 l-4,10" stroke="{INK}" stroke-width="2"/>'      # claws
    # head (big anime head) on top
    if not back:
        g += f'<g transform="translate(0,186) rotate(-5) scale(1.3) translate(0,-188)">{head("smirk")}</g>'
    else:
        g += f'<g transform="translate(0,186) scale(1.3) translate(0,-188)"><path d="M-82,90 C-92,20 -40,-25 0,-25 C40,-25 92,20 82,90 C62,150 -62,150 -82,90Z" fill="{INK}"/>'
        g += f'<path d="M-44,-14 L-36,-46 L-22,-22 L-10,-56 L0,-24 L12,-58 L22,-22 L36,-48 L44,-14 Q0,-2 -44,-14Z" fill="#b9b2bd" stroke="{INK}" stroke-width="3"/></g>'
    g += '</g>'
    return g

def lantern(x, y, sc=1.0):
    return f'''<g transform="translate({x},{y}) scale({sc})">
      <path d="M10,150 C-4,60 -20,-60 -10,-190 C0,-220 30,-230 46,-214" stroke="#f3efe6" stroke-width="12" fill="none" stroke-linecap="round"/>
      <path d="M10,150 C-4,60 -20,-60 -10,-190 C0,-220 30,-230 46,-214" stroke="{INK}" stroke-width="7" fill="none" stroke-linecap="round"/>
      <path d="M46,-214 q12,10 8,28" stroke="{INK}" stroke-width="3" fill="none"/>
      <circle cx="54" cy="-170" r="50" fill="url(#glow)"/>
      <circle cx="54" cy="-172" r="15" fill="#fff6b8" stroke="{INK}" stroke-width="3"/>
      <path d="M44,-176 q10,-12 20,0" stroke="{YEL}" stroke-width="3" fill="none"/></g>'''

def scribble(x, y, w, lines=3, size=11):
    s = ''
    for k in range(lines):
        d = f'M{x},{y + k * size * 1.6}'; xx = x
        while xx < x + w - 10:
            seg = random.uniform(6, 14); xx += seg
            d += f' q{seg / 2:.1f},{random.uniform(-size, size) * .5:.1f} {seg:.1f},0'
            if random.random() < .15: xx += 8; d += ' m8,0'
        s += f'<path d="{d}" fill="none" stroke="#3a343c" stroke-width="1.6" opacity=".75"/>'
    return s

MAIN_X, MAIN_Y, MAIN_S = 400, 120, 0.94
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
  <filter id="paper"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="3" seed="3"/><feColorMatrix values="0 0 0 0 .55  0 0 0 0 .5  0 0 0 0 .45  0 0 0 .08 0"/><feComposite in2="SourceGraphic" operator="over"/></filter>
  <filter id="rough"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="7"/><feDisplacementMap in="SourceGraphic" scale="3"/></filter>
  <linearGradient id="gownShade" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#1a171e"/><stop offset=".55" stop-color="#26212c"/><stop offset=".85" stop-color="#3b3443"/><stop offset="1" stop-color="#2a252f"/></linearGradient>
  <radialGradient id="glow"><stop offset="0" stop-color="#fff3a0" stop-opacity=".95"/><stop offset=".45" stop-color="{YEL}" stop-opacity=".45"/><stop offset="1" stop-color="{YEL}" stop-opacity="0"/></radialGradient>
</defs>
<rect width="{W}" height="{H}" fill="#f3efe6"/><rect width="{W}" height="{H}" filter="url(#paper)" fill="#f3efe6"/>
<g filter="url(#rough)">
  {figure(MAIN_X, MAIN_Y, MAIN_S)}
  {lantern(MAIN_X - 186 * MAIN_S, MAIN_Y + 345 * MAIN_S, MAIN_S)}
  {figure(1010, 590, 0.42, back=True)}
  {figure(1215, 590, 0.42)}
  <g transform="translate(1000,95) scale(1.05)">{head('smirk', backhair=True)}</g>
  <g transform="translate(1300,95) scale(1.05)">{head('hiss', crown=False, backhair=True)}<path d="M-80,90 C-90,20 -40,-25 0,-25 C40,-25 90,20 80,90" fill="none"/></g>
</g>
<g font-family="DejaVu Sans" font-size="15" fill="#3a343c">
  <text x="966" y="372">spokojna</text><text x="1272" y="372">syczy</text>
  <text x="990" y="1035">tył</text><text x="1190" y="1035">przód</text>
</g>
{scribble(930, 392, 220, 2)}{scribble(1230, 392, 220, 2)}
<g transform="translate(1420,600)">
  <rect width="36" height="36" fill="{INK}"/><rect y="44" width="36" height="36" fill="{CLOTH2}"/>
  <rect y="88" width="36" height="36" fill="{SKIN}" stroke="{INK}"/><rect y="132" width="36" height="36" fill="{YEL}"/>
  {scribble(46, 14, 110, 1, 8)}{scribble(46, 58, 110, 1, 8)}{scribble(46, 102, 110, 1, 8)}{scribble(46, 146, 110, 1, 8)}
</g>
<text x="930" y="1080" font-family="DejaVu Serif" font-style="italic" font-size="44" fill="{INK}">Głębinowa Wiedźma</text>
<path d="M930,1090 q170,10 400,-4" stroke="{INK}" stroke-width="2.5" fill="none"/>
</svg>'''
open('glebinowa_wiedzma.svg', 'w').write(svg)
