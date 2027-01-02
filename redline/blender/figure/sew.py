"""Combine the shaped and unwrapped jersey pieces at their stitch lines.
Shared positions keep the shoulder closed under subdivision while the UV
corners still belong to their individual paper patterns. Per-side meshes
allow the other sleeve to be hidden in hand detail studies.
"""
import bpy
import numpy as np
from jacket import A,B,MT
from pattern import side,length

def arrays(m,start):
    p=np.empty((len(m.vertices),3),'f')
    q=np.empty((len(m.loops),2),'f')
    f=np.empty(len(m.loops),'i')
    assert len(f)==4*len(m.polygons)
    m.vertices.foreach_get('co',p.ravel())
    m.loops.foreach_get('vertex_index',f)
    m.uv_layers.active.data.foreach_get('uv',q.ravel())
    return p,q,f.reshape(-1,4)+start

def half(col,s):
    names=('Front   /   jersey','Back   /   jersey','Sleeve   /   set-in')
    parts=[bpy.data.objects[name+side(s)] for name in names]
    group=[]
    count=0
    for ob in parts:
        group.append(arrays(ob.data,count))
        count+=len(ob.data.vertices)
    v,q,f=[np.vstack(k) for k in zip(*group)]
    mapid=np.arange(count)
    n=len(group[0][0])
    front=mapid[:n].reshape(-1,MT).copy()
    back=mapid[n:2*n].reshape(-1,MT).copy()
    arm=mapid[2*n:].reshape(-1,2*B).copy()
    distances=[]
    def stitch(left,right):
        gap=length(v[left]-v[right])*1000.
        distances.append(gap.max())
        if max(gap)>.05:raise ValueError('Open panel '+str((gap.max(),np.argmax(gap))))
        mapid[right]=mapid[left]
    stitch(front[:A+1,-1],back[:A+1,0])
    stitch(front[A+B:,-1],back[A+B:,0])
    loop=np.r_[front[A:A+B,-1],back[A+B:A:-1,0]]
    stitch(loop,arm[0])
    unique,idx=np.unique(mapid,return_inverse=True)
    name='Shell   /   sewn jacket'+side(s)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v[unique].tolist(),[],idx[f].tolist())
    if mesh.validate():raise ValueError('Check jacket joint topology')
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    mesh.materials.append(parts[0].data.materials[0])
    layer=mesh.uv_layers.new(name='Relaxed grain  /  180 mm')
    layer.data.foreach_set('uv',q.ravel())
    obj=bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    for label,indices in [('Front',front),('Back',back),('Sleeve',arm),('Armscye',loop)]:
        obj.vertex_groups.new(name=label).add(idx[indices].ravel().tolist(),1.,'REPLACE')
    # Mark the actual UV cuts, including the curved one under the tape.
    corners=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('edge_index',corners)
    ids=np.argsort(corners)
    a,b=ids[:-1],ids[1:]
    same=corners[a]==corners[b]
    a,b=a[same],b[same]
    vb=b//4*4+(b+1)%4
    va=a//4*4+(a+1)%4
    if not np.array_equal(idx[f].ravel()[a],idx[f].ravel()[vb]):
        raise ValueError('One panel has reversed winding at a join')
    cuts=np.zeros(len(mesh.edges),bool)
    cuts[corners[a]]=(length(q[a]-q[vb])+length(q[va]-q[b]))>1.e-6
    mesh.edges.foreach_set('use_seam',cuts)
    sub=obj.modifiers.new('Whole garment • Catmull-Clark','SUBSURF')
    sub.render_levels=sub.levels=1
    sub.uv_smooth='PRESERVE_BOUNDARIES'
    thick=obj.modifiers.new('Knit thickness','SOLIDIFY')
    thick.thickness=.0018
    thick.offset=-1.
    bpy.context.view_layer.update()
    obj['largest seam error mm']=float(max(distances))
    print('SEWN',name,len(mesh.vertices),'vertices',round(float(max(distances)),6),'mm',flush=True)
    for part in parts:
        original=part.data
        bpy.data.objects.remove(part,do_unlink=True)
        if not original.users:bpy.data.meshes.remove(original)
    return obj

def finish(sc):
    col=bpy.data.collections['08.1   /   Knit panels']
    for s in [1,-1]:half(col,s)
    bpy.context.view_layer.update()
    sc['sewn shell']=True
