"""Camera + layout for reference frames 49-247 from the tracked eyes (track23.json) and the man's blobs (man2.json)."""
import json, math, numpy as np
W, H = 944, 530
FOV = 60.0
f = (H / 2) / math.tan(math.radians(FOV) / 2)
DIST_K = 1.04                      # real heads look slightly smaller relative to the eyes than LDraw prints
SP = {'officer': 7.0 * 0.96 / 1.28, 'woman': 7.33 * 0.92 / 1.25}

tr = json.load(open('track23.json'))
woman = {int(k): (np.array(v) if v else None) for k, v in tr['woman'].items()}
officer = {int(k): (np.array(v) if v else None) for k, v in tr['officer'].items()}
# fill gaps in the woman track (frames 96, 105, ...) by linear interpolation
ks = sorted(k for k, v in woman.items() if v is not None)
for n in range(min(ks), max(ks) + 1):
    if woman.get(n) is None:
        a = max(k for k in ks if k < n); b = min(k for k in ks if k > n)
        woman[n] = woman[a] + (woman[b] - woman[a]) * (n - a) / (b - a)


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
        rel.append(cw - co)
REL = np.median(np.array(rel), 0)
E_W = E_O + REL
print('woman eyes relative to officer eyes (LDU):', REL.round(1))

frames = {}
for n in range(49, 248):
    o = officer.get(n); w = woman.get(n)
    cams = []
    if o is not None:
        c, ro = eye_cam_coords(o, 'officer'); cams.append(('o', E_O - c))
    if w is not None and n <= 162:
        c, rw = eye_cam_coords(w, 'woman'); cams.append(('w', E_W - c))
    if not cams:
        cam = frames[n - 1]['cam']
    elif len(cams) == 2:
        k = min(1.0, max(0.0, (n - 140) / 20.0))       # hand over from the woman to the officer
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
json.dump(dict(fov=FOV, E_O=E_O.tolist(), E_W=E_W.tolist(), man_hand=MAN_HAND.tolist(), man_head=MAN_HEAD_TOPVIS.tolist(),
               man_entrance=entr, frames=[frames[n] for n in range(49, 248)]), open('shot23_solution.json', 'w'))
print('man hand', MAN_HAND.round(1), 'man head (visible part)', MAN_HEAD_TOPVIS.round(1))
for n in (49, 66, 90, 110, 130, 140, 150, 160, 170, 200, 247):
    fr = frames[n]; print(n, 'cam', np.round(fr['cam'], 1), 'rollW %.1f rollO %.1f' % (fr['woman_roll'], fr['officer_roll']))
print('entrance', {k: np.round(v, 0).tolist() for k, v in entr.items()})
