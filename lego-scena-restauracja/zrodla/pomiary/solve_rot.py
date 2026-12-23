"""Shots 2-4 with a camera that TURNS (pan / tilt) from a fixed place, like the reference:
the set stays where it is; only the camera moves. Orientation per frame from the tracked eyes."""
import json, math, numpy as np, sys
from scipy.optimize import least_squares
from scipy.interpolate import UnivariateSpline
sys.path.insert(0, '../render')
from proj import project
OLD = json.load(open('shot23_solution_translate.json')); FO = {f['n']: f for f in OLD['frames']}
tr = json.load(open('track23.json'))
W, H = 944, 530; FOV = OLD['fov']; FY = (H / 2) / math.tan(math.radians(FOV) / 2)
def R(yaw, pitch):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    return Ry @ Rx
def cam(C, yaw, pitch):
    return dict(pos=list(C), target=list(np.asarray(C) + R(yaw, pitch) @ np.array([0, 0, 100.0])), fov=FOV)
def eyes(who, n):
    v = tr[who].get(str(n)); return np.array(v) if v else None
E_W = np.array(OLD['E_W']); E_O_old = np.array(OLD['E_O'])
C = np.array(FO[80]['cam'])                       # the camera stands here (frames 66-95), then only turns
CA = np.array(FO[55]['cam'])                      # before the nudge at frame 66
def solve_orient(P, uv, C_, guess):
    # level camera: it turns left/right (yaw) and rises (crane); x[1] = height change in LDU (- = up)
    f = lambda x: project(np.array([P]), cam(C_ + np.array([0, x[1], 0]), x[0], 0.0))[0] - uv
    return least_squares(f, guess).x
# 1) orientation from the woman's eyes (frames 96-162)
ori = {}; g = np.zeros(2)
for n in range(96, 163):
    e = eyes('woman', n)
    if e is None: continue
    g = solve_orient(E_W, e.mean(0), C, g); ori[n] = g.copy()
# 2) the officer's place: from frames where both are visible
pts = []
for n in range(135, 163):
    e = eyes('officer', n)
    if e is None or n not in ori: continue
    sp = np.linalg.norm(e[1] - e[0]); dist = FY * 7.25 / sp
    m = e.mean(0); d = np.array([(m[0] - W / 2) / FY, (m[1] - H / 2) / FY, 1.0]); d /= np.linalg.norm(d)
    # camera basis: x right, y down (LDraw +Y), z forward
    pts.append(C + np.array([0, ori[n][1], 0]) + R(ori[n][0], 0.0) @ d * dist)
E_O = np.median(np.array(pts), 0)
print('officer eyes (new place):', E_O.round(1), ' old:', E_O_old.round(1))
# 3) orientation from the officer's eyes (frames 135-247)
ori_o = {}; g = ori[max(ori)] if ori else np.zeros(2)
for n in range(135, 248):
    e = eyes('officer', n)
    if e is None: continue
    g = solve_orient(E_O, e.mean(0), C, g); ori_o[n] = g.copy()
# 4) combine, hold on the reference's holds, smooth
N = np.arange(96, 248); Y = []
for n in N:
    a = ori.get(n); b = ori_o.get(n)
    k = min(1.0, max(0.0, (n - 134) / 16.0))
    if a is not None and b is not None: v = (1 - k) * a + k * b
    else: v = a if a is not None else b
    Y.append(v if v is not None else [np.nan, np.nan])
Y = np.array(Y, float)
ok = ~np.isnan(Y[:, 0])
Nk = np.concatenate([[85, 90, 95], N[ok]]); Yk = np.concatenate([np.zeros((3, 2)), Y[ok]])
w = np.concatenate([[20, 20, 20], np.ones(ok.sum())])
sm = np.stack([UnivariateSpline(Nk, Yk[:, j], w=w, k=3, s=len(Nk) * 0.25)(N) for j in range(2)], 1)
blend = np.clip((N - 95) / 6.0, 0, 1)[:, None]; sm = sm * blend
frames = []
for f in OLD['frames']:
    n = f['n']; f = dict(f)
    pos = CA if n <= 65 else C
    yaw, dy = (sm[n - 96] if n >= 96 else (0.0, 0.0))
    pos = pos + np.array([0, dy, 0])
    f['cam'] = list(map(float, pos)); f['yaw'] = float(yaw); f['pitch'] = 0.0
    # keep how the woman looks to the camera: her turn was fitted with the old (sliding) camera
    Hh = np.array(OLD['H_W'])
    a_old = math.degrees(math.atan2(FO[n]['cam'][0] - Hh[0], Hh[2] - FO[n]['cam'][2]))
    a_new = math.degrees(math.atan2(pos[0] - Hh[0], Hh[2] - pos[2]))
    f['woman_body'] = float(f['woman_body'] + a_old - a_new)
    frames.append(f)
out = dict(OLD, frames=frames, E_O=E_O.tolist(), camera_model='turning')
# officer faces the camera as before (old: body yaw 8 seen from frame 200's old camera)
O_old = np.array([0.0, 25.0]); c200 = FO[200]['cam']
a_off_old = math.degrees(math.atan2(c200[0] - O_old[0], O_old[1] - c200[2]))
a_off_new = math.degrees(math.atan2(C[0] - E_O[0], E_O[2] + 12.3 - C[2]))
out['officer_yaw'] = float(8 + a_off_old - a_off_new)
json.dump(out, open('shot23_solution.json', 'w'))
for n in (96, 110, 124, 140, 160, 200, 247):
    f = frames[n - 49]; print(n, 'yaw %.1f  height %.1f  woman body %.1f' % (f['yaw'], f['cam'][1], f['woman_body']))
print('officer body yaw', round(out['officer_yaw'], 1))
