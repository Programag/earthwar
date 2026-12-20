import json, math, sys, numpy as np
from scipy.optimize import minimize
sys.path.insert(0, '/tmp/claude-0/s/567937301956/scratchpad/render')
from ldlib import *
import solve1 as S
meas = S.meas; W, H = S.W, S.H
ANG = np.arange(-30, 200, 1.5)
SPL = np.arange(-15, 15.1, 1.5)
HC = np.array([0, -1.5, -7.0, 1.0])

def edge(h):
    b = h.get('bbox') or []
    return bool(b) and (b[0] <= 1 or b[0] + b[2] >= W - 1 or b[1] + b[3] >= H - 1 or b[1] <= 1)

def cam_rot(cy, cp):
    return Ry(D(cy))[:3, :3] @ Rx(D(cp))[:3, :3]

# hand positions for all (angle, splay) in body coordinates; splay = rotation about the shoulder's Z axis (outwards +)
def table(byaw):
    body = standing(0, 0, 0, byaw); out = {}
    for s in 'RL':
        sh, hand = S.SIDES[s]; sgn = 1 if s == 'L' else -1
        pts = np.zeros((len(ANG), len(SPL), 3))
        for i, a in enumerate(ANG):
            for j, sp in enumerate(SPL):
                m = sh @ Rz(D(sgn * sp)) @ Rx(-D(a)) @ inv(sh)
                pts[i, j] = (body @ m @ hand @ HC)[:3]
        out[s] = pts
    return out, body

def head_cam(m, body, f, Rc):
    fx, fy, fw, fh = m['face']; (x1, y1), (x2, y2) = m['eyes']
    roll = math.degrees(math.atan2(y2 - y1, x2 - x1))
    off = ((x1 + x2) / 2 - (fx + fw / 2)) / (fw / 2)
    yaw = -math.degrees(math.asin(max(-0.6, min(0.6, off))))
    eye_w = (body @ NECK @ Ry(D(yaw)) @ Rz(D(roll)) @ S.HEAD_EYES)[:3]
    Z = f * 25.5 / fw - 11.5
    u, v = (x1 + x2) / 2, (y1 + y2) / 2
    cam = eye_w - Rc @ np.array([(u - W / 2) * Z / f, (v - H / 2) * Z / f, Z])
    return cam, yaw, roll, (x1 + x2) / 2

def run(params, splay_w=6.0, detail=False):
    fov, byaw, cy, cp = params
    f = (H / 2) / math.tan(math.radians(fov) / 2); Rc = cam_rot(cy, cp); Rt = Rc.T
    tab, body = table(byaw)
    tot = 0; n = 0; res = []; prev = {'R': (10.0, 0.0), 'L': (10.0, 0.0)}
    for m in meas:
        cam, yaw, roll, ex = head_cam(m, body, f, Rc)
        out = dict(n=m['n'], cam=cam.tolist(), yaw=yaw, roll=roll)
        for s in 'RL':
            d = np.einsum('ij,abj->abi', Rt, tab[s] - cam)
            px = np.stack([W / 2 + f * d[..., 0] / d[..., 2], H / 2 + f * d[..., 1] / d[..., 2]], -1)
            smooth = 0.15 * np.abs(ANG[:, None] - prev[s][0]) + 0.3 * np.abs(SPL[None, :] - prev[s][1])
            cands = [h for h in m['hands'] if (h['c'][0] < ex) == (s == 'R')]
            if not cands:
                outside = (px[..., 0] < -25) | (px[..., 0] > W + 25) | (px[..., 1] > H + 25)
                cost = np.where(outside, 0, 200.0) + 3 * smooth + splay_w * np.abs(SPL)[None, :]
                e = None
            else:
                h = max(cands, key=lambda h: h['area']); c = np.array(h['c'])
                e = np.hypot(px[..., 0] - c[0], px[..., 1] - c[1])
                if edge(h):
                    farther = (px[..., 0] <= c[0] + 5) if c[0] < W / 2 else (px[..., 0] >= c[0] - 5)
                    e = np.where(farther, np.abs(px[..., 1] - c[1]), e)
                cost = e + smooth + splay_w * np.abs(SPL)[None, :]
            i, j = np.unravel_index(np.argmin(cost), cost.shape)
            out['arm' + s] = float(ANG[i]); out['splay' + s] = float(SPL[j]); prev[s] = (ANG[i], SPL[j])
            if e is not None:
                if not edge(h): tot += e[i, j]; n += 1
                if detail: out['pred' + s] = px[i, j].tolist(); out['meas' + s] = c.tolist(); out['edge' + s] = edge(h)
        res.append(out)
    return tot / max(n, 1), res

def bounded(p):
    lo = np.array([25, -15, -15, -15]); hi = np.array([65, 15, 15, 15])
    return np.clip(p, lo, hi), np.sum(np.maximum(0, lo - p) + np.maximum(0, p - hi)) * 50

def obj(p):
    q, pen = bounded(np.asarray(p)); return run(q)[0] + pen

if __name__ == '__main__':
    best = None
    for x0 in ([40, 0, 0, 0], [30, 5, -5, 5], [55, -5, 5, -5], [45, 0, -8, -8]):
        r = minimize(obj, x0, method='Nelder-Mead', options=dict(maxiter=300, xatol=0.1, fatol=0.1))
        q, _ = bounded(r.x); print('start', x0, '->', np.round(q, 2), 'err %.1f' % r.fun, flush=True)
        if best is None or r.fun < best[1]: best = (q, r.fun)
    e, res = run(best[0], detail=True)
    print('BEST', np.round(best[0], 2), 'mean err %.1f px' % e)
    json.dump(dict(params=best[0].tolist(), frames=res), open('shot1_solution.json', 'w'))
    for r in res:
        s = f"{r['n']:2d} yaw {r['yaw']:5.1f} roll {r['roll']:5.1f}"
        for side in 'RL':
            a, sp = r['arm' + side], r['splay' + side]
            if 'pred' + side not in r: s += f" {side} {a:6.1f}/{sp:5.1f} (hidden)"; continue
            s += f" {side} {a:6.1f}/{sp:5.1f} err {math.hypot(r['pred'+side][0]-r['meas'+side][0], r['pred'+side][1]-r['meas'+side][1]):4.0f}{'E' if r['edge'+side] else ''}"
        print(s)
