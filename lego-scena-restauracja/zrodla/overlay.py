"""Draw the reference outlines (green) and my figures' outlines (red) over a frame."""
import sys, os, json, glob, numpy as np, cv2
argv = sys.argv[1:]; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenelab as S
job = json.load(open('film3/job.json')); FR = {f['n']: f for f in job['frames']}
REP = json.load(open('film3/holds.json'))['rep']
def contours(m, img, col, th=2):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(img, cs, -1, col, th)
def ref_union(n, char):
    u = REP[n]; m = None
    for f in glob.glob('film3/outl/%03d_%s*.png' % (u, char)) + glob.glob('film3/sam/%03d_%s.png' % (u, char)):
        a = cv2.imread(f, 0) > 0; m = a if m is None else (m | a)
    return m
def overlay(n, base='ref'):
    items = S.parse('film3/ldr/ref_%03d.ldr' % n); lab = S.render(items, FR[n]['cam'])
    img = cv2.imread('/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png' % (n + 1)) if base == 'ref' else \
        cv2.resize(cv2.imread(base % n), (S.W, S.H))
    scores = {}
    for name, c in S.CHARS.items():
        mine = (lab >= c * 8 + 1) & (lab <= c * 8 + 7)
        ref = ref_union(n, name)
        if ref is not None: contours(ref, img, (0, 255, 0), 3)
        if mine.sum() > 50: contours(mine, img, (0, 0, 255), 2)
        if ref is not None and mine.sum() > 50:
            scores[name] = round(float((ref & mine).sum() / max(1, (ref | mine).sum())), 2)
    cv2.putText(img, '%d %s' % (n, scores), (6, 22), 0, 0.6, (0, 255, 255), 2)
    return img, scores
if __name__ == '__main__':
    ns = [int(x) for x in argv[0].split(',')]; base = argv[2] if len(argv) > 2 else 'ref'
    tiles = [cv2.resize(overlay(n, base)[0], (472, 265)) for n in ns]
    while len(tiles) % 3: tiles.append(np.zeros_like(tiles[0]))
    cv2.imwrite(argv[1], np.vstack([np.hstack(tiles[i:i + 3]) for i in range(0, len(tiles), 3)]))
