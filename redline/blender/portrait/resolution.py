"""Extract a coarse and a selective close-up skin from the finished sculpture.

The original Catmull-Clark face hierarchy survives the sculpt and the fitted
eyelids. Recover the hierarchy by ancestry, never a spatial weld across the
lips. Read *positions and normals* from the approved limit surface in metres.
This requires the REDLINE II portrait master, not a generic decimated file.
"""
import bpy
import numpy as np
from pathlib import Path
from forms import mesh,hair_curves
from studio import flat
from inspect_mesh import check
from mathutils.bvhtree import BVHTree
from mathutils import Vector

HERE=Path(__file__).resolve().parent
def read(data,attr,dim,dtype='f'):
    a=np.empty((len(data),dim),dtype)
    data.foreach_get(attr,a.ravel())
    return a
def read_skin(ob):
    bpy.context.view_layer.update()
    m=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    p=read(m.vertices,'co',3)
    n=read(m.vertices,'normal',3)
    f=read(m.loops,'vertex_index',1,'i').reshape(-1,4)
    uv=read(m.uv_layers.active.data,'uv',2).reshape(-1,4,2)
    attrs={a.name:read(a.data,'value',1)[:,0] for a in m.attributes
            if a.domain=='POINT' and a.data_type=='FLOAT'}
    return p,n,f,uv,attrs

def ancestry(f,uv):
    i=np.arange(4)
    levels=[]
    for _ in range(3):
        t=f.reshape(-1,4,4)
        corners=t[:,i,i]
        mids=t[:,i,(i+1)%4]
        centres=t[:,0,2]
        assert (t[:,i,(i+2)%4]==centres[:,None]).all()
        assert (t[:,(i+1)%4,i]==mids).all()
        q=uv.reshape(-1,4,4,2)
        f,uv=corners,q[:,i,i]
        levels.append((f,mids,centres,uv,q[:,i,(i+1)%4],q[:,0,2]))
    with np.load(HERE/'foundation.npz') as original:
        assert (levels[-1][0]==original['f']).all(),'Base cage order changed'
    return levels[::-1]

def features(p,n,level):
    f,mid,c,*_=level
    # Distance in mm from a coarse chord to the tangent plane where it
    # crosses the sculpt, including saddles at the inner canthus.
    x,d,z=(p[c]*[1000,-1000,1000]).T
    a=np.abs(x)
    b=p[f]
    edge=(b+np.roll(b,-1,axis=1))*.5-p[mid]
    centre=b.mean(axis=1)-p[c]
    E=np.abs((edge*n[mid]).sum(2)).max(1)
    F=np.abs((centre*n[c]).sum(1))
    err=np.maximum(E,F)*1000.
    # Raise density over the facial silhouette, with additional protection
    # for the eyelid margin, vermilion, nostrils, nose saddle and the ear.
    face=(d>26)&(z>-128)&(z<57)
    gaze=(d>72)&(a>8)&(a<56)&(np.abs(z)<14)
    nose=(d>85)&(a<20)&(z>-54)&(z<18)
    lip=(d>84)&(a<32)&(np.abs(z+65)<16)
    chin=(d>54)&(a<52)&(z<-78)&(z>-121)
    # Only refine the pinna, not the full skull under the hair.
    ear=(a>65)&(d>-42)&(d<17)&(z>-48)&(z<24)
    target=np.where(face,.144,.34)
    target[ear]=.126
    target[chin]=.083
    target[nose|lip]=.061
    target[gaze]=.033
    return err/target

def topology(dataset,detail):
    p,n,f,uv,attrs=dataset
    levels=ancestry(f,uv)
    if detail=='cage':
        faces,m,center,coords,_,_=levels[0]
        return faces.tolist(),coords.reshape(-1,2)
    # Balance adjacent quads. A partial edge receives the *same* midpoint
    # on both sides and an ordered fan, so no T-junctions are introduced.
    used=np.zeros(len(p),bool)
    used[levels[0][0]]=True
    mid_faces=levels[1][0]
    priority=features(p,n,levels[0])
    k={'hero':.68,'near':1.,'middle':2.35}[detail]
    split=priority>k
    used[levels[0][1][split]]=True
    used[levels[0][2][split]]=True
    faces=[];tex=[]
    def add(a,b):
        faces.append(a)
        tex.extend(b)
    for level,draw in [(levels[0],~split),(levels[1],np.repeat(split,4))]:
        f,m,center,tc,tm,t0=level
        for j in np.flatnonzero(draw):
            extra=used[m[j]]
            if not extra.any():
                add(f[j].tolist(),tc[j])
                continue
            ring=[];coords=[]
            for v in range(4):
                ring.append(f[j,v]);coords.append(tc[j,v])
                if extra[v]:
                    ring.append(m[j,v]);coords.append(tm[j,v])
            for v in range(len(ring)):
                add([ring[v-1],ring[v],center[j]],[coords[v-1],coords[v],t0[j]])
    return faces,np.asarray(tex)

def surface(col,dataset,detail,mat,custom=True):
    p,n,_,_,attrs=dataset
    f,uv=topology(dataset,detail)
    lengths=np.array(list(map(len,f)))
    k,ids=np.unique(np.concatenate(f),return_inverse=True)
    if detail=='cage':
        polys=ids.reshape(-1,4).tolist()
    else:
        polys=[a.tolist() for a in np.split(ids,np.cumsum(lengths)[:-1])]
    ob=mesh('Skin  /  '+detail,col,p[k]*[1000,-1000,1000],polys,mat,sub=0,uv=uv,orient=False)
    m=ob.data
    for label,values in attrs.items():
        att=m.attributes.new(label,'FLOAT','POINT')
        att.data.foreach_set('value',values[k].astype('f'))
    if custom:m.normals_split_custom_set_from_vertices(n[k].tolist())
    m.update()
    ob['source vertex count']=len(p)
    ob['triangles']=len(m.loop_triangles)
    ob['vertices']=len(k)
    ob['source normals']=bool(custom)
    return ob,k

def inspect(ob,p):
    # One-way point-to-surface distance at every original evaluated vertex.
    # Percentiles are vertex-weighted, not area-weighted or pixel distances.
    import bmesh
    if check(ob):raise ValueError('Intersecting skin '+ob.name)
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='FIXED')
    bm.free()
    m=ob.data
    idx=read(m.loop_triangles,'vertices',3,'i')
    q=read(m.vertices,'co',3)
    tree=BVHTree.FromPolygons(q.tolist(),idx.tolist(),all_triangles=True)
    assert not any(i!=j and not set(idx[i])&set(idx[j]) for i,j in tree.overlap(tree))
    e=np.fromiter((tree.find_nearest(Vector(v))[3] for v in p),float,len(p))*1000
    x,d,z=(p*[1000.,-1000.,1000.]).T
    a=np.abs(x)
    masks={'all':e>=0,'face':(d>35)&(z>-124)&(z<54),
        'eyes':(a>8)&(a<56)&(d>72)&(np.abs(z)<14),
        'lips':(a<33)&(d>83)&(np.abs(z+66)<15),
        'nose':(a<20)&(d>85)&(z>-53)&(z<16),
        'jaw':(d>43)&(z<-81)&(z>-121)}
    report={k:ob[k] for k in ['vertices','triangles','source vertex count','source normals']}
    report['name']=ob.name
    report['samples']={}
    for label,mask in masks.items():
        vals=e[mask]
        report['samples'][label]={'count':len(vals),'mm':np.percentile(vals,[50,95,99,100]).round(6).tolist()}
    print('SURVEY',report,flush=True)
    return report

def wire(col,ob,r=.061):
    m=ob.data
    pts=read(m.vertices,'co',3)*[1000.,-1000.,1000.]
    edges=read(m.edges,'vertices',2,'i')
    mat=flat('Topology   /   graphite',.016,.65,.15)
    path=pts[edges]
    link=hair_curves('Actual edges   /   '+ob.name,col,[path],[np.full(path.shape[:2],r)],mat)
    link.visible_shadow=False
    link.data.set_types(type='POLY')
    link['edge count']=len(edges)
    return link
