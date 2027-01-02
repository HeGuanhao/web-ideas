"""Extract only the positive-X hand and wrist of Blender Studio's CC0
Human Base Meshes 1.4.1. No need to load the source after extraction.
Usage: Blender -b -P extract_hand.py -- /absolute/path/to/human_base_meshes_bundle.blend
"""
from pathlib import Path
import sys
import numpy as np
import bpy

def read(file):
    with bpy.data.libraries.load(str(file)) as (src,dst):
        dst.collections=['Body Male - Realistic']
    shell=dst.collections[0]
    bpy.context.scene.collection.children.link(shell)
    bpy.context.view_layer.update()
    palm=next(o for o in shell.all_objects if o.name=='GEO-body_male_realistic')
    m=palm.data
    p=np.array([palm.matrix_world@v.co for v in m.vertices])*[1000.,-1000.,1000.]
    p[:,0]-=.5*(max(p[:,0])+min(p[:,0]))
    # The raw retopology includes crease loops and numbered phalanges.
    faces=[];uv=[];idn=[]
    for polygon,part in zip(m.polygons,m.attributes['.sculpt_face_set'].data):
        verts=polygon.vertices[:]
        if np.min(p[list(verts),0])<303 or np.max(p[list(verts),2])>948:continue
        faces.append(verts)
        idn.append(part.value)
        uv.extend([list(m.uv_layers.active.data[j].uv) for j in polygon.loop_indices])
    indices=sorted(set(i for r in faces for i in r))
    lookup={a:i for i,a in enumerate(indices)}
    loops=np.array([lookup[v] for r in faces for v in r],dtype=np.int32)
    sizes=np.array(list(map(len,faces)),dtype='i')
    np.savez_compressed(Path(__file__).with_name('hand.npz'),p=p[indices].astype('f'),loops=loops,
                        uv=np.array(uv,'f'),sizes=sizes,labels=np.array(idn,dtype='i'))
    print('Wrist',len(indices),'verts,',len(sizes),'faces, groups',np.unique(idn),
          'corners',min(sizes),max(sizes))
if __name__=='__main__':read(Path(sys.argv[-1]))
