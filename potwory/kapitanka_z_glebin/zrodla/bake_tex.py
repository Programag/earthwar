"""Bake painted-looking detail into real textures (game ready): ambient occlusion in creases and folds,
lighter convex edges (pointiness), and seam lines with stitching along the UV cuts (the garment seams)."""
import bpy, bmesh, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def mark_body_seams(body, co_t):
    """seams like a game artist would cut them: torso and neck front/back, each arm top/bottom, each leg front/back"""
    co = np.asarray(co_t); bm = bmesh.new(); bm.from_mesh(body.data); bm.faces.ensure_lookup_table()
    C = np.array([co[[v.index for v in f.verts]].mean(0) for f in bm.faces])
    ax = np.abs(C[:, 0]); arm = (ax > 0.21) & (C[:, 2] > 1.25)
    # arm axis height per position along the arm, leg/torso centre depth per height
    bins = np.round(ax[arm] / 0.02).astype(int); zc = {b: np.median(C[arm][bins == b, 2]) for b in set(bins)}
    arm_top = np.array([C[i, 2] > zc.get(int(round(ax[i] / 0.02)), 1.45) for i in range(len(C))])
    zb = np.round(C[:, 2] / 0.03).astype(int); yc = {b: np.median(C[zb == b, 1]) for b in set(zb)}
    front = np.array([C[i, 1] < yc[zb[i]] for i in range(len(C))])
    crotch = 0.93; leg = (C[:, 2] < crotch) & ~arm
    lab = np.where(arm, np.where(C[:, 0] > 0, 10, 20) + arm_top, np.where(leg, np.where(C[:, 0] > 0, 30, 40) + front, 50 + front))
    n = 0
    for e in bm.edges:
        fs = e.link_faces
        if len(fs) == 2 and lab[fs[0].index] != lab[fs[1].index]: e.seam = True; n += 1
    bm.to_mesh(body.data); bm.free(); return n

def ensure_uv(ob):
    if any(e.use_seam for e in ob.data.edges) and ob.name != 'wlosy' and ob.name != 'macki':
        for u in [u for u in ob.data.uv_layers if u.name != 'makijaz']: ob.data.uv_layers.remove(u)
        ob.data.uv_layers.new(name='atlas'); ob.data.uv_layers.active = ob.data.uv_layers['atlas']
        bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0.01)
        bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False)
        return 'atlas'
    return smart_uv(ob)

def smart_uv(ob):
    """every baked part gets its own clean, non-overlapping unwrap (the base mesh UVs overlap)"""
    keep = [u.name for u in ob.data.uv_layers if u.name == 'makijaz']
    for u in [u for u in ob.data.uv_layers if u.name not in keep]: ob.data.uv_layers.remove(u)
    ob.data.uv_layers.new(name='atlas'); ob.data.uv_layers.active = ob.data.uv_layers['atlas']
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01)
    bpy.ops.object.mode_set(mode='OBJECT'); ob.select_set(False)
    return 'atlas'

def join(objs, name):
    objs = [o for o in objs if o and o.type == 'MESH']
    if len(objs) < 2: return objs[0] if objs else None
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            if m.type != 'SOLIDIFY' or True:
                try: bpy.ops.object.modifier_apply(modifier=m.name)
                except Exception: pass
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs: o.select_set(True)
    bpy.ops.object.join(); ob = bpy.context.view_layer.objects.active; ob.name = name; ob.select_set(False)
    return ob

def _bake(ob, img, kind, samples):
    sc = bpy.context.scene; sc.cycles.samples = samples
    m = ob.data.materials[0]; N = m.node_tree.nodes
    tn = N.new('ShaderNodeTexImage'); tn.image = img; N.active = tn
    out = N['Material Output']; old = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].links else None
    tmp = []
    if kind == 'COLOR':
        at = N.new('ShaderNodeAttribute'); at.attribute_name = _bake.attr; em = N.new('ShaderNodeEmission'); tmp += [at, em]
        m.node_tree.links.new(at.outputs['Color'], em.inputs['Color']); m.node_tree.links.new(em.outputs[0], out.inputs['Surface']); kind = 'EMIT'
    elif kind == 'EMIT':
        g = N.new('ShaderNodeNewGeometry'); em = N.new('ShaderNodeEmission'); tmp += [g, em]
        m.node_tree.links.new(g.outputs['Pointiness'], em.inputs['Color']); m.node_tree.links.new(em.outputs[0], out.inputs['Surface'])
    sol = [md for md in ob.modifiers if md.type == 'SOLIDIFY']
    for md in sol: md.show_render = md.show_viewport = False
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type=kind, margin=12, use_clear=True)
    for md in sol: md.show_render = md.show_viewport = True
    if old is not None: m.node_tree.links.new(old, out.inputs['Surface'])
    for n in tmp + [tn]: N.remove(n)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(img.size[1], img.size[0], 4)[::-1]
    return a

def seams(ob, uvname, res):
    """UV-space segments of the garment seams: edges whose UVs differ on the two sides, or open borders"""
    bm = bmesh.new(); bm.from_mesh(ob.data); uv = bm.loops.layers.uv[uvname]; segs = []
    for e in bm.edges:
        ls = list(e.link_loops)
        def uvs(l):
            a = l[uv].uv; b = l.link_loop_next[uv].uv
            return (a, b) if l.vert == e.verts[0] else (b, a)
        cut = len(ls) == 1          # open borders only: hems, cuffs, collar and front edges
        if cut:
            for l in ls:
                a, b = uvs(l); c = l.face.calc_center_median()
                cu = sum((ll[uv].uv for ll in l.face.loops), start=a * 0) / len(l.face.loops)
                segs.append(((a.x * res, (1 - a.y) * res), (b.x * res, (1 - b.y) * res), (cu.x * res, (1 - cu.y) * res)))
    bm.free(); return segs

def bake_detail(ob, col, outdir, res=1024, samples=24, stitch=True, ao_strength=1.0, edge=0.6, stitch_col=None, color_attr=None):
    uvname = ensure_uv(ob)
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, margin=0.006); bpy.ops.object.mode_set(mode='OBJECT')
    m = ob.data.materials[0].copy(); ob.data.materials.clear(); ob.data.materials.append(m)
    img = bpy.data.images.new(ob.name + '_bake', res, res, alpha=False, float_buffer=True)
    ao = _bake(ob, img, 'AO', samples)[..., 0]
    pt = _bake(ob, img, 'EMIT', 4)[..., 0]
    pt = np.clip((pt - np.median(pt[pt > 0]) if np.any(pt > 0) else pt) * 6, -1, 1)
    shade = (0.35 + 0.65 * np.clip(ao, 0, 1) ** 1.3) ** ao_strength * (1 + edge * 0.25 * pt)
    if color_attr:
        _bake.attr = color_attr; cmap = _bake(ob, img, 'COLOR', 1)[..., :3]
        cmap = np.where(cmap.sum(-1, keepdims=True) > 0, cmap, np.array(col, np.float32))
        base = cmap * shade[..., None]
    else:
        base = np.array(col, np.float32)[None, None, :] * shade[..., None]
    lin2srgb = lambda c: np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(np.clip(c, 0, None), 1 / 2.4) - 0.055)
    rgb = (np.clip(lin2srgb(np.clip(base, 0, 1)), 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(rgb, 'RGB')
    if stitch:
        d = ImageDraw.Draw(im, 'RGBA'); sc_ = stitch_col or tuple(int(255 * min(1, c * 2.2 + 0.15)) for c in lin2srgb(np.array(col)))
        for a, b, c in seams(ob, uvname, res):
            a = np.array(a); b = np.array(b); c = np.array(c); L = np.linalg.norm(b - a)
            if L < 1: continue
            d.line([tuple(a), tuple(b)], fill=(0, 0, 0, 110), width=max(2, res // 400))
            nrm = np.array([-(b - a)[1], (b - a)[0]]) / L
            if np.dot(c - a, nrm) < 0: nrm = -nrm
            off = nrm * res / 220; n = int(L / (res / 128))
            for k in range(n):
                t0, t1 = k / max(n, 1), (k + 0.55) / max(n, 1)
                d.line([tuple(a + (b - a) * t0 + off), tuple(a + (b - a) * t1 + off)], fill=(*sc_, 200), width=max(1, res // 600))
    path = os.path.join(outdir, ob.name + '_tekstura.png'); im.save(path)
    tex = bpy.data.images.load(path); N = m.node_tree.nodes; L_ = m.node_tree.links
    bs = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tn = N.new('ShaderNodeTexImage'); tn.image = tex; uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = uvname
    L_.new(uvn.outputs[0], tn.inputs[0]); L_.new(tn.outputs['Color'], bs.inputs['Base Color'])
    bpy.data.images.remove(img)
    return path
