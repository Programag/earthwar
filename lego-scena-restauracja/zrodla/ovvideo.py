"""Video: my frames with the reference outlines on top (green = original, red = my figure)."""
import sys, os, json, numpy as np, cv2
sys.argv = ['x']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import overlay as O, scenelab as S
REP = O.REP; out = 'film3/ovv'; os.makedirs(out, exist_ok=True)
cache = {}; allsc = {}
for n in range(248):
    u = REP[n]
    if u not in cache:
        img, sc = O.overlay(u, 'film3/postF/f_%04d.jpg'); cache[u] = img; allsc[u] = sc
    cv2.imwrite(os.path.join(out, 'v_%04d.png' % n), cache[u])
json.dump({str(k): v for k, v in allsc.items()}, open('film3/overlay_scores.json', 'w'))
for name in ('man', 'woman', 'officer'):
    v = [s[name] for s in allsc.values() if name in s]
    if v: print(name, 'frames %d  mean overlap %.2f  min %.2f' % (len(v), np.mean(v), np.min(v)))
