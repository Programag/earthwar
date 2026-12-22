"""Shots 2-3: the man in black is only a body at the right edge -> align his whole outline."""
import sys, os, json, numpy as np, cv2
argv = sys.argv[1:]; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenelab as S, align as A
job = json.load(open('film3/job.json')); FR = {f['n']: f for f in job['frames']}
ALN = json.load(open('film3/align.json'))
for n in [int(x) for x in argv[0].split(',')]:
    p = 'film3/outl/%03d_man_body.png' % n
    if not os.path.exists(p): continue
    ref = cv2.imread(p, 0) > 0
    items = S.parse('film3/ldr/ref_%03d.ldr' % n); lab = S.render(items, FR[n]['cam'])
    mine = (lab >= 25) & (lab <= 31)
    res = A.best_shift(mine, ref)
    if res is None or res['iou'] < 0.4: continue
    pos, f, r, u, fy = S.cam_basis(FR[n]['cam'])
    P = None
    for c, cls, col, Mm, Tt, part in items:
        if c == 3 and part.startswith('97'): P = Tt + Mm @ np.array([0, 16.0, 0])
    if P is None: continue
    Z = (P - pos) @ f
    d = r * res['du'] * Z / fy - u * res['dv'] * Z / fy + (P - pos) * (1 / res['s'] - 1)
    old = np.array(ALN.get(str(n), {}).get('man', [0, 0, 0]))
    ALN.setdefault(str(n), {})['man'] = (old + d).tolist()
    print(n, 'man %.2f->%.2f' % (res['iou0'], res['iou']), flush=True)
json.dump(ALN, open('film3/align.json', 'w'))
