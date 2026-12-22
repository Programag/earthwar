"""Camera + layout for reference frames 49-247 from the tracked eyes (track23.json) and the man's blobs (man2.json)."""
import json, math, numpy as np
W, H = 944, 530
FOV = 60.0
f = (H / 2) / math.tan(math.radians(FOV) / 2)
DIST_K = 1.0                      # real heads look slightly smaller relative to the eyes than LDraw prints
SP = {'officer': 7.25, 'woman': 7.25}       # true eye chord of the classic print (photo): 2*13.06*sin(3.67/13.06)

tr = json.load(open('track23.json'))
woman = {int(k): (np.array(v) if v else None) for k, v in tr['woman'].items()}
officer = {int(k): (np.array(v) if v else None) for k, v in tr['officer'].items()}
# fill gaps in the woman track (frames 96, 105, ...) by linear interpolation
ks = sorted(k for k, v in woman.items() if v is not None)
for n in range(min(ks), max(ks) + 1):
    if woman.get(n) is None:
        a = max(k for k in ks if k < n); b = min(k for k in ks if k > n)
        woman[n] = woman[a] + (woman[b] - woman[a]) * (n - a) / (b - a)


# woman's turn, fitted to the reference (render/fitturn.py): how far her face is turned in the frame and how much
# of her face the hair covers. body = whole figure (torso, hair, head), frel = the head turning inside the hair.
# ldlib/LDraw yaw: + turns her towards screen-left (the officer), - towards screen-right (the man).
BODY_KEYS = [(0, -20.0), (94, -20.0), (100, -16.0), (108, -12.0), (112, -4.0), (124, -4.0), (128, 12.0),
             (150, 40.0), (247, 40.0)]
FREL_KEYS = [(0, -4.0), (88, -4.0), (90, -2.0), (92, 0.0), (94, 2.0), (98, 12.0), (134, 12.0), (150, 16.0), (247, 16.0)]
def curve(keys, n):
    for (a, ya), (b, yb) in zip(keys, keys[1:]):
        if a <= n <= b:
            u = (n - a) / (b - a); u = u * u * (3 - 2 * u)
            return ya + (yb - ya) * u
    return keys[-1][1]
W_BODY, W_FREL, W_YAW = {}, {}, {}
for n in range(49, 248):
    held = n > 49 and woman.get(n) is not None and woman.get(n - 1) is not None and \
        np.abs(np.asarray(woman[n]) - np.asarray(woman[n - 1])).max() < 0.4
    W_BODY[n] = W_BODY[n - 1] if held else curve(BODY_KEYS, n)
    W_FREL[n] = W_FREL[n - 1] if held else curve(FREL_KEYS, n)
    W_YAW[n] = W_BODY[n] + W_FREL[n]

def Ry(a):
    c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]])
E_LOC = np.array([0.0, 9.37, -12.27])          # woman's eye midpoint relative to her head origin (neck)


def eye_cam_coords(pair, who):
    mid = pair.mean(0); sp = np.linalg.norm(pair[1] - pair[0])
    Z = DIST_K * f * SP[who] / sp
    return np.array([(mid[0] - W / 2) * Z / f, (mid[1] - H / 2) * Z / f, Z]), \
        math.degrees(math.atan2(pair[1][1] - pair[0][1], pair[1][0] - pair[0][0]))


# officer eyes fixed in the world (officer stands at x=0, feet at y=-24, z=25 -> eyes as in ldlib)
E_O = np.array([0.0, -24 - 72 - 24 + 10.0, 25 - 12.3])
# woman's eyes relative to the officer's from frames where both are visible
rel = []
for n in range(135, 163):
    if officer.get(n) is not None and woman.get(n) is not None:
        co, _ = eye_cam_coords(officer[n], 'officer')
        cw, _ = eye_cam_coords(woman[n], 'woman')
        rel.append(cw - co - Ry(W_YAW[n]) @ E_LOC)
REL = np.median(np.array(rel), 0)
H_W = E_O + REL                                 # woman's head origin
E_W = H_W + E_LOC                               # her eyes when looking straight ahead
print('woman head origin relative to officer eyes (LDU):', REL.round(1))

frames = {}
for n in range(49, 248):
    o = officer.get(n); w = woman.get(n)
    cams = []
    if o is not None:
        c, ro = eye_cam_coords(o, 'officer'); cams.append(('o', E_O - c))
    if w is not None and n <= 162:
        c, rw = eye_cam_coords(w, 'woman'); cams.append(('w', H_W + Ry(W_YAW[n]) @ E_LOC - c))
    if not cams:
        cam = frames[n - 1]['cam']
    elif len(cams) == 2:
        k = min(1.0, max(0.0, (n - 134) / 8.0))        # hand over from the woman to the officer
        cam = (1 - k) * cams[1][1] + k * cams[0][1]
    else:
        cam = cams[0][1]
    fr = dict(n=n, cam=np.asarray(cam).tolist(),
              woman_roll=float(math.degrees(math.atan2(w[1][1] - w[0][1], w[1][0] - w[0][0]))) if w is not None else None,
              officer_roll=float(math.degrees(math.atan2(o[1][1] - o[0][1], o[1][0] - o[0][0]))) if o is not None else None)
    frames[n] = fr

# carry rolls forward where the eyes were not visible
last = {'woman_roll': 0.0, 'officer_roll': 0.0}
for n in range(49, 248):
    for k in last:
        if frames[n][k] is None: frames[n][k] = last[k]
        last[k] = frames[n][k]

for k, win in (('woman_roll', 15), ('officer_roll', 15)):
    vals = np.array([frames[n][k] for n in range(49, 248)])
    pad = np.pad(vals, win // 2, mode='edge'); sm = np.convolve(pad, np.ones(win) / win, mode='valid')
    for i, n in enumerate(range(49, 248)):
        frames[n][k] = float(sm[i] * 0.6)
for n in range(49, 248):
    frames[n]['woman_yaw'] = float(W_YAW[n])
    frames[n]['woman_body'] = float(W_BODY[n]); frames[n]['woman_frel'] = float(W_FREL[n])
# camera path: in the reference the camera stands still until ~frame 95 (only the actors move), then it
# cranes up-left. Static part = median, moving part = smoothing spline anchored to the static position.
from scipy.interpolate import UnivariateSpline
C = np.array([frames[n]['cam'] for n in range(49, 248)])
N = np.arange(49, 248)
# the camera gets nudged once, when the woman's head is swapped (frame 66): two static set-ups
staticA = np.median(C[(N >= 49) & (N <= 65)], 0)
static = np.median(C[(N >= 66) & (N <= 95)], 0)
C2 = C.copy(); C2[N <= 95] = static
w = np.where(N <= 95, 8.0, 1.0)
sm = np.stack([UnivariateSpline(N, C2[:, j], w=w, k=3, s=len(N) * 0.35)(N) for j in range(3)], 1)
sm[N <= 95] = static
blend = np.clip((N - 95) / 6.0, 0, 1)[:, None]
sm = static * (1 - blend) + sm * blend
sm[N <= 65] = staticA
for i, n in enumerate(range(49, 248)):
    frames[n]['cam'] = sm[i].tolist()

# the man: his hand blob (bottom right) -> 3D position at the woman's depth
man = json.load(open('man2.json'))
def to_world(px, n, depth_ref):
    cam = np.array(frames[n]['cam'])
    Z = depth_ref - cam[2]
    return cam + np.array([(px[0] - W / 2) * Z / f, (px[1] - H / 2) * Z / f, Z])
hand_pts = []
for n in range(70, 100):
    bl = [b for b in man.get(str(n), []) if b[1][1] > 350]
    if bl: hand_pts.append(to_world(bl[0][1], n, E_W[2] - 20))
MAN_HAND = np.median(np.array(hand_pts), 0)
head_pts = []
for n in range(70, 100):
    bl = [b for b in man.get(str(n), []) if b[1][1] < 120 and b[0] > 8000]
    if bl: head_pts.append(to_world(bl[0][1], n, E_W[2]))
MAN_HEAD_TOPVIS = np.median(np.array(head_pts), 0)
# entrance: head blob x over frames 55-66 (image) -> world x offset relative to the final place
entr = {}
for n in range(55, 67):
    bl = [b for b in man.get(str(n), []) if b[1][1] < 200]
    if bl:
        b = max(bl, key=lambda b: b[0])
        entr[n] = to_world(b[1], n, E_W[2]).tolist()
json.dump(dict(fov=FOV, E_O=E_O.tolist(), E_W=E_W.tolist(), H_W=H_W.tolist(), man_hand=MAN_HAND.tolist(), man_head=MAN_HEAD_TOPVIS.tolist(),
               man_entrance=entr, frames=[frames[n] for n in range(49, 248)]), open('shot23_solution.json', 'w'))
print('man hand', MAN_HAND.round(1), 'man head (visible part)', MAN_HEAD_TOPVIS.round(1))
for n in (49, 66, 90, 110, 130, 140, 150, 160, 170, 200, 247):
    fr = frames[n]; print(n, 'cam', np.round(fr['cam'], 1), 'rollW %.1f rollO %.1f' % (fr['woman_roll'], fr['officer_roll']))
print('entrance', {k: np.round(v, 0).tolist() for k, v in entr.items()})
