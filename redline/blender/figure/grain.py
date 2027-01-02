"""Unfold each sewn cloth panel in its final fitted pose, in millimetres.

A local/global rigid fit makes the two yarn directions approximately
orthonormal on the *surface*. Texture space is independent of the number
of rings or their spacing. A cut only splits UVs, never garment vertices.
"""
import sys, os
from pathlib import Path
import numpy as np

LIBS=Path(__file__).resolve().parents[1]/'scratch'/'figure'/'pydeps'
if LIBS.is_dir():
    sys.path.insert(0,str(LIBS))
from scipy import sparse
from scipy.sparse.linalg import splu

def length(a):
    return np.linalg.norm(a,axis=-1)

def derivatives(p,mask):
    n,m=p.shape[:2]
    v=np.arange(n*m).reshape(n,m)[:-1,:-1].ravel()
    if mask is not None:v=v[mask.ravel()]
    tri=(v[:,None,None]+[[0,1,m+1],[0,m+1,m]]).reshape(-1,3)
    q=p.reshape(-1,3)[tri]
    b=q[:,1]-q[:,0]
    c=q[:,2]-q[:,0]
    # Work in a separate orthonormal coordinate frame on every triangle.
    edge=np.maximum(1.e-6,length(b))
    area2=np.maximum(1.e-8,length(np.cross(b,c)))
    t=np.sum(b*c,axis=-1)/edge
    dx=[-1.,1.,0.]/edge[:,None]
    dy=([-1.,0.,1.]-dx*t[:,None])*(edge/area2)[:,None]
    def mat(a):
        return sparse.csr_matrix((a.ravel(),tri.ravel(),3*np.arange(len(tri)+1)),
                                 shape=(len(tri),n*m))
    return mat(dx),mat(dy),area2*.5

def flat(p,label,old=None,grain=.5,iterations=21,mask=None):
    """Free boundary, one positional pin for translation. Let the upper
    edges and side darts take their true curved shape on the cutting table.
    """
    n,m=p.shape[:2]
    mid=int(round(grain*(m-1)))
    origin=(n//2)*m+mid
    dx,dy,area=derivatives(p.astype(float),mask)
    ax=dx.T.multiply(area[None,:]).tocsr()
    ay=dy.T.multiply(area[None,:]).tocsr()
    system=(ax@dx+ay@dy).tocsc()
    if mask is not None:
        unused=system.diagonal()==0.
        assert not unused[origin]
        system+=sparse.diags(unused.astype(float),format='csc')
    system[origin,origin]+=1.
    solve=splu(system).solve
    def measure(uv):
        a,b=(dx@uv).T
        c,d=(dy@uv).T
        plus=np.hypot(a+d,b-c)*.5
        minus=np.hypot(a-d,b+c)*.5
        err=abs(plus-1.)+minus
        idx=err.argsort()
        quantiles=err[idx[np.searchsorted(area[idx].cumsum(),np.array([.5,.95,.99])*area.sum())]]
        bad=area[plus<=minus].sum()/area.sum()
        return tuple(float(100*x) for x in (*quantiles,bad))

    u=np.c_[np.zeros(n),length(np.diff(p,axis=1)).cumsum(axis=1)]
    u-=u[:,mid:mid+1]
    v=np.r_[0.,length(np.diff(p[:,mid],axis=0)).cumsum()]
    uv=np.stack([u,np.broadcast_to(v[:,None],u.shape)],axis=-1).reshape(-1,2)
    uv-=uv[origin]
    if old is None:old=uv
    before=measure(old.reshape(-1,2))
    for _ in range(iterations):
        a,b=(dx@uv).T
        c,d=(dy@uv).T
        cs=a+d
        sn=b-c
        r=1./np.maximum(1.e-10,np.hypot(cs,sn))
        x,y=cs*r,sn*r
        uv=solve(ax@np.stack([x,y],1)+ay@np.stack([-y,x],1))
    after=measure(uv)
    report=' p50/95/99=%.2f/%.2f/%.2f%% flip=%.5f%%'
    print('GRAIN',label,report%before,'->',report%after,flush=True)
    # Put the dominant direction on the warp. For a bodice this is the
    # centre seam. On a leg or sleeve it is the long centre crease.
    uv=uv.reshape(n,m,2)
    low,high=max(0,int(n*.15)),min(n-1,int(n*.9))
    du,dv=uv[high,mid]-uv[low,mid]
    uv-=uv[0,mid]
    uv=uv@np.array([[dv,du],[-du,dv]])/np.hypot(du,dv)
    return uv

def grid_mesh(ob,position):
    """Map the finally shaped Blender loop order back onto flat panels."""
    mesh=ob.data
    layer=mesh.uv_layers.active
    if not layer:return
    name=ob.name
    wrap=False
    grain=.5
    if name.startswith('Front   /   jersey'):width=92;grain=0.
    elif name.startswith('Back   /   jersey'):width=92;grain=1.
    elif name.startswith('Sleeve   /   set-in'):width=112;wrap=True
    elif name.startswith('Sleeve   /   racing line'):width=9
    elif name.startswith('Slash pocket   /   knitted welt'):width=13
    else:return
    p=(position*1000.).astype(float).reshape(-1,width,3)
    count=len(mesh.loops)
    v=np.empty(count,dtype='i')
    mesh.loops.foreach_get('vertex_index',v)
    old=np.empty((count,2),dtype='f')
    layer.data.foreach_get('uv',old.ravel())
    if wrap:
        start=width//2
        p=p[:,(np.arange(width+1)+start)%width]
        j=(v%width-start)%width
        cols=j.reshape(-1,4)
        cols[(cols.max(1)[:,None]==width-1)&(cols==0)]=width
        v=(v//width)*(width+1)+j
    base=np.zeros(p.shape[:2]+(2,))
    base.reshape(-1,2)[v]=old*([178.,-185.] if wrap else [180.,-180.])
    if wrap and 'grain_seam' in ob:
        # Cut a second panel seam underneath the dorsal tape. The exact
        # edge shifts by one column at a time as the tape tracks the arm.
        split=(np.array(ob['grain_seam'])-start)%width
        assert len(split)==p.shape[0]-1 and np.max(abs(np.diff(split)))<=1
        strip=np.arange(width)[None,:]<split[:,None]
        faces=v.reshape(-1,4)
        a=(faces//(width+1)).min(axis=1)
        b=(faces%(width+1)).min(axis=1)
        loops=np.empty((count,2))
        for mask,mid,suffix in [(strip,.25,' inner'),(~strip,.75,' outer')]:
            panel=flat(p,name+suffix,base,mid,mask=mask).reshape(-1,2)
            selected=np.repeat(mask[a,b],4)
            loops[selected]=panel[v[selected]]
    else:loops=flat(p,name,base,grain).reshape(-1,2)[v]
    layer.data.foreach_set('uv',(loops/[180.,-180.]).astype('f').ravel())
    layer.name='Relaxed grain  /  180 mm'
    mesh.update()
