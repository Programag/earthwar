"""Per frame and per figure: the 3D offset that puts the figure's head (and hair) outline on the reference outline."""
import sys, os, json, math, numpy as np, cv2
sys.argv_ = sys.argv; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenelab as S
from multiprocessing import Pool
job = json.load(open('film3/job.json')); FR = {f['n']: f for f in job['frames']}
HOLDS = json.load(open('film3/holds.json'))

def masks_for(n, lab, char, rc):
    if char == 1:   # woman: head + hair  <->  skin + pale hair
        mine = (lab == 9) | (lab == 10); ref = rc['skin'] | rc['pale'] | rc['hil'] | rc['ink']
    else:           # head only <-> skin (+ ink and highlights inside the face)
        mine = lab == char * 8 + 1; ref = rc['skin'] | rc['hil'] | rc['ink']
    return mine, ref

def best_shift_slow(mine, ref):
    ys, xs = np.where(mine)
    if len(xs) < 150: return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    pad = int(0.45 * max(x1 - x0, y1 - y0)) + 20
    X0, X1, Y0, Y1 = max(0, x0 - pad), min(S.W, x1 + pad), max(0, y0 - pad), min(S.H, y1 + pad)
    m = mine[Y0:Y1, X0:X1].astype(np.uint8); r = ref[Y0:Y1, X0:X1].astype(np.uint8)
    # keep only reference blobs that touch the (dilated) figure region
    k, cc = cv2.connectedComponents(r)
    near = cv2.dilate(m, np.ones((2 * pad // 3 + 1, 2 * pad // 3 + 1), np.uint8))
    keep = np.unique(cc[(near > 0) & (r > 0)]); keep = keep[keep > 0]
    r = np.isin(cc, keep).astype(np.uint8)
    cx, cy = xs.mean() - X0, ys.mean() - Y0
    def score(du, dv, s, mm, rr, q):
        Mx = np.float32([[s, 0, (1 - s) * cx / q + du / q], [0, s, (1 - s) * cy / q + dv / q]])
        w = cv2.warpAffine(mm, Mx, (rr.shape[1], rr.shape[0]), flags=cv2.INTER_NEAREST)
        inter = np.logical_and(w, rr).sum(); uni = np.logical_or(w, rr).sum()
        return inter / max(1, uni)
    q = 4
    ms = cv2.resize(m, (m.shape[1] // q, m.shape[0] // q), interpolation=cv2.INTER_NEAREST)
    rs = cv2.resize(r, (m.shape[1] // q, m.shape[0] // q), interpolation=cv2.INTER_NEAREST)
    best = (score(0, 0, 1.0, ms, rs, q), 0, 0, 1.0)
    base = best[0]
    R = pad
    for s in np.arange(0.8, 1.21, 0.04):
        for du in range(-R, R + 1, q):
            for dv in range(-R, R + 1, q):
                sc = score(du, dv, s, ms, rs, q)
                if sc > best[0]: best = (sc, du, dv, s)
    _, du0, dv0, s0 = best
    best = (score(du0, dv0, s0, m, r, 1), du0, dv0, s0)
    for s in (s0 - 0.02, s0, s0 + 0.02):
        for du in range(du0 - 4, du0 + 5):
            for dv in range(dv0 - 4, dv0 + 5):
                sc = score(du, dv, s, m, r, 1)
                if sc > best[0]: best = (sc, du, dv, s)
    return dict(iou0=float(score(0, 0, 1.0, m, r, 1)), iou=float(best[0]), du=int(best[1]), dv=int(best[2]), s=float(best[3]),
                cx=float(cx + X0), cy=float(cy + Y0))

def head_point(items, char):
    for c, cls, col, Mm, Tt, part in items:
        if c == char and cls == 1: return Mm @ np.array([0, 10.0, 0]) + Tt
    return None

def solve(n, prev=None):
    items = S.parse('film3/ldr/ref_%03d.ldr' % n)
    cam = FR[n]['cam']; lab = S.render(items, cam)
    rc = S.ref_classes(n)
    pos, f, r, u, fy = S.cam_basis(cam)
    out = {}
    for name, char in S.CHARS.items():
        if char == 3 and n >= 49: continue          # the man in shot 2 is only a dark shape at the edge
        mine, ref = masks_for(n, lab, char, rc)
        res = best_shift(mine, ref)
        P = head_point(items, char)
        if res is None or P is None: continue
        if res['iou'] < 0.35 or res['iou'] < res['iou0'] + 0.01:
            out[name] = dict(res, d=[0.0, 0.0, 0.0]); continue
        Z = (P - pos) @ f
        d = r * res['du'] * Z / fy - u * res['dv'] * Z / fy + (P - pos) * (1 / res['s'] - 1)
        out[name] = dict(res, d=d.tolist())
    return n, out

if __name__ == '__main__':
    todo = [int(x) for x in sys.argv_[1].split(',')] if len(sys.argv_) > 1 else HOLDS['uniq']
    with Pool(os.cpu_count()) as pool:
        res = dict(pool.map(solve, todo))
    json.dump({str(k): v for k, v in res.items()}, open('film3/align_pass.json', 'w'))
    for n in sorted(res):
        print(n, ' '.join('%s iou %.2f->%.2f d=%s' % (k, v['iou0'], v['iou'], np.round(v['d'], 1).tolist()) for k, v in res[n].items()))


def best_shift(mine, ref):
    """all shifts at once (FFT cross-correlation) on a 3x smaller grid, then a small full-resolution refinement"""
    ys, xs = np.where(mine)
    if len(xs) < 150: return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    pad = int(0.45 * max(x1 - x0, y1 - y0)) + 20
    X0, X1, Y0, Y1 = max(0, x0 - pad), min(S.W, x1 + pad), max(0, y0 - pad), min(S.H, y1 + pad)
    m8 = mine[Y0:Y1, X0:X1].astype(np.uint8); r8 = ref[Y0:Y1, X0:X1].astype(np.uint8)
    k, cc = cv2.connectedComponents(r8)
    near = cv2.dilate(m8, np.ones((2 * pad // 3 + 1, 2 * pad // 3 + 1), np.uint8))
    keep = np.unique(cc[(near > 0) & (r8 > 0)]); keep = keep[keep > 0]
    r8 = np.isin(cc, keep).astype(np.uint8)
    cx, cy = xs.mean() - X0, ys.mean() - Y0
    q = 3
    m = cv2.resize(m8, (m8.shape[1] // q, m8.shape[0] // q), interpolation=cv2.INTER_AREA).astype(np.float32)
    r = cv2.resize(r8, (m8.shape[1] // q, m8.shape[0] // q), interpolation=cv2.INTER_AREA).astype(np.float32)
    h, w = m.shape; P = pad // q + 1
    Hh, Ww = h + P, w + P
    Fr = np.fft.rfft2(r, (Hh, Ww)); B = r.sum()
    best = None
    for s in [1.0] + [x for x in np.arange(0.82, 1.185, 0.04) if abs(x - 1) > 0.01]:
        Mx = np.float32([[s, 0, (1 - s) * cx / q], [0, s, (1 - s) * cy / q]])
        ws = cv2.warpAffine(m, Mx, (w, h), flags=cv2.INTER_LINEAR)
        corr = np.fft.irfft2(Fr * np.conj(np.fft.rfft2(ws, (Hh, Ww))), (Hh, Ww))
        A_ = ws.sum()
        for dv in range(-P, P + 1):
            row = corr[dv % Hh]
            idx = np.arange(-P, P + 1) % Ww
            v = row[idx] / np.maximum(1, A_ + B - row[idx])
            j = int(np.argmax(v))
            if best is None or v[j] > best[0]: best = (float(v[j]), (j - P) * q, dv * q, float(s))
    def score(du, dv, s):
        Mx = np.float32([[s, 0, (1 - s) * cx + du], [0, s, (1 - s) * cy + dv]])
        wm = cv2.warpAffine(m8, Mx, (m8.shape[1], m8.shape[0]), flags=cv2.INTER_NEAREST)
        return np.logical_and(wm, r8).sum() / max(1, np.logical_or(wm, r8).sum())
    _, du0, dv0, s0 = best
    iou0 = score(0, 0, 1.0); best = (score(du0, dv0, s0), du0, dv0, s0)
    for s in (s0 - 0.02, s0, s0 + 0.02):
        for du in range(du0 - 3, du0 + 4):
            for dv in range(dv0 - 3, dv0 + 4):
                sc = score(du, dv, s)
                if sc > best[0]: best = (sc, du, dv, s)
    return dict(iou0=float(iou0), iou=float(best[0]), du=int(best[1]), dv=int(best[2]), s=float(best[3]), cx=float(cx + X0), cy=float(cy + Y0))
