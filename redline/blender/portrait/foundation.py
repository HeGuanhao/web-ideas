"""Extract the animation-topology head only from Blender Studio's CC0 bundle.
Run with -- /path/to/human_base_meshes_bundle.blend. No source scripts run.
The small .npz keeps just numeric data, ready to reshape inside Blender.
"""
import sys
import bpy, numpy as np
from pathlib import Path

def extract(path):
    with bpy.data.libraries.load(str(path)) as (pool,task):
        task.collections=['Head (Animation) - Realistic']
    bpy.context.scene.collection.children.link(task.collections[0])
    bpy.context.view_layer.update()
    o=bpy.data.objects['GEO-head_animation_realistic']
    model=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=model.data
    assert len(m.vertices)==12950 and len(o.data.vertices)==3242
    v=np.array([o.matrix_world@q.co for q in m.vertices])*[1000.,-1000.,1000.]-[1462.572,40.,766.69]
    f=np.array([list(p.vertices) for p in m.polygons],dtype=np.int32)
    uv=np.array([u.uv for u in m.uv_layers.active.data],dtype=np.float32)
    groups=np.array([q.value for q in m.attributes['.sculpt_face_set'].data],dtype=np.int16)
    np.savez_compressed(Path(__file__).with_name('foundation.npz'),v=v.astype(np.float32),f=f,uv=uv,groups=groups)
    print(v.shape,f.shape,uv.shape,groups.shape)

if __name__=='__main__': extract(Path(sys.argv[-1]))
