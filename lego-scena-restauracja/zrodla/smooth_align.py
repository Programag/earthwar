"""Turn per-frame outline offsets into steady motion: no jitter, no size pumping."""
import json, numpy as np
from scipy.ndimage import median_filter, gaussian_filter1d
raw = json.load(open('film3/align_raw.json')); REP = json.load(open('film3/holds.json'))['rep']
out = {str(n): {} for n in range(248)}
def series(name, a, b):
    xs, vs = [], []
    for n in range(a, b + 1):
        v = raw.get(str(REP[n]), {}).get(name)
        if v is not None: xs.append(n); vs.append(v)
    return np.array(xs), np.array(vs)
for name, a, b, mode in (('man', 0, 48, 'move'), ('man', 49, 167, 'still'), ('woman', 49, 247, 'still'), ('officer', 49, 247, 'const')):
    xs, vs = series(name, a, b)
    if not len(xs): continue
    full = np.array([np.interp(np.arange(a, b + 1), xs, vs[:, k]) for k in range(3)]).T
    if mode == 'const':
        # he stands still in the reference: one position, measured where he is fully in frame (frames >= 128)
        sel = np.arange(a, b + 1) >= 128
        sm = np.repeat(np.median(full[sel], 0)[None], len(full), 0)
    elif mode == 'still':
        sm = gaussian_filter1d(median_filter(full, size=(15, 1), mode='nearest'), 10, axis=0, mode='nearest')
    else:   # the man in shot 1 really moves: remove only the measuring noise
        sm = gaussian_filter1d(median_filter(full, size=(5, 1), mode='nearest'), 1.5, axis=0, mode='nearest')
    for i, n in enumerate(range(a, b + 1)):
        out[str(n)][name] = sm[i].tolist()
json.dump(out, open('film3/align.json', 'w'))
for name in ('man', 'woman', 'officer'):
    v = np.array([out[str(n)][name] for n in range(248) if name in out[str(n)]])
    r = np.array([raw[str(REP[n])][name] for n in range(248) if name in raw.get(str(REP[n]), {})])
    print(name, 'frame-to-frame jump before %.2f  after %.2f LDU' % (np.abs(np.diff(r, axis=0)).max(), np.abs(np.diff(v, axis=0)).max()))
