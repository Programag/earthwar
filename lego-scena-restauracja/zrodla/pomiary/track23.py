import cv2, numpy as np, json
R = '/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png'
W, H = 944, 530
def blobs(im, box):
    x0, y0, x1, y1 = [int(round(t)) for t in box]
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
    if x1 - x0 < 10 or y1 - y0 < 10: return []
    v = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)[..., 2][y0:y1, x0:x1]
    d = (v < 75).astype(np.uint8)
    k, l, st, c = cv2.connectedComponentsWithStats(d)
    out = []
    for j in range(1, k):
        x, y, w, h, a = st[j]
        if 25 < a < 2000 and 0.45 < w / h < 2.2 and a / (w * h) > 0.45 and x > 0 and y > 0 and x + w < x1 - x0 and y + h < y1 - y0:
            out.append(np.array([c[j][0] + x0, c[j][1] + y0, a]))
    return out

def track(seed_n, seed_pair, frames):
    res = {}; prev = np.array(seed_pair, float)
    for n in frames:
        im = cv2.imread(R % (n + 1))
        mid = prev.mean(0); sp = np.linalg.norm(prev[1] - prev[0])
        bl = blobs(im, (mid[0] - 2.2 * sp, mid[1] - 1.4 * sp, mid[0] + 2.2 * sp, mid[1] + 1.4 * sp))
        best = None
        for i in range(len(bl)):
            for j in range(len(bl)):
                if i == j: continue
                a, b = bl[i], bl[j]
                if a[0] >= b[0]: continue
                d = np.hypot(*(b[:2] - a[:2]))
                if not (0.75 * sp < d < 1.3 * sp) or abs(b[1] - a[1]) > 0.3 * d: continue
                cost = np.hypot(*(a[:2] - prev[0])) + np.hypot(*(b[:2] - prev[1])) + 2 * abs(a[2] - b[2]) / max(a[2], b[2]) * sp
                if best is None or cost < best[0]: best = (cost, np.array([a[:2], b[:2]]))
        if best is not None and best[0] < 2.5 * sp:
            prev = best[1]; res[n] = prev.tolist()
        else:
            res[n] = None
    return res

out = {}
w1 = track(60, [[314, 226], [377, 227]], range(60, 48, -1))
w2 = track(60, [[314, 226], [377, 227]], range(60, 66))
w3 = track(80, [[308, 240], [372, 240]], range(80, 65, -1))
w4 = track(80, [[308, 240], [372, 240]], range(80, 200))
woman = {**w1, **w2, **w3, **w4}
o1 = track(200, [[289, 219], [357, 224]], range(200, 120, -1))
o2 = track(200, [[289, 219], [357, 224]], range(200, 248))
officer = {**o1, **o2}
json.dump(dict(woman={str(k): v for k, v in woman.items()}, officer={str(k): v for k, v in officer.items()}), open('track23.json', 'w'))
for n in range(49, 248):
    w = woman.get(n); o = officer.get(n)
    fmt = lambda p: '-' if p is None else f"({p[0][0]:.0f},{p[0][1]:.0f})-({p[1][0]:.0f},{p[1][1]:.0f})"
    if n % 3 == 0 or n in (65, 66, 67): print(n, 'W', fmt(w), ' O', fmt(o))
