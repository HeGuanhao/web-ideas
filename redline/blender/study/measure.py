"""Import the untouched reference once and report the real Blender coordinates."""
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT / "models" / "redline-blockout.glb"))
bpy.context.view_layer.update()

def bounds(ob):
    pts = [o.matrix_world @ v.co for o in ob if o.type == 'MESH' for v in o.data.vertices]
    lo, hi = [Vector([f(v[i] for v in pts) for i in range(3)]) for f in (min, max)]
    return ' '.join(str(tuple(round(x*1000,2) for x in v)) for v in (lo, hi, hi-lo))

for o in bpy.context.scene.objects:
    if o.type == 'EMPTY':
        print(o.name, 'origin', tuple(round(x*1000,2) for x in o.matrix_world.translation), 'bounds mm', bounds(o.children_recursive))
    elif o.type == 'MESH':
        print('  ',o.name, [m.name for m in o.data.materials], bounds([o]))
print('head transform',bpy.data.objects['Head'].matrix_world)
