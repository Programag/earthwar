"""Monster woman on a CC-BY anime base body (Free_Stylized_Female_Anime_Base_Body by Den_Setya, Sketchfab).
Stages: pose (arms down), tight outfit made from the body surface, mermaid skirt lofted around the legs."""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))

def load_base():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HERE, 'base/base.glb'))
    for o in list(bpy.data.objects):
        if o.name.startswith('Low Poly'): bpy.data.objects.remove(o, do_unlink=True)
    body = bpy.data.objects['High Poly_Material.001_0']; head = bpy.data.objects['High Poly_Material.002_0']
    for o in (body, head):        # bake transforms so vertex coords are world coords
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for o in list(bpy.data.objects):
        if o.type == 'EMPTY': bpy.data.objects.remove(o, do_unlink=True)
    body.name = 'cialo'; head.name = 'glowa'
    return body, head

def get_co(ob):
    a = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)
def set_co(ob, co):
    ob.data.vertices.foreach_set('co', co.ravel()); ob.data.update()

SH = (0.155, 1.43)    # shoulder pivot (x, z)
def pose_arms(co, angle=68.0, sh=None, zmin=None):
    """T-pose -> arms down: rotate about the shoulder (around the Y axis) with a smooth weight from the armpit"""
    out = co.copy(); shx, shz = sh if sh else SH; zmin = zmin if zmin is not None else shz - 0.21
    for s in (1, -1):
        ax = s * co[:, 0]
        w = np.clip((ax - (shx - 0.045)) / 0.10, 0, 1); w = w * w * (3 - 2 * w)
        w *= np.clip((co[:, 2] - zmin) / 0.10, 0, 1)          # only at arm height (keeps the waist / hips)
        a = np.radians(angle) * w * s
        px, pz = s * shx, shz
        dx, dz = co[:, 0] - px, co[:, 2] - pz
        nx = px + dx * np.cos(a) + dz * np.sin(a)
        nz = pz - dx * np.sin(a) + dz * np.cos(a)
        sel = w > 0
        out[sel, 0] = nx[sel]; out[sel, 2] = nz[sel]
    return out

def thicken(co, kw=1.06, kd=1.25):
    """proportions measured on the reference: hips and thighs deeper (~1.25x) and a little wider.
    Smooth falloff around hip/thigh height; the bust is left as it is."""
    out = co.copy(); z = co[:, 2]
    w = np.exp(-((z - 0.93) / 0.21) ** 2) * (np.abs(co[:, 0]) < 0.32)
    yc = -0.035
    out[:, 0] = co[:, 0] * (1 + (kw - 1) * w)
    out[:, 1] = yc + (co[:, 1] - yc) * (1 + (kd - 1) * w)
    return out

def bust(co, k=1.2):
    """chest depth to the reference's proportion (~1.2x protrusion in front of the chest wall)"""
    out = co.copy(); y0 = -0.10
    for sx in (1, -1):
        d2 = (co[:, 0] - 0.073 * sx) ** 2 + (co[:, 2] - 1.43) ** 2
        w = np.exp(-d2 / (2 * 0.05 ** 2)) * (co[:, 1] < y0) * (co[:, 0] * sx > -0.01)
        out[:, 1] = np.where(w > 0, y0 + (out[:, 1] - y0) * (1 + (k - 1) * w), out[:, 1])
    return out

HEAD_PIVOT = np.array([0.0, -0.02, 1.62]); HEAD_S = 1.3
def bighead(co):
    """anime proportions: head ~1.3x (the reference's head+neck is ~28% of the height)"""
    return HEAD_PIVOT + (co - HEAD_PIVOT) * HEAD_S

if __name__ == '__main__':
    body, head = load_base()
    co = get_co(body)
    print('arm-height verts', ((np.abs(co[:, 0]) > 0.3) & (co[:, 2] > 1.3)).sum(), 'z range', co[:, 2].min(), co[:, 2].max())
    co2 = pose_arms(thicken(co)); set_co(body, co2)
    # gray preview
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 12
    w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w
    ld = bpy.data.lights.new('k', 'SUN'); ld.energy = 3; o = bpy.data.objects.new('k', ld); sc.collection.objects.link(o); o.rotation_euler = (0.8, 0.2, 0.5)
    cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (1.2, -4.0, 1.0); cam.rotation_euler = (Vector((0, 0, 0.98)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.lens = 50
    sc.render.resolution_x = 360; sc.render.resolution_y = 600
    sc.render.filepath = os.path.join(HERE, 'pose_test.png'); bpy.ops.render.render(write_still=True)
