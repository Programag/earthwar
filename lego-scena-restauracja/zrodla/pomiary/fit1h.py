import json, math, sys, numpy as np
sys.path.insert(0, '/tmp/claude-0/s/567937301956/scratchpad/render')
from ldlib import *
import solve1 as S
import fit1c as F
meas = S.meas; W, H = S.W, S.H
F.ANG = np.arange(-20, 181, 1.0); F.SPL = np.arange(-46, 36.1, 2.0)
ANG, SPL = F.ANG, F.SPL
fov, cp = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (38.0, 18.0)
f = (H / 2) / math.tan(math.radians(fov) / 2); Rc = F.cam_rot(0, cp); Rt = Rc.T
BY = np.arange(-6, 6.1, 3.0)
tabs = {b: F.table(b) for b in BY}
# semantic key poses read from the reference, frame by frame: (armR, armL)  R = screen-left arm
KEY = {0: (5, 5), 4: (5, 5), 5: (45, 45), 6: (45, 45), 7: (95, 95), 9: (98, 96), 16: (98, 96), 17: (90, 90),
       18: (65, 65), 19: (40, 40), 20: (120, 120), 21: (150, 150), 24: (150, 150), 25: (140, 125), 26: (100, 95),
       27: (60, 60), 28: (55, 55), 29: (75, 78), 35: (75, 70), 36: (85, 50), 37: (128, 40), 38: (150, 30), 48: (150, 30)}
ks = sorted(KEY)
def key_at(n, s):
    i = 0 if s == 'R' else 1
    for a, b in zip(ks, ks[1:]):
        if a <= n <= b:
            return KEY[a][i] + (KEY[b][i] - KEY[a][i]) * (n - a) / (b - a)
    return KEY[ks[-1]][i]

res = []; prev = {'R': (5.0, 0.0), 'L': (5.0, 0.0)}; pby = 0.0; last_edge = {}
for m in meas:
    best = None
    for by in BY:
        tab, body = tabs[by]
        fx, fy, fw, fh = m['face']; (x1, y1), (x2, y2) = m['eyes']
        roll = math.degrees(math.atan2(y2 - y1, x2 - x1))
        off = ((x1 + x2) / 2 - (fx + fw / 2)) / (fw / 2)
        yaw_cam = -math.degrees(math.asin(max(-0.6, min(0.6, off))))
        eye_w = (body @ NECK @ Ry(D(yaw_cam - by)) @ Rz(D(roll)) @ S.HEAD_EYES)[:3]
        Z = f * 25.5 / fw - 11.5; u, v = (x1 + x2) / 2, (y1 + y2) / 2
        cam = eye_w - Rc @ np.array([(u - W / 2) * Z / f, (v - H / 2) * Z / f, Z])
        tot = 3.0 * abs(by - pby); o = dict(n=m['n'], cam=cam.tolist(), yaw=yaw_cam - by, roll=roll, byaw=float(by))
        for s in 'RL':
            d = np.einsum('ij,abj->abi', Rt, tab[s] - cam)
            px = np.stack([W / 2 + f * d[..., 0] / d[..., 2], H / 2 + f * d[..., 1] / d[..., 2]], -1)
            k = key_at(m['n'], s)
            window = np.where(np.abs(ANG - k) <= 25, 0, 1e6)[:, None]
            smooth = 0.1 * np.abs(ANG[:, None] - prev[s][0]) + 0.3 * np.abs(SPL[None, :] - prev[s][1])
            cands = [h for h in m['hands'] if (h['c'][0] < u) == (s == 'R')]
            if not cands and last_edge.get(s) is not None and m['n'] - last_edge[s][2] <= 12:
                # hand left the frame at the side: keep it just beyond the edge at the same height
                tx, ty = last_edge[s][0], last_edge[s][1]
                e = None
                cost = np.hypot(px[..., 0] - tx, px[..., 1] - ty) + smooth + 0.6 * np.abs(SPL)[None, :] + window
            elif not cands:
                outside = (px[..., 0] < -25) | (px[..., 0] > W + 25) | (px[..., 1] > H + 25)
                cost = np.where(outside, 0, 150.0) + 0.5 * np.abs(ANG[:, None] - k) + 0.6 * np.abs(SPL)[None, :] + window
                e = None
            else:
                h = max(cands, key=lambda h: h['area']); c = np.array(h['c'])
                e = np.hypot(px[..., 0] - c[0], px[..., 1] - c[1])
                if F.edge(h) and (h['bbox'][0] <= 1 or h['bbox'][0] + h['bbox'][2] >= W - 1):
                    tx = c[0] - 70 if c[0] < W / 2 else c[0] + 70     # true centre lies beyond the edge
                    e = np.hypot(px[..., 0] - tx, px[..., 1] - c[1])
                    last_edge[s] = (tx, c[1], m['n'])
                cost = e + smooth + 0.6 * np.abs(SPL)[None, :] + window
            i, j = np.unravel_index(np.argmin(cost), cost.shape)
            tot += cost[i, j]
            o['arm' + s] = float(ANG[i]); o['splay' + s] = float(SPL[j])
            o['err' + s] = None if (e is None or F.edge(h)) else float(e[i, j])
        if best is None or tot < best[0]: best = (tot, o)
    o = best[1]; res.append(o); pby = o['byaw']; prev = {s: (o['arm' + s], o['splay' + s]) for s in 'RL'}
errs = [o[k] for o in res for k in ('errR', 'errL') if o.get(k) is not None]
print('mean err %.1f px, max %.0f' % (np.mean(errs), np.max(errs)))
for o in res:
    print(o['n'], 'body', o['byaw'], 'yaw %.1f roll %.1f' % (o['yaw'], o['roll']), 'R', o['armR'], o['splayR'], o['errR'] and round(o['errR']), 'L', o['armL'], o['splayL'], o['errL'] and round(o['errL']))
json.dump(dict(params=dict(fov=fov, pitch=cp), frames=res), open('shot1_solution.json', 'w'))
