import sys, json, numpy as np, cv2
SCR = '/tmp/claude-0/s/567937301956/scratchpad'
TR = json.load(open(SCR + '/match/track23.json'))['woman']
def classify(r):
    r = r.astype(float); b, g, rr = r[..., 0], r[..., 1], r[..., 2]
    face = (b / (rr + 1) < 0.22) & (rr > 120) & (g / (rr + 1) > 0.5) & (g / (rr + 1) < 0.86)
    hil = (rr > 225) & (g > 205) & (b > 135)
    hair = (b / (rr + 1) > 0.27) & (rr > 140) & (g / (rr + 1) > 0.72) & ~hil
    ink = r.max(-1) < 95
    return face, hil, hair, ink
res = {}
for n in range(49, 166):
    e = TR.get(str(n))
    if e is None: continue
    e = np.array(e); r = cv2.imread(SCR + '/ref2/full/r_%04d.png' % (n + 1))
    face, hil, hair, ink = classify(r)
    skin = face | hil | ink
    sp = np.linalg.norm(e[1] - e[0]); mid = e.mean(0)
    R, L = [], []
    for y in range(int(mid[1] + 0.3 * sp), int(mid[1] + 0.9 * sp)):
        x = int(e[1][0]); gap = 0
        while x < 943:
            if skin[y, x + 1]: gap = 0
            else:
                gap += 1
                if gap > 4: break
            x += 1
        R.append(x - gap)
    for y in range(int(e[0][1] - 0.1 * sp), int(e[0][1] + 0.4 * sp)):
        x = int(e[0][0] - 0.2 * sp); gap = 0
        while x > 0:
            if hair[y, x - 1]: gap += 1
            else: gap = 0
            if gap > 3: break
            x -= 1
        L.append(x + gap)
    re, le = float(np.median(R)), float(np.median(L))
    res[n] = dict(sp=float(sp), ratio=(re - mid[0]) / sp, hairgap=(e[0][0] - le) / sp, re=re, le=le)
    if n % 2 == 0: print(n, 'ratio %.2f  hairgap %.2f  (right edge %d, hair edge %d, eyes %s)' % (res[n]['ratio'], res[n]['hairgap'], re, le, e[:, 0].round().astype(int).tolist()))
json.dump(res, open('film3/turn_meas.json', 'w'))
