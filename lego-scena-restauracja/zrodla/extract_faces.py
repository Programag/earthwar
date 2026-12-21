#!/usr/bin/env python3
"""Lift the face prints straight from the reference clip.

For a frontal frame: level the eyes, unwrap the head cylinder to (s, y) texture space (s = arc length LDU,
y = LDU down from the head top, eyes at y = 10), threshold the black ink, trace it into polygons and write a
head part with those polygons wrapped back onto the cylinder (r = 13.06).
"""
import json, math, os
import cv2, numpy as np
import mapbox_earcut as earcut

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'ldraw', 'parts'); DBG = os.path.join(HERE, 'film3', 'faces'); os.makedirs(DBG, exist_ok=True)
REF = '/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png'
R = 13.06          # print radius (just outside the 3626b surface)
S_EYE = 3.5        # eye centres at s = +-3.5, y = 10 on our heads
STEP = 0.04        # texture resolution (LDU per texel)


def unwrap(n, eyes, s_rng, y_rng, ink_v=95, yaw_deg=0.0, s_eye=S_EYE):
    im = cv2.imread(REF % (n + 1))
    (x1, y1), (x2, y2) = eyes
    mid = np.array([(x1 + x2) / 2, (y1 + y2) / 2]); d = math.hypot(x2 - x1, y2 - y1)
    roll = math.degrees(math.atan2(y2 - y1, x2 - x1))
    M = cv2.getRotationMatrix2D(tuple(mid), roll, 1.0)
    im = cv2.warpAffine(im, M, (im.shape[1], im.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    yaw = math.radians(yaw_deg)
    # half eye distance in px = k_r * (sin(S_EYE/R + yaw) - sin(-S_EYE/R + yaw)) / 2
    k_r = (d / 2) / (math.sin(s_eye / R) * math.cos(yaw))
    cx = mid[0] - k_r * math.sin(yaw) * math.cos(s_eye / R)
    k = k_r / R
    ss = np.arange(s_rng[0], s_rng[1], STEP); ys = np.arange(y_rng[0], y_rng[1], STEP)
    S, Y = np.meshgrid(ss, ys)
    mapx = (cx + k_r * np.sin(S / R + yaw)).astype(np.float32)
    mapy = (mid[1] + (Y - 10.0) * k).astype(np.float32)
    tex = cv2.remap(im, mapx, mapy, cv2.INTER_CUBIC)
    hsv = cv2.cvtColor(tex, cv2.COLOR_BGR2HSV).astype(np.float32)
    V, Sat = hsv[..., 2], hsv[..., 1]
    skin = Sat > np.percentile(Sat, 60)
    v_skin = np.median(V[skin]); s_skin = np.median(Sat[skin]); v_ink = np.percentile(V, 1.5)
    a_v = np.clip((v_skin - V) / max(v_skin - v_ink, 1), 0, 1)
    # where a specular highlight crosses the ink, the ink is whitish but colourless
    a_s = np.clip((0.75 * s_skin - Sat) / (0.75 * s_skin - 25), 0, 1) * (V < 225)
    alpha = np.maximum(a_v, a_s)
    return tex, alpha, ss, ys



def clean(ink, min_area_ldu2=0.15, keep_box=None):
    ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink)
    out = np.zeros_like(ink)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a * STEP * STEP < min_area_ldu2: continue
        if keep_box is not None and not keep_box(x, y, w, h): continue
        out[lab == i] = 255
    return out


def polygons(mask, ss, ys):
    """contours (with holes) -> list of (outer, [holes]) in (s, y) LDU"""
    cs, hier = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    res = []
    if hier is None: return res
    hier = hier[0]
    to_ldu = lambda c: np.stack([ss[0] + c[:, 0, 0] * STEP, ys[0] + c[:, 0, 1] * STEP], 1)
    for i, c in enumerate(cs):
        if hier[i][3] != -1: continue           # holes handled with their parent
        outer = to_ldu(cv2.approxPolyDP(c, 0.5, True))
        holes = []
        j = hier[i][2]
        while j != -1:
            holes.append(to_ldu(cv2.approxPolyDP(cs[j], 0.5, True))); j = hier[j][0]
        if len(outer) >= 3: res.append((outer, [h for h in holes if len(h) >= 3]))
    return res


def subdivide(tri, max_len=0.9):
    a, b, c = tri
    L = [np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)]
    if max(L) <= max_len: return [tri]
    i = int(np.argmax(L))
    if i == 0: m = (a + b) / 2; return subdivide((a, m, c), max_len) + subdivide((m, b, c), max_len)
    if i == 1: m = (b + c) / 2; return subdivide((a, b, m), max_len) + subdivide((a, m, c), max_len)
    m = (c + a) / 2; return subdivide((a, b, m), max_len) + subdivide((m, b, c), max_len)


def wrap_tris(polys, back=False):
    lines = []
    for outer, holes in polys:
        rings = [outer] + holes
        verts = np.concatenate(rings).astype(np.float64)
        ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        idx = earcut.triangulate_float64(verts, ends).reshape(-1, 3)
        for t in idx:
            for a, b, c in subdivide(tuple(verts[t])):
                cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
                if (cross < 0) == back: b, c = c, b
                P = []
                for s, y in (a, b, c):
                    th = s / R
                    P.append((-R * math.sin(th), y, R * math.cos(th)) if back else (R * math.sin(th), y, -R * math.cos(th)))
                lines.append('3 0 ' + ' '.join('%.3f %.3f %.3f' % p for p in P))
    return lines


def save(name, title, lines):
    with open(os.path.join(OUT, name), 'w') as f:
        f.write(f"0 {title}\n0 Name: {name}\n0 Author: traced from the reference clip\n0 !LDRAW_ORG Unofficial_Part\n"
                "0 BFC CERTIFY CCW\n\n1 16 0 0 0 1 0 0 0 1 0 0 0 1 3626b.dat\n" + '\n'.join(lines) + '\n')


tr = json.load(open('/tmp/claude-0/s/567937301956/scratchpad/match/track23.json'))
m1 = {m['n']: m for m in json.load(open('/tmp/claude-0/s/567937301956/scratchpad/match/shot1_meas.json'))}

jobs = {
    'man': dict(n=2, eyes=m1[2]['eyes'], s=(-9.6, 9.6), y=(6.8, 19.6), yaw=-4.0),
    'woman_smile': dict(n=57, eyes=tr['woman']['57'], s=(-6.4, 6.4), y=(6.0, 18.6), yaw=0.0, s_eye=3.5 * 63 / 76.5),
    'woman_worried': dict(n=75, eyes=tr['woman']['75'], s=(-6.6, 6.6), y=(4.2, 18.6), yaw=-2.0, s_eye=3.5 * 64 / 77),
    'officer': dict(n=200, eyes=tr['officer']['200'], s=(-6.8, 6.8), y=(6.2, 18.6), yaw=0.0, s_eye=3.5 * 68 / 83),
}
polys = {}
FR = {'man': [0, 1, 2, 3], 'woman_smile': [50, 52, 54, 56, 58, 60], 'woman_worried': [68, 72, 76, 80, 84],
      'officer': [170, 180, 190, 200, 210, 220]}
def eyes_of(key, n):
    if key == 'man': return m1[n]['eyes']
    return tr['woman' if key.startswith('woman') else 'officer'][str(n)]
for key, j in jobs.items():
    acc = None; texs = []
    for n in FR[key]:
        tex, alpha, ss, ys = unwrap(n, eyes_of(key, n), j['s'], j['y'], yaw_deg=j['yaw'], s_eye=j.get('s_eye', S_EYE))
        acc = alpha if acc is None else acc + alpha; texs.append(tex.astype(np.float32))
    alpha = cv2.GaussianBlur(acc / len(FR[key]), (0, 0), 1.2)
    tex = (sum(texs) / len(texs)).astype(np.uint8)
    H, W = alpha.shape
    mask = (alpha > 0.5).astype(np.uint8) * 255                     # edge = half-way between ink and plastic
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    n_, lab, st, _ = cv2.connectedComponentsWithStats(mask)
    keep = np.zeros_like(mask)
    for i in range(1, n_):
        x, y, w, h, a = st[i]
        if a * STEP * STEP < 0.12 or w > 0.75 * W or h > 0.7 * H: continue
        keep[lab == i] = 255
    P = polygons(keep, ss, ys)
    def cen(poly): return poly[0][:, 0].mean(), poly[0][:, 1].mean()
    if key == 'man':
        # keep the directly traced left cheek line, but drop background specks beyond it
        P = [q for q in P if cen(q)[0] > -8.6 and len(q[0]) > 4]
    if key == 'woman_worried':
        right = [q for q in P if cen(q)[0] > 2.0 and cen(q)[1] < 8.5]
        P = [q for q in P if not (cen(q)[0] < -2.0 and cen(q)[1] < 8.5)] + [(q[0] * [-1, 1], [h * [-1, 1] for h in q[1]]) for q in right]
    polys[key] = P
    # check image: the traced outline drawn over the (averaged) photo texture
    vis = cv2.resize(tex, (W * 2, H * 2), interpolation=cv2.INTER_CUBIC)
    for outer, holes in P:
        for ring in [outer] + holes:
            pts = np.stack([(ring[:, 0] - ss[0]) / STEP * 2, (ring[:, 1] - ys[0]) / STEP * 2], 1).astype(np.int32)
            cv2.polylines(vis, [pts], True, (255, 0, 255), 2)
    cv2.imwrite(os.path.join(DBG, f'{key}.png'), vis)
    print(key, 'shapes', len(P))

save('xhead_man.dat', 'Minifig Head - face print traced from the reference (man)', wrap_tris(polys['man']))
save('xhead_woman.dat', 'Minifig Head Female 2-sided - smile / worried, traced from the reference',
     wrap_tris(polys['woman_smile']) + wrap_tris(polys['woman_worried'], back=True))
save('xhead_officer.dat', 'Minifig Head - face print traced from the reference (officer)', wrap_tris(polys['officer']))
