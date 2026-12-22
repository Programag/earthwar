"""Label renderer for the scene files: which figure (and which part of it) covers each pixel."""
import os, sys, json, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fitwoman as FW
W, H = 944, 530
CHARS = {'woman': 1, 'officer': 2, 'man': 3}
HAIR = ('85974.dat', '3901.dat', '40251.dat', '68508.dat', '21788.dat')
# classes: 1 head (incl. print), 2 hair, 3 hands, 4 cloth
def cam_basis(cam):
    pos = np.array(cam['pos'], float); f = np.array(cam['target'], float) - pos; f /= np.linalg.norm(f)
    r = np.cross(f, [0, -1.0, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    fy = (H / 2) / math.tan(math.radians(cam.get('fov', 40)) / 2)
    return pos, f, r, u, fy

def parse(ldr):
    items = []; char = 0
    for l in open(ldr):
        t = l.split()
        if not t: continue
        if t[0] == '0' and len(t) > 2 and t[1] == 'CHAR':
            char = CHARS.get(t[2], 0); continue
        if t[0] != '1': continue
        v = np.array(list(map(float, t[2:14]))); part = ' '.join(t[14:])
        cls = 2 if part in HAIR else (1 if part.startswith('xhead') or part.startswith('3626') else (3 if part == '3820.dat' else 4))
        items.append((char, cls, t[1], v[3:12].reshape(3, 3), v[:3], part))
    return items

_flat = {}
def tris_of(part, col):
    k = (part, col)
    if k not in _flat:
        d = FW.flatten(part, col)
        _flat[k] = np.concatenate(list(d.values())) if d else np.zeros((0, 3, 3))
    return _flat[k]

def render(items, cam, offsets=None):
    """label image: char*8 + cls (0 = background / scenery)"""
    pos, f, r, u, fy = cam_basis(cam)
    allp, alll, allz = [], [], []
    for char, cls, col, Mm, Tt, part in items:
        tr = tris_of(part, col)
        if not len(tr): continue
        P = np.einsum('ij,nkj->nki', Mm, tr) + Tt
        if offsets and char in offsets: P = P + offsets[char]
        d = P - pos; z = d @ f
        ok = (z > 1).all(1)
        if not ok.any(): continue
        d, z = d[ok], z[ok]
        uv = np.stack([W / 2 + fy * (d @ r) / z, H / 2 - fy * (d @ u) / z], -1)
        allp.append(uv); allz.append(z.mean(1)); alll.append(np.full(len(z), char * 8 + cls if char else 0))
    P = np.concatenate(allp); Z = np.concatenate(allz); Lb = np.concatenate(alll)
    keep = (P[..., 0].max(1) > -50) & (P[..., 0].min(1) < W + 50) & (P[..., 1].max(1) > -50) & (P[..., 1].min(1) < H + 50)
    P, Z, Lb = P[keep], Z[keep], Lb[keep]
    lab = np.zeros((H, W), np.uint8)
    for i in np.argsort(-Z):
        cv2.fillConvexPoly(lab, np.round(P[i] * 4).astype(np.int32), int(Lb[i]), shift=2)
    return lab

def ref_classes(n):
    r = cv2.imread('/tmp/claude-0/s/567937301956/scratchpad/ref2/full/r_%04d.png' % (n + 1)).astype(float)
    b, g, rr = r[..., 0], r[..., 1], r[..., 2]
    skin = (b / (rr + 1) < 0.25) & (rr > 110) & (g / (rr + 1) > 0.5) & (g / (rr + 1) < 0.86)
    hil = (rr > 225) & (g > 205) & (b > 135)
    pale = (b / (rr + 1) > 0.27) & (rr > 140) & (g / (rr + 1) > 0.72) & ~hil
    ink = r.max(-1) < 70
    return dict(skin=skin, hil=hil, pale=pale, ink=ink, img=r)
