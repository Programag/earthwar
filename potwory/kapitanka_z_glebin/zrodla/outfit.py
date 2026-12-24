import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import *

STYLE = os.environ.get('STYLE', 'soft')

def soft(name, col, rough=0.6, spec=0.35, emit=0.0, emit_col=None, sss=0.0, coat=0.0):
    """soft stylised shading: plain principled surface, smooth light falloff, no outlines"""
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (0.9, 0.5, 0.6); b.inputs['Subsurface Scale'].default_value = 0.01
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.15
    if emit: b.inputs['Emission Color'].default_value = (*(emit_col or col), 1); b.inputs['Emission Strength'].default_value = emit
    return m

def toon(name, col, shade=0.55, gloss=0.25, glossy_size=0.12, emit=0.0, emit_col=None):
    if STYLE == 'soft':
        return soft(name, col, rough=float(np.clip(0.8 - gloss * 1.1, 0.18, 0.85)), spec=0.25 + 0.5 * gloss, emit=emit * 0.5, emit_col=emit_col)
    """anime shading for Cycles: hard-edged toon diffuse + small toon specular + soft ambient so shadows are tinted, not black"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = N['Material Output']
    td = N.new('ShaderNodeBsdfToon'); td.component = 'DIFFUSE'; td.inputs['Size'].default_value = 0.55; td.inputs['Smooth'].default_value = 0.04
    td.inputs['Color'].default_value = (*col, 1)
    tg = N.new('ShaderNodeBsdfToon'); tg.component = 'GLOSSY'; tg.inputs['Size'].default_value = glossy_size; tg.inputs['Smooth'].default_value = 0.05
    tg.inputs['Color'].default_value = (1, 1, 1, 1)
    amb = N.new('ShaderNodeEmission'); amb.inputs['Color'].default_value = (*[c * shade for c in col], 1); amb.inputs['Strength'].default_value = 1.0
    a1 = N.new('ShaderNodeAddShader'); L.new(td.outputs[0], a1.inputs[0]); L.new(amb.outputs[0], a1.inputs[1])
    mx = N.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = gloss
    L.new(a1.outputs[0], mx.inputs[1]); L.new(tg.outputs[0], mx.inputs[2])
    last = mx
    if emit:
        em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*(emit_col or col), 1); em.inputs['Strength'].default_value = emit
        a2 = N.new('ShaderNodeAddShader'); L.new(mx.outputs[0], a2.inputs[0]); L.new(em.outputs[0], a2.inputs[1]); last = a2
    L.new(last.outputs[0], out.inputs['Surface'])
    return m

def ink_material():
    m = bpy.data.materials.get('INK')
    if m: return m
    m = bpy.data.materials.new('INK'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.03, 0.02, 0.04, 1)
    tr = N.new('ShaderNodeBsdfTransparent'); geo = N.new('ShaderNodeNewGeometry'); mx = N.new('ShaderNodeMixShader')
    L.new(geo.outputs['Backfacing'], mx.inputs['Fac']); L.new(em.outputs[0], mx.inputs[1]); L.new(tr.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
    return m

def add_outline(ob, t=0.004):
    ob.data.materials.append(ink_material())
    md = ob.modifiers.new('ink', 'SOLIDIFY'); md.thickness = t; md.offset = 1.0; md.use_flip_normals = True
    md.material_offset = len(ob.data.materials) - 1; md.use_rim = False
    return ob

def new_obj(name, verts, faces):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    return ob

def shell_from_body(body, co_tpose, name, keep, push, lap=False):
    """copy of the body surface restricted to `keep` (mask on T-pose coords), pushed out along the normals"""
    me = body.data.copy(); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    drop = [v for v in bm.verts if not keep[v.index]]
    bmesh.ops.delete(bm, geom=drop, context='VERTS')
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    # smooth the creases first, then push out along the new normals (so the body never pokes through)
    if lap:
        md = ob.modifiers.new('gladz', 'LAPLACIANSMOOTH'); md.lambda_factor = 0.6; md.lambda_border = 0.0; md.iterations = 10; md.use_volume_preserve = True; md.use_normalized = True
    else:
        md = ob.modifiers.new('gladz', 'SMOOTH'); md.factor = 0.35; md.iterations = 3
    bpy.context.view_layer.objects.active = ob; ob.select_set(True); bpy.ops.object.modifier_apply(modifier='gladz'); ob.select_set(False)
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    for v in bm.verts: v.co += v.normal * (push + 0.007)
    bm.to_mesh(me); bm.free()
    return ob

def radial_slice(pts2, n=96):
    """outline of a 2-D point slice as radius per angle around its centre (convex hull)"""
    from scipy.spatial import ConvexHull
    c = pts2.mean(0); hull = pts2[ConvexHull(pts2).vertices]
    ang = np.arctan2(hull[:, 1] - c[1], hull[:, 0] - c[0]); order = np.argsort(ang); hull = hull[order]
    rs = []
    for t in np.linspace(-np.pi, np.pi, n, endpoint=False):
        u = np.array([np.cos(t), np.sin(t)]); best = 0
        for a, b in zip(hull, np.roll(hull, -1, 0)):
            # ray c + s*u  vs segment a + q*(b-a)
            M = np.array([u, a - b]).T
            if abs(np.linalg.det(M)) < 1e-12: continue
            s, q = np.linalg.solve(M, a - c)
            if s > 0 and 0 <= q <= 1: best = max(best, s)
        rs.append(best)
    return c, np.array(rs)

def mermaid_skirt(co_posed, co_tpose, z_top=1.02, z_bot=0.02, knee=0.48, flare=0.26, n=96, push=0.018):
    legs = (np.abs(co_tpose[:, 0]) < 0.26) | (co_tpose[:, 2] < 0.8)     # no arms/hands
    zs = np.arange(z_top, z_bot - 1e-6, -0.012)
    rings = []; prev_c = None
    for z in zs:
        sel = legs & (np.abs(co_posed[:, 2] - z) < 0.014)
        if sel.sum() < 12:
            c, rs = prev
        else:
            c, rs = radial_slice(co_posed[sel][:, :2], n); prev = (c, rs)
        f = max(0.0, (knee - z) / knee)
        r = rs + push + flare * f ** 1.7
        th = np.linspace(-np.pi, np.pi, n, endpoint=False)
        rings.append(np.stack([c[0] + r * np.cos(th), c[1] + r * np.sin(th) * (1 - 0.25 * f), np.full(n, z)], 1))
    # smooth the radii over height so the slices do not ripple
    R = np.array(rings)
    # never smaller than the neighbouring slices (keeps knees inside), then smooth
    C = R[:, :, :2].mean(1, keepdims=True); rad = np.linalg.norm(R[:, :, :2] - C, axis=2)
    rad2 = rad.copy(); rad2[1:-1] = np.maximum(np.maximum(rad[:-2], rad[2:]), rad[1:-1])
    for _ in range(3): rad2[1:-1] = 0.25 * rad2[:-2] + 0.5 * rad2[1:-1] + 0.25 * rad2[2:]
    rad2 = np.maximum(rad2, rad)
    R[:, :, :2] = C + (R[:, :, :2] - C) * (rad2 / np.maximum(rad, 1e-6))[:, :, None]
    # wavy, slightly lifted hem (jellyfish-like) on the lowest rings
    nr = len(R); th = np.linspace(-np.pi, np.pi, n, endpoint=False)
    for i in range(nr):
        f = max(0.0, (i - (nr - 9)) / 8.0)
        if f > 0:
            C2 = R[i, :, :2].mean(0)
            R[i, :, :2] = C2 + (R[i, :, :2] - C2) * (1 + 0.06 * f * np.sin(th * 9))[:, None]
            R[i, :, 2] += 0.025 * f * (0.5 + 0.5 * np.cos(th * 9))
    verts = R.reshape(-1, 3); faces = []
    for i in range(len(zs) - 1):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    return verts, faces, R[-1]

def frill(center_ring, z0, depth, waves=18, out=0.06, n=None):
    """jellyfish frill: a short flaring band with a scalloped lower edge"""
    ring = center_ring; n = len(ring); c = ring[:, :2].mean(0)
    rows = 6; verts = []
    for k in range(rows + 1):
        t = k / rows
        for j in range(n):
            p = ring[j].copy(); d = p[:2] - c; d /= np.linalg.norm(d)
            ang = 2 * np.pi * j / n
            scal = 0.5 + 0.5 * np.cos(ang * waves)
            p[:2] += d * (out * t + 0.01)
            p[2] = z0 - depth * t - depth * 0.45 * t * scal
            verts.append(p)
    faces = [(k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j) for k in range(rows) for j in range(n)]
    return verts, faces

def collar(head_co, z0=1.575, h=0.06, n=64, waves=10):
    sel = np.abs(head_co[:, 2] - z0) < 0.01
    return sel

if __name__ == '__main__':
    body, head = load_base()
    co_t = get_co(body)
    co_p = pose_arms(thicken(co_t)); set_co(body, co_p)
    # ---- bodice + sleeves: body surface from the hips up to the neck, without hands
    hands = np.abs(co_t[:, 0]) > 0.66
    keep = (co_t[:, 2] > 0.90) & (co_t[:, 2] < 1.605) & ~hands
    top = shell_from_body(body, co_t, 'gorset', keep, 0.0065)
    # ---- mermaid skirt lofted around the (thickened) hips and legs
    v, f, last = mermaid_skirt(co_p, co_t)
    skirt = new_obj('spodnica', v, f)
    fv, ff = frill(last, 0.16, 0.09, out=0.035, waves=22); fr1 = new_obj('falbana1', fv, ff)
    fv, ff = frill(last * np.array([1.04, 1.04, 1]), 0.08, 0.08, out=0.05, waves=26); fr2 = new_obj('falbana2', fv, ff)
    for o in (skirt, fr1, fr2):
        md = o.modifiers.new('sol', 'SOLIDIFY'); md.thickness = 0.004
    # ---- materials
    skin = toon('skora', (0.80, 0.77, 0.88), shade=0.6, gloss=0.08)
    dress = toon('suknia', (0.07, 0.05, 0.11), shade=0.7, gloss=0.35, glossy_size=0.08)
    frm = toon('falbany', (0.20, 0.16, 0.27), shade=0.7, gloss=0.2)
    for o, m in ((body, skin), (head, skin), (top, dress), (skirt, dress), (fr1, frm), (fr2, frm)):
        o.data.materials.clear(); o.data.materials.append(m)
    for o in (body, head, top, skirt, fr1, fr2): add_outline(o, 0.0045)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'stage_outfit.blend'))
    # ---- preview
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 16
    sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.93, 0.91, 0.95, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6; sc.world = w
    ld = bpy.data.lights.new('k', 'SUN'); ld.energy = 2.5; o = bpy.data.objects.new('k', ld); sc.collection.objects.link(o); o.rotation_euler = (0.9, 0.1, 0.6)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (1.4, -4.3, 1.1); cam.rotation_euler = (Vector((0, 0, 0.98)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.lens = 50
    sc.render.resolution_x = 420; sc.render.resolution_y = 700
    sc.render.filepath = os.path.join(HERE, 'outfit_test.png'); bpy.ops.render.render(write_still=True)
