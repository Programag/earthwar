import sys, os, math; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build import *
import bpy
body, head = load_base(); bpy.data.objects.remove(body)
m = bpy.data.materials.new('g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1)
head.data.materials.clear(); head.data.materials.append(m)
for p in head.data.polygons: p.use_smooth = True
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.render.resolution_x = sc.render.resolution_y = 1024
w = bpy.data.worlds.new('w'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6; w.node_tree.nodes['Background'].inputs['Color'].default_value = (1, 1, 1, 1); sc.world = w
l = bpy.data.lights.new('s', 'SUN'); l.energy = 3; lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(30), 0, 0)   # light from above: creases cast shade
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 0.30; cam.data.shift_x = 0; 
sc.render.resolution_x = int(1024 * 0.26 / 0.30); sc.render.resolution_y = 1024
cam.location = (0, -2, 1.79); cam.rotation_euler = (math.radians(90), 0, 0)
sc.render.filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'head_ortho.png'); bpy.ops.render.render(write_still=True)
