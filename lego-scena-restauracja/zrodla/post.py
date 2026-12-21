#!/usr/bin/env python3
"""Cinematic post: depth-of-field from the depth pass, halation/bloom, and a per-frame grade matched to the
corresponding frame of the reference clip.  usage: post.py <job.json> <render_dir> <out_dir> [frame_idx,...]"""
import json, os, sys
import cv2, numpy as np

job = json.load(open(sys.argv[1])); rd, od = sys.argv[2], sys.argv[3]
os.makedirs(od, exist_ok=True)
only = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
FAR = job.get('depthFar', 2000)
REF = '/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png'
LEVELS = [0, 1.2, 2.2, 3.5, 5.0, 7.0, 9.5, 12.5, 16.0, 20.0, 25.0, 31.0, 38.0, 46.0, 55.0]
K_COC = {1: 50.0, 2: 58.0, 3: 58.0, 4: 58.0}          # circle of confusion of the far background (px @1440)

def srgb2lin(x): return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def lin2srgb(x): x = np.clip(x, 0, None); return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)

_discs = {}
def disc(r):
    if r not in _discs:
        n = int(np.ceil(r)); y, x = np.mgrid[-n:n + 1, -n:n + 1]
        k = np.clip(r + 0.5 - np.sqrt(x * x + y * y), 0, 1).astype(np.float32)   # anti-aliased disc
        _discs[r] = k / k.sum()
    return _discs[r]

def dof(lin, depth, focus, K):
    coc = K * np.abs(depth - focus) / np.maximum(depth, 1e-3)
    coc = np.clip(cv2.medianBlur(coc.astype(np.float32), 5), 0, LEVELS[-1])
    lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    boost = 1.0 + 5.0 * np.clip((lum - 0.75) / 0.25, 0, 1) ** 2            # bright spots -> bokeh balls
    src = lin * boost[..., None]
    layers = [lin]
    for r in LEVELS[1:]:
        m = (coc >= 0.6 * r).astype(np.float32)                           # only pixels at least this blurry
        k = disc(r)
        num = cv2.filter2D(src * m[..., None], -1, k, borderType=cv2.BORDER_REFLECT)
        den = cv2.filter2D(m * boost, -1, k, borderType=cv2.BORDER_REFLECT)
        lay = num / np.maximum(den, 1e-4)[..., None]
        lay = np.where(den[..., None] > 1e-3, lay, lin)
        layers.append(lay)
    out = np.zeros_like(lin)
    for i in range(len(LEVELS) - 1):
        a, b = LEVELS[i], LEVELS[i + 1]
        sel = (coc >= a) & (coc < b) if i < len(LEVELS) - 2 else (coc >= a)
        t = np.clip((coc - a) / (b - a), 0, 1)[..., None]
        out = np.where(sel[..., None], layers[i] * (1 - t) + layers[i + 1] * t, out)
    return out

def halation(lin, strength):
    lum = lin @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    hl = lin * np.clip((lum - 0.55) / 0.45, 0, 1)[..., None]
    g1 = cv2.GaussianBlur(hl, (0, 0), 9); g2 = cv2.GaussianBlur(hl, (0, 0), 38); g3 = cv2.GaussianBlur(hl, (0, 0), 110)
    glow = 0.5 * g1 + 0.8 * g2 + 0.6 * g3
    return lin + strength * glow * np.array([0.55, 0.75, 1.0], np.float32)  # BGR order: warm (more red) glow

def match_to_ref(img, ref, amount=0.85):
    """float BGR [0,1] -> Lab; L: histogram matching, a/b: mean+std matching to the reference frame."""
    A = cv2.cvtColor(img.astype(np.float32), cv2.COLOR_BGR2LAB)
    B = cv2.cvtColor(ref.astype(np.float32), cv2.COLOR_BGR2LAB)
    qs = np.linspace(0, 100, 513)
    s_q = np.percentile(A[..., 0], qs); r_q = np.percentile(B[..., 0], qs)
    s_q = np.maximum.accumulate(s_q + np.linspace(0, 1e-3, len(qs)))
    out = A.copy()
    out[..., 0] = A[..., 0] * (1 - amount) + np.interp(A[..., 0], s_q, r_q) * amount
    for c in (1, 2):
        ms, ss = A[..., c].mean(), A[..., c].std() + 1e-3
        mr, sr = B[..., c].mean(), B[..., c].std() + 1e-3
        out[..., c] = A[..., c] * (1 - amount) + ((A[..., c] - ms) * (sr / ss) + mr) * amount
    return np.clip(cv2.cvtColor(out, cv2.COLOR_LAB2BGR), 0, 1)


frames = job['frames']
todo = only if only is not None else [k for k in range(len(frames)) if os.path.exists(os.path.join(rd, f'c_{k:04d}.png'))]
for i in todo:
    fr = frames[i]; shot = fr.get('shot', 1)
    c = cv2.imread(os.path.join(rd, f'c_{i:04d}.png')); H, W = c.shape[:2]
    dp = os.path.join(rd, f'd_{i:04d}.png')
    if os.path.exists(dp):
        d8 = cv2.imread(dp).astype(np.float64)
        depth = ((d8[..., 2] * 65536 + d8[..., 1] * 256 + d8[..., 0]) / 16777215.0 * FAR).astype(np.float32)
    else:
        depth = None
    lin = srgb2lin(c.astype(np.float32) / 255.0).astype(np.float32)
    if not os.environ.get('NODOF'):
        lin = dof(lin, depth, fr['dof']['focus'], K_COC[shot] * W / 1440)
    # stop-motion: every photo has its own tiny exposure / white-balance wobble
    rs = np.random.default_rng(1000 + i)
    lin = lin * (1.0 + rs.normal(0, 0.012)) * np.array([1 + rs.normal(0, 0.006), 1.0, 1 + rs.normal(0, 0.006)], np.float32)
    lin = halation(lin, 0.55 if shot == 1 else 0.35)
    lin = cv2.GaussianBlur(lin, (0, 0), 0.6 * W / 1440)                     # lens softness
    # lateral chromatic aberration of a phone lens: red slightly larger, blue slightly smaller towards the edges
    ca = 0.0012
    for ch, k in ((2, 1 + ca), (0, 1 - ca)):
        Mx = cv2.getRotationMatrix2D((W / 2, H / 2), 0, k)
        lin[..., ch] = cv2.warpAffine(np.ascontiguousarray(lin[..., ch]), Mx, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    img = np.clip(lin2srgb(lin), 0, 1).astype(np.float32)
    ref = cv2.imread(REF % (fr['n'] + 1))
    ref = cv2.resize(ref, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    img = match_to_ref(img, ref)
    img = (np.clip(img + np.random.uniform(-0.5, 0.5, img.shape) / 255.0, 0, 1) * 255).astype(np.uint8)  # dither
    cv2.imwrite(os.path.join(od, f'f_{i:04d}.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print('post', i, flush=True)
