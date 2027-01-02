"""Capture the approved B archive in its original bind coordinates.
Use from Blender in a fresh, background process. No writes to the source file.
"""
from pathlib import Path
import json
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
OUT=HERE.parent/'scratch'/'seat'/'bind'
OUT.mkdir(parents=True,exist_ok=True)
def read(elements,key,n=1,dtype='f'):
    buf=np.empty(len(elements)*n,dtype)
    elements.foreach_get(key,buf)
    return buf.reshape(-1,n) if n>1 else buf

def save():
    sc=bpy.context.scene
    assert 'relaxed hands' in sc.get('release',''), 'Open driver-v2-standing-b-hands.blend'
    entries=[]
    for col in sc.collection.children:
        g=int(col.name[:2])
        if g>12 or col.hide_render:continue
        for ob in col.all_objects:
            if ob.hide_render or ob.type not in {'MESH','CURVES'}:continue
            if ob.type=='CURVES' and g>=7 and ('Nap' in ob.name or 'filaments' in ob.name or 'seam' in ob.name):continue
            m=ob.data
            A=np.array(ob.matrix_world)
            v={}
            t=ob.type
            if t=='MESH':
                p=read(m.vertices,'co',3)
                # Capture the unsubdivided mesh and its actual face labels.
                tri=read(m.loop_triangles,'vertices',3,'i')
                face=read(m.loop_triangles,'polygon_index',1,'i')
                v['tri']=tri
                if len(m.materials)>1:v['mat']=read(m.polygons,'material_index',1,'i')[face]
                for key in ('Phalanges','Clay concentration','Pore weight','Sculpt region','Iris value','Sclera','T-zone','Lacrimal recess','Lip mask','Lid margin','Tear trough','Jaw shade','Malar plane'):
                    a=m.attributes.get(key)
                    if a and a.data_type in ('FLOAT','INT'):
                        v[key]=read(a.data,'value',1,'i' if a.data_type=='INT' else 'f')
                        if a.domain=='FACE':v[key]=v[key][face]
                        print(key,a.domain,len(v[key]),min(v[key]),max(v[key]))
                if m.uv_layers and g>=7:
                    ij=read(m.loop_triangles,'loops',3,'i')
                    v['uv']=read(m.uv_layers.active.uv,'vector',2)[ij]
                if len(ob.vertex_groups):
                    for group in ob.vertex_groups:
                        v['group_'+group.name]=np.fromiter((next((w.weight for w in vt.groups if w.group==group.index),0.) for vt in m.vertices),dtype='f')
            else:
                p=read(m.attributes['position'].data,'vector',3)
                v['r']=read(m.attributes['radius'].data,'value')*(1000*np.linalg.norm(A[:3,0]))
                v['offset']=read(m.curve_offset_data,'value',1,'i')
                if 'Reflectance' in m.attributes:v['light']=read(m.attributes['Reflectance'].data,'value')
            # Internal pose coordinates: character left, forward, down, mm.
            v['p']=((p@A[:3,:3].T+A[:3,3])*[1000,-1000,-1000]).astype('f')
            key='%03d'%len(entries)
            np.savez(OUT/(key+'.npz'),**v)
            entries.append(dict(key=key,name=ob.name,group=g,kind=t,materials=[m.name for m in m.materials if m]))
    (OUT/'index.json').write_text(json.dumps(entries,ensure_ascii=False,indent=1),'utf8')
    print('SCANNED',len(entries))
save()
