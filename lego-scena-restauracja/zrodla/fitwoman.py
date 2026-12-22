import os, sys, json, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ldlib import *
HERE = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(HERE, 'ldraw')
SCR = '/tmp/claude-0/s/567937301956/scratchpad'
S23 = json.load(open(SCR + '/match/shot23_solution.json'))
TR = json.load(open(SCR + '/match/track23.json'))['woman']
E_W = np.array(S23['E_W']); FOV = S23['fov']
W_TORSO = (float(E_W[0]), float(E_W[1] + 24 - 9.37 + 72), float(E_W[2] + 12.27))
W, H = 944, 530; FY = (H / 2) / math.tan(math.radians(FOV) / 2)

def find(name):
    n = name.lower().replace('\\', '/')
    for d in ('', 'parts', 'p', 'parts/s', 'p/48', 'models', 'p/8'):
        p = os.path.join(LIB, d, n)
        if os.path.exists(p): return p
_c = {}
def flatten(name, colour):
    key = (name.lower(), str(colour))
    if key in _c: return _c[key]
    out = {}; path = find(name)
    if path:
        for raw in open(path, errors='ignore'):
            t = raw.split()
            if not t or t[0] == '0': continue
            col = t[1]; col = str(colour) if col == '16' else col
            if t[0] == '1':
                v = list(map(float, t[2:14])); Mm = np.array(v[3:12]).reshape(3, 3); Tt = np.array(v[:3])
                for c2, tr in flatten(' '.join(t[14:]), col).items():
                    out.setdefault(c2, []).append(np.einsum('ij,nkj->nki', Mm, tr) + Tt)
            elif t[0] in '34':
                k = int(t[0]); p = np.array(list(map(float, t[2:2 + 3 * k]))).reshape(k, 3)
                out.setdefault(col, []).append(p[None, [0, 1, 2]] if k == 3 else np.stack([p[[0, 1, 2]], p[[0, 2, 3]]]))
    out = {k: np.concatenate(v) for k, v in out.items()}
    _c[key] = out; return out

EYE_L = np.array([[3.51, 10.04, 12.56], [-3.51, 10.04, 12.56]])     # back (worried) print eye centroids, head-local

PRINT = dict(s=1.0, dy=0.0)
def warp_print(tr):
    # tr: (n,3,3) head-local ink triangles of the back print; scale angle and height about the eye line
    th = np.arctan2(tr[..., 0], tr[..., 2]); r = np.hypot(tr[..., 0], tr[..., 2])
    th = th * PRINT['s']; y = 10.0 + (tr[..., 1] - 10.0) * PRINT['s'] + PRINT['dy']
    return np.stack([r * np.sin(th), y, r * np.cos(th)], -1)

def woman(body, face, roll=0.0, tilt=0.0):
    place = standing(*W_TORSO, body) @ Rz(D(roll))
    lines_ = minifig(place, dict(hair='85974.dat', hairC=2, head='xhead_woman.dat', torso='973.dat', torsoC=4, legC=4),
                     dict(face=180, faceYaw=face, headTilt=tilt, armR=-8, armL=-8))
    tris = []
    eyes = None
    for l in lines_:
        t = l.split(); v = np.array(list(map(float, t[2:14]))); part = t[14]
        Mm = v[3:12].reshape(3, 3); Tt = v[:3]
        lab = 1 if part == '85974.dat' else (2 if part.startswith('xhead') else 0)
        for col, tr in flatten(part, t[1]).items():
            L = lab
            if lab == 2 and col == '0':
                L = 3     # ink
                back = tr[..., 2].mean(1) > 0
                tr = warp_print(tr[back]) * 1.003
            tris.append((np.einsum('ij,nkj->nki', Mm, tr) + Tt, L))
        if part.startswith('xhead'):
            # face=180 shows the back print; its eyes mirror to the front
            th = np.arctan2(EYE_L[:, 0], EYE_L[:, 2]) * PRINT['s']; r = np.hypot(EYE_L[:, 0], EYE_L[:, 2])
            el = np.stack([r * np.sin(th), 10.0 + (EYE_L[:, 1] - 10.0) * PRINT['s'] + PRINT['dy'], r * np.cos(th)], -1)
            eyes = (el @ Mm.T) + Tt
    return tris, eyes

def solve_cam(eyes3, eyes2):
    A, b = [], []
    for (X, Y, Z), (u, v) in zip(eyes3, eyes2):
        A.append([FY, 0, -(u - W / 2)]); b.append(FY * X - (u - W / 2) * Z)
        A.append([0, FY, -(v - H / 2)]); b.append(FY * Y - (v - H / 2) * Z)
    return np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]

def render(tris, cam):
    lab = np.full((H, W), 255, np.uint8); allt = []; alll = []
    for tr, L in tris:
        d = tr - cam; z = d[..., 2]
        ok = (z > 1).all(1)
        uv = np.stack([W / 2 + FY * d[..., 0] / z, H / 2 + FY * d[..., 1] / z], -1)[ok]
        allt.append(np.concatenate([uv, z[ok].mean(1)[:, None, None].repeat(3, 1)], -1)); alll.append(np.full(ok.sum(), L))
    allt = np.concatenate(allt); alll = np.concatenate(alll)
    order = np.argsort(-allt[:, 0, 2])
    for i in order:
        cv2.fillConvexPoly(lab, np.round(allt[i, :, :2] * 4).astype(np.int32), int(alll[i]), lineType=cv2.LINE_8, shift=2)
    return lab

def ref_masks(n):
    r = cv2.imread(SCR + '/ref2/full/r_%04d.png' % (n + 1)).astype(float)
    b, g, rr = r[..., 0], r[..., 1], r[..., 2]
    hair = (b / (rr + 1) > 0.27) & (rr > 150) & (g / (rr + 1) > 0.72)
    face = (b / (rr + 1) < 0.2) & (rr > 140) & (g / (rr + 1) > 0.55) & (g / (rr + 1) < 0.85)
    v = r.max(-1)
    ink = (v < 95)
    return hair, face, ink

def score(lab, hair, face, eyes2, ink=None):
    c = np.mean(eyes2, 0); sp = np.linalg.norm(eyes2[1] - eyes2[0])
    x0, x1 = int(max(0, c[0] - 2.4 * sp)), int(min(W, c[0] + 2.4 * sp)); y0, y1 = int(max(0, c[1] - 2.3 * sp)), int(min(H, c[1] + 1.3 * sp))
    sl = (slice(y0, y1), slice(x0, x1))
    mf = lab[sl] == 2; mh = lab[sl] == 1
    iou = lambda a, b: (a & b).sum() / max(1, (a | b).sum())
    if ink is None: return iou(mf, face[sl]), iou(mh, hair[sl]), sl
    # ink only where the reference shows the face (head region), so dark background does not count
    head = face[sl] | ink[sl]
    head = cv2.morphologyEx(head.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)) > 0
    mi = (lab[sl] == 3) & head; ri = ink[sl] & head & cv2.dilate(face[sl].astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    mf = (lab[sl] == 2) | (lab[sl] == 3); rf = face[sl] | ri
    return iou(mf, rf), iou(mh, hair[sl]), iou(mi, ri)

if __name__ == '__main__':
    frames = [int(x) for x in sys.argv[1].split(',')]
    res = {}
    for n in frames:
        e2 = np.array(TR[str(n)]); hair, face = ref_masks(n)
        best = None
        for body in range(-40, 41, 5):
            for face_ in range(-40, 41, 5):
                tris, eyes = woman(body, face_)
                cam = solve_cam(eyes, e2)
                if cam[2] > -10 + E_W[2] - 200 and cam[2] > E_W[2] - 15: continue
                lab = render(tris, cam)
                fi, hi, sl = score(lab, hair, face, e2)
                s = fi + 0.5 * hi
                if best is None or s > best[0]: best = (s, body, face_, fi, hi, cam.tolist())
        res[n] = best
        print(n, 'body %d faceRel %d  faceIoU %.2f hairIoU %.2f cam %s' % (best[1], best[2], best[3], best[4], np.round(best[5], 1)), flush=True)
    json.dump(res, open(SCR + '/render/film3/fitwoman_%s.json' % sys.argv[2], 'w'))
