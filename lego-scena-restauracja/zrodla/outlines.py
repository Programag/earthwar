"""Whole-figure and hand outlines of the reference (Segment Anything), for overlays and the arm fit."""
import sys, os, json, math, numpy as np, cv2, torch
argv = sys.argv[1:]; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align2 as A2, scenelab as S, sam_seg as SS
SCR = '/tmp/claude-0/s/567937301956/scratchpad'
OUT = 'film3/outl'; os.makedirs(OUT, exist_ok=True)

def skin_only(img):
    r = img.astype(float); b, g, rr = r[..., 0], r[..., 1], r[..., 2]
    return (b / (rr + 1) < 0.22) & (rr > 110) & (g / (rr + 1) > 0.5) & (g / (rr + 1) < 0.86)

def pick(cands, kind):
    areas = [c.sum() for c in cands]
    if kind == 'body':      # largest plausible object
        ok = [i for i, a in enumerate(areas) if a < 0.55 * cands[0].size]
        return cands[max(ok, key=lambda i: areas[i])] if ok else cands[int(np.argmin(areas))]
    return cands[int(np.argmin(areas))] if kind == 'part' else cands[0]

def run(n):
    img = cv2.imread(SCR + '/ref2/full/r_%04d.png' % (n + 1)); rgb = img[..., ::-1].copy(); holder = {}
    res = {}
    def save(name, m):
        cv2.imwrite(os.path.join(OUT, '%03d_%s.png' % (n, name)), m.astype(np.uint8) * 255); res[name] = int(m.sum())
    heads = {k: (cv2.imread('film3/sam/%03d_%s.png' % (n, k), 0) > 0) for k in ('man', 'woman', 'officer')
             if os.path.exists('film3/sam/%03d_%s.png' % (n, k))}
    sk = skin_only(img).astype(np.uint8); sk = cv2.morphologyEx(sk, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    allheads = np.zeros(sk.shape, bool)
    for h in heads.values(): allheads |= cv2.dilate(h.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    k, cc, st, ce = cv2.connectedComponentsWithStats((sk > 0) & ~allheads)
    blobs = [(st[j][4], ce[j]) for j in range(1, k) if st[j][4] > 1200]
    blobm = {tuple(np.round(ce[j], 3)): cc == j for j in range(1, k) if st[j][4] > 1200}
    for name, h in heads.items():
        ys, xs = np.where(h)
        if len(xs) < 100: continue
        cx, top, bot = xs.mean(), ys.min(), ys.max(); hh = bot - top; hw = xs.max() - xs.min()
        pos = [[cx, top + 0.6 * hh]]
        tor = [cx, bot + 0.55 * hh]
        if tor[1] < S.H - 4: pos.append(tor)
        hands = []
        if name == 'man' and n < 49:
            for a, c in blobs:
                if abs(c[0] - cx) < 2.6 * hw and c[1] > top: hands.append(c)
            # each hand on its own (exact outline for the arm fit)
            for i, c in enumerate(sorted(hands, key=lambda c: c[0])[:2]):
                side = 'R' if c[0] < cx else 'L'
                cm = A2.sam_candidates(n, 'hand%s' % side, rgb, holder, [c], [[cx, top + 0.6 * hh]])
                bm = cv2.dilate(blobm[tuple(np.round(c, 3))].astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
                ious = [(m & bm).sum() / max(1, (m | bm).sum()) for m in cm]
                save('man_hand%s' % side, cm[int(np.argmax(ious))])
        cand = A2.sam_candidates(n, name + '_body', rgb, holder, pos + [list(c) for c in hands], [])
        save(name + '_body', pick(cand, 'body') | h)
    # the man in shot 2: a dark figure at the right edge with one hand
    if 49 <= n < 168:
        right = [(a, c) for a, c in blobs if c[0] > 0.78 * S.W and c[1] > 0.55 * S.H]
        if right:
            c = max(right, key=lambda t: t[0])[1]
            cand = A2.sam_candidates(n, 'man2_body', rgb, holder, [list(c), [c[0] + 15, c[1] - 140]], [])
            save('man_body', pick(cand, 'body'))
    return res

if __name__ == '__main__':
    todo = [int(x) for x in argv[0].split(',')] if argv and argv[0] != 'all' else json.load(open('film3/holds.json'))['uniq']
    for n in todo:
        print(n, run(n), flush=True)
