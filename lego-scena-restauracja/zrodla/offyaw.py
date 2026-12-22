"""Officer: body turn (head keeps its direction) so his whole outline matches the reference outline."""
import sys, os, json, numpy as np, cv2
argv = sys.argv[1:]; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ldlib import *
import scenelab as S, armfit as AF
job = json.load(open('film3/job.json')); FR = {f['n']: f for f in job['frames']}
S23 = json.load(open('../match/shot23_solution.json')); F23 = {f['n']: f for f in S23['frames']}
ALN = json.load(open('film3/align.json'))
OFF = dict(hair='3901.dat', hairC=70, head='xhead_officer.dat', torso='973.dat', torsoC=72, legC=72)
out = {}
for n in [int(x) for x in argv[0].split(',')]:
    p = 'film3/outl/%03d_officer_body.png' % n
    if not os.path.exists(p): continue
    ref = cv2.imread(p, 0) > 0
    hp = 'film3/sam/%03d_officer.png' % n
    if os.path.exists(hp): ref |= cv2.imread(hp, 0) > 0
    d = np.array(ALN.get(str(n), {}).get('officer', [0, 0, 0]))
    best = None
    for yaw in range(-40, 41, 4):
        place = T(*(np.array([0.0, -24 - 72, 25.0]) + d)) @ Ry(D(yaw))
        ls = [l for l in minifig(place, OFF, dict(headRoll=F23[n]['officer_roll'], headYaw=4 - (yaw + 4), armR=-14, armL=-14)) if not l.endswith('3820.dat')]
        items = []
        for l in ls:
            t = l.split(); v = np.array(list(map(float, t[2:14])))
            items.append((1, 4, t[1], v[3:12].reshape(3, 3), v[:3], t[14]))
        lab = AF.render_items(items, FR[n]['cam']) > 0
        iou = (lab & ref).sum() / max(1, (lab | ref).sum())
        if best is None or iou > best[0]: best = (iou, yaw)
    out[str(n)] = best[1]
    print(n, 'officer body yaw %d  iou %.2f' % (best[1], best[0]), flush=True)
json.dump(out, open('film3/offyaw.json', 'w'))
