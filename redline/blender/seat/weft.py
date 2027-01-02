"""Relax the garment UVs on the seated pattern without sliding knit detail.

Each panel keeps the warp direction from the standing sample. Split only
at its original UV boundaries. Local 2D polar factors determine the ideal
unstrained edge vectors on each triangle. A sparse Poisson solve integrates
the field to a single UV value for both sides of each interior edge.
"""
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu
from pose import load,posed,entries,OUT

def norm(x):return np.linalg.norm(x,axis=-1)
def dot(a,b):return np.sum(a*b,axis=-1)
def cross(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]

def relax(p,t,corner,scale):
    key=np.column_stack((t.ravel(),np.rint(1.e5*corner.reshape(-1,2))))
    _,index,ids=np.unique(key,axis=0,return_index=True,return_inverse=True)
    ids=ids.reshape(-1,3)
    start=corner.reshape(-1,2)[index].astype(float)*scale
    u=start.copy()
    a,b,c=np.moveaxis(p[t],1,0)
    v=b-a;w=c-a
    dx=np.maximum(norm(v),1.e-5)
    x=dot(v,w)/dx
    area=norm(np.cross(v,w))
    y=area/dx
    st,tu=corner[:,1]-corner[:,0],corner[:,2]-corner[:,0]
    y*=np.where(cross(st,tu)<0.,-1.,1.)
    # Unroll the triangle into its own tangent plane.
    zero=np.zeros_like(dx)
    e0=np.column_stack([dx,zero]);e2=-np.column_stack([x,y])
    e1=-e0-e2
    sides=np.stack([e0,e1,e2],axis=1)
    nextid=np.roll(ids,-1,axis=1)
    i,j=ids.ravel(),nextid.ravel()
    n=len(u)
    weight=np.clip(area[:,None]/np.maximum(.015,norm(sides)**2),.05,8.)
    w=weight.reshape(-1,1)
    W=coo_matrix((w[:,0],(i,j)),shape=(n,n)).tocsr();W=W+W.T
    pin=np.bincount(i,np.repeat(area/6.,3),minlength=n)*.00061+1.e-7
    lu=splu((diags(pin+W.sum(axis=1).A1)-W).tocsc(),permc_spec='MMD_AT_PLUS_A')
    for _ in range(6):
        q=u[nextid]-u[ids]
        h=(weight*dot(sides,q)).sum(1)
        g=(weight*(sides[:,:,0]*q[:,:,1]-sides[:,:,1]*q[:,:,0])).sum(1)
        mag=np.maximum(np.hypot(h,g),1.e-10)
        r=np.stack((h,-g,g,h),axis=-1).reshape(-1,2,2)/mag[:,None,None]
        diff=(sides@r.transpose(0,2,1)).reshape(-1,2)*w
        rhs=pin[:,None]*start
        for a in range(2):rhs[:,a]+=np.bincount(j,diff[:,a],n)-np.bincount(i,diff[:,a],n)
        u=lu.solve(rhs)
    def stretch(uv):
        length=norm(sides).ravel()
        return np.percentile((norm(uv[i]-uv[j])/np.maximum(length,.001))[length>.35],[5,50,95]).round(3)
    print('UV',stretch(start),stretch(u))
    return (u[ids]/scale).astype('f')

def bake(all):
    for e in all:
        if e['kind']!='MESH' or e['group']!=8:continue
        shell='sewn jacket' in e['name']
        if not shell and 'racing line' not in e['name']:continue
        v=load(e);q=posed(e)
        uv=relax(q,v['tri'],v['uv'],146. if shell else 143.)
        assert np.isfinite(uv).all()
        np.save(OUT/(e['key']+'.uv.npy'),uv)

if __name__=='__main__':bake(entries())
