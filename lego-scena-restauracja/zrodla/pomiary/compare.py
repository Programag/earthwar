import cv2, numpy as np, sys, json
# usage: compare.py job.json render_dir out.jpg
job = json.load(open(sys.argv[1])); rd = sys.argv[2]
R = '/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png'
rows = []
for i, fr in enumerate(job['frames']):
    n = fr['n']
    ref = cv2.resize(cv2.imread(R % (n + 1)), (472, 265))
    me = cv2.resize(cv2.imread(f'{rd}/f_{i:04d}.jpg'), (472, 265))
    blend = cv2.addWeighted(ref, 0.5, me, 0.5, 0)
    for im, t in ((ref, 'oryginal'), (me, 'odtworzenie'), (blend, 'nalozenie')):
        cv2.putText(im, f'{t} #{n}', (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    rows.append(np.hstack([ref, me, blend]))
cv2.imwrite(sys.argv[3], np.vstack(rows))
