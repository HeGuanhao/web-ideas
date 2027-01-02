"""Construction functions for the neutral portrait."""
import bpy,bmesh,math,numpy as np
from mathutils import Vector
from studio import pt,flat,collection,DETAIL
from math import sin,cos,pi
from cranium import head_geo,globe
PALETTE={}
def palette():
    M=PALETTE
    M.clear()
    for key,grey,rough,spec,metal in [
       ('Clay',.427,.60,.31,0),('Kohl',.018,.47,.2,0),
       ('Sclera',.63,.24,.48,0),('Graphite',.062,.33,.39,0),
       ('Pupil',.006,.18,.42,0),('Satin',.22,.58,.27,0),
       ('Shell',.121,.65,.22,0),('Silver',.58,.23,.42,.80),
       ('Acetate',.013,.285,.38,.04),('Porcelain',.57,.55,.24,0),
       ('Cavity',.030,.72,.08,0),('Lip',.351,.51,.34,0)]:
        M[key]=flat(key,grey,rough,spec,metal)
    return M
def mesh(name,col,P,F,material='Clay',sub=1,uv=None,orient=True,midx=None,mats=None):
    m=bpy.data.meshes.new(name)
    crd=np.array(P,dtype=float)*[.001,-.001,.001]
    m.from_pydata(crd.tolist(),[],F.tolist() if isinstance(F,np.ndarray) else F)
    m.update()
    if m.validate(verbose=False): raise ValueError('Bad topology '+name)
    if orient:
        bm=bmesh.new()
        bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(m);bm.free()
    if uv is not None:
        layer=m.uv_layers.new(name='Head • Base UV')
        layer.data.foreach_set('uv',uv.astype(np.float32).ravel())
    if material:m.materials.append(PALETTE[material] if type(material)==str else material)
    for mat in mats or []:m.materials.append(PALETTE[mat] if type(mat)==str else mat)
    if midx is not None:m.polygons.foreach_set('material_index',np.asarray(midx,dtype=np.int32))
    m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),dtype=bool))
    m.update()
    o=bpy.data.objects.new(name,m)
    col.objects.link(o)
    if sub:
        mod=o.modifiers.new('Surface • Catmull-Clark','SUBSURF')
        mod.levels=min(sub,1)
        mod.render_levels=sub
        mod.show_only_control_edges=True
        mod.quality=4
    return o

def grid_faces(n,m,wrap=False,caps=False):
    f=[[i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j] for i in range(n-1) for j in range(m if wrap else m-1)]
    if caps:f.extend([list(reversed(range(m))),list(range((n-1)*m,n*m))])
    return f
def skin(col):
    base,q,f,g,uv=head_geo()
    o=mesh('01   /   Visage  •  ears  •  neck',col,q,f,sub=2,uv=uv,orient=False)
    ar=o.data.attributes.new('Sculpt region','INT','FACE');ar.data.foreach_set('value',g.astype(np.int32))
    return o
def trial_globe(col,s):
    grid=[];m=88
    for a in np.linspace(.014,math.pi-.014,60):
        ring=[]
        for t in np.arange(m)*(2*pi/m):
            x=31.55+19.45*cos(t)*sin(a)
            z=-.53+12.4*sin(t)*sin(a)
            d=globe(x,z) if a<pi/2 else globe(x,z)-28*(-cos(a))
            ring.append((s*x,d,z))
        grid.extend(ring)
    mesh('Test • Sclera',col,grid,grid_faces(60,m,True,True),'Sclera',1)
    for r,k,dep in [(6.05,'Graphite',.085),(2.95,'Pupil',.155)]:
        g=[]
        for rad in np.linspace(.05,r,12):
            for t in np.arange(m)*(2*pi/m):
                x=31.55+rad*cos(t);z=-.18+rad*sin(t)
                g.append((s*x,globe(x,z)+dep,z))
        mesh('Test • '+k,col,g,grid_faces(12,m,True,True),k,1)

from mathutils.bvhtree import BVHTree
class Surface:
    def __init__(self,ob):
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        self.tree=BVHTree.FromObject(ob,deps)
    def cast(self,start,direction,length=600):
        p,n,i,r=self.tree.ray_cast(pt(start),pt(direction).normalized(),length*.001)
        if p is None:return None
        return np.asarray(p)*[1000.,-1000.,1000.]
    def face(self,x,z):
        p=self.cast((x,190,z),(0,-1,0))
        if p is None:raise ValueError('Ray missed '+str((x,z)))
        return float(p[1])
    def side(self,d,z,s=1):
        p=self.cast((200*s,d,z),(-s,0,0))
        return p[0] if p is not None else None
    def eyelid(self,x,up=True):
        # First hit on the forward rim of the lid from inside the aperture.
        seed=float(np.interp(abs(x),[16.8,19,22,31,39,44,47.4],[-2.48,-2.22,-1.65,-1.22,-.4,.41,1.15]))
        if DETAIL:
            from anatomy import ocular
            seed=float(np.interp(abs(x),[16.7,18,20,23,31,37,41,43,44.5,45.5],[-2.33,-1.8,-1.21,-.61,-.48,-.18,.28,.58,.98,1.22]))
        a,b=(seed,7.5) if up else (seed,-9.)
        wall=0.
        for k in range(15):
            mid=(a+b)/2
            p=self.face(x,mid)
            if p>(ocular(x,mid) if DETAIL else globe(x,mid))+.09:
                b=mid;wall=p
            else:a=mid
        return b,wall

def add_float(data,attr,values,domain='POINT'):
    layer=data.attributes.get(attr) or data.attributes.new(attr,'FLOAT',domain)
    layer.data.foreach_set('value',np.asarray(values,dtype=np.float32).ravel())
    return layer
def hair_curves(name,col,paths,radii,mat,weight=None):
    """Real editable Blender hair curves with tapered point radii (mm)."""
    if not len(paths):return None
    h=bpy.data.hair_curves.new(name)
    if np.ndim(paths[0])==3:
        h.add_curves([shape[1] for p in paths for shape in [p.shape]*len(p)])
        xyz=np.concatenate([p.reshape(-1,3) for p in paths],axis=0)
        r=np.concatenate([p.ravel() for p in radii])
        if weight is not None:weight=np.concatenate(weight)
    else:
        h.add_curves([len(p) for p in paths])
        xyz=np.concatenate(paths,axis=0)
        r=np.concatenate(radii,axis=0)
    h.attributes['position'].data.foreach_set('vector',(xyz*np.array([.001,-.001,.001],dtype='f')).astype('f').ravel())
    add_float(h,'radius',r*.001)
    h.set_types(type='CATMULL_ROM')
    if weight is not None:add_float(h,'Reflectance',weight,'CURVE')
    h.materials.append(PALETTE[mat] if type(mat)==str else mat)
    o=bpy.data.objects.new(name,h)
    col.objects.link(o)
    return o
def uvball(name,col,center,radii,mat,rot=None,nu=30,nv=16,sub=1):
    t=np.arange(nu)*(2*pi/nu)
    p=np.linspace(-pi/2+.017,pi/2-.017,nv)[:,None]
    pts=np.stack([np.cos(p)*np.cos(t),np.cos(p)*np.sin(t),np.sin(p)+0*t],-1).reshape(-1,3)*radii
    if rot is not None:pts=pts@np.asarray(rot).T
    return mesh(name,col,pts+center,grid_faces(nv,nu,True,True),mat,sub)
def hermite(keys,u,loop=False):
    keys=np.asanyarray(keys,dtype=float)
    N=len(keys)
    t=np.asarray(u)
    a=(t%1)*N if loop else np.clip(t,0.,1.)*(N-1)
    i=a.astype(int);v=(a-i)[...,None]
    def point(k):
        if loop:return keys[k%N]
        return keys[np.clip(k,0,N-1)]
    p,q,r,s=point(i-1),point(i),point(i+1),point(i+2)
    return q+.5*v*(r-p+v*(2*p-5*q+4*r-s+v*(-p+3*q-3*r+s)))
def norm(x):
    return x/np.maximum(1e-10,np.linalg.norm(x,axis=-1,keepdims=True))
def ribbon(name,col,points,width,height,mat,orient=(0,1,0),m=8,sub=1):
    """Oval solid sections along a centerline with a preferred normal."""
    c=np.array(points,float)
    W,H=np.asarray(width),np.asarray(height)
    T=norm(np.gradient(c,axis=0))
    U=norm(np.cross(orient,T)); V=np.cross(T,U)
    t=np.arange(m)*2*pi/m
    p=(c[:,None,:]+U[:,None,:]*np.cos(t)[None,:,None]*W.reshape(-1,1,1)
       +V[:,None,:]*np.sin(t)[None,:,None]*H.reshape(-1,1,1))
    return mesh(name,col,p.reshape(-1,3),grid_faces(len(c),m,True,True),mat,sub)
