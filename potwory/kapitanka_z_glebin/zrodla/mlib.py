"""Helpers: procedural creature modelling, materials, studio lighting, rendering and glTF export (Blender bpy)."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = int(os.environ.get('SAMPLES', 96)); sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.film_transparent = False
    return sc

# ---------------------------------------------------------------- materials
def mat(name, color, rough=0.5, metal=0.0, sss=0.0, sss_col=None, emit=None, emit_str=0.0, alpha=1.0,
        noise_col=None, noise_scale=8.0, bump=0.0, transmission=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = sss_col or (1.0, 0.4, 0.25)
        b.inputs['Subsurface Scale'].default_value = 0.05
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = emit_str
    if transmission: b.inputs['Transmission Weight'].default_value = transmission
    if coat: b.inputs['Coat Weight'].default_value = coat
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
    if noise_col is not None or bump:
        tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = noise_scale; nz.inputs['Detail'].default_value = 8
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        if noise_col is not None:
            mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'
            ramp = N.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = 0.35; ramp.inputs['From Max'].default_value = 0.65
            L.new(nz.outputs['Fac'], ramp.inputs['Value']); L.new(ramp.outputs['Result'], mix.inputs['Factor'])
            mix.inputs['A'].default_value = (*color, 1); mix.inputs['B'].default_value = (*noise_col, 1)
            L.new(mix.outputs['Result'], b.inputs['Base Color'])
        if bump:
            bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
            n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = noise_scale * 6; n2.inputs['Detail'].default_value = 10
            L.new(tc.outputs['Object'], n2.inputs['Vector']); L.new(n2.outputs['Fac'], bp.inputs['Height'])
            L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def scales_mat(name, c1, c2, scale=40.0, rough=0.35, sss=0.1):
    """reptile scales: voronoi cells, dark seams, bumped"""
    m = mat(name, c1, rough=rough, sss=sss)
    N = m.node_tree.nodes; L = m.node_tree.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'
    vo.inputs['Scale'].default_value = scale; L.new(tc.outputs['Object'], vo.inputs['Vector'])
    ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[1].position = 0.12
    ramp.color_ramp.elements[0].color = (*c2, 1); ramp.color_ramp.elements[1].color = (*c1, 1)
    L.new(vo.outputs['Distance'], ramp.inputs['Fac']); L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.4
    L.new(vo.outputs['Distance'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def assign(ob, m):
    ob.data.materials.clear(); ob.data.materials.append(m); return ob

# ---------------------------------------------------------------- geometry
def link(ob):
    bpy.context.collection.objects.link(ob); return ob

def skin(name, verts, edges, radii, subsurf=2, root=0):
    """organic body from a stick skeleton: Skin modifier + subdivision, applied."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], edges, []); me.update()
    ob = link(bpy.data.objects.new(name, me))
    mod = ob.modifiers.new('skin', 'SKIN'); mod.use_smooth_shade = True
    sv = me.skin_vertices[0].data
    for i, r in enumerate(radii):
        sv[i].radius = r if isinstance(r, (tuple, list)) else (r, r)
    sv[root].use_root = True
    ob.modifiers.new('sub', 'SUBSURF').levels = subsurf
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    for md in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    ob.select_set(False)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def sphere(name, loc, scale, rot=(0, 0, 0), seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name; ob.scale = scale
    bpy.ops.object.shade_smooth(); return ob

def cone(name, loc, r1, r2, depth, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name; bpy.ops.object.shade_smooth(); return ob

def tube(name, pts, r0, r1=0.0, res=12, taper_pow=1.0):
    """curved tapering tube along points (hair strands, tentacles, snakes, horns) -> mesh"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 1.0; cu.bevel_resolution = 4; cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    n = len(pts)
    for i, p in enumerate(pts):
        t = i / max(1, n - 1); sp.points[i].co = (*p, 1); sp.points[i].radius = r0 + (r1 - r0) * (t ** taper_pow)
    sp.use_endpoint_u = True; sp.order_u = min(4, n)
    ob = link(bpy.data.objects.new(name, cu))
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.convert(target='MESH'); ob = bpy.context.object; ob.select_set(False)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
    ob = bpy.context.object; ob.name = name; return ob

def displace(ob, strength=0.02, scale=1.5, kind='CLOUDS'):
    tex = bpy.data.textures.new(ob.name + '_d', kind); tex.noise_scale = scale
    md = ob.modifiers.new('disp', 'DISPLACE'); md.texture = tex; md.strength = strength; md.mid_level = 0.5
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=md.name)
    return ob

def lowpoly(ob, ratio=0.08):
    md = ob.modifiers.new('dec', 'DECIMATE'); md.ratio = ratio
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier=md.name)
    for p in ob.data.polygons: p.use_smooth = False
    return ob

def outline(ob, thickness=0.012):
    """toon ink line: inverted hull"""
    m = bpy.data.materials.get('INK') or mat('INK', (0.02, 0.015, 0.02), rough=1.0)
    m.use_backface_culling = True
    ob.data.materials.append(m)
    md = ob.modifiers.new('ink', 'SOLIDIFY'); md.thickness = thickness; md.offset = 1.0
    md.use_flip_normals = True; md.material_offset = len(ob.data.materials) - 1
    return ob

# ---------------------------------------------------------------- stage
def stage(floor_col=(0.05, 0.05, 0.06), world=(0.02, 0.022, 0.03), key=260, rim_col=(0.5, 0.7, 1.0), rim=300,
          key_col=(1.0, 0.92, 0.82), fill=50, floor=True):
    sc = bpy.context.scene
    w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (*world, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0; sc.world = w
    if floor:
        bpy.ops.mesh.primitive_circle_add(vertices=64, radius=6, fill_type='NGON', location=(0, 0, 0))
        f = bpy.context.object; f.name = 'floor'; assign(f, mat('floor', floor_col, rough=0.6))
    def area(name, loc, energy, col, size):
        ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = col; ld.size = size
        ob = link(bpy.data.objects.new(name, ld)); ob.location = loc
        d = Vector((0, 0, 1.0)) - ob.location; ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return ob
    area('key', (2.6, -3.0, 3.6), key, key_col, 2.0)
    area('fill', (-3.2, -2.2, 1.8), fill, (0.75, 0.8, 1.0), 3.0)
    area('rim', (-1.5, 3.2, 3.0), rim, rim_col, 1.5)

def camera(loc, target, lens=50):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens
    ob = link(bpy.data.objects.new('cam', cd)); ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = ob; return ob

def render(path, w=1200, h=1500):
    sc = bpy.context.scene; sc.render.resolution_x = w; sc.render.resolution_y = h
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

def turnaround(path_prefix, target=(0, 0, 1.0), dist=5.2, height=1.3, lens=50, w=900, h=1200):
    """front, three-quarter, side, back"""
    out = []
    for name, ang in (('przod', 0), ('34', 35), ('bok', 90), ('tyl', 180)):
        a = math.radians(ang)
        camera((dist * math.sin(a), -dist * math.cos(a), height), target, lens)
        p = f'{path_prefix}_{name}.png'; render(p, w, h); out.append(p)
    return out

def export_glb(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_format='GLB')
