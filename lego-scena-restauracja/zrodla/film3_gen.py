#!/usr/bin/env python3
"""1:1 recreation driven by frame-by-frame measurements of the reference clip.

shot 1 (frames 0-48)   : camera + man's head/arms/body solved from the reference (match/shot1_solution.json)
shot 2-3 (49-167)      : camera solved from the tracked eyes of the woman / officer (match/track23.json)
shot 4 (168-247)       : idem, officer close-up
fade 244-255, black until 289.
One unique LDraw model per reference frame; the reference itself repeats poses (on ones / twos), so do we.
"""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ldlib import *

MATCH = os.path.join(HERE, '..', 'match')
OUT = os.path.join(HERE, 'film3')
os.makedirs(os.path.join(OUT, 'ldr'), exist_ok=True)
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1440, 810)
ONLY = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None

BLACK, WHITE, DBG, SANDG, BLY, RB, DRED, RED, GREEN, PGOLD, DBROWN, TAN = 0, 15, 72, 378, 226, 70, 320, 4, 2, 297, 308, 19
MAN = dict(hair='3901.dat', hairC=BLACK, head='xhead_man.dat', torso='xtorso_man.dat', torsoC=BLACK, legC=BLACK)
WOMAN = dict(hair='85974.dat', hairC='0x2F8E48A', head='xhead_woman.dat', torso='xtorso_woman.dat', torsoC=SANDG, legC=SANDG)
OFFICER = dict(hair='3901.dat', hairC=RB, head='xhead_officer.dat', torso='xtorso_officer.dat', torsoC='0x24A4E54', legC='0x24A4E54')


def cam_dict(pos, cy, cp, fov):
    Rc = Ry(D(cy))[:3, :3] @ Rx(D(cp))[:3, :3]
    tgt = np.asarray(pos) + Rc @ np.array([0, 0, 100.0])
    return dict(pos=[float(v) for v in pos], target=[float(v) for v in tgt], fov=fov)



# per-frame position corrections that make each figure's outline lie on the reference outline (render/align.py)
ALIGN = json.load(open(os.path.join(OUT, 'align.json'))) if os.path.exists(os.path.join(OUT, 'align.json')) else {}
ARMFIT = json.load(open(os.path.join(OUT, 'armfit.json'))) if os.path.exists(os.path.join(OUT, 'armfit.json')) else {}
HOLD_REP = json.load(open(os.path.join(OUT, 'holds.json')))['rep']
def tagged(name, n, lines_):
    d = ALIGN.get(str(n), {}).get(name)
    out = ['0 CHAR ' + name]
    for l in lines_:
        t = l.split()
        if d and t and t[0] == '1':
            t[2:5] = ['%.3f' % (float(t[2 + k]) + d[k]) for k in range(3)]
            l = ' '.join(t)
        out.append(l)
    out.append('0 CHAR end')
    return out

# ------------------------------------------------------------------ shot 1
S1 = json.load(open(os.path.join(MATCH, 'shot1_solution.json')))
S1X = -600.0     # where the man stands


def backdrop1():
    """Backdrop seen behind the man (60 deg lens, camera ~55 LDU in front of him)."""
    L = []
    Z = 300.0
    # wall of dark-red bricks with a stepped arch opening (bright window behind it)
    for row in range(-13, 7):
        y = row * 24.0
        if y < -200:
            lo, hi = 9e9, -9e9                       # solid above the arch
        else:
            t = min(1.0, (y + 200) / 120.0)           # arch widens over the first rows, then straight jambs
            lo = -640 - 110 * t ** 0.5 - 12 * (row % 2)
            hi = -560 + 150 * t ** 0.5 + 14 * ((row + 1) % 3)
        x = -1000.0
        while x < -180:
            if not (lo < x < hi):
                L.append(line(DRED, T(x + 10, y, Z + (8 if (int(x) // 20) % 3 == 0 else 0)), '3005.dat'))
            x += 20
    # velvet curtain folds on the right
    for i in range(6):
        for k in range(-12, 8):
            L.append(line(DRED, T(-330 + 22 * i, 24 * k, 230 + (i % 2) * 16), '3062b.dat'))
    # pearl-gold vase with red flowers, front left
    VX, VZ = -715, 120
    for k in range(3):
        L.append(line(PGOLD, T(VX, -24 * k, VZ), '3941.dat'))
    L.append(line(PGOLD, T(VX, -72, VZ) @ M([0, 0, 0, 1, 0, 0, 0, -1, 0, 0, 0, -1]), '4740.dat'))
    for i, (dx, dz, h) in enumerate([(-14, 0, 2), (8, -6, 3), (0, 8, 4), (-24, -10, 2), (18, 6, 3), (-6, -14, 4), (26, 2, 2)]):
        for k in range(h):
            L.append(line(GREEN, T(VX + dx * (1 + 0.35 * k), -80 - 24 * (k + 1), VZ + dz), '3741.dat'))
        y = -80 - 24 * (h + 1)
        for j, (ex, ez) in enumerate([(0, 0), (12, -4), (-9, 6), (4, 10)]):
            L.append(line(RED, T(VX + dx * (1 + 0.35 * h) + ex, y + 7 * j, VZ + dz + ez)
                          @ Ry(D(40 * i + 50 * j)) @ Rx(D(25 * (j - 1))), '4728.dat'))
    return L


# frames where the arm fit failed (hands hidden or ambiguous): poses read from the reference by eye
ARM_FIX = {5: (62, -10, 62, -32), 6: (62, -10, 62, -32), 18: (90, 5, 90, 5), 19: (60, 10, 60, 10), 20: (110, 15, 110, 15),
           21: (140, 18, 140, 18), 22: (145, 18, 145, 20), 23: (145, 18, 145, 20), 24: (145, 18, 145, 20),
           25: (135, 15, 130, 15), 26: (100, 10, 95, 10), 27: (85, 0, 80, 5), 28: (78, -15, 75, 5)}
def shot1(n):
    fr = dict(S1['frames'][n])
    if n in ARM_FIX: fr['armR'], fr['splayR'], fr['armL'], fr['splayL'] = ARM_FIX[n]
    # arms fitted to the reference outlines (render/armfit.py); held frames use their photo's fit
    af = ARMFIT.get(str(HOLD_REP[n]))
    hands = {}
    if af:
        for side, v in af.items():
            fr['arm' + side], fr['splay' + side], hands['hand' + side] = v[0], v[1], v[2]
    pose = dict(hands, armR=fr['armR'], armL=fr['armL'], splayR=fr['splayR'], splayL=fr['splayL'],
                headYaw=fr['yaw'], headRoll=fr['roll'])
    L = backdrop1() + tagged('man', n, minifig(standing(S1X, 0, 0, fr['byaw']), MAN, pose))
    cam = np.array(fr['cam']) + np.array([S1X, 0, 0])
    p = S1['params']
    c = cam_dict(cam, 0, p['pitch'], p['fov'])
    _d = np.array(ALIGN.get(str(n), {}).get('man', [0, 0, 0]))
    focus = float(np.linalg.norm(np.array([S1X, -84, -11]) + _d - cam))      # focus follows the aligned figure
    return L, c, dict(focus=focus, aperture=0.0016, maxblur=0.035, coc=0.035)   # hands beside the head stay sharp, as in the reference



# ------------------------------------------------------------------ shots 2-4
S23 = json.load(open(os.path.join(MATCH, 'shot23_solution.json')))
F23 = {fr['n']: fr for fr in S23['frames']}
E_O, E_W = np.array(S23['E_O']), np.array(S23['E_W'])
# officer: his eyes where the turning camera sees them; neck = eyes moved back to the head axis and down
_oy = math.radians(S23['officer_yaw'])
_front = np.array([-math.sin(_oy), 0.0, -math.cos(_oy)])
O_NECK = tuple((E_O - 12.3 * _front + np.array([0, 14.0, 0])).tolist())      # torso origin (top of the torso)
O_TORSO = (O_NECK[0], O_NECK[1] + 72, O_NECK[2])
_v = E_O - np.array(F23[80]['cam']); _v[1] = 0; O_VIEW = _v / np.linalg.norm(_v)
def AXROT(axis, a):
    x, y, z = axis; c, s_, C = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[c + x * x * C, x * y * C - z * s_, x * z * C + y * s_, 0], [y * x * C + z * s_, c + y * y * C, y * z * C - x * s_, 0],
                     [z * x * C - y * s_, z * y * C + x * s_, c + z * z * C, 0], [0, 0, 0, 1]])
W_TORSO = (float(E_W[0]), float(E_W[1] + 24 - 9.37 + 72), float(E_W[2] + 12.27))
_hand = np.array(S23['man_hand'])                                  # his visible (left) hand, measured
_torso = _hand - (Ry(D(120)) @ np.array([23.69, 26.77, -9.9, 0.0]))[:3]
MAN_FAR = (float(_torso[0]), float(_torso[1] + 72), float(_torso[2]))      # where he walks in (head in frame)
# In the reference he stands much closer to the lens than the woman: his black jacket fills the right edge
# and only his chin is in frame. Torso top at image (1000, 100) at 34 LDU from the camera (frame 80).
_c80 = np.array(F23[80]['cam']); _fy = (530 / 2) / math.tan(math.radians(S23["fov"]) / 2); _d = 34.0
MAN_END = (float(_c80[0] + (1000 - 472) * _d / _fy), float(_c80[1] + (100 - 265) * _d / _fy + 72), float(_c80[2] + _d))
DINER = [dict(hair='3901.dat', hairC=BLACK, head='3626bp01.dat', torso='973p18.dat', torsoC=BLACK, legC=BLACK),
         dict(hair='21788.dat', hairC=BLACK, head='3626bp01.dat', torso='973pu3.dat', torsoC=DBG, legC=DBG),
         dict(hair='3901.dat', hairC=DBROWN, head='3626bp01.dat', torso='973p18.dat', torsoC=BLACK, legC=BLACK),
         dict(hair='40251.dat', hairC=BLACK, head='3626cp8s.dat', torso='973pbj.dat', torsoC=DRED, legC=DRED)]


FY = (530 / 2) / math.tan(math.radians(S23['fov']) / 2)
_c80 = np.array(F23[80]['cam'])
# lit golden wall / dark wood boundary: just right of the woman's hair at frame 80 (x = 352 px in the reference)
GOLD_EDGE = float(_c80[0] + (352 - 472) * (331 - _c80[2]) / FY)
# things seen mostly after the camera has turned (lamps, guests, pillar) were laid out for the old sliding camera:
# put each one where it appeared in frame 200, now seen through the turning camera (same distance from the lens)
_OLD = json.load(open(os.path.join(MATCH, 'shot23_solution_translate.json')))
_O200 = {f['n']: f for f in _OLD['frames']}[200]['cam']
def _basis(cam):
    pos = np.array(cam['pos'], float); f = np.array(cam['target'], float) - pos; f /= np.linalg.norm(f)
    r = np.cross(f, [0, -1.0, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); return pos, f, r, u
def REMAP(P):
    P = np.asarray(P, float)
    po, fo, ro, uo = _basis(dict(pos=_O200, target=list(np.array(_O200) + [0, 0, 100.0])))
    d = P - po; z = d @ fo; x = (d @ ro) / z; y = (d @ uo) / z; dist = np.linalg.norm(d)
    fr = F23[200]; pn, fn, rn, un = _basis(cam_dict(np.array(fr['cam']), fr['yaw'], fr['pitch'], S23['fov']))
    ray = fn + x * rn + y * un; ray /= np.linalg.norm(ray)
    return pn + ray * dist

def lobby(n=999):
    L = []
    # dark wooden panels / curtain folds behind the woman (right half in shot 2)
    # two curtains behind the woman's right side (measured: x 53..107 at z 150 and x 160..300 at z 220)
    # the real camera also panned left, so the background slides right faster than a translating camera shows:
    # place the curtains where the reference shows them (image x of their centre, 944 px frame)
    def pan_u(u0):
        return u0
    def at_u(u, Z):
        c = np.array(F23[80]['cam']); fy = FY                           # the set does not move
        return float(c[0] + (u - 472) * (Z - c[2]) / fy)
    if n >= 49:
        # one dark curtain hanging just behind the woman. Its depth, place and width are fitted to how its left
        # edge moves in the reference while the camera slides (x = 80.5, z = 40.8, 41 wide; error <= 16 px)
        L.append(line('0x2582418', T(80.5 + 20.5, -250, 40.8) @ M([0, 0, 0, 41 / 60.0, 0, 0, 0, 1, 0, 0, 0, 1]), 'xcurtain.dat'))
    # a guest standing behind the woman's left shoulder (out of focus in the reference)
    L += [l for l in minifig(standing(18, 20, 110, 15), dict(hair='3901.dat', hairC=BLACK, head='3626bp01.dat', torso='973p18.dat',
                                                torsoC=DBG, legC=DBG), {'armR': -4, 'armL': -4}) if not l.endswith('3820.dat')]
    # dark pillar at the left edge of the officer close-up (close to the camera, blurred)
    for k in range(-12, 3):
        L.append(line(DBROWN, T(*REMAP([-62, 24 * k, 70])), '3062b.dat'))
        L.append(line(DBROWN, T(*REMAP([-62, 24 * k, 90])), '3062b.dat'))
    # guests in the background (seated -> heads low)
    for (x, g, z, yaw), fig in zip([(-35, 45, 160, 20), (60, 40, 230, -30), (-130, 45, 200, 40), (215, 40, 250, -20)], DINER):
        q = REMAP([x, g - 72, z])
        L += [l for l in minifig(T(*q) @ Ry(D(yaw - 56)), fig, {'armR': -6, 'armL': -6}) if not l.endswith('3820.dat')]
    return L


def man_place(n):
    """The man walks in from the right (frames 54-66), measured from his head blob, further back (head in frame),
    then steps up close to the lens (frame 66 on: only his chin is in frame)."""
    E = {int(k): v[0] for k, v in S23['man_entrance'].items()}        # his head, measured (at the woman's depth)
    off = {55: 12, 57: 12, 59: 12, 61: 10, 63: 6, 65: 4}
    # in the reference only a dark sliver shows at frame 55; his head appears at 57
    keys = [(0, E[55] + 45), (54, E[55] + 45), (55, E[55] + 28)] + [(k, E[k] + off[k]) for k in (57, 59, 61, 63)]
    if n >= 65:
        return MAN_END, dict(armL=-4, armR=-4, headYaw=-10)
    if n >= 63:
        k = (n - 63) / 2.0
        p = tuple(a + (b - a) * k for a, b in zip((E[63] + off[63], MAN_FAR[1], MAN_FAR[2]), MAN_END))
    else:
        for (a, xa), (b, xb) in zip(keys, keys[1:]):
            if a <= n <= b:
                x = xa + (xb - xa) * (n - a) / max(1, b - a); break
        p = (x, MAN_FAR[1], MAN_FAR[2])
    sw = 7 * math.sin(n * 0.8)          # a calm walk: no big arm swings
    return p, dict(armL=-4 + 0.4 * sw, armR=-4 - 0.4 * sw, legL=-sw * 0.7, legR=sw * 0.7, headYaw=-10)


def scaled_hair(lines_, k=1.12):
    out = []
    for l in lines_:
        if l.endswith(' 40251.dat'):
            t = l.split(); v = list(map(float, t[2:14]))
            m = M(v) @ np.diag([k, k * 1.05, k, 1.0])
            l = line(t[1], m, '40251.dat')
        out.append(l)
    return out


def shot23(n):
    fr = F23[n]
    L = lobby(n)
    oa = 0                      # arms hang straight down, hands included
    # he stands where the turning camera finds him in the reference, facing it; the whole figure leans
    # slightly to the right of the frame (eye line ~4.6 deg clockwise), tilted about his neck
    O_LEAN = float(os.environ.get('O_LEAN', '5.6'))   # head axis then tilts ~4.2 deg, as measured in the reference   # gives the measured 4.6 deg in the image
    oplace = T(*O_NECK) @ AXROT(O_VIEW, D(O_LEAN)) @ Ry(D(S23['officer_yaw']))
    off = minifig(oplace, OFFICER, dict(headYaw=-8, armR=oa, armL=oa))
    L += tagged('officer', n, off)
    face = 0 if n < 66 else 180
    tilt = 0 if n < 145 else min(14.0, (n - 145) * 0.9)          # she lowers her head during the tilt-up
    # measured turn: body = whole figure, frel = head turning inside the hair (render/fitturn.py)
    L += tagged('woman', n, scaled_hair(minifig(standing(*W_TORSO, fr['woman_body']), WOMAN, dict(face=face, faceYaw=fr['woman_frel'], armR=-8, armL=-8))))
    mpos, mp = man_place(n)
    L += tagged('man', n, minifig(standing(mpos[0], mpos[1], mpos[2], 120), dict(MAN, torso='973.dat'), mp))   # seen from the side: plain black jacket
    cam = np.array(fr['cam'])
    c = cam_dict(cam, fr['yaw'], fr['pitch'], S23['fov'])          # the camera stands still and turns
    _a = ALIGN.get(str(n), {})
    eo = E_O + np.array(_a.get('officer', [0, 0, 0])); ew = E_W + np.array(_a.get('woman', [0, 0, 0]))
    tgt = eo if n >= 150 else (ew if n < 135 else ew + (eo - ew) * (n - 135) / 15)
    focus = float(np.linalg.norm(tgt - cam))
    return L, c, dict(focus=focus, aperture=0.0022, maxblur=0.05)

LIGHTS = [
    # --- shot 1: man in front of a bright window: soft warm key from front-left, strong back/rim light
    dict(type='hemi', sky='#ffe6c8', ground='#2a1408', intensity=0.15, shots=[1]),
    dict(type='spot', color='#ffd2a0', intensity=1.9, pos=[-760, -170, -90], target=[-600, -86, 0],
         angle=0.5, penumbra=1.0, shadow=True, shots=[1]),
    dict(type='spot', color='#fff1dc', intensity=16.0, pos=[-505, -215, 170], target=[-600, -92, -4],
         angle=0.45, penumbra=0.9, shots=[1]),                                            # rim right
    dict(type='spot', color='#ffe8cc', intensity=11.0, pos=[-700, -190, 160], target=[-600, -92, -4],
         angle=0.45, penumbra=0.9, shots=[1]),                                            # rim left
    dict(type='point', color='#fff0dc', intensity=26000, pos=[-590, -170, 140], decay=2, shots=[1]),
    # --- shots 2-4: warm low-key lobby; key from the left, rims from the lamps behind
    dict(type='hemi', sky='#ffd9a8', ground='#1e0e06', intensity=0.12, shots=[2, 3, 4]),
    dict(type='spot', color='#ffcf98', intensity=2.2, pos=[-230, -200, -90], target=[30, -85, 15],
         angle=0.55, penumbra=1.0, shadow=True, shots=[2, 3, 4]),
    dict(type='spot', color='#ffe2b8', intensity=15.0, pos=[150, -125, 260], target=[40, -95, 20],
         angle=0.34, penumbra=0.9, shots=[2, 3, 4]),                                      # rim from back right (misses the man in front)
    dict(type='spot', color='#ffd9a0', intensity=9.0, pos=[-150, -115, 240], target=[10, -100, 25],
         angle=0.5, penumbra=0.9, shots=[2, 3, 4]),                                       # rim from back left
    dict(type='point', color='#ffb870', intensity=30000, pos=[60, -200, 260], decay=2, shots=[2, 3, 4]),
]
EMISSIVE = [
    dict(pos=[-575, -80, 340], size=[600, 560, 4], color='#fff3e2', intensity=2.0),      # shot-1 window
    # lobby (positions as seen at the end of the camera move; they slide with the pan, nothing fades on or off):
    # lit golden wall on the left, dark wood on the right, warm lamps on the golden wall
    # far lit golden wall behind everything (the curtain in front of it gives the dark part)
    dict(pos=[40, -300, 331], size=[2000, 1400, 4], color='#b07a2c', intensity=0.85, shots=[2, 3, 4]),
    dict(pos=REMAP([183, -148, 300]).tolist(), size=[88, 183, 88], color='#ffc98a', intensity=0.55, shots=[2, 3, 4]),
    dict(pos=REMAP([330, -171, 300]).tolist(), size=[60, 110, 60], color='#ffc480', intensity=0.45, shots=[2, 3, 4]),
    dict(pos=REMAP([260, -60, 300]).tolist(), size=[40, 90, 40], color='#ffbf78', intensity=0.35, shots=[2, 3, 4]),
]

if __name__ == '__main__':
    frames = []
    todo = ONLY if ONLY is not None else list(range(248))
    for n in todo:
        L, cam, dof = shot1(n) if n < 49 else shot23(n)
        name = f'ref_{n:03d}.ldr'
        with open(os.path.join(OUT, 'ldr', name), 'w') as f:
            f.write('\n'.join([f'0 Klatka {n} (odpowiada klatce {n} oryginalu)', f'0 Name: {name}', ''] + L) + '\n')
        shot = 1 if n < 49 else (2 if n < 128 else (3 if n < 168 else 4))
        frames.append(dict(ldr=f'film3/ldr/{name}', cam=cam, dof=dof, n=n, shot=shot,
                           exposure=1.0 if shot == 1 else 0.9))
    job = dict(w=W, h=H, exposure=1.0, ev=1.4, worldScale=0.6, spotScale=1.6, cocFrac=0.065, envIntensity=0.3, roughness=0.22, depthFar=2000, background='#1b0e07', edges=False, lights=LIGHTS, emissive=EMISSIVE,
               frames=frames)
    json.dump(job, open(os.path.join(OUT, 'job.json'), 'w'))
    print('frames', len(frames))
