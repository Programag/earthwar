"""Shot 1: shoulder/wrist angles of the man's arms so his hands lie on the reference hands' outlines."""
import sys, os, json, math, numpy as np, cv2
argv = sys.argv[1:]; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ldlib import *
import scenelab as S
SCR = '/tmp/claude-0/s/567937301956/scratchpad'
job = json.load(open('film3/job.json')); FR = {f['n']: f for f in job['frames']}
S1 = json.load(open(SCR + '/match/shot1_solution.json'))
MAN = dict(hair='3901.dat', hairC=0, head='xhead_man.dat', torso='xtorso_man.dat', torsoC=0, legC=0)
ALN = json.load(open('film3/align_new.json'))

def part_items(lines_, keep):
    out = []
    for l in lines_:
        t = l.split(); part = t[14]
        if part in keep:
            v = np.array(list(map(float, t[2:14])))
            out.append((1, 3 if part == '3820.dat' else 4, t[1], v[3:12].reshape(3, 3), v[:3], part))
    return out

def render_items(items, cam):
    pos, f, r, u, fy = S.cam_basis(cam); lab = np.zeros((S.H, S.W), np.uint8)
    P_, Z_, L_ = [], [], []
    for char, cls, col, Mm, Tt, part in items:
        tr = S.tris_of(part, col); P = np.einsum('ij,nkj->nki', Mm, tr) + Tt
        d = P - pos; z = d @ f
        uv = np.stack([S.W / 2 + fy * (d @ r) / z, S.H / 2 - fy * (d @ u) / z], -1)
        P_.append(uv); Z_.append(z.mean(1)); L_.append(np.full(len(z), cls))
    P = np.concatenate(P_); Z = np.concatenate(Z_); Lb = np.concatenate(L_)
    for i in np.argsort(-Z):
        cv2.fillConvexPoly(lab, np.round(P[i] * 4).astype(np.int32), int(Lb[i]), shift=2)
    return lab

def ref_hands(n, head):
    rc = S.ref_classes(n); sk = (rc['skin'] | rc['hil']).astype(np.uint8)
    sk = cv2.morphologyEx(sk, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    k, cc, st, ce = cv2.connectedComponentsWithStats(sk)
    hd = cv2.dilate(head.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    out = []
    for j in range(1, k):
        if st[j][4] < 2500: continue
        m = cc == j
        if (m & hd).sum() > 0.3 * m.sum(): continue
        out.append(m)
    return out

def fit(n, prev):
    fr = dict(S1['frames'][n]); cam = FR[n]['cam']
    off = np.array(ALN.get(str(n), {}).get('man', [0, 0, 0]))
    place = T(*(np.array([-600.0, -72, 0]) + off)) @ Ry(D(fr['byaw']))
    base = dict(headYaw=fr['yaw'], headRoll=fr['roll'])
    body = cv2.imread('film3/outl/%03d_man_body.png' % n, 0)
    body = body > 0 if body is not None else None
    res = {}
    for side in ('R', 'L'):
        hm = cv2.imread('film3/outl/%03d_man_hand%s.png' % (n, side), 0)
        ref = hm > 0 if hm is not None else None
        if ref is None and body is None: continue
        keep = ('3818.dat', '3820.dat') if side == 'R' else ('3819.dat', '3820.dat')
        if ref is not None:
            yr, xr = np.where(ref); RC = (xr.mean(), yr.mean())
        best = None
        p0 = prev.get(side) if prev else None
        def score(a, sp, h):
            pose = dict(base, **{'arm' + side: a, 'splay' + side: sp, 'hand' + side: h})
            ls = minifig(place, MAN, pose)
            # only this side's arm and hand
            hand_l = [l for l in ls if l.split()[14] == '3820.dat']
            hand_l = [hand_l[0]] if side == 'R' else [hand_l[1]]
            arm_l = [l for l in ls if l.split()[14] == keep[0]]
            lab = render_items(part_items(hand_l + arm_l, keep), cam)
            mh = lab == 3; ma = lab > 0
            iou = (mh & ref).sum() / max(1, (mh | ref).sum()) if ref is not None else 0.0
            if ref is not None:
                ya, xa = np.where(mh)
                dist = np.hypot(xa.mean() - RC[0], ya.mean() - RC[1]) if len(xa) else 400.0
                iou -= 0.0015 * dist
            vis = ma.sum()
            inside = (ma & body).sum() / max(1, vis) if body is not None and vis > 0 else 1.0
            if ref is None:      # hand not visible: the arm must stay inside the outline (or out of frame)
                iou = 0.0; inside = inside if vis > 0 else 1.0
            iou = iou + 0.5 * inside
            pen = 0.0
            if p0: pen = 0.0002 * (abs(a - p0[0]) + 0.5 * abs(sp - p0[1]))
            if ref is None: pen += 0.002 * (abs(a - fr['arm' + side]) + 0.5 * abs(sp - fr['splay' + side]))
            return iou - pen, iou
        for a in range(-20, 186, 6):
            for sp in range(-80, 81, 8):
                for h in (-60, 0, 60):
                    sc = score(a, sp, h)
                    if best is None or sc[0] > best[0]: best = (sc[0], sc[1], a, sp, h)
        _, _, a0, s0, h0 = best
        for a in range(a0 - 4, a0 + 5, 2):
            for sp in range(s0 - 6, s0 + 7, 3):
                for h in range(h0 - 45, h0 + 46, 15):
                    sc = score(a, sp, h)
                    if sc[0] > best[0]: best = (sc[0], sc[1], a, sp, h)
        res[side] = [best[2], best[3], best[4], round(best[1], 3)]
    return res

if __name__ == '__main__':
    todo = [int(x) for x in argv[0].split(',')] if argv else [u for u in json.load(open('film3/holds.json'))['uniq'] if u < 49]
    out = json.load(open('film3/armfit.json')) if os.path.exists('film3/armfit.json') else {}
    prev = None
    for n in todo:
        r = fit(n, prev); out[str(n)] = r; prev = {k: v for k, v in r.items()}
        print(n, r, flush=True)
        json.dump(out, open('film3/armfit.json', 'w'))
