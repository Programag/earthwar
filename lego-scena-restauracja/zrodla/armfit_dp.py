"""Shot 1: arm angles for the whole sequence at once (Viterbi): hands on the reference hand outlines,
arms inside the body outline, and smooth motion from frame to frame (no jumps, no vanishing hands)."""
import sys, os, json, numpy as np, cv2
argv = sys.argv[1:]; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ldlib import *
import armfit as AF
from multiprocessing import Pool
AS = np.arange(-20, 187, 6); SS = np.arange(-80, 81, 8); HS = (-60, 0, 60)
UNI = json.load(open('film3/holds.json'))['uniq']; FR1 = [u for u in UNI if u < 49]

def unary(args):
    n, side = args
    path = 'film3/armgrid/%03d_%s.npz' % (n, side)
    if os.path.exists(path): return np.load(path)['u'], np.load(path)['h']
    fr = dict(AF.S1['frames'][n]); cam = AF.FR[n]['cam']
    off = np.array(AF.ALN.get(str(n), {}).get('man', [0, 0, 0]))
    place = T(*(np.array([-600.0, -72, 0]) + off)) @ Ry(D(fr['byaw']))
    base = dict(headYaw=fr['yaw'], headRoll=fr['roll'])
    body = cv2.imread('film3/outl/%03d_man_body.png' % n, 0); body = body > 0 if body is not None else None
    hm = cv2.imread('film3/outl/%03d_man_hand%s.png' % (n, side), 0); ref = hm > 0 if hm is not None else None
    hd = cv2.imread('film3/sam/%03d_man.png' % n, 0); head = hd > 0 if hd is not None else np.zeros((530, 944), bool)
    if ref is not None:
        yr, xr = np.where(ref); RC = (xr.mean(), yr.mean())
    keep = ('3818.dat', '3820.dat') if side == 'R' else ('3819.dat', '3820.dat')
    U = np.zeros((len(AS), len(SS))); Hb = np.zeros((len(AS), len(SS)))
    for i, a in enumerate(AS):
        for j, sp in enumerate(SS):
            best = -9; bh = 0
            for h in HS:
                ls = minifig(place, AF.MAN, dict(base, **{'arm' + side: a, 'splay' + side: sp, 'hand' + side: h}))
                hl = [l for l in ls if l.split()[14] == '3820.dat']; hl = [hl[0]] if side == 'R' else [hl[1]]
                al = [l for l in ls if l.split()[14] == keep[0]]
                lab = AF.render_items(AF.part_items(hl + al, keep), cam)
                mh = lab == 3; ma = lab > 0; vis = ma.sum()
                inside = (ma & body).sum() / max(1, vis) if (body is not None and vis > 0) else 1.0
                sc = 0.5 * inside
                # in the reference his hands never cover his face
                sc -= 1.5 * (mh & head).sum() / max(1, mh.sum())
                if ref is not None:
                    sc += (mh & ref).sum() / max(1, (mh | ref).sum())
                    ya, xa = np.where(mh)
                    dist = np.hypot(xa.mean() - RC[0], ya.mean() - RC[1]) if len(xa) else 400.0
                    sc -= 0.0015 * dist + 0.35 * abs(np.log(max(1, mh.sum()) / max(1, ref.sum())))
                else:
                    # hand not seen in the reference: it is hidden or out of frame -> my hand must not show either
                    sc -= 0.003 * abs(a - 60)   # hand not found in the outline: it is low / hidden -> prefer a lowered arm
                if sc > best: best, bh = sc, h
            U[i, j] = best; Hb[i, j] = bh
    os.makedirs('film3/armgrid', exist_ok=True); np.savez(path, u=U, h=Hb)
    return U, Hb

def viterbi(Us, lam=0.005):
    A, S_ = np.meshgrid(AS, SS, indexing='ij'); a = A.ravel(); s = S_.ravel()
    pair = lam * (np.abs(a[:, None] - a[None]) + 0.5 * np.abs(s[:, None] - s[None]))
    # a real minifig shoulder only turns about one axis: allow just a little sideways play
    ok = (np.abs(s) <= 40).astype(float); BIG = 1e3 * (1 - ok)
    Us = [U.ravel() - BIG for U in Us]
    cost = -Us[0]; back = []
    for U in Us[1:]:
        tot = cost[:, None] + pair
        b = tot.argmin(0); back.append(b); cost = tot.min(0) - U
    path = [int(cost.argmin())]
    for b in reversed(back): path.append(int(b[path[-1]]))
    return path[::-1]

if __name__ == '__main__':
    jobs = [(n, s) for n in FR1 for s in ('R', 'L')]
    with Pool(os.cpu_count()) as p: res = p.map(unary, jobs)
    R = dict(zip(jobs, res)); out = {}
    for side in ('R', 'L'):
        path = viterbi([R[(n, side)][0] for n in FR1])
        for n, k in zip(FR1, path):
            i, j = divmod(k, len(SS))
            out.setdefault(str(n), {})[side] = [float(AS[i]), float(SS[j]), float(R[(n, side)][1][i, j]), float(R[(n, side)][0][i, j])]
    json.dump(out, open('film3/armfit.json', 'w'))
    for n in FR1: print(n, out[str(n)])
