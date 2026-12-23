"""Physically based (Cycles) renderer for the LDraw frames described by a job.json (same format as film2.html).

usage: python blender_render.py <job.json> <out_dir> [idx,idx,...] [--samples N] [--scale S]
Writes out_dir/c_####.png (colour).  1 LDU = 0.4 mm, LDraw (x, y, z) -> Blender (x, z, -y).
"""
import bpy, bmesh, json, math, os, re, sys, time
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, 'ldraw')
args = [a for a in sys.argv[1:]]
job_path, out_dir = args[0], args[1]
only = None; SAMPLES = 64; SCALE = 1.0
i = 2
while i < len(args):
    if args[i] == '--samples': SAMPLES = int(args[i + 1]); i += 2
    elif args[i] == '--scale': SCALE = float(args[i + 1]); i += 2
    else: only = [int(x) for x in args[i].split(',')]; i += 1
os.makedirs(out_dir, exist_ok=True)
job = json.load(open(job_path))
U = 0.0004                                   # metres per LDU
CONV = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)   # LDraw -> Blender (x, z, -y) as row-vector map: b = CONV @ l
CONV = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # b = (x, z, -y)


# ------------------------------------------------------------------ colours
COLOURS = {}
for l in open(os.path.join(LIB, 'LDConfig.ldr'), errors='ignore'):
    if '!COLOUR' not in l: continue
    t = l.split()
    try:
        code = int(t[t.index('CODE') + 1]); val = t[t.index('VALUE') + 1]
        alpha = int(t[t.index('ALPHA') + 1]) if 'ALPHA' in t else 255
        COLOURS[code] = dict(rgb=val, alpha=alpha, metal=('METAL' in t or 'CHROME' in t), pearl=('PEARLESCENT' in t))
    except Exception:
        pass

def colour_info(c):
    c = str(c)
    if c.lower().startswith('0x2'):
        return dict(rgb='#' + c[3:], alpha=255, metal=False, pearl=False)
    return COLOURS.get(int(c), COLOURS[7])

def srgb2lin(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


# ------------------------------------------------------------------ LDraw parsing with BFC, cached per (file, colour)
def find(name):
    n = name.lower().replace('\\', '/')
    for d in ('', 'parts', 'p', 'parts/s', 'p/48', 'models', 'p/8'):
        p = os.path.join(LIB, d, n)
        if os.path.exists(p): return p
    return None

_cache = {}
def flatten(name, colour):
    """triangles of a sub-file: dict colour -> list of (3x3 vertex array) in file coordinates, CCW outward."""
    key = (name.lower(), str(colour))
    if key in _cache: return _cache[key]
    path = find(name); out = {}
    if path is None:
        _cache[key] = out; return out
    ccw = True; invert_next = False
    for raw in open(path, errors='ignore'):
        t = raw.split()
        if not t: continue
        if t[0] == '0':
            if len(t) > 2 and t[1] == 'BFC':
                rest = ' '.join(t[2:])
                if 'INVERTNEXT' in rest: invert_next = True
                if 'CW' in t[2:] and 'CCW' not in t[2:]: ccw = False
                if 'CCW' in t[2:]: ccw = True
            continue
        col = t[1] if len(t) > 1 else '16'
        col = str(colour) if col == '16' else col
        if t[0] == '1':
            v = list(map(float, t[2:14])); sub = ' '.join(t[14:])
            M = np.array([[v[3], v[4], v[5]], [v[6], v[7], v[8]], [v[9], v[10], v[11]]]); T = np.array(v[:3])
            flip = (np.linalg.det(M) < 0) != invert_next
            invert_next = False
            for c2, tris in flatten(sub, col).items():
                if not tris: continue
                arr = np.einsum('ij,nkj->nki', M, np.asarray(tris)) + T
                if flip: arr = arr[:, ::-1, :]
                out.setdefault(c2, []).extend(list(arr))
        elif t[0] in ('3', '4'):
            k = int(t[0]); p = np.array(list(map(float, t[2:2 + 3 * k]))).reshape(k, 3)
            tris = [p[[0, 1, 2]]] if k == 3 else [p[[0, 1, 2]], p[[0, 2, 3]]]
            if not ccw: tris = [tr[::-1] for tr in tris]
            out.setdefault(col, []).extend(tris)
    _cache[key] = out
    return out


# ------------------------------------------------------------------ materials
_mats = {}
def plastic(code):
    code = str(code)
    if code in _mats: return _mats[code]
    info = colour_info(code); h = info['rgb'].lstrip('#')
    rgb = [srgb2lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]
    m = bpy.data.materials.new(f'ABS_{code}'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; Lk = nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['IOR'].default_value = 1.54
    # scratches / finger prints: noise-driven roughness 0.12..0.32
    tc = N.new('ShaderNodeTexCoord'); noise = N.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 900.0; noise.inputs['Detail'].default_value = 6
    Lk.new(tc.outputs['Object'], noise.inputs['Vector'])
    ramp = N.new('ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value = 0.35; ramp.inputs['From Max'].default_value = 0.7
    ramp.inputs['To Min'].default_value = 0.12; ramp.inputs['To Max'].default_value = 0.34
    if code.lower() in ('0x2301008', '0x2240c06', '0x2582418'):   # velvet curtains: no plastic shine
        ramp.inputs['To Min'].default_value = 0.95; ramp.inputs['To Max'].default_value = 1.0
        b.inputs['Specular IOR Level'].default_value = 0.05
    if code == '0':   # black jacket / hair: matte-ish, so the bright wall does not reflect as a white stripe
        ramp.inputs['To Min'].default_value = 0.70; ramp.inputs['To Max'].default_value = 0.85
        b.inputs['Specular IOR Level'].default_value = 0.25
    Lk.new(noise.outputs['Fac'], ramp.inputs['Value']); Lk.new(ramp.outputs['Result'], b.inputs['Roughness'])
    # slightly rounded moulded edges + micro surface relief
    bevel = N.new('ShaderNodeBevel'); bevel.inputs['Radius'].default_value = 0.22 * U; bevel.samples = 6
    FAST = os.environ.get('FAST')
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.035
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 4000.0
    Lk.new(tc.outputs['Object'], n2.inputs['Vector']); Lk.new(n2.outputs['Fac'], bump.inputs['Height'])
    if not FAST: Lk.new(bevel.outputs['Normal'], bump.inputs['Normal'])
    Lk.new(bump.outputs['Normal'], b.inputs['Normal'])
    if info['metal'] or info['pearl']:
        b.inputs['Metallic'].default_value = 0.85 if info['metal'] else 0.55
    else:
        # ABS plastic lets a little light through (most visible on yellow skin)
        b.inputs['Subsurface Weight'].default_value = 0.0 if FAST else 0.12
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.7, 0.4)
        b.inputs['Subsurface Scale'].default_value = 1.2 * U
    if info['alpha'] < 255:
        b.inputs['Transmission Weight'].default_value = 0.9; b.inputs['Roughness'].default_value = 0.05
    _mats[code] = m
    return m


# ------------------------------------------------------------------ part meshes (one per top-level part line), cached
_meshes = {}
def part_mesh(name, colour):
    key = (name.lower(), str(colour))
    if key in _meshes: return _meshes[key]
    tris_by_col = flatten(name, colour)
    verts, faces, mats, mat_index = [], [], [], {}
    for col, tris in tris_by_col.items():
        if col not in mat_index: mat_index[col] = len(mats); mats.append(plastic(col))
        for tr in tris:
            base = len(verts)
            for p in tr: verts.append(tuple(CONV @ p * U))
            faces.append((base, base + 1, base + 2, mat_index[col]))
    me = bpy.data.meshes.new(f'{name}_{colour}')
    me.from_pydata(verts, [], [f[:3] for f in faces])
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', [f[3] for f in faces])
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02 * U)
    # outward orientation check (signed volume)
    vol = sum(f.calc_area() * f.normal.dot(f.calc_center_median()) for f in bm.faces)
    if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    try:
        soft = any(k in name.lower() for k in ('40251', '85974', '68508', '3901', '21788', '25972', '3626', 'xhead'))
        me.set_sharp_from_angle(angle=math.radians(75 if soft else 38))
    except Exception:
        pass
    _meshes[key] = me
    return me


def to_b(p):
    return tuple(CONV @ np.asarray(p, float) * U)


# ------------------------------------------------------------------ scene
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.denoiser = 'OPENIMAGEDENOISE'
scene.cycles.max_bounces = 6; scene.cycles.diffuse_bounces = 3; scene.cycles.glossy_bounces = 3
if os.environ.get('FAST'):
    scene.cycles.max_bounces = 3; scene.cycles.diffuse_bounces = 2; scene.cycles.glossy_bounces = 2
    scene.cycles.use_adaptive_sampling = True; scene.cycles.adaptive_threshold = 0.05
    scene.render.use_persistent_data = True
scene.cycles.transmission_bounces = 4; scene.cycles.transparent_max_bounces = 4
scene.cycles.blur_glossy = 1.0
scene.render.resolution_x = int(job['w'] * SCALE); scene.render.resolution_y = int(job['h'] * SCALE)
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.render.image_settings.file_format = 'PNG'
scene.render.threads_mode = 'AUTO'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)

world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
bgnode = world.node_tree.nodes['Background']

cam_data = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_data)
scene.collection.objects.link(cam); scene.camera = cam
cam_data.sensor_fit = 'VERTICAL'; cam_data.sensor_height = 24.0; cam_data.sensor_width = 24.0 * job['w'] / job['h']
cam_data.clip_start = 2 * U; cam_data.clip_end = 8000 * U
cam_data.dof.use_dof = True

def hexrgb(h):
    h = h.lstrip('#'); return [srgb2lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)]

# lights
light_objs = []
for L in job.get('lights', []):
    shots = L.get('shots')
    if L['type'] == 'hemi':
        light_objs.append(('world', L, shots)); continue
    if L['type'] == 'point':
        ld = bpy.data.lights.new('p', 'POINT'); ld.shadow_soft_size = 25 * U
        ld.energy = L['intensity'] * 1.6e-6 * job.get('pointScale', 1.0)
    elif L['type'] in ('spot', 'dir'):
        ld = bpy.data.lights.new('s', 'SPOT'); ld.spot_size = min(math.pi * 0.95, 2 * (L.get('angle', 0.6) + 0.25))
        ld.spot_blend = L.get('penumbra', 0.8); ld.shadow_soft_size = 55 * U
        ld.energy = L['intensity'] * 0.012 * job.get('spotScale', 1.0)
    ld.color = hexrgb(L.get('color', '#ffffff'))
    ob = bpy.data.objects.new('L', ld); scene.collection.objects.link(ob)
    ob.location = to_b(L['pos'])
    if L['type'] in ('spot', 'dir'):
        d = np.array(to_b(L['target'])) - np.array(ob.location)
        ob.rotation_mode = 'QUATERNION'
        from mathutils import Vector
        ob.rotation_quaternion = Vector(d).to_track_quat('-Z', 'Y')
    light_objs.append((ob, L, shots))

# emissive backdrops (real light sources in Cycles)
emis = []; emis_fade = []; emis_pan = []
for E in job.get('emissive', []):
    if E.get('shape') == 'sphere':
        bpy.ops.mesh.primitive_uv_sphere_add(radius=E['size'][0] * U, location=to_b(E['pos']))
    else:
        sx, sy, sz = E['size']
        bpy.ops.mesh.primitive_cube_add(size=1, location=to_b(E['pos']))
        bpy.context.object.scale = (sx * U, sz * U, sy * U)
    ob = bpy.context.object
    m = bpy.data.materials.new('E'); m.use_nodes = True
    N = m.node_tree.nodes; N.remove(N['Principled BSDF'])
    em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*hexrgb(E['color']), 1)
    em.inputs['Strength'].default_value = E.get('intensity', 1.0) * job.get('emisScale', 1.0)
    m.node_tree.links.new(em.outputs['Emission'], N['Material Output'].inputs['Surface'])
    ob.data.materials.append(m)
    emis.append((ob, E.get('shots')))
    if E.get('pan'): emis_pan.append((ob, np.array(ob.location), E))
    if 'fade' in E or 'fadeColor' in E: emis_fade.append((ob, E))


_tex = {}
def tex_overlay(name):
    """photo-print overlay for torsos with a texture lifted from the reference (ldraw/tex/<part>.png)"""
    key = name.lower()
    if key in _tex: return _tex[key]
    path = os.path.join(LIB, 'tex', key.replace('.dat', '.png'))
    if not os.path.exists(path):
        _tex[key] = None; return None
    z = -10.06
    corners = [(-19.5, 0, z), (19.5, 0, z), (19.5, 32, z), (-19.5, 32, z)]
    me = bpy.data.meshes.new(key + '_tex')
    me.from_pydata([tuple(CONV @ np.array(c) * U) for c in corners], [], [(0, 3, 2, 1)])
    uv = me.uv_layers.new(name='UV')
    for li, vi in enumerate(me.loops):
        x, y, _ = corners[vi.vertex_index]
        uv.data[li].uv = ((x + 19.5) / 39.0, 1.0 - y / 32.0)
    m = bpy.data.materials.new(key + '_texmat'); m.use_nodes = True
    N = m.node_tree.nodes; Lk = m.node_tree.links; b = N['Principled BSDF']
    img = bpy.data.images.load(path); it = N.new('ShaderNodeTexImage'); it.image = img
    Lk.new(it.outputs['Color'], b.inputs['Base Color']); Lk.new(it.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.3; b.inputs['IOR'].default_value = 1.54
    me.materials.append(m)
    _tex[key] = me
    return me

model_root = None
def load_model(path):
    global model_root
    if model_root is not None:
        for o in list(model_root.objects): bpy.data.objects.remove(o, do_unlink=True)
    else:
        model_root = bpy.data.collections.new('model'); scene.collection.children.link(model_root)
    for raw in open(os.path.join(HERE, path), errors='ignore'):
        t = raw.split()
        if not t or t[0] != '1': continue
        v = list(map(float, t[2:14])); sub = ' '.join(t[14:])
        Ml = np.array([[v[3], v[4], v[5]], [v[6], v[7], v[8]], [v[9], v[10], v[11]]]); Tl = np.array(v[:3])
        me = part_mesh(sub, t[1])
        ob = bpy.data.objects.new(sub, me); model_root.objects.link(ob)
        Mb = CONV @ Ml @ CONV.T; Tb = CONV @ Tl * U
        ob.matrix_world = Matrix([[*Mb[0], Tb[0]], [*Mb[1], Tb[1]], [*Mb[2], Tb[2]], [0, 0, 0, 1]])
        tm = tex_overlay(sub)
        if tm is not None:
            o2 = bpy.data.objects.new(sub + '_tex', tm); model_root.objects.link(o2); o2.matrix_world = ob.matrix_world

frames = job['frames']
todo = only if only is not None else list(range(len(frames)))
for idx in todo:
    t0 = time.time()
    f = frames[idx]; shot = f.get('shot')
    load_model(f['ldr'])
    for ob, L, shots in light_objs:
        vis = (not shots) or (shot in shots)
        if ob == 'world':
            if vis:
                bgnode.inputs['Color'].default_value = (*hexrgb(L['sky']), 1)
                bgnode.inputs['Strength'].default_value = L['intensity'] * job.get('worldScale', 0.5)
        else:
            ob.hide_render = not vis
    for ob, shots in emis: ob.hide_render = not ((not shots) or (shot in shots))
    for ob, E in emis_fade:
        nd = ob.active_material.node_tree.nodes['Emission']
        if 'fade' in E:
            a, b_, i0, i1 = E['fade']; k = min(1.0, max(0.0, (f.get('n', idx) - a) / float(b_ - a))); k = k * k * (3 - 2 * k)
            nd.inputs['Strength'].default_value = (i0 + (i1 - i0) * k) * E.get('intensity', 1.0) * job.get('emisScale', 1.0)
        if 'fadeColor' in E:
            a, b_, c0, c1 = E['fadeColor']; k = min(1.0, max(0.0, (f.get('n', idx) - a) / float(b_ - a))); k = k * k * (3 - 2 * k)
            ca, cb = np.array(hexrgb(c0)), np.array(hexrgb(c1))
            nd.inputs['Color'].default_value = (*(ca + (cb - ca) * k), 1)
    # background that slides with the reference's camera pan (px of a 944x530 frame -> world x at its depth)
    fyp = (530 / 2) / math.tan(math.radians(f['cam'].get('fov', 40)) / 2)
    for ob, base, E in emis_pan:
        dz = E['pos'][2] - f['cam']['pos'][2]
        ob.location = (base[0] + f.get('bgpan', 0.0) * dz / fyp * U, base[1], base[2])
    # camera
    pos = np.array(to_b(f['cam']['pos'])); tgt = np.array(to_b(f['cam']['target']))
    from mathutils import Vector
    cam.location = pos
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = Vector(tgt - pos).to_track_quat('-Z', 'Y')
    fov = math.radians(f['cam'].get('fov', 40))
    cam_data.lens = 12.0 / math.tan(fov / 2)                      # sensor height 24 mm
    focus = f['dof']['focus'] * U
    cam_data.dof.focus_distance = focus
    # aperture: background blur diameter ~ coc_frac of the frame width (iPhone macro look)
    coc_frac = f['dof'].get('coc', job.get('cocFrac', 0.04))
    A = coc_frac * focus * cam_data.sensor_width / cam_data.lens    # aperture diameter (same units as focus, metres*mm/mm)
    cam_data.dof.aperture_fstop = max(0.5, (cam_data.lens / 1000.0) / max(A, 1e-6))
    scene.view_settings.exposure = math.log2(f.get('exposure', 1.0)) + job.get('ev', 0.0)
    scene.render.filepath = os.path.join(out_dir, f'c_{idx:04d}.png')
    bpy.ops.render.render(write_still=True)
    print(f'frame {idx} {time.time() - t0:.1f}s', flush=True)
