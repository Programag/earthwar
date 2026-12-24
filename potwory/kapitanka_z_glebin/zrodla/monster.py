"""Morska Wiedźma - original monster woman on a CC-BY anime base body.
Base mesh: 'Free_Stylized_Female_Anime_Base_Body' by Den_Setya (Sketchfab, CC BY 4.0)."""
import bpy, bmesh, math, os, sys, random
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'monsters'))
from build import load_base, get_co, set_co, pose_arms, thicken, bust, bighead, HEAD_PIVOT, HEAD_S
from outfit import toon, soft, STYLE, add_outline, new_obj, shell_from_body, mermaid_skirt, frill
import mlib
random.seed(9)
OUT = os.environ.get('OUT', os.path.join(HERE, 'out')); os.makedirs(OUT, exist_ok=True)
SAMPLES = int(os.environ.get('SAMPLES', 32))

body, head = load_base()
co_t = get_co(body)
# body: silhouette fitted to the reference proportions (fit_sil.py: 95% front / 97% side overlap below the neck)
cb = np.load(os.path.join(HERE, 'fitted_body.npy'))
def mapped(mask):
    return cb[mask].mean(0)
neck_base = np.array([0.0, co_t[(co_t[:, 2] > 1.62) & (co_t[:, 2] < 1.645) & (np.abs(co_t[:, 0]) < 0.06), 1].mean(), 1.636])
neck_new = mapped((co_t[:, 2] > 1.62) & (co_t[:, 2] < 1.645) & (np.abs(co_t[:, 0]) < 0.06))
HS = 1.5
def bighead(P):
    return neck_new + (np.asarray(P, float) - neck_base) * HS
_shm = (np.abs(np.abs(co_t[:, 0]) - 0.155) < 0.012) & (np.abs(co_t[:, 2] - 1.43) < 0.012)
shoulder_new = np.array([np.abs(cb[_shm, 0]).mean(), cb[_shm, 1].mean(), cb[_shm, 2].mean()])
_tor = ~((np.abs(co_t[:, 0]) > 0.20) & (co_t[:, 2] > 1.30))
_zs = np.arange(0.95, 1.45, 0.01)
_hw = [np.abs(cb[_tor & (np.abs(cb[:, 2] - z) < 0.006), 0]).max() for z in _zs]
waist_z = float(_zs[int(np.argmin(_hw))])
knee_z = mapped((np.abs(co_t[:, 2] - 0.50) < 0.01))[2]
L_ = dict(waist=waist_z, H=1.0)
import bake_tex; print('seams', bake_tex.mark_body_seams(body, co_t))
set_co(body, pose_arms(cb, 62.0, sh=(abs(shoulder_new[0]), shoulder_new[2]), zmin=shoulder_new[2] - 0.17))
set_co(head, bighead(get_co(head)))
print('neck', neck_new.round(3), 'shoulder', shoulder_new.round(3), 'waist', round(waist_z, 3), 'knee', round(knee_z, 3))

def scaled(ob):
    """build in the original head space, then scale with the head"""
    if ob.type != 'MESH': return ob
    set_co(ob, bighead(get_co(ob)) if True else None); return ob

def T(pts):
    return [tuple(bighead(np.array(p, float))) for p in pts]

# ---------------- materials
M = {}
SKIN = (0.56, 0.52, 0.72)
M['skin'] = soft('skora', SKIN, rough=0.55, spec=0.3, sss=0.12) if STYLE == 'soft' else toon('skora', SKIN, shade=0.30, gloss=0.0)
M['dress'] = toon('suknia', (0.07, 0.05, 0.12), shade=0.75, gloss=0.4, glossy_size=0.07)
M['frill'] = toon('falbany', (0.24, 0.17, 0.34), shade=0.7, gloss=0.2)
M['belt'] = toon('gorset_pas', (0.16, 0.10, 0.22), shade=0.7, gloss=0.5, glossy_size=0.05)
M['hair'] = toon('wlosy', (0.06, 0.05, 0.12), shade=0.8, gloss=0.45, glossy_size=0.06)
M['tent'] = toon('macki', (0.30, 0.16, 0.42), shade=0.65, gloss=0.35, glossy_size=0.08)
M['suck'] = toon('przyssawki', (0.86, 0.74, 0.92), shade=0.7, gloss=0.1)
M['sclera'] = toon('bialko', (0.98, 0.96, 0.93), shade=0.9, gloss=0.0, emit=0.15)
M['iris'] = toon('teczowka', (1.0, 0.78, 0.12), shade=0.9, gloss=0.0, emit=1.2, emit_col=(1.0, 0.75, 0.1))
M['pupil'] = toon('zrenica', (0.02, 0.01, 0.03), shade=1.0, gloss=0.0)
M['shine'] = toon('blysk', (1, 1, 1), shade=1.0, gloss=0.0, emit=2.0)
M['lash'] = toon('rzesy', (0.03, 0.02, 0.05), shade=1.0, gloss=0.0)
M['lips'] = toon('usta', (0.36, 0.10, 0.26), shade=0.7, gloss=0.5, glossy_size=0.05)
M['fin'] = toon('pletwy', (0.62, 0.52, 0.82), shade=0.7, gloss=0.3)
def put(ob, key):
    ob.data.materials.clear(); ob.data.materials.append(M[key]); return ob

parts = {'body': [], 'outline': []}
put(body, 'skin'); parts['outline'] += [body, head]
def face_material():
    from PIL import Image as _I
    t = _I.open(os.path.join(HERE, 'face_tex.png')).convert('RGBA')
    srgb = lambda c: c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    base = _I.new('RGBA', t.size, tuple(int(255 * srgb(c)) for c in SKIN) + (255,))
    path = os.path.join(OUT, 'tekstury', 'twarz_tekstura.png'); os.makedirs(os.path.dirname(path), exist_ok=True)
    _I.alpha_composite(base, t).convert('RGB').save(path)
    m = bpy.data.materials.new('skora_twarz'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    bsdf = N['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.55; bsdf.inputs['Specular IOR Level'].default_value = 0.3
    bsdf.inputs['Subsurface Weight'].default_value = 0.12; bsdf.inputs['Subsurface Radius'].default_value = (0.9, 0.5, 0.6); bsdf.inputs['Subsurface Scale'].default_value = 0.01
    tx = N.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path); tx.extension = 'EXTEND'
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'makijaz'; L.new(uv.outputs[0], tx.inputs[0]); L.new(tx.outputs['Color'], bsdf.inputs['Base Color'])
    return m
me = head.data; uvl = me.uv_layers.new(name='makijaz'); me.uv_layers.active = uvl
Hc = get_co(head); Ho = neck_base + (Hc - neck_new) / HS
for poly in me.polygons:
    for li in poly.loop_indices:
        x, y, z = Ho[me.loops[li].vertex_index]
        uvl.data[li].uv = ((x + 0.13) / 0.26, (z - 1.64) / 0.30) if y < -0.03 else (0.0005, 0.0005)
head.data.materials.clear(); head.data.materials.append(face_material())

# ---------------- outfit: deep-sea captain - fitted jacket with tails, corset, tight trousers, tall boots
M['jacket'] = toon('kurtka', (0.04, 0.09, 0.13), shade=0.75, gloss=0.15, glossy_size=0.06)
M['pants'] = toon('spodnie', (0.10, 0.06, 0.14), shade=0.75, gloss=0.3, glossy_size=0.07)
M['boots'] = toon('kozaki', (0.03, 0.025, 0.04), shade=0.8, gloss=0.6, glossy_size=0.05)
M['gold'] = toon('zloto', (0.95, 0.70, 0.25), shade=0.7, gloss=0.6, glossy_size=0.05)
hands = np.abs(co_t[:, 0]) > 0.66
jk = (co_t[:, 2] > 1.02) & (co_t[:, 2] < 1.632) & ~hands
jacket = put(shell_from_body(body, co_t, 'kurtka', jk, 0.019, lap=True), 'jacket')
pk = (co_t[:, 2] > 0.36) & (co_t[:, 2] < 1.10) & ~((np.abs(co_t[:, 0]) > 0.28) & (co_t[:, 2] > 1.25))
pants = put(shell_from_body(body, co_t, 'spodnie', pk, 0.006, lap=True), 'pants')
bk = (co_t[:, 2] < 0.42)
boots = put(shell_from_body(body, co_t, 'kozaki', bk, 0.011), 'boots')
cuffk = (co_t[:, 2] > 0.37) & (co_t[:, 2] < 0.43)
cuffs = put(shell_from_body(body, co_t, 'mankiet', cuffk, 0.027), 'boots')
waist = (co_t[:, 2] > 1.22) & (co_t[:, 2] < 1.36) & (np.abs(co_t[:, 0]) < 0.30)
belt = put(shell_from_body(body, co_t, 'gorset_pas', waist, 0.034), 'belt')
neck = (co_t[:, 2] > 1.56) & (co_t[:, 2] < 1.625) & (np.abs(co_t[:, 0]) < 0.07)
coll = put(shell_from_body(body, co_t, 'kolnierz', neck, 0.012), 'jacket')
# coat tails: the back half of a flared loft from the waist to just below the knee
v, f, last = mermaid_skirt(get_co(body), co_t, z_top=L_['waist'] - 0.02, z_bot=knee_z - 0.04, knee=knee_z + 0.45, flare=0.10, push=0.03)
n_ = 96; th = np.linspace(-np.pi, np.pi, n_, endpoint=False); keepcol = np.sin(th) > -0.15      # +y = back
rows_ = len(v) // n_; V2 = []; F2 = []; idx = {}
for i in range(rows_):
    for j in range(n_):
        if keepcol[j]: idx[(i, j)] = len(V2); V2.append(v[i * n_ + j])
for i in range(rows_ - 1):
    for j in range(n_):
        jn = (j + 1) % n_
        if keepcol[j] and keepcol[jn]: F2.append((idx[(i, j)], idx[(i, jn)], idx[(i + 1, jn)], idx[(i + 1, j)]))
tails = put(new_obj('poly', V2, F2), 'jacket')
for o in (jacket, pants, boots, cuffs, belt, coll, tails):
    md = o.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.004
parts['outline'] += [jacket, pants, boots, cuffs, belt, coll, tails]
# ---- bust: tight fabric spans across the cleavage instead of following the skin into it
Pb = get_co(body); Jc = get_co(jacket)
_front = lambda z, x0, x1: Pb[(np.abs(Pb[:, 2] - z) < 0.012) & (np.abs(Pb[:, 0]) > x0) & (np.abs(Pb[:, 0]) < x1)]
bz = np.arange(1.15, 1.60, 0.01); fy = []
for z in bz:
    sl = _front(z, 0.03, 0.16); fy.append(sl[:, 1].min() if len(sl) else np.nan)
fy = np.array(fy); ok = ~np.isnan(fy); fy = np.interp(bz, bz[ok], fy[ok])
bust_z = float(bz[np.argmin(fy)])
w = np.clip(1 - np.abs(Jc[:, 0]) / 0.06, 0, 1) * np.exp(-((Jc[:, 2] - bust_z) / 0.06) ** 2) * (Jc[:, 1] < -0.02) / (1 + np.exp(-(Jc[:, 2] - (bust_z - 0.02)) / 0.008))
target = np.interp(Jc[:, 2], bz, fy) - 0.026
Jc[:, 1] = np.where(w > 0, Jc[:, 1] + (np.minimum(Jc[:, 1], target) - Jc[:, 1]) * np.clip(w * 1.6, 0, 1), Jc[:, 1])
set_co(jacket, Jc)
print('bust height', round(bust_z, 3))
# ---- front placket with gold piping, and a cream jabot at the collar
Jc = get_co(jacket); zs_ = np.linspace(L_['waist'] + 0.01, 1.60, 24); front_pts = []
for z in zs_:
    sl = Jc[(np.abs(Jc[:, 2] - z) < 0.008) & (np.abs(Jc[:, 0]) < 0.02)]
    if len(sl): front_pts.append((0.0, sl[:, 1].min() - 0.004, z))
M['cream'] = toon('zabot', (0.92, 0.88, 0.80), shade=0.7, gloss=0.1)
if len(front_pts) > 4:
    for sx in (1, -1):
        edge = []
        for z in zs_:
            sl = Jc[(np.abs(Jc[:, 2] - z) < 0.01) & (np.abs(Jc[:, 0] - sx * 0.026) < 0.012)]
            if len(sl): edge.append((sx * 0.026, sl[:, 1].min() - 0.003, z))
        ez = np.array(edge)
        if len(ez) > 4:
            from scipy.ndimage import gaussian_filter1d
            ez[:, 1] = gaussian_filter1d(ez[:, 1], 1.5)
            parts['outline'].append(put(mlib.tube('lamowka', [tuple(p) for p in ez], 0.0032, 0.0032, res=6), 'gold'))
# ---- hands: leather captain gloves with cuffs, and monster claws on every finger
M['glove'] = toon('rekawiczki', (0.05, 0.04, 0.06), shade=0.8, gloss=0.55, glossy_size=0.05)
M['claw'] = toon('pazury', (0.88, 0.84, 0.78), shade=0.7, gloss=0.4, glossy_size=0.05)
gk = np.abs(co_t[:, 0]) > 0.63
gloves = put(shell_from_body(body, co_t, 'rekawiczki', gk, 0.002), 'glove')
ck = (np.abs(co_t[:, 0]) > 0.585) & (np.abs(co_t[:, 0]) < 0.635)
gcuff = put(shell_from_body(body, co_t, 'mankiet_rek', ck, 0.016), 'glove')
for o in (gloves, gcuff):
    md = o.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.003
parts['outline'] += [gloves, gcuff]
Pb = get_co(body)
for sx in (1, -1):
    for yb in np.arange(-0.095, 0.066, 0.0185):
        cand = np.where((sx * co_t[:, 0] > 0.70) & (np.abs(co_t[:, 1] - yb) < 0.008))[0]
        if len(cand) < 6: continue
        tip = cand[np.argmax(sx * co_t[cand, 0])]
        back = cand[np.argmin(np.abs(sx * co_t[cand, 0] - (sx * co_t[tip, 0] - 0.03)))]
        d = Pb[tip] - Pb[back]; d /= np.linalg.norm(d) + 1e-9
        a = Pb[tip] + d * 0.001; b = a + d * 0.016; c = b + d * 0.010 + np.array([0, -0.004, -0.004])
        parts['outline'].append(put(mlib.tube('pazur', [tuple(a), tuple(b), tuple(c)], 0.0052, 0.0006, res=6), 'claw'))
# ---- boots: thick sole, flared folded cuff, ankle strap with a gold buckle
M['sole'] = toon('podeszwa', (0.12, 0.08, 0.06), shade=0.8, gloss=0.1)
Pb = get_co(body)
from scipy.spatial import ConvexHull
for sx in (1, -1):
    ft = Pb[(Pb[:, 2] < 0.03) & (sx * Pb[:, 0] > 0)]
    if len(ft) < 10: continue
    h2 = ft[:, :2][ConvexHull(ft[:, :2]).vertices]; c2 = h2.mean(0)
    ring = c2 + (h2 - c2) * 1.0 + (h2 - c2) / np.linalg.norm(h2 - c2, axis=1, keepdims=True) * 0.016
    n2 = len(ring)
    V = [(x, y, -0.004) for x, y in ring] + [(x, y, 0.024) for x, y in ring]
    F = [tuple(range(n2))[::-1], tuple(range(n2, 2 * n2))] + [(i, (i + 1) % n2, n2 + (i + 1) % n2, n2 + i) for i in range(n2)]
    sole = put(new_obj('podeszwa', V, F), 'sole'); parts['outline'].append(sole)
    ank = Pb[(np.abs(Pb[:, 2] - 0.13) < 0.01) & (sx * Pb[:, 0] > 0)]
    if len(ank):
        ca = ank.mean(0); r_ = np.abs(ank[:, :2] - ca[:2]).max(0) + 0.022
        pts = [(ca[0] + r_[0] * math.cos(t), ca[1] + r_[1] * math.sin(t), 0.13 + 0.01 * math.cos(t)) for t in np.linspace(0, 2 * math.pi, 25)]
        parts['outline'].append(put(mlib.tube('pasek_buta', pts, 0.008, 0.008, res=24), 'belt'))
        parts['outline'].append(put(mlib.sphere('klamra', (ca[0] + sx * r_[0], ca[1], 0.135), (0.006, 0.014, 0.012), seg=10), 'gold'))
# gold buttons down the front of the jacket (on the cloth surface)
Jc = get_co(jacket)
for z in np.linspace(L_['waist'] + 0.05, 1.52, 6):
    sl = Jc[(np.abs(Jc[:, 2] - z) < 0.01) & (np.abs(Jc[:, 0]) < 0.02)]
    if len(sl):
        parts['outline'].append(put(mlib.sphere('guzik', (0.0, sl[:, 1].min() - 0.004, z), (0.011, 0.006, 0.011), seg=12), 'gold'))
# full-skin body for other outfits and animations: a complete copy before the hidden skin is removed
full_body = body.copy(); full_body.data = body.data.copy(); full_body.name = 'cialo_pelne'
bpy.context.collection.objects.link(full_body); full_body.hide_render = True
def _g(d, s_): return np.exp(-(d / s_) ** 2)
ax_ = np.abs(co_t[:, 0])
pink = np.clip(0.9 * _g(co_t[:, 2] - 0.50, 0.035) * (co_t[:, 1] < -0.02)                            # knees
               + 0.8 * _g(ax_ - 0.47, 0.03) * (co_t[:, 1] > 0.0) * (co_t[:, 2] > 1.38)               # elbows
               + 0.7 * _g(ax_ - 0.755, 0.012) * (co_t[:, 2] > 1.50) * (ax_ > 0.70)                   # knuckles
               + 0.6 * _g(co_t[:, 2] - 0.02, 0.03) * (co_t[:, 1] > 0.03), 0, 1)                    # heels
nails = ((ax_ > 0.822) & (co_t[:, 2] > 1.497)) | ((co_t[:, 2] < 0.035) & (co_t[:, 1] < -0.115) & (co_t[:, 2] > 0.012))
attr = full_body.data.color_attributes.new('detal', 'FLOAT_COLOR', 'POINT')
SK = np.array(SKIN); PK = np.array([0.78, 0.50, 0.70]); NL = np.array([0.55, 0.38, 0.72])
cols = SK[None] * (1 - pink[:, None]) + PK[None] * pink[:, None]; cols[nails] = NL
attr.data.foreach_set('color', np.hstack([cols, np.ones((len(cols), 1))]).astype(np.float32).ravel())
# remove the skin hidden under the clothes (as in game models): nothing can poke through
covered = jk | pk | bk | gk
import bmesh as _bm
bm = _bm.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
dead = [v for v in bm.verts if covered[v.index] and all(covered[e.other_vert(v).index] for e in v.link_edges)]
_bm.ops.delete(bm, geom=dead, context='VERTS'); bm.to_mesh(body.data); bm.free()
print('hidden skin removed', len(dead))

# ---------------- face (built in the original head space, then scaled with the head)
face = []
EYE_C = np.array([0.0565, -0.066, 1.7770]); EYE_R = 0.0290; IRIS_C = np.array([0.0560, 1.7760]); IRIS_R = 0.0138
def eye_material():
    from PIL import Image as _I
    n = 512; yy, xx = np.mgrid[0:n, 0:n]; u = (xx + 0.5) / n * 2 - 1; v = 1 - (yy + 0.5) / n * 2
    r = np.sqrt(u ** 2 + v ** 2) / 0.5            # 1.0 at the iris edge
    stops = [(0.00, (0.45, 0.20, 0.02)), (0.30, (0.85, 0.48, 0.04)), (0.62, (1.00, 0.80, 0.18)), (0.86, (0.62, 0.30, 0.04)),
             (0.95, (0.10, 0.04, 0.03)), (1.00, (0.10, 0.04, 0.03)), (1.04, (0.97, 0.95, 0.92)), (9.0, (0.97, 0.95, 0.92))]
    P = np.array([s_[0] for s_ in stops]); C = np.array([s_[1] for s_ in stops])
    col = np.stack([np.interp(r, P, C[:, k]) for k in range(3)], -1)
    slit = np.clip((np.sqrt((u * 3.2) ** 2 + v ** 2) / 0.5 - 0.52) / 0.06, 0, 1)[..., None]
    col = col * slit + np.array([0.02, 0.01, 0.02]) * (1 - slit)
    srgb = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.power(col, 1 / 2.4) - 0.055)
    path = os.path.join(OUT, 'tekstury', 'oko_tekstura.png'); os.makedirs(os.path.dirname(path), exist_ok=True)
    _I.fromarray((np.clip(srgb, 0, 1) * 255).astype(np.uint8)).save(path)
    m = bpy.data.materials.new('oko'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    bsdf = N['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.08; bsdf.inputs['Specular IOR Level'].default_value = 0.6
    tx = N.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path); tx.extension = 'EXTEND'
    uv = N.new('ShaderNodeUVMap'); uv.uv_map = 'teczowka'; L.new(uv.outputs[0], tx.inputs[0])
    L.new(tx.outputs['Color'], bsdf.inputs['Base Color']); L.new(tx.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = 0.25
    return m
M['eye'] = eye_material()
eyes = []
for sx in (1, -1):
    eb = mlib.sphere('oko', (EYE_C[0] * sx, EYE_C[1], EYE_C[2]), (EYE_R, EYE_R, EYE_R), seg=48)
    bpy.context.view_layer.objects.active = eb; eb.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); eb.select_set(False)
    me = eb.data; uvl = me.uv_layers.new(name='teczowka')
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (0.5 + 0.25 * (v.x - IRIS_C[0] * sx) / IRIS_R, 0.5 + 0.25 * (v.z - IRIS_C[1]) / IRIS_R) if v.y < EYE_C[1] else (0.98, 0.98)
    eb.data.materials.clear(); eb.data.materials.append(M['eye']); face.append(eb); eyes.append(eb)
    face.append(put(mlib.sphere('blysk', (0.0515 * sx, -0.0955, 1.7830), (0.0034, 0.0015, 0.0034), seg=12), 'shine'))
    face.append(put(mlib.sphere('blysk2', (0.0605 * sx, -0.0955, 1.7700), (0.0016, 0.0010, 0.0016), seg=10), 'shine'))
for sx in (1, -1):
    # fin ears
    fin_root = np.array([0.122 * sx, -0.01, 1.785])
    spines = [fin_root + np.array([0.075 * sx, 0.045, 0.06]), fin_root + np.array([0.085 * sx, 0.07, 0.0]), fin_root + np.array([0.06 * sx, 0.06, -0.055])]
    verts = [fin_root] + [fin_root + (spines[0] - fin_root) * 0.15 + np.array([0, 0, 0.012])]
    fv = [tuple(fin_root)]
    pts = [spines[0], (spines[0] + spines[1]) / 2 - np.array([0.012 * sx, 0, 0]), spines[1], (spines[1] + spines[2]) / 2 - np.array([0.012 * sx, 0, 0]), spines[2]]
    fv += [tuple(p) for p in pts]
    fin = new_obj('pletwa', fv, [(0, i, i + 1) for i in range(1, len(fv) - 1)])
    md = fin.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.003; put(fin, 'fin'); face.append(fin)
    for sp in spines: face.append(put(mlib.tube('kolec', [tuple(fin_root), tuple(sp)], 0.0025, 0.0008), 'tent'))
fang = put(mlib.cone('kiel', (0.0075, -0.1312, 1.6955), 0.0018, 0.0, 0.006, rot=(math.radians(180), 0, 0), verts=8), 'sclera'); face.append(fang)
for o in face:
    if o.type == 'MESH':
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.select_set(False)
        set_co(o, bighead(get_co(o)))
parts['outline'] += [o for o in face if o.name.startswith('pletwa')]

def ribbon(name, pts, w0, w1, centre, thick=0.010, sharp=True, wave=0.0):
    """flat pointed hair strand: a strip along pts, oriented across the head surface, then thickened"""
    P = mlib_smooth(np.array(pts, float), 3); n = len(P); V = []; F = []
    for i in range(n):
        t = i / (n - 1)
        d = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-9
        outw = P[i] - centre; outw /= np.linalg.norm(outw) + 1e-9
        side = np.cross(d, outw); side /= np.linalg.norm(side) + 1e-9
        w = (w0 + (w1 - w0) * t) * ((1 - t) ** 0.6 if sharp else 1) + 1e-4
        off = side * w / 2 + outw * wave * math.sin(t * 9) * w
        V += [P[i] - off, P[i] + off, P[i] + outw * thick * (1 - t * 0.7)]
    for i in range(n - 1):
        a = 3 * i; b = 3 * (i + 1)
        F += [(a, b, b + 2, a + 2), (a + 2, b + 2, b + 1, a + 1), (a + 1, b + 1, b, a)]
    ob = new_obj(name, V, F)
    md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = 1
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.modifier_apply(modifier='sub'); ob.select_set(False)
    return ob

def mlib_smooth(P, it):
    for _ in range(it):
        Q = [P[0]]
        for a, b in zip(P[:-1], P[1:]): Q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        Q.append(P[-1]); P = np.array(Q)
    return P

# ---------------- hair: cap + bangs + side locks + long back locks ending in tentacles (original head space)
C = np.array([0.0, -0.015, 1.80]); RH = 0.142
hair = []
co_h = get_co(head)
def on_scalp(az, el, r=RH):
    return C + r * np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el) * -1, math.sin(el)])
# cap: sphere slightly bigger than the skull, trimmed at the hairline
cap = mlib.sphere('czapa', tuple(C + np.array([0, 0.01, 0.012])), (0.147, 0.158, 0.150), seg=40)
bm = bmesh.new(); bm.from_mesh(cap.data)
cut = [v for v in bm.verts if (v.co.y * 0.158 < -0.06 * 0.158 and v.co.z < 0.62) or v.co.z < -0.25]
bmesh.ops.delete(bm, geom=cut, context='VERTS'); bm.to_mesh(cap.data); bm.free()
put(cap, 'hair'); hair.append(cap)
# bangs: a full fringe of overlapping, side-swept clumps with soft points (front and second layer)
for layer, (zr, yoff, nb) in enumerate(((1.925, -0.098, 9), (1.940, -0.080, 7))):
    for i in range(nb):
        x0 = -0.115 + i * (0.23 / (nb - 1))
        L = (0.105 + 0.03 * math.sin(i * 2.1 + layer)) * (0.85 if layer else 1.0)
        sw = 0.03 + 0.012 * math.cos(i)
        root = np.array([x0 * 0.85, yoff + 0.02 * (x0 / 0.115) ** 2, zr - 0.03 * (x0 / 0.115) ** 2])
        pts = [root - np.array([0, -0.03, -0.035]), root, root + np.array([sw * 0.3, -0.045, -0.025]), root + np.array([sw * 0.7, -0.055, -L * 0.55]), root + np.array([sw, -0.046, -L])]
        hair.append(put(ribbon('grzywka', pts, 0.075, 0.05, C, thick=0.022), 'hair'))
# side locks framing the face down to the chest, slight curl
for sx in (1, -1):
    for k, (dz, wv) in enumerate(((0.40, 0.06), (0.30, 0.05))):
        root = np.array([0.112 * sx, -0.06 + 0.035 * k, 1.90])
        pts = [root, root + np.array([0.02 * sx, -0.015, -0.10]), root + np.array([0.025 * sx, -0.03, -0.22]),
               root + np.array([0.035 * sx, -0.04, -dz + 0.04]), root + np.array([0.055 * sx, -0.035, -dz])]
        hair.append(put(ribbon('pasmo', pts, wv * 1.4, 0.04, C, thick=0.016, wave=0.15), 'hair'))
# long back hair: wide ribbons from the crown down the back; each ends in a tentacle with suckers
tentacles = []
for i in range(13):
    az = math.radians(-118 + i * 19.7)
    side = math.sin(az)
    root = C + 0.12 * np.array([math.sin(az) * 0.9, math.cos(az) * 0.6 + 0.45, 0.85])
    length = 0.58 + 0.07 * math.cos(i * 1.7)
    pts = [root, root + np.array([side * 0.07, 0.07, -0.06])]
    for k in range(1, 6):
        t = k / 5
        pts.append(root + np.array([side * (0.10 + 0.08 * t) + 0.025 * math.sin(t * 5 + i), 0.10 + 0.04 * t, -0.06 - length * t]))
    hair.append(put(ribbon('wlosy_tyl', pts, 0.14, 0.085, C + np.array([0, 0.0, -0.4]), thick=0.026, sharp=False, wave=0.1), 'hair'))
    e = np.array(pts[-1]); d = 1 if side >= 0 else -1
    tp = [e]
    for k in range(1, 9):
        a_ = k / 8 * math.pi * 1.4
        tp.append(e + np.array([d * (0.02 + 0.05 * math.sin(a_)) * (k / 8 + 0.3), 0.02 * k / 8, -0.12 * (1 - math.cos(a_)) / 2 - 0.02 * k / 8]))
    tentacles.append(put(mlib.tube('macka', [tuple(p) for p in tp], 0.022, 0.002, taper_pow=0.9), 'tent'))
    for k in range(1, 7):
        q = np.array(tp[k]); qn = np.array(tp[k + 1]) - q
        sv = np.cross(qn, [0, 1, 0]); sv = sv / (np.linalg.norm(sv) + 1e-9)
        tentacles.append(put(mlib.sphere('przyssawka', tuple(q - sv * 0.013 * (1 - k / 8)), (0.0045 * (1 - k / 9),) * 3, seg=10), 'suck'))
for o in hair + tentacles:
    if o.type == 'MESH':
        bpy.context.view_layer.objects.active = o; o.select_set(True)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); o.select_set(False)
        set_co(o, bighead(get_co(o)))
parts['outline'] += [o for o in hair if o.name != 'czapa'] + [o for o in tentacles if o.name.startswith('macka')] + [hair[0]]

# ---------------- tentacles growing from the lower back (a monster "tail")
cbp = get_co(jacket)          # the skin under the clothes was removed: use the jacket surface
sl = cbp[(np.abs(cbp[:, 2] - (L_['waist'] - 0.05)) < 0.012) & (np.abs(cbp[:, 0]) < 0.05)]
back_y = sl[:, 1].max()
for i in range(4):
    sx = (-1.5 + i) / 1.5
    base = np.array([0.05 * sx, back_y + 0.02, L_['waist'] - 0.06])
    pts = [base, base + np.array([0.10 * sx, 0.12, -0.10]), base + np.array([0.22 * sx, 0.22, -0.32]),
           base + np.array([0.28 * sx, 0.20, -0.58]), base + np.array([0.20 * sx, 0.12, -0.78]), base + np.array([0.10 * sx, 0.18, -0.86])]
    t = put(mlib.tube('macka_ogon', [tuple(p) for p in pts], 0.05, 0.004), 'tent'); parts['outline'].append(t)
    for k in range(1, 5):
        q = np.array(pts[k]) + np.array([0, -0.035 * (1 - k / 6), 0])
        put(mlib.sphere('przyssawka', tuple(q), (0.01 * (1 - k / 7),) * 3, seg=10), 'suck')
for o in parts['outline']:
    if o is head or STYLE == 'soft': continue
    add_outline(o, 0.0045)

# ---------------- stage
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.80, 0.78, 0.86, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = (0.9 if STYLE == 'soft' else 0.4); sc.world = w
sun = bpy.data.lights.new('slonce', 'SUN'); sun.energy = (2.4 if STYLE == 'soft' else 1.3); sun.angle = math.radians(18 if STYLE == 'soft' else 3)
so = bpy.data.objects.new('slonce', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), math.radians(-12), math.radians(32))
rim = bpy.data.lights.new('kontra', 'SUN'); rim.energy = 1.6; rim.color = (0.75, 0.7, 1.0)
ro = bpy.data.objects.new('kontra', rim); sc.collection.objects.link(ro); ro.rotation_euler = (math.radians(70), 0, math.radians(200))
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=3, fill_type='NGON'); fl = bpy.context.object; fl.name = 'podloga'
fl.data.materials.append(toon('podloga', (0.42, 0.40, 0.50), shade=0.7, gloss=0.0))
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
# ---------------- baked detail textures (creases, folds, seams) - game ready
if os.environ.get('BAKE', '1') == '1':
    import bake_tex
    TEXDIR = os.path.join(OUT, 'tekstury'); os.makedirs(TEXDIR, exist_ok=True)
    def col_of(ob):
        b = next(n for n in ob.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); return tuple(b.inputs['Base Color'].default_value[:3])
    def grab(prefixes):
        return [o for o in bpy.data.objects if o.type == 'MESH' and any(o.name.startswith(p) for p in prefixes)]
    hair_obj = bake_tex.join(grab(['grzywka', 'wlosy_tyl', 'pasmo', 'lok', 'czapa', 'wlosy']), 'wlosy')
    tent_obj = bake_tex.join(grab(['macka']), 'macki')
    for ob in (hair_obj, tent_obj):
        if ob:
            while ob.data.uv_layers: ob.data.uv_layers.remove(ob.data.uv_layers[0])
    jobs = [(body, dict(stitch=False, edge=0.3)), (jacket, {}), (tails, {}), (pants, {}), (boots, dict(edge=1.0)), (cuffs, {}),
            (gloves, dict(edge=1.0)), (gcuff, {}), (belt, {}), (coll, {}), (hair_obj, dict(stitch=False, edge=1.2)), (tent_obj, dict(stitch=False, edge=0.8))]
    import time
    for ob, kw in jobs:
        if ob is None: continue
        t0 = time.time(); path = bake_tex.bake_detail(ob, col_of(ob), TEXDIR, res=int(os.environ.get('TEXRES', '1024')), samples=int(os.environ.get('BAKESAMPLES', '24')), **kw)
        print('BAKED', ob.name, '%.0fs' % (time.time() - t0))
    full_body.hide_render = False
    t0 = time.time(); bake_tex.bake_detail(full_body, SKIN, TEXDIR, res=int(os.environ.get('TEXRES', '1024')), samples=int(os.environ.get('BAKESAMPLES', '24')), stitch=False, edge=0.5, color_attr='detal')
    full_body.hide_render = True; print('BAKED cialo_pelne', '%.0fs' % (time.time() - t0))
    sc.cycles.samples = SAMPLES

def shot(path, ang, dist, h, target, lens, W, H):
    a = math.radians(ang); cam.location = (dist * math.sin(a), -dist * math.cos(a), h)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
views = os.environ.get('VIEWS', 'hero').split(',')
if 'hero' in views: shot(os.path.join(OUT, 'kapitanka_z_glebin_hero.png'), 28, 3.6, 1.25, (0, 0, 1.0), 50, int(os.environ.get('W', 1000)), int(os.environ.get('H', 1500)))
if 'face' in views:
    fc = tuple(bighead(np.array([0.0, -0.02, 1.79])))
    shot(os.path.join(OUT, 'kapitanka_z_glebin_twarz.png'), 18, 1.55, fc[2] + 0.04, fc, 70, 1000, 1000)
if 'detale' in views:
    Pb = get_co(gloves); hc = Pb[Pb[:, 0] > 0].mean(0)
    shot(os.path.join(OUT, 'kapitanka_z_glebin_dlon.png'), 60, 0.75, hc[2] + 0.05, tuple(hc), 60, 800, 800)
    Pb = get_co(boots); fc_ = Pb.mean(0)
    shot(os.path.join(OUT, 'kapitanka_z_glebin_kozaki.png'), 25, 1.6, 0.35, (fc_[0], fc_[1], 0.18), 55, 800, 800)
    Pb = get_co(jacket); tc = np.array([0.0, Pb[:, 1].min() + 0.1, 1.38])
    shot(os.path.join(OUT, 'kapitanka_z_glebin_kurtka.png'), 20, 1.4, 1.42, tuple(tc), 50, 800, 800)
for name, ang in (('przod', 0), ('bok', 90), ('tyl', 180)):
    if name in views: shot(os.path.join(OUT, f'kapitanka_z_glebin_{name}.png'), ang, 3.8, 1.1, (0, 0, 1.0), 50, 700, 1100)
if os.environ.get('BLEND'): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'kapitanka_z_glebin.blend'))
if os.environ.get('GLB'):
    # game export: plain PBR copies of the toon colours, no outline shells
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        for md in list(o.modifiers):
            if md.name == 'ink': o.modifiers.remove(md)
        if STYLE == 'soft': continue
        mats = [m for m in o.data.materials if m and m.name != 'INK']
        o.data.materials.clear()
        for m in mats:
            col = None
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_TOON' and n.component == 'DIFFUSE': col = n.inputs['Color'].default_value[:]
            pm = bpy.data.materials.get(m.name + '_pbr') or mlib.mat(m.name + '_pbr', col[:3] if col else (0.8, 0.8, 0.8), rough=0.5)
            o.data.materials.append(pm)
    bpy.data.objects.remove(fl, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name != 'cialo_pelne': o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'kapitanka_z_glebin.glb'), use_selection=True, export_apply=True, export_format='GLB')
    # full-skin body + head + face parts, without clothes and hair: base for other outfits
    bpy.ops.object.select_all(action='DESELECT')
    for o in [full_body, head] + [o for o in face]: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'kapitanka_cialo_pelne.glb'), use_selection=True, export_apply=True, export_format='GLB')
