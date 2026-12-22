import sys; sys.argv = ['x']; sys.path.insert(0, '.')
import fitwoman as F, numpy as np, json
F.PRINT.update(s=1.0, dy=0.0)
def metrics(body, frel, e2):
    tris, eyes = F.woman(body, frel); cam = F.solve_cam(eyes, e2)
    lab = F.render(tris, cam)
    head = F.render([t for t in tris if t[1] in (2, 3)], cam)
    sp = np.linalg.norm(e2[1] - e2[0]); mid = e2.mean(0)
    R = []
    for y in range(int(mid[1] + 0.3 * sp), min(529, int(mid[1] + 0.9 * sp))):
        xs = np.where(head[y] != 255)[0]
        if len(xs): R.append(xs.max() if xs.max() < 943 else 2000)
    L = []
    for y in range(int(e2[0][1] - 0.1 * sp), int(e2[0][1] + 0.4 * sp)):
        x = int(e2[0][0] - 0.2 * sp)
        while x > 0 and lab[y, x] != 1: x -= 1
        L.append(x)
    if not R or not L: return 9, 9, cam
    return (np.median(R) - mid[0]) / sp, (e2[0][0] - np.median(L)) / sp, cam
TARGET0 = {56: (1.14, 0.82), 80: (1.21, 0.90), 90: (1.28, 0.76), 92: (1.30, 0.71), 94: (1.31, 0.60), 100: (1.80, 0.25),
          108: (1.87, 0.26), 112: (2.18, 0.27), 120: (1.95, 0.25), 124: (1.90, 0.24), 128: (2.3, 0.23), 134: (2.8, 0.22),
          140: (2.9, 0.20), 150: (2.9, 0.21), 158: (2.9, 0.20)}
TARGET = {k: v for k, v in TARGET0.items() if k >= 128}
TR = F.TR
res = {}
for n, (rt, gt) in TARGET.items():
    e2 = np.array(TR[str(n)])
    best = None
    for body in range(-60, 61, 4):
        for frel in range(-40, 41, 4):
            r, g, cam = metrics(body, frel, e2)
            if cam[2] > -15: continue
            if rt >= 2.6: r = min(r, rt) if r > 2.6 else r       # beyond the frame edge: only 'far enough' is measurable
            err = ((r - rt) / 0.15) ** 2 + ((g - gt) / 0.06) ** 2 + (frel / 60.0) ** 2
            if best is None or err < best[0]: best = (err, body, frel, r, g, cam.tolist())
    res[n] = best
    print(n, 'target ratio %.2f gap %.2f -> body %d faceRel %d (ratio %.2f gap %.2f, err %.2f) cam %s' % (rt, gt, best[1], best[2], best[3], best[4], best[0], np.round(best[5], 1)), flush=True)
json.dump(res, open('film3/fitturn2.json', 'w'))
