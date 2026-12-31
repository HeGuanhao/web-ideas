"""Small modeling tools for the REDLINE maquette.
Control points are in millimetres (screen right, forward, up) in the neutral portrait.
All editable mesh data in the .blend is in metres, with forward = -Y.
"""
from math import sin, cos, pi, sqrt, atan2, radians, exp, ceil
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
import bpy, bmesh
import numpy as np

TAU = 2 * pi
def xyz(p):
    return V((p[0]*.001, -p[1]*.001, p[2]*.001))

def local(p):
    return V((1000*p[0],-1000*p[1],1000*p[2]))

def unit(p):
    return V(p).normalized()

def lin(a,b,t):
    return a + (b-a)*t

def sat(x):
    return min(1.,max(0.,x))

def gauss(t):
    return exp(-t*t)

def smooth(x):
    t=sat(x)
    return t*t*(3-2*t)

def seq(n):
    return [i/n for i in range(n+1)]

def circle(n):
    return [TAU*i/n for i in range(n)]

def interp(pts,t,loop=False):
    """Centrally differenced cubic through an artist's section sequence."""
    m=len(pts)
    t=(t%1)*m if loop else sat(t)*(m-1)
    i=int(t)
    u=t-i
    def get(j):
        return pts[j%m if loop else min(m-1,max(0,j))]
    a,b,c,d=get(i-1),get(i),get(i+1),get(i+2)
    return b+(.5*u)*((c-a)+u*((2*a-5*b+4*c-d)+u*(3*b-3*c+d-a)))

def spline(pts,n,loop=False):
    pp=[np.array(p,dtype=float) for p in pts]
    return [interp(pp,i/n,loop) for i in range(n+(not loop))]

def bez(pts,t):
    p=[V(v) for v in pts]
    while len(p)>1:
        p=[a.lerp(b,t) for a,b in zip(p,p[1:])]
    return p[0]

def collection(name, parent=None, tag=None):
    c=bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    if tag is not None:
        c.color_tag='COLOR_%02d'%tag
    return c

def empty(name,col,kind='PLAIN_AXES',at=(0,0,0),size=.015):
    o=bpy.data.objects.new(name,None)
    col.objects.link(o)
    o.empty_display_type=kind
    o.empty_display_size=size
    o.location=xyz(at)
    return o

def clay(name,val,rough=.72,alpha=1.,glow=0):
    m=bpy.data.materials.new('Study / '+name)
    m.use_nodes=True
    color=tuple(val) if isinstance(val,tuple) else (val,val,val)
    m.diffuse_color=(*color,alpha)
    nd=m.node_tree.nodes.get("Principled BSDF")
    nd.inputs['Base Color'].default_value=(*color,1)
    nd.inputs['Roughness'].default_value=rough
    nd.inputs['Specular IOR Level'].default_value=.24
    nd.inputs['Alpha'].default_value=alpha
    if glow:
        nd.inputs['Emission Color'].default_value=(*color,1)
        nd.inputs['Emission Strength'].default_value=glow
    return m

def palette():
    global MAT
    MAT.clear()
    for k,name,v,r in [
        ('skin','Kaolin',.54,.82),('light','Limestone',.70,.68),
        ('soft','Soft shade',.35,.78),('shell','Felt',.265,.76),
        ('trim','Piping',.15,.68),('slate','Glove',.117,.68),
        ('graphite','Frame',.022,.34),('brow','Brows',.043,.80),
        ('ink','Edge',.012,.76),('iris','Iris',.067,.62),
        ('lip','Lip seam',.087,.82),('line','Fold',.205,.78),
        ('bright','Sclera',.82,.52),('alloy','Hardware',.44,.32),
        ('ash','Short hair',.425,.82),('rubber','Insert',.074,.68),
        ('vehicle','Body',.086,.4),('seat','Seat',.225,.68),
        ('rim','Rim',.175,.5),('white','Chalk',.625,.79)]:
        MAT[k]=clay(name,v,r)
    MAT['pin']=clay('Eye light',.92,.3,glow=.38)
    MAT['clear']=clay('Lens placeholder',.66,.32,alpha=.018)
    MAT['glass']=clay('Reference windscreen',.74,.24,alpha=.085)
MAT={}

def mesh(name,col,pts,faces,mat='skin',sub=0,parent=None,normal=None,smooth_shade=True):
    data=bpy.data.meshes.new(name)
    data.from_pydata([xyz(p) for p in pts],[],faces)
    data.update()
    if data.validate(verbose=False):
        raise ValueError('Invalid cage '+name)
    bm=bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if normal:
        n=xyz(normal).normalized()
        total=sum(f.normal.dot(n)*f.calc_area() for f in bm.faces)
        if total<0:
            bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    data.update()
    data.polygons.foreach_set('use_smooth',[smooth_shade]*len(data.polygons))
    if mat:
        data.materials.append(MAT[mat] if isinstance(mat,str) else mat)
    o=bpy.data.objects.new(name,data)
    col.objects.link(o)
    if parent:
        o.parent=parent
    if sub:
        md=o.modifiers.new('Limit surface','SUBSURF')
        md.levels=min(2,sub)
        md.render_levels=sub
        md.show_only_control_edges=True
        md.show_on_cage=True
        md.quality=4
    return o

class Cage:
    """Build connected circuits, stitch adjacent rows, retain the cage."""
    def __init__(self):
        self.v=[]
        self.f=[]
        self.groups={}
    def p(self,p):
        self.v.append(tuple(p))
        return len(self.v)-1
    def row(self,row):
        return [self.p(p) for p in row]
    def join(self,a,b,closed=False):
        assert len(a)==len(b)
        for i in range(len(a)-(not closed)):
            j=(i+1)%len(a)
            face=list(dict.fromkeys((a[i],a[j],b[j],b[i])))
            if len(face)>2:
                self.f.append(face)
    def patch(self,boundary,offset=0,peak=None):
        """Close a round opening with four-sided grid flow and no pole fan.

        A harmonic fill keeps vertex spacing continuous with the perimeter.
        Optionally bias the middle toward a hand-chosen crown landmark.
        """
        n=len(boundary)//4
        assert n>=2 and n*4==len(boundary)
        ring=boundary[offset:]+boundary[:offset]
        idx=np.zeros((n+1,n+1),dtype=int)
        idx[0,:n],idx[:n,n]=ring[:n],ring[n:2*n]
        idx[n,n:0:-1],idx[n:0:-1,0]=ring[2*n:3*n],ring[3*n:]
        p=np.array(self.v,dtype=float)[idx]
        mid=p[1:-1,1:-1]
        mid[:]=np.array([self.v[i] for i in ring]).mean(axis=0)
        for _ in range(2*n*n):
            mid[:]=(p[2:,1:-1]+p[:-2,1:-1]+p[1:-1,:-2]+p[1:-1,2:])*.25
        if peak is not None:
            w=np.sin(np.arange(1,n)*pi/n)
            bias=np.array(peak)-mid.mean(axis=(0,1)) if n%2 else np.array(peak)-p[n//2,n//2]
            mid[:]+=np.outer(w,w)[:,:,None]*bias
        ids=self.row(mid.reshape((-1,3)))
        idx[1:-1,1:-1]=np.reshape(ids,(n-1,n-1))
        for a,b in zip(idx,idx[1:]):
            self.join(a.tolist(),b.tolist())
        return ids
    def label(self,name,ids):
        self.groups.setdefault(name,[]).extend(ids)
    def make(self,name,col,mat='skin',sub=0,**kw):
        ob=mesh(name,col,self.v,self.f,mat,sub,**kw)
        for k,g in self.groups.items():
            ob.vertex_groups.new(name=k).add(list(set(g)),1.,'REPLACE')
        return ob

def loft(name,col,rows,mat='skin',sub=1,wrap=True,loop=False,caps=False,**kw):
    c=Cage()
    ix=[c.row(r) for r in rows]
    for a,b in zip(ix,ix[1:]+([ix[0]] if loop else [])):
        c.join(a,b,wrap)
    if caps:
        c.f.extend([ix[0][::-1],ix[-1]])
    return c.make(name,col,mat,sub,**kw)

def ell(name,col,center,r,mat='skin',n=16,rings=10,axes=None,sub=1,**kw):
    c=Cage()
    u,v,w=[V(a) for a in axes] if axes else (V((1,0,0)),V((0,1,0)),V((0,0,1)))
    center=V(center)
    old=[c.p(center-w*r[2])]*n
    for j in range(1,rings):
        a=pi*(j/rings-.5)
        row=c.row([center+u*(r[0]*cos(t)*cos(a))+v*(r[1]*sin(t)*cos(a))+w*(r[2]*sin(a)) for t in circle(n)])
        c.join(old,row,True)
        old=row
    c.join(old,[c.p(center+w*r[2])]*n,True)
    return c.make(name,col,mat,sub,**kw)

def axes_along(points,hint=None,loop=False):
    """Rotation-minimising frame. A hint is the intended outward normal."""
    p=[V(t) for t in points]
    out=[]
    last=None
    for i,o in enumerate(p):
        back=i-1 if loop else max(0,i-1)
        forward=(i+1)%len(p) if loop else min(len(p)-1,i+1)
        direction=((p[forward]-o).normalized()+(o-p[back]).normalized()).normalized()
        up=V(hint(i)) if callable(hint) else V(hint) if hint else last
        if up is None or up.cross(direction).length<1e-5:
            up=direction.orthogonal()
        side=direction.cross(up).normalized()
        last=side.cross(direction).normalized()
        out.append((side,last,direction))
    return out

def pipe(name,col,pts,r=.5,mat='skin',sides=8,sub=1,hint=None,loop=False,aspect=1.,**kw):
    rows=[]
    for i,(u,v,t) in enumerate(axes_along(pts,hint,loop)):
        width=r[i] if hasattr(r,'__len__') else r
        height=aspect[i] if hasattr(aspect,'__len__') else aspect
        rows.append([V(pts[i])+float(width)*(cos(a)*u+sin(a)*float(height)*v) for a in circle(sides)])
    return loft(name,col,rows,mat,sub,loop=loop,caps=not loop,**kw)

def band(name,col,outline,depth,normal,mat='trim',sub=1,**kw):
    n=unit(normal)
    p=[V(i) for i in outline]
    rows=[[q+n*(s*depth) for q in p] for s in (-.5,-.38,.38,.5)]
    return loft(name,col,rows,mat,sub,caps=True,**kw)

class SeamGuide:
    """Map a drawn seam to the smoothed mesh in its own coordinate system."""
    def __init__(self,ob):
        bpy.context.view_layer.update()
        self.tree=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get())
    def trace(self,guide,res=2):
        knots=spline(guide,(len(guide)-1)*res)
        co=[]
        ns=[]
        for p in knots:
            a,n,i,d=self.tree.find_nearest(xyz(p))
            if a is None:
                raise ValueError('No surface near '+str(p))
            q=local(a)
            if co and (q-co[-1]).length<.18:
                continue
            co.append(q)
            ns.append(local(n).normalized())
        return co,ns
    def stitch(self,name,col,guide,r,mat='trim',depth=.48,off=0.,tip=.12,res=2,sub=1):
        co,ns=self.trace(guide,res)
        assert len(co)>=3
        path=[]
        rr=[]
        for i,(p,n) in enumerate(zip(co,ns)):
            w=min(i,len(co)-i-1)
            edge=lin(tip,1.,smooth(w/(1.5*res)))
            rr.append(r*edge)
            path.append(p+n*off*edge)
        return pipe(name,col,path,rr,mat,8,sub,hint=lambda i: ns[i],aspect=depth)

def skin_ray(ob):
    bpy.context.view_layer.update()
    tree=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get())
    def hit(x,z,off=0):
        a,n,i,d=tree.ray_cast(xyz((x,250,z)),V((0,1,0)),.5)
        if a is None:
            raise ValueError('Outside surface on %s at %.4f %.4f'%(ob.name,x,z))
        return V((x,-1000*a.y+off,z))
    return hit

def contour(name,col,fn,knots,mat='line',offset=.14,depth=.38,res=2,**kw):
    """Tapered low-relief bevel on the evaluated surface, in camera x,z."""
    p=spline(knots,res*(len(knots)-1))
    return pipe(name,col,[fn(x,z,offset) for x,z,w in p],
                [max(.018,w) for x,z,w in p],mat,8,1,hint=(0,1,0),aspect=depth,**kw)
