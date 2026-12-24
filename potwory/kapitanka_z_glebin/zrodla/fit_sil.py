"""Iteratively warp the base body so its front and side silhouettes (from the neck down) match the reference's.
Normalisation: heights and widths divided by the neck height (the head is designed separately)."""
import bpy, os, sys, math, numpy as np, cv2
from mathutils import Vector
from scipy.ndimage import gaussian_filter1d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from build import load_base, get_co, set_co
S = 1000

def setup_render():
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1); sc.world = w
    mat = bpy.data.materials.new('flat'); mat.use_nodes = True; N = mat.node_tree.nodes
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    em = N.new('ShaderNodeEmission'); mat.node_tree.links.new(em.outputs[0], N['Material Output'].inputs['Surface'])
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    sc.render.resolution_x = S; sc.render.resolution_y = S
    return sc, mat, cam, cd

def silhouettes(objs, tag):
    sc, mat, cam, cd = RENDER
    for o in objs:
        o.data.materials.clear(); o.data.materials.append(mat)
        for p in o.data.polygons: p.material_index = 0
    P = np.concatenate([(np.c_[np.array([v.co[:] for v in o.data.vertices]), np.ones(len(o.data.vertices))] @ np.array(o.matrix_world).T)[:, :3] for o in objs])
    z0, z1 = P[:, 2].min(), P[:, 2].max(); H = z1 - z0; cx = (P[:, 0].min() + P[:, 0].max()) / 2; cy = (P[:, 1].min() + P[:, 1].max()) / 2
    scale = max(H, P[:, 0].max() - P[:, 0].min()) * 1.04; cd.ortho_scale = scale; czm = z0 + H / 2
    out = {}
    for name, loc in (('front', (cx, cy - H * 3, czm)), ('side', (cx + H * 3, cy, czm))):
        cam.location = loc; cam.rotation_euler = (Vector((cx, cy, czm)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        path = os.path.join(HERE, f'fs_{tag}_{name}.png'); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
        out[name] = cv2.imread(path, 0) > 128
    # pixel -> world: row r -> z, column c -> x (front) / y (side, image left = -y side)
    px = scale / S
    out['geo'] = dict(z=lambda r: czm + (S / 2 - r) * px, x=lambda c: cx + (c - S / 2) * px, y=lambda c: cy + (c - S / 2) * px, px=px, z0=z0, cx=cx, cy=cy)
    return out

def runs(row):
    xs = np.where(row)[0]
    if not len(xs): return []
    sp = np.split(xs, np.where(np.diff(xs) > 1)[0] + 1)
    return [(a[0], a[-1]) for a in sp]

def analyse(sil, arm_band=None):
    """per row (world z): body edges in the front view (torso: [L,R]; legs: [L1,R1,L2,R2]) and front/back in the side view"""
    g = sil['geo']; fr, sd = sil['front'], sil['side']
    rows = {}
    mid = S // 2
    for r in range(S):
        rr = runs(fr[r])
        if not rr: continue
        # body runs: those within the central body column (arms are far out, only near the shoulder line)
        body = [q for q in rr if q[0] < mid + S * 0.16 and q[1] > mid - S * 0.16]
        if not body: continue
        merged = len(body) == 1 and (body[0][1] - body[0][0]) > S * 0.36   # arms joined to the torso (shoulder line)
        sr = runs(sd[r])
        rows[r] = dict(z=g['z'](r), front=None if merged else [(g['x'](a), g['x'](b)) for a, b in body],
                       side=(g['y'](sr[0][0]), g['y'](sr[-1][1])) if sr else None, width=g['x'](rr[-1][1]) - g['x'](rr[0][0]))
    return rows

def landmarks(rows):
    zs = np.array([v['z'] for v in rows.values()]); ws = np.array([v['width'] for v in rows.values()])
    nlegs = np.array([len(v['front']) if v['front'] else 0 for v in rows.values()])
    halfw = np.array([max(abs(e) for seg in v['front'] for e in seg) if v['front'] else np.inf for v in rows.values()])
    order = np.argsort(zs); zs, ws, nlegs, halfw = zs[order], ws[order], nlegs[order], halfw[order]
    z0, z1 = zs.min(), zs.max(); H = z1 - z0
    t = (zs - z0) / H
    crotch = zs[np.where((nlegs == 1) & (t > 0.25))[0][0]]
    arm = zs[np.argmax(np.where(t > 0.55, ws, -1))]
    sel = (zs > arm) & (zs < arm + 0.15 * H); neck = zs[sel][np.argmin(halfw[sel])]
    sel = (zs > crotch + 0.04 * H) & (zs < arm - 0.06 * H); waist = zs[sel][np.argmin(halfw[sel])]
    return dict(foot=z0, crotch=crotch, waist=waist, arm=arm, neck=neck)

def body_centre(rows, lm):
    """centre of the torso at waist height (front view x, side view y) - ignores hair, ears, arms"""
    r = min([v for v in rows.values() if v['front']], key=lambda v: abs(v['z'] - lm['waist']))
    return (r['front'][0][0] + r['front'][-1][1]) / 2, (r['side'][0] + r['side'][1]) / 2

def norm_rows(rows, lm, cx, cy):
    """heights / widths normalised by the neck height above the floor"""
    k = lm['neck'] - lm['foot']; out = []
    for v in rows.values():
        out.append(dict(z=(v['z'] - lm['foot']) / k, front=[((a - cx) / k, (b - cx) / k) for a, b in v['front']] if v['front'] else None,
                        side=((v['side'][0] - cy) / k, (v['side'][1] - cy) / k) if v['side'] else None))
    out.sort(key=lambda d: d['z']); return out, k

def edges_at(nr, z, legs):
    """smoothed edges at normalised height z: torso (2 values) or legs (4 values); side (2 values)"""
    zs = np.array([d['z'] for d in nr])
    def col(fn):
        vals = np.array([fn(d) for d in nr], float); m = ~np.isnan(vals)
        v = gaussian_filter1d(np.interp(zs, zs[m], vals[m]), 2.0)
        return np.interp(z, zs, v)
    if legs:
        f = lambda i: (lambda d: ([e for seg in d['front'] for e in seg][i] if d['front'] and len(d['front']) == 2 else np.nan))
        E = [col(f(i)) for i in range(4)]
    else:
        E = [col(lambda d: d['front'][0][0] if d['front'] else np.nan), col(lambda d: d['front'][-1][1] if d['front'] else np.nan)]
    sf = col(lambda d: d['side'][0] if d['side'] else np.nan); sb = col(lambda d: d['side'][1] if d['side'] else np.nan)
    return E, (sf, sb)

def arm_profile(sil, lm, k, cxy):
    """front view, normalised: for each |x| beyond the shoulders, the arm's top and bottom height (both sides averaged)"""
    g = sil['geo']; fr = sil['front']; xs = np.arange(S)
    xn = (g['x'](xs) - cxy[0]) / k
    band = (g['z'](np.arange(S)) - lm['foot']) / k
    out = {}
    for c in range(S):
        col = np.where(fr[:, c] & (band > 0.75) & (band < 1.05))[0]
        if not len(col): continue
        zt = (g['z'](col.min()) - lm['foot']) / k; zb = (g['z'](col.max()) - lm['foot']) / k
        out.setdefault(round(abs(xn[c]), 3), []).append((zt, zb))
    ax = np.array(sorted(out)); top = np.array([np.mean([t for t, b in out[a]]) for a in ax]); bot = np.array([np.mean([b for t, b in out[a]]) for a in ax])
    return ax, top, bot

def iou(a, b, search=25):
    """overlap after the best horizontal shift (position in the frame does not matter for proportions)"""
    best = (0, 0)
    for dx in range(-search, search + 1):
        sh = np.roll(a, dx, axis=1); v = (sh & b).sum() / max(1, (sh | b).sum())
        if v > best[0]: best = (v, dx)
    return best[0] if not RETURN_SHIFT else best
RETURN_SHIFT = False

if __name__ == '__main__':
    body, head = load_base()
    co_t = get_co(body); co_h = get_co(head)
    is_arm = (np.abs(co_t[:, 0]) > 0.20) & (co_t[:, 2] > 1.30)          # T-pose arms + hands (from the base)
    # reference
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'ref/ref.glb'))
    ref_objs = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) > 100 and not o.name.startswith(('cialo', 'glowa'))]
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o not in ref_objs and o not in (body, head): bpy.data.objects.remove(o, do_unlink=True)
    RENDER = setup_render()
    for o in (body, head): o.hide_render = True
    rs = silhouettes(ref_objs, 'ref'); rrows = analyse(rs); rlm = landmarks(rrows)
    RC = body_centre(rrows, rlm); rnorm, rk = norm_rows(rrows, rlm, *RC)
    rcrotch = (rlm['crotch'] - rlm['foot']) / rk
    for o in ref_objs: o.hide_render = True
    body.hide_render = False; head.hide_render = True
    co = co_t.copy(); BEST = [0, None, -1]
    for it in range(5):
        set_co(body, co)
        ms = silhouettes([body], f'mine{it}'); mrows = analyse(ms); mlm = landmarks(mrows)
        MC = body_centre(mrows, mlm); mnorm, mk = norm_rows(mrows, mlm, *MC)
        # body-only IoU (below the neck) in normalised space: resample both masks
        def body_mask(sil, lm, k, cxy, view):
            g = sil['geo']; m = sil[view].copy()
            rows = np.arange(S); zr = (g['z'](rows) - lm['foot']) / k
            m[zr > 1.0, :] = False
            # normalised canvas
            canvas = np.zeros((600, 600), bool)
            ys, xs = np.where(m)
            zn = (g['z'](ys) - lm['foot']) / k; xn = ((g['x'](xs) if view == 'front' else g['y'](xs)) - (cxy[0] if view == 'front' else cxy[1])) / k
            ci = np.clip((zn * 500).astype(int), 0, 599); cj = np.clip((xn * 500 + 300).astype(int), 0, 599)
            canvas[599 - ci, cj] = True
            return cv2.morphologyEx(canvas.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
        sc_f = iou(body_mask(ms, mlm, mk, MC, 'front'), body_mask(rs, rlm, rk, RC, 'front'))
        sc_s = iou(body_mask(ms, mlm, mk, MC, 'side'), body_mask(rs, rlm, rk, RC, 'side'))
        print(f'ITER {it}: body silhouette overlap front {sc_f:.3f} side {sc_s:.3f}', flush=True)
        vis = []
        for view in ('front', 'side'):
            a = body_mask(ms, mlm, mk, MC, view); b = body_mask(rs, rlm, rk, RC, view)
            globals()['RETURN_SHIFT'] = True; _, dx = iou(a, b); globals()['RETURN_SHIFT'] = False
            a = np.roll(a, dx, axis=1)
            img = np.full((600, 600, 3), 245, np.uint8); img[a] = (205, 170, 190)
            cs, _ = cv2.findContours(b.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(img, cs, -1, (40, 40, 220), 2)
            vis.append(img)
        cv2.imwrite(os.path.join(HERE, f'fit_overlay_{it}.png'), np.hstack(vis))
        if min(sc_f, sc_s) > BEST[0]: BEST[:] = [min(sc_f, sc_s), co.copy(), it]
        if min(sc_f, sc_s) > 0.955 or it == 4: break
        # ---- vertical map (landmarks), then per-height edge maps
        mkeys = [mlm[k] for k in ('foot', 'crotch', 'waist', 'arm', 'neck')]
        rkeys = [(rlm[k] - rlm['foot']) / rk for k in ('foot', 'crotch', 'waist', 'arm', 'neck')]
        zn_new = np.interp(co[:, 2], mkeys, rkeys, right=None)
        above = co[:, 2] > mlm['neck']; zn_new[above] = rkeys[-1] + (co[above, 2] - mlm['neck']) / mk
        zn_old = (co[:, 2] - mlm['foot']) / mk
        new = co.copy()
        mcx, mcy = MC
        mcrotch = (mlm['crotch'] - mlm['foot']) / mk
        for i in np.where(~is_arm & (zn_old <= 1.0))[0]:
            pass
        # vectorised by binning heights
        idx = np.where(~is_arm & (zn_old <= 1.02))[0]
        bins = np.round(zn_old[idx] * 400).astype(int)
        for b in np.unique(bins):
            sel = idx[bins == b]; zo = b / 400.0; zt = float(np.interp(zo, [(k - mlm['foot']) / mk for k in mkeys], rkeys))
            legs_m = zo < mcrotch - 0.004; legs_r = zt < rcrotch - 0.004
            Em, Sm = edges_at(mnorm, zo, legs_m and legs_r); Er, Sr = edges_at(rnorm, zt, legs_m and legs_r)
            if np.any(np.isnan(Em)) or np.any(np.isnan(Er)):
                Em, Sm = edges_at(mnorm, zo, False); Er, Sr = edges_at(rnorm, zt, False)
            xn = (co[sel, 0] - mcx) / mk; yn = (co[sel, 1] - mcy) / mk
            xp = np.interp(xn, Em, Er, left=None, right=None)
            lo, hi = xn < Em[0], xn > Em[-1]
            xp[lo] = Er[0] + (xn[lo] - Em[0]); xp[hi] = Er[-1] + (xn[hi] - Em[-1])
            yp = np.interp(yn, list(Sm), list(Sr))
            lo, hi = yn < Sm[0], yn > Sm[1]; yp[lo] = Sr[0] + (yn[lo] - Sm[0]); yp[hi] = Sr[1] + (yn[hi] - Sm[1])
            new[sel, 0] = mcx + xp * mk; new[sel, 1] = mcy + yp * mk
        new[:, 2] = mlm['foot'] + zn_new * mk
        # arms: length (shoulder -> fingertips) and the top/bottom edges per position along the arm, from the front view
        ma, mt, mb = arm_profile(ms, mlm, mk, MC); ra, rt, rb = arm_profile(rs, rlm, rk, RC)
        Em_s, _ = edges_at(mnorm, (mlm['arm'] - mlm['foot']) / mk - 0.03, False); Er_s, _ = edges_at(rnorm, rkeys[3] - 0.03, False)
        shm = (Em_s[1] - Em_s[0]) / 2; shr = (Er_s[1] - Er_s[0]) / 2; spm = ma.max(); spr = ra.max()
        xa = (co[is_arm, 0] - mcx) / mk; za = (co[is_arm, 2] - mlm['foot']) / mk; sg = np.sign(xa); axn = np.abs(xa)
        t = np.clip((axn - shm) / (spm - shm), 0, 1.2)
        axr = np.where(axn > shm, shr + t * (spr - shr), axn * shr / max(shm, 1e-6))
        tm = np.interp(axn, ma, mt); bm = np.interp(axn, ma, mb); tr = np.interp(axr, ra, rt); br = np.interp(axr, ra, rb)
        u = (za - bm) / np.maximum(tm - bm, 1e-4)
        zr = br + u * (tr - br)
        far = axn > shm + 0.02            # near the shoulder blend into the torso's vertical map
        wgt = np.clip((axn - shm) / 0.06, 0, 1)
        zr = np.where(far, zr, zn_new[is_arm] * (1 - wgt) + zr * wgt)
        new[is_arm, 0] = mcx + sg * axr * mk; new[is_arm, 1] = co[is_arm, 1]; new[is_arm, 2] = mlm['foot'] + zr * mk
        co = new
    print('BEST iteration', BEST[2], 'min overlap %.3f' % BEST[0]); co = BEST[1]
    np.save(os.path.join(HERE, 'fitted_body.npy'), co)
    np.save(os.path.join(HERE, 'fitted_meta.npy'), np.array([mlm['foot'], mlm['neck'], rlm['neck'], rk, mk]))
    # comparison image (normalised, below the neck = body; head region shown faded)
    print('DONE')
