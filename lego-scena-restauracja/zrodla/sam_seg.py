"""Outlines of the figures in the reference frames (Segment Anything, prompted with points on the face / hair)."""
import sys, os, json, numpy as np, cv2, torch
from transformers import SamModel, SamProcessor
SCR = '/tmp/claude-0/s/567937301956/scratchpad'
torch.set_num_threads(os.cpu_count())
model = SamModel.from_pretrained('facebook/sam-vit-base').eval(); proc = SamProcessor.from_pretrained('facebook/sam-vit-base')
TR = json.load(open(SCR + '/match/track23.json')); S1 = json.load(open(SCR + '/match/shot1_meas.json'))
OUT = 'film3/sam'; os.makedirs(OUT, exist_ok=True)

def eyes(who, n):
    t = TR[who]; ks = sorted(int(k) for k, v in t.items() if v)
    if str(n) in t and t[str(n)]: return np.array(t[str(n)])
    a = [k for k in ks if k < n]; b = [k for k in ks if k > n]
    if not a or not b: return None
    a, b = a[-1], b[0]
    if b - a > 8: return None
    ea, eb = np.array(t[str(a)]), np.array(t[str(b)]); return ea + (eb - ea) * (n - a) / (b - a)

def pale(img):
    r = img.astype(float); b, g, rr = r[..., 0], r[..., 1], r[..., 2]
    return (b / (rr + 1) > 0.27) & (rr > 140) & (g / (rr + 1) > 0.72)

def segment(n):
    img = cv2.imread(SCR + '/ref2/full/r_%04d.png' % (n + 1)); rgb = img[..., ::-1]
    prompts = {}   # name -> (positive points, negative points)
    if n < 49:
        m = S1[n]; fx, fy_, fw, fh = m['face']
        if m.get('eyes') and len(m['eyes']) == 2:
            e = np.array(m['eyes']); mid = e.mean(0); sp = np.linalg.norm(e[1] - e[0])
        else:
            mid = np.array([fx + fw / 2, fy_ + 0.33 * fh]); sp = 0.28 * fw
        prompts['man_head'] = ([mid + [0, 0.45 * sp], mid + [0, 0.9 * sp]], [mid + [0, -1.5 * sp]])
        prompts['man_hair'] = ([mid + [0, -1.35 * sp], mid + [-0.6 * sp, -1.3 * sp]], [mid + [0, 0.5 * sp]])
        for i, h in enumerate(m['hands'][:2]):
            c = np.array(h[:2] if not isinstance(h, dict) else h['c'], float)
            prompts['man_hand%d' % i] = ([c], [mid])
    else:
        e = eyes('woman', n)
        if e is not None and n < 248:
            mid = e.mean(0); sp = np.linalg.norm(e[1] - e[0])
            prompts['woman_head'] = ([mid + [0, 0.45 * sp], mid + [0.15 * sp, 1.0 * sp]], [])
            P = pale(img); ys, xs = np.where(P)
            if len(xs):
                tgt = mid + [-1.25 * sp, 0.3 * sp]
                d = np.hypot(xs - tgt[0], ys - tgt[1]); i = d.argmin()
                if d[i] < 0.8 * sp: prompts['woman_hair'] = ([[xs[i], ys[i]]], [mid + [0, 0.45 * sp]])
        e = eyes('officer', n)
        if e is not None:
            mid = e.mean(0); sp = np.linalg.norm(e[1] - e[0])
            prompts['officer_head'] = ([mid + [0, 0.45 * sp], mid + [0, 0.9 * sp]], [mid + [0, -1.6 * sp]])
    if not prompts: return n, {}
    inp = proc(rgb, return_tensors='pt')
    with torch.no_grad():
        emb = model.get_image_embeddings(inp['pixel_values'])
    res = {}
    for name, (pos, neg) in prompts.items():
        pts = [list(map(float, p)) for p in pos] + [list(map(float, p)) for p in neg]
        lbl = [1] * len(pos) + [0] * len(neg)
        ii = proc(rgb, input_points=[[pts]], input_labels=[[lbl]], return_tensors='pt')
        with torch.no_grad():
            o = model(image_embeddings=emb, input_points=ii['input_points'], input_labels=ii['input_labels'], multimask_output=True)
        ms = proc.image_processor.post_process_masks(o.pred_masks, ii['original_sizes'], ii['reshaped_input_sizes'])[0][0].numpy()
        sc = o.iou_scores[0, 0].numpy()
        # parts (head, hair, hand): prefer the best-scored mask that is not a huge region
        order = np.argsort(-sc); pick = order[0]
        for k in order:
            if ms[k].sum() < 0.25 * ms[k].size: pick = k; break
        cv2.imwrite(os.path.join(OUT, '%03d_%s.png' % (n, name)), ms[pick].astype(np.uint8) * 255)
        res[name] = float(sc[pick])
    return n, res

if __name__ == '__main__':
    todo = [int(x) for x in sys.argv[1].split(',')]
    for n in todo:
        print(*segment(n), flush=True)
