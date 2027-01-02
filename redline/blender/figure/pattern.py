"""Metric pattern pieces for the standing driver. Units in this folder
are mm in x (wearer's left), d (front), h (below the eye line).
The Blender frame is right handed, with the face towards -Y and Z up.
"""
import bpy
import numpy as np
from math import pi
from cranium import G,H,spline
from forms import mesh,grid_faces,norm,hermite,hair_curves,uvball,PALETTE
from studio import collection
import os

FINE=int(os.getenv('WEAVE','1'))
DRAFT=not FINE
W=np.array([1.,1.,-1.])
TO=np.array([.001,-.001,-.001])
def xyz(x,d,h):
    return np.stack(np.broadcast_arrays(x,d,h),axis=-1)
def mirror(p,s):
    return p*np.array([s,1.,1.])
def side(s):
    return '.L' if s>0 else '.R'
def smooth(v):
    return np.sign(v)*np.abs(v)
def e(v,power):
    return np.sign(v)*np.abs(v)**power
def length(v):
    return np.linalg.norm(v,axis=-1)
def lens(p):
    return np.r_[0.,np.cumsum(length(np.diff(p,axis=0)))]
def at(p,s):
    """Even arc-length interpolation in mm."""
    d=lens(p)
    return np.stack([np.interp(s,d,c) for c in p.T],axis=-1)
def sample(table,t):
    a=np.asarray(table,dtype=float)
    return np.stack([spline(t,a[:,[0,j]]) for j in range(1,a.shape[1])],axis=-1)
def ease(p):
    return H(p,0.,1.)
def unit(v):
    a=np.asarray(v,dtype=float)
    return a/np.maximum(1.e-9,length(a)[...,None])
def sq(v):
    return np.sum(v*v,axis=-1)
def curve(a,b,c,d,t):
    t=np.asarray(t)[...,None]
    return (1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d
def normals(p,wrap=True):
    du=np.roll(p,-1,axis=1)-np.roll(p,1,axis=1) if wrap else np.gradient(p,axis=1)
    return unit(np.cross(du,np.gradient(p,axis=0)))
def lerp(a,b,u):return a+(b-a)*np.asarray(u)[...,None]
def xy_sample(p,row,col,wrap=True):
    # Cubic in both parameters so the stitching sits on the subdivided panel.
    r,t=np.broadcast_arrays(row,col)
    n,m=p.shape[:2]
    i=np.floor(r).astype('i');j=np.floor(t).astype('i')
    def cat(a,b,c,d,t):
        w=t[...,None]
        return b+.5*w*(c-a+w*(2*a-5*b+4*c-d+w*(3*(b-c)+d-a)))
    def band(k):
        def cell(l):
            return p[np.clip(i+k,0,n-1),(j+l)%m if wrap else np.clip(j+l,0,m-1)]
        return cat(cell(-1),cell(0),cell(1),cell(2),t-j)
    return cat(band(-1),band(0),band(1),band(2),r-i)
def facepiece(label,col,p,f,mat,sub=1,uv=None,orient=True,normal=None,thick=0.,period=(180.,180.)):
    a=np.asarray(p)
    ob=mesh(label,col,a.reshape(-1,3)*W,f,mat,sub,orient=orient)
    m=ob.data
    if normal is not None:
        j,v=normal
        if np.dot(np.array(m.polygons[j].normal)*[1,-1,-1],v)<0:
            m.flip_normals()
            m.update()
    if uv is not None:
        ij=np.empty(len(m.loops),dtype='i')
        m.loops.foreach_get('vertex_index',ij)
        maps=np.asarray(uv).reshape(-1,2)[ij]
        layer=m.uv_layers.new(name='Pattern in millimetres')
        layer.data.foreach_set('uv',(maps/np.asarray(period)).astype('f').ravel())
    if thick:
        k=ob.modifiers.new('Turned lining','SOLIDIFY')
        k.thickness=thick*.001; k.offset=-1.
    return ob
def grid(label,col,p,mat,wrap=True,caps=False,sub=1,uv=None,normal=None,thick=0.,period=(180.,180.)):
    n,m=p.shape[:2]
    f=grid_faces(n,m,wrap,caps)
    return facepiece(label,col,p,f,mat,sub,uv,orient=normal is None,normal=normal,
                     thick=thick,period=period)
def griduv(p,vertical=None,along=0,base=None):
    n,m=p.shape[:2]
    u=np.concatenate([np.zeros((n,1)),np.cumsum(length(np.diff(p,axis=1)),axis=1)],axis=1)
    if base is not None:u-=u[:,base:base+1]
    v=lens(p[:,along]) if vertical is None else vertical
    return np.stack(np.broadcast_arrays(u,-np.asarray(v)[:,None]),axis=-1)
def tube_uv(ob,p,origin=0,scale=(180.,180.),vertical=None,constant=False):
    """Cut only the UV seam of a closed ring. No coincident boundary geometry."""
    n,m=p.shape[:2]
    raw=ob.data
    ii=np.empty(len(raw.loops),dtype='i')
    raw.loops.foreach_get('vertex_index',ii)
    i=ii//m;j=(ii%m-origin)%m
    ar=np.roll(p,-origin,axis=1)
    arc=length(np.roll(ar,-1,axis=1)-ar).sum(axis=1)
    if constant:arc[:]=scale[0]
    count=(n-1)*m*4
    jj=j[:count].reshape(-1,4)
    jj[(jj.max(axis=1)[:,None]>m-2)&(jj==0)]=m
    row=lens(ar[:,0]) if vertical is None else vertical
    uv=np.stack([j*arc[i]/m/scale[0],-row[i]/scale[1]],axis=-1)
    layer=raw.uv_layers.new(name='Cut seam')
    layer.data.foreach_set('uv',uv.astype('f').ravel())
    raw.update()
def profile(p,n,wrap=False):
    tang=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0) if wrap else np.gradient(p,axis=0))
    n=np.broadcast_to(np.asarray(n),p.shape)
    w=unit(np.cross(tang,n))
    return w,unit(np.cross(w,tang))
def welting(label,c,p,material,r=.56,depth=None,normal=(0,1,0),sides=8,loop=False,sub=1):
    p=np.asarray(p)
    w,n=profile(p,normal,loop)
    a=np.arange(sides)*2*pi/sides
    dl=r if depth is None else depth
    pts=p[:,None,:]+(w*np.asarray(r).reshape(-1,1))[:,None,:]*np.cos(a)[None,:,None]
    pts+=(n*np.asarray(dl).reshape(-1,1))[:,None,:]*np.sin(a)[None,:,None]
    if loop:
        N=len(p)
        faces=grid_faces(N+1,sides,True)
        return facepiece(label,c,pts,np.asarray(faces)%(N*sides),material,sub)
    return grid(label,c,pts,material,caps=True,sub=sub)
def thread(label,c,p,mat,normal=(0,1,0),pitch=3.,radius=.107,height=.156,slack=.04):
    """Closed spun-thread stitches. Each bridge dips underneath the fabric."""
    if DRAFT:return None
    p=np.asarray(p)
    n=profile(p,normal)[1] if np.ndim(normal)==1 else np.asarray(normal)
    d=lens(p)
    count=max(2,round(d[-1]/pitch))
    u=(np.arange(count)[:,None]+np.array([.052,.137,.32,.68,.862,.95]))*d[-1]/count
    def interp(q):return np.stack([np.interp(u,d,v) for v in q.T],axis=-1)
    t=np.array([-.8,.22,.8,.82,.17,-.8])*height
    q=interp(p)+unit(interp(n))*t[None,:,None]
    width=radius*np.ones(u.shape)
    width*=1.+slack*np.cos(np.arange(count)[:,None]*.911)
    return hair_curves(label,c,[q*W],[width],mat)
def box(label,c,center,size,mat,rounding=.5,rot=None):
    a=np.array([[x,y,z] for x in [-1,1] for y in [-1,1] for z in [-1,1]])*.5*size
    if rot is not None:a=a@np.asarray(rot).T
    fc=[[0,2,3,1],[4,5,7,6],[0,4,6,2],[1,3,7,5],[0,1,5,4],[2,6,7,3]]
    o=facepiece(label,c,a+center,fc,mat,0)
    if rounding:
        b=o.modifiers.new('Milled edge','BEVEL'); b.width=rounding*.001
        b.segments=3;b.harden_normals=True
        o.modifiers.new('Polished planes','WEIGHTED_NORMAL')
    return o
def bead(label,c,center,r,mat,rot=None,sub=1):
    mat3=None if rot is None else np.diag(W)@np.asarray(rot)@np.diag(W)
    return uvball(label,c,center*W,r,mat,mat3,nu=20,nv=12,sub=sub)
def puff(table,center,size,tilt,amplitude):
    a,b=table
    x0,y0=center
    raw=a-x0
    h=b-y0-tilt*raw
    return amplitude*G(raw/size[0])*G(h/size[1])
def wrinkle(x,y,x0,y0,slope,span,half,depth,bend=0.,angle=0.):
    u=(x-x0)/span
    v=(y-y0-slope*(x-x0)-bend*u*u)/half
    return depth*G(u)*(G(v)-.60*G((v+.98+.12*u)/.695)-.31*G((v-1.26)/.86))
def form(t,n=0):
    return np.linspace(0.,1.,t+1)[:-1] if n else np.linspace(0.,1.,t)
