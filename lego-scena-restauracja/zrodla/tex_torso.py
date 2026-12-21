#!/usr/bin/env python3
"""Torso print textures lifted from the reference clip.
The torso front is a plane (z = -10 in part space, x +-19, y 0..32); every texel is projected through the solved
camera of a reference frame (corrected by the tracked-eye offset) and sampled from that frame. Lighting is divided
out, leaving the print. Output: ldraw/tex/<part>.png (RGBA, x -19.5..19.5, y 0..32, 20 px per LDU)."""
import json, os, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from proj import project
REF = '/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png'
job = json.load(open(os.path.join(HERE, 'film3', 'job.json')))
tr = json.load(open('/tmp/claude-0/s/567937301956/scratchpad/match/track23.json'))
m1 = {m['n']: m for m in json.load(open('/tmp/claude-0/s/567937301956/scratchpad/match/shot1_meas.json'))}
os.makedirs(os.path.join(HERE, 'ldraw', 'tex'), exist_ok=True)
PX = 20                                   # texels per LDU
TABS = [(185, 0, 305, 115), (512, 0, 622, 142)]
BADGES = [(503, 305, 23, 23, 'centre'), (475, 470, 40, 52, 'oval'), (622, 470, 34, 50, 'oval')]
XS = np.arange(-19.5, 19.5, 1 / PX); YS = np.arange(0, 32, 1 / PX)
X, Y = np.meshgrid(XS, YS)
half = np.where(Y < 2, 12 + (14.345 - 12) * Y / 2, np.where(Y < 29, 14.345 + (Y - 2) * (19 - 14.345) / 27, 19))
inside = np.abs(X) <= half - 0.15


def part_matrix(ldr, part):
    for l in open(os.path.join(HERE, ldr)):
        t = l.split()
        if len(t) > 14 and t[0] == '1' and t[14].lower() == part:
            v = list(map(float, t[2:14]))
            return np.array([[v[3], v[4], v[5]], [v[6], v[7], v[8]], [v[9], v[10], v[11]]]), np.array(v[:3])
    raise KeyError(part)


def eye_world(ldr, head_part):
    M, T = part_matrix(ldr, head_part)
    return M @ np.array([0, 10.2, -11.5]) + T


def sample(n, part, head_part, ref_eyes):
    fr = job['frames'][n]
    M, T = part_matrix(fr['ldr'], part)
    pts = (np.stack([X.ravel(), Y.ravel(), np.full(X.size, -10.0)], 1) @ M.T) + T
    off = np.array(ref_eyes).mean(0) - project(eye_world(fr['ldr'], head_part), fr['cam'])[0]
    uv = project(pts, fr['cam']) + off
    im = cv2.imread(REF % (n + 1))
    mx = uv[:, 0].reshape(X.shape).astype(np.float32); my = uv[:, 1].reshape(X.shape).astype(np.float32)
    tex = cv2.remap(im, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    valid = (mx > 2) & (mx < im.shape[1] - 3) & (my > 2) & (my < im.shape[0] - 3)
    valid &= ~((mx < 300) & (my > 470))            # never copy the author's watermark (bottom left)
    return tex.astype(np.float32), valid


def delight(tex, valid, base_rgb):
    """divide out the slow lighting gradient, re-tint to the plastic's base colour"""
    lum = tex.mean(2); w = (valid & inside).astype(np.float32)
    k = 3.0 * PX
    smooth = cv2.GaussianBlur(lum * w, (0, 0), k) / np.maximum(cv2.GaussianBlur(w, (0, 0), k), 1e-3)
    out = tex / np.maximum(smooth, 1)[..., None] * np.mean(base_rgb)
    return np.clip(out, 0, 255)



def remove_insignia(tex):
    """Keep the photographic print; only the symbols are removed and filled from their own surroundings."""
    img = np.clip(tex, 0, 255).astype(np.uint8)
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV); V = hsv[..., 2].astype(int); S = hsv[..., 1].astype(int)
    hole = np.zeros(V.shape, np.uint8)
    # collar tabs: black patches; the light marks enclosed by them (runes) are removed, the piping around stays
    for (x0, y0, x1, y1) in TABS:
        dark = ((V[y0:y1, x0:x1] < 75)).astype(np.uint8)
        dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))       # tab area incl. the marks
        inner = cv2.erode(dark, np.ones((15, 15), np.uint8))                              # keep clear of the piping
        marks = (inner > 0) & (V[y0:y1, x0:x1] >= 75)
        hole[y0:y1, x0:x1] |= cv2.dilate(marks.astype(np.uint8), np.ones((5, 5), np.uint8))
    # badges: remove the inner detail, keep the badge's own colour and rim
    for (cx, cy, rx, ry, kind) in BADGES:
        yy, xx = np.ogrid[:V.shape[0], :V.shape[1]]
        ell = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0
        if kind == 'centre':          # dark symbol in the middle of a coloured disc
            m = ell & (V < np.percentile(V[ell], 35))
        else:                         # relief detail inside an oval: everything but the rim
            m = ((xx - cx) / (rx * 0.72)) ** 2 + ((yy - cy) / (ry * 0.72)) ** 2 <= 1.0
        hole |= cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8))
    out = cv2.inpaint(img, hole * 255, 9, cv2.INPAINT_TELEA)
    # oval badges: dark oxidised metal with the same grain as the rest of the photo texture
    rng = np.random.default_rng(3)
    for (cx, cy, rx, ry, kind) in BADGES:
        if kind != 'oval': continue
        yy, xx = np.ogrid[:V.shape[0], :V.shape[1]]
        inner = ((xx - cx) / (rx * 0.74)) ** 2 + ((yy - cy) / (ry * 0.74)) ** 2 <= 1.0
        grain = rng.normal(0, 7, out.shape).astype(np.float32)
        grain = cv2.GaussianBlur(grain, (0, 0), 0.8)
        base = np.array([40, 40, 43], np.float32) + 18 * np.clip(1 - (((xx - cx + rx * 0.3) / rx) ** 2 + ((yy - cy + ry * 0.3) / ry) ** 2), 0, 1)[..., None]
        fill = np.clip(base + grain, 0, 255)
        out = np.where(inner[..., None], fill, out.astype(np.float32)).astype(np.uint8)
    cv2.imwrite(os.path.join(HERE, 'film3', 'officer_hole.png'), hole * 255)
    return out.astype(np.float32)

def save(name, rgb, alpha):
    # fill holes (watermark area, parts outside the frame) from the surrounding print: the overlay covers the whole front
    hole = (~alpha.astype(bool)) & inside
    rgb = cv2.inpaint(np.clip(rgb, 0, 255).astype(np.uint8), hole.astype(np.uint8) * 255, 12, cv2.INPAINT_TELEA).astype(np.float32)
    alpha = inside
    a = (alpha * 255).astype(np.uint8)
    a = cv2.GaussianBlur(a, (0, 0), 1.5)
    cv2.imwrite(os.path.join(HERE, 'ldraw', 'tex', name), np.dstack([rgb.astype(np.uint8), a]))


# ---------------- officer: collar from frame 200 (exact camera), chest and pockets from frame 140
t200, v200 = sample(200, 'xtorso_officer.dat', 'xhead_officer.dat', tr['officer']['200'])
t140, v140 = sample(140, 'xtorso_officer.dat', 'xhead_officer.dat', tr['officer']['140'])
use200 = v200 & (Y < 11)
tex = np.where(use200[..., None], t200, t140); valid = (use200 | v140) & inside
base = np.array([84, 78, 74], np.float32)          # BGR of the dark grey cloth
tex = delight(tex, valid, base)
# landmark fit: the real torso appears 1.30x narrower in the texture (edges 110..620 px, tie at 378 px);
# map it onto our torso (centre 390 px, width 664 px at chest height)
sx = 1.30
H_, W_ = tex.shape[:2]
gx, gy = np.meshgrid(np.arange(W_, dtype=np.float32), np.arange(H_, dtype=np.float32))
mapx = (gx - 390) / sx + 365; mapy = gy / sx
tex = cv2.remap(tex, mapx, mapy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
valid = cv2.remap(valid.astype(np.float32), mapx, mapy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) > 0.99
valid &= inside
if os.environ.get('NOMASK'):
    cv2.imwrite(os.path.join(HERE, 'film3', 'officer_raw.png'), np.clip(tex, 0, 255).astype(np.uint8))
else:
    tex = remove_insignia(tex)
save('xtorso_officer.png', tex, valid)

# ---------------- the man: frame 0 (arms down, torso front facing the camera)
t0, v0 = sample(0, 'xtorso_man.dat', 'xhead_man.dat', m1[0]['eyes'])
valid = v0 & inside
tex = delight(t0, valid, np.array([30, 30, 32], np.float32))
save('xtorso_man.png', tex, valid)
print('torso textures written')
