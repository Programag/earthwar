"""Outline matching: Segment Anything outlines of each figure's head+hair in the reference vs the same parts in
my scene (label render). Finds per frame and per figure the 3D offset that makes the outlines coincide."""
import sys, os, json, math, numpy as np, cv2, torch
argv = sys.argv[1:]; sys.argv = ['x']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenelab as S
import align as A
from transformers import SamModel, SamProcessor
SCR = '/tmp/claude-0/s/567937301956/scratchpad'
torch.set_num_threads(int(os.environ.get('THREADS', os.cpu_count())))
MID = os.environ.get('SAM_MODEL', 'facebook/sam-vit-base')
model = SamModel.from_pretrained(MID).eval(); proc = SamProcessor.from_pretrained(MID)
import sam_seg as SS
job = json.load(open('film3/job.json')); FR = {f['n']: f for f in job['frames']}
CACHE = os.environ.get('SAM_CACHE', 'film3/samc'); os.makedirs(CACHE, exist_ok=True)

def sam_candidates(n, name, rgb, emb_holder, pos, neg):
    path = os.path.join(CACHE, '%03d_%s.npz' % (n, name))
    if os.path.exists(path): return np.load(path)['m']
    if emb_holder.get('emb') is None:
        ep = os.path.join(CACHE, 'emb_%03d.pt' % n)
        if os.path.exists(ep): emb_holder['emb'] = torch.load(ep)
        else:
            inp = proc(rgb, return_tensors='pt')
            with torch.no_grad(): emb_holder['emb'] = model.get_image_embeddings(inp['pixel_values'])
            torch.save(emb_holder['emb'].half(), ep)
        emb_holder['emb'] = emb_holder['emb'].float()
    pts = [list(map(float, p)) for p in pos] + [list(map(float, p)) for p in neg]
    lbl = [1] * len(pos) + [0] * len(neg)
    ii = proc(rgb, input_points=[[pts]], input_labels=[[lbl]], return_tensors='pt')
    with torch.no_grad():
        o = model(image_embeddings=emb_holder['emb'], input_points=ii['input_points'], input_labels=ii['input_labels'], multimask_output=True)
    ms = proc.image_processor.post_process_masks(o.pred_masks, ii['original_sizes'], ii['reshaped_input_sizes'])[0][0].numpy().astype(bool)
    np.savez_compressed(path, m=ms)
    return ms

def shape_iou(a, b):
    ya, xa = np.where(a); yb, xb = np.where(b)
    if len(xa) < 50 or len(xb) < 50: return 0
    Mx = np.float32([[1, 0, xb.mean() - xa.mean()], [0, 1, yb.mean() - ya.mean()]])
    w = cv2.warpAffine(a.astype(np.uint8), Mx, (a.shape[1], a.shape[0]), flags=cv2.INTER_NEAREST) > 0
    return (w & b).sum() / max(1, (w | b).sum())

def prompts(n, name, mine, img):
    ys, xs = np.where(mine)
    if len(xs) < 100: return None
    if n < 49 and name == 'man':
        m = SS.S1[n]; fx, fy_, fw, fh = m['face']
        if m.get('eyes') and len(m['eyes']) == 2:
            e = np.array(m['eyes']); mid = e.mean(0); sp = np.linalg.norm(e[1] - e[0])
        else:
            mid = np.array([fx + fw / 2, fy_ + 0.33 * fh]); sp = 0.28 * fw
        return [mid + [0, 0.45 * sp], mid + [0, -1.35 * sp]], [mid + [0, 3.0 * sp]]
    e = SS.eyes(name, n)
    if e is None:
        # not tracked: a point on my figure's face where the reference is face-coloured
        c = np.array([xs.mean(), ys.mean()]); rc = S.ref_classes(n)
        sk = rc['skin']; yy, xx = np.where(sk)
        if not len(xx): return None
        d = np.hypot(xx - c[0], yy - c[1]); i = d.argmin()
        if d[i] > 0.5 * (xs.max() - xs.min()): return None
        return [[xx[i], yy[i]]], []
    mid = e.mean(0); sp = np.linalg.norm(e[1] - e[0])
    pos = [mid + [-0.55 * sp, 0.6 * sp], mid + [0.55 * sp, 0.6 * sp]]
    if name == 'woman':
        P = SS.pale(img); yy, xx = np.where(P)
        tgt = mid + [-1.25 * sp, 0.3 * sp]
        if len(xx):
            d = np.hypot(xx - tgt[0], yy - tgt[1]); i = d.argmin()
            if d[i] < 0.8 * sp: pos.append([xx[i], yy[i]])
    else:
        hp = mid + [0, -1.7 * sp]
        if hp[1] > 2: pos.append(hp)
    return pos, [mid + [0, 2.6 * sp]]

def solve(n, offsets=None):
    items = S.parse('film3/ldr/ref_%03d.ldr' % n)
    cam = FR[n]['cam']; lab = S.render(items, cam, offsets)
    img = cv2.imread(SCR + '/ref2/full/r_%04d.png' % (n + 1)); rgb = img[..., ::-1].copy()
    pos_, f, r, u, fy = S.cam_basis(cam)
    holder = {}; out = {}
    for name, char in S.CHARS.items():
        if char == 3 and n >= 49: continue
        mine = (lab == char * 8 + 1) | (lab == char * 8 + 2)
        pr = prompts(n, name, mine, img)
        if pr is None: continue
        cands = sam_candidates(n, name, rgb, holder, *pr)
        sc = [shape_iou(mine, c) - 0.3 * abs(math.log(max(1, c.sum()) / max(1, mine.sum()))) for c in cands]
        ref = cands[int(np.argmax(sc))]
        cv2.imwrite('film3/sam/%03d_%s.png' % (n, name), ref.astype(np.uint8) * 255)
        res = A.best_shift(mine, ref)
        P = A.head_point(items, char)
        if offsets and char in offsets: P = P + offsets[char]
        if res is None or P is None: continue
        Z = (P - pos_) @ f
        d = r * res['du'] * Z / fy - u * res['dv'] * Z / fy + (P - pos_) * (1 / res['s'] - 1)
        out[name] = dict(res, d=d.tolist())
    return out

if __name__ == '__main__':
    todo = [int(x) for x in argv[0].split(',')] if argv and argv[0] != 'all' else json.load(open('film3/holds.json'))['uniq']
    passes = int(argv[1]) if len(argv) > 1 else 2
    os.makedirs('film3/sam', exist_ok=True)
    prev = json.load(open('film3/align.json')) if os.path.exists('film3/align.json') and '--continue' in argv else {}
    total = {}
    for n in todo:
        off = {S.CHARS[k]: np.array(v) for k, v in prev.get(str(n), {}).items()}
        log = []
        for p in range(passes):
            # the scene file already has the old offsets baked in only if regenerated; here offsets are applied live
            res = solve(n, off if off else None)
            for name, v in res.items():
                c = S.CHARS[name]; off[c] = off.get(c, np.zeros(3)) + np.array(v['d'])
                log.append('%s %.2f->%.2f' % (name, v['iou0'], v['iou']))
        total[str(n)] = {k: off[c].tolist() for k, c in S.CHARS.items() if c in off}
        print(n, ' | '.join(log), flush=True)
        json.dump(total, open(os.environ.get('ALIGN_OUT', 'film3/align_new.json'), 'w'))
