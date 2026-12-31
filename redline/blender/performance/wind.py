"""Inextensible guide dynamics for the swept locks of the driver.

Centres of the modelling rings are guide particles. Root constraints, spring
memory, quadratic wind loading, drag, bend and alternating length projections
run in head space. The acetates and scalp limit the freedom of near-surface
guides. Parallel transport carries the sculpted sections with the guides.
"""
import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
from math import radians
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from drape import values

R=(Matrix.Rotation(radians(37.25),3,'Z')@
   Matrix.Rotation(radians(-5.9),3,'Y')@Matrix.Rotation(radians(-4.55),3,'X'))
FLOW=np.array([(1,0.,.03,.02),(15,17.,-.16,.17),(22,32.,-.31,.27),(29,56.,.22,.115),
   (37,39.,.35,.05),(41,54.,.27,.42),(46,112.,-.52,.47),(49,163.,-.31,.23),
   (53,82.,.38,.06),(61,52.,.33,.28),(70,32.,-.24,.09),(76,53.,-.13,.25),
   (89,27.,.28,.22),(97,31.,.22,.16),(106,33.,-.2,.112),(115,26.,-.22,.2)])
def hair():
    return [o for o in next(c for c in bpy.data.collections if c.name.startswith('05   Hair')).all_objects
        if o.type=='MESH' and not o.name.startswith(('Temple cut','Fitted cap'))]
def magnitude(v):
    return np.sqrt((v*v).sum(axis=-1,keepdims=True))
def unit(v):
    return v/np.maximum(1e-9,magnitude(v))
def section(ob):
    n=max(len(f.vertices) for f in ob.data.polygons)
    p=values(ob.data).astype(float).reshape(-1,n,3)
    c=.5*(p.min(axis=1)+p.max(axis=1))
    return p,c

def layout(ob):
    """Strand chart. The longitudinal direction and density are not screen space."""
    m=ob.data
    chart=m.uv_layers.new(name='Fibre • from parting')
    p,c=section(ob)
    n=p.shape[1]
    axial=np.concatenate(([0],np.cumsum(magnitude(np.diff(c,axis=0)))))
    r=np.roll(p,-1,axis=1)-p
    edge=magnitude(r)[...,0].mean(0)
    run=np.cumsum(np.r_[0,edge[:-1]])/edge.sum()
    for poly in m.polygons:
        vs=np.array(poly.vertices)
        col=vs%n
        u=run[col].copy()
        if len(vs)<=4 and col.max()==n-1 and col.min()==0:
            u[col==0]=1.
        for li,a,b in zip(poly.loop_indices,u,axial[vs//n]):
            chart.data[li].uv=(float(a),float(b*8.))
    m.update()

def obstacle(group):
    dg=bpy.context.evaluated_depsgraph_get()
    verts=[];faces=[]
    for ob in next(c for c in bpy.data.collections if c.name.startswith(group)).all_objects:
        if ob.type!='MESH':continue
        m=ob.evaluated_get(dg).data
        off=len(verts)
        verts.extend((ob.matrix_world@v.co).to_tuple() for v in m.vertices)
        faces.extend(tuple(j+off for j in f.vertices) for f in m.polygons)
    return BVHTree.FromPolygons(verts,faces)

def simulate(frames=110,gain=.505):
    bpy.context.window.scene=bpy.data.scenes[0]
    bpy.context.view_layer.update()
    objects=hair()
    specs=[section(o) for o in objects]
    frame=obstacle('04   Acetate')
    head=obstacle('01   Craniofacial')
    rng=np.random.default_rng(109)
    sizes=np.array([len(c) for p,c in specs])
    start=np.cumsum(sizes)-sizes
    tip=start+sizes-1
    rest=np.concatenate([c for p,c in specs])
    ids=np.arange(len(rest))
    loc=ids-np.repeat(start,sizes)
    nxt=np.minimum(ids+1,np.repeat(tip,sizes))
    prv=np.maximum(ids-1,np.repeat(start,sizes))
    length=magnitude(rest-rest[prv])
    radius=np.concatenate([magnitude(p-c[:,None,:]).max(axis=1) for p,c in specs])
    arc=np.concatenate([np.cumsum(length[a:b+1]) for a,b in zip(start,tip)])[:,None]
    size=np.repeat(arc[tip],sizes,axis=0)
    pos=arc/size
    # Clearance measured at actual sections, not at a sphere on the guide.
    distance=[];skin=[];push=[]
    for p,c in specs:
        for row,centre in zip(p,c):
            candidates=[frame.find_nearest(v) for v in row]
            d=min(u[3] for u in candidates)
            distance.append(d)
            ha=head.find_nearest(centre)
            skin.append(ha[3]-np.max(magnitude(row-centre))*.72)
            push.append(np.asarray(ha[1]))
    clear=np.array(distance)[:,None]
    safe=np.maximum(.0,np.array(skin)[:,None])
    outward=unit(np.array(push))
    # Lock everything close to the bridge, including one adjacent station.
    contact=np.minimum(clear,np.minimum(clear[prv],clear[nxt])+.003)
    compliance=np.clip((contact-.00075)/.019,0.,1.)
    compliance=compliance*compliance*(3.-2.*compliance)
    breeze=pos**1.46*compliance*np.clip(size/.094,.44,1.25)
    w=pos**.85*compliance
    signal=np.repeat(rng.random((len(objects),1)),sizes,axis=0)
    elastic=29.-8.*np.clip(size/.155,0.,1.)+signal*3.
    divide=np.minimum(1.,.011/np.maximum(radius,.001))**.3
    proj=[]
    for parity in (0,1):
        b=ids[(loc>0)&(loc%2==parity)]
        a=prv[b]
        iw=1./np.maximum(1e-8,w[a]+w[b])
        proj.append((a,b,iw*w[a],iw*w[b]))
    # Mass-normalised semi-implicit integrator with position projections.
    p=rest.copy()
    v=np.zeros_like(p)
    samples=[]
    steps=5
    dt=1./(42*steps)
    gravity=np.asarray(R.inverted())@np.array([0.,0.,-2.65])
    memory=.43*np.minimum(1.,.015/np.maximum(.0001,length))
    phase=rest[:,0:1]*17.+rest[:,1:2]*25.+signal*1.7
    for f in range(frames):
        for sub in range(steps):
            tick=f+(1+sub)/steps
            t=tick/42.
            s,yaw,lift=(np.interp(tick,FLOW[:,0],r) for r in FLOW[:,1:].T)
            thrust=(s/163.)**1.3
            forward=unit(np.asarray(R.inverted())@np.array([yaw,1.,lift+.25]))
            # Flow separates over the head. Do not drive the fringe back into the face.
            wake=np.stack([np.sin(phase+19*t),.35*np.sin(phase*1.3+13*t),np.cos(phase+16*t)],axis=-1)[:,0,:]
            radial=unit((rest-[0.,0.,.012])*[.88,1.,1.19])
            force=(forward+.32*wake+.11*np.sin(phase*.5+t*10.)+.17*radial)
            force-=np.minimum(0.,(force*radial).sum(1,keepdims=True))*radial*.95
            force+=np.array([0.,0.,.16])
            force=force*(1.28+15.3*thrust)*gain*divide
            a=breeze*(force+gravity)-elastic**2*(p-rest)-v*(10.3+signal*2.7)
            q=p+v*dt+a*(dt*dt)
            z=q-rest
            flex=.5*(z[prv]+z[nxt])-z
            flex[tip]=0.
            q+=flex*memory*w
            for rep in range(5):
                for i,j,wi,wj in proj:
                    edge=q[j]-q[i]
                    delta=edge*(1-length[j]/np.maximum(1e-8,magnitude(edge)))
                    q[i]+=wi*delta*.85
                    q[j]-=wj*delta*.85
                disp=q-rest
                collision=np.minimum(0.,(disp*outward).sum(axis=1,keepdims=True)+safe*.68)
                disp-=collision*outward
                travel=np.minimum(.032*pos**.96,np.maximum(.0,contact-.0007)*.73)
                q=rest+disp*np.minimum(1.,travel/np.maximum(magnitude(disp),1e-10))
            v=(q-p)/dt
            p=q
        samples.append(p.copy())
    result=np.stack(samples)
    err=np.abs(magnitude(result-result[:,prv])-length)
    motion=magnitude(result[:,tip]-rest[tip])*1000.
    print('HAIR',len(objects),'locks',len(rest),'guide points. Peak motion (mm)',motion.max().round(3),
          'peak stretch (mm)',round(float(err.max()*1000.),4),'mean (mm)',round(float(err.mean()*1000.),5),flush=True)
    for k in (19,24,36,46,49,52,55,60,70,89,109):
        if k<frames:
            print('HAIR',k+1,'tip p50/90/max',np.percentile(motion[k],[50,90,100]).round(3),'fastest',objects[np.argmax(motion[k])].name,
               'root',float(magnitude(result[k,start]-rest[start]).max()))
    out={}
    initial=unit(rest[nxt]-rest[prv])
    tangent=unit(result[:,nxt]-result[:,prv])
    cross=np.cross(initial,tangent)
    dot=(initial*tangent).sum(axis=-1,keepdims=True)
    for ob,(p,c),i,j in zip(objects,specs,start,tip+1):
        radial=p-c[:,None,:]
        axis=cross[:,i:j,None,:]
        first=np.cross(axis,radial)
        rot=first+np.cross(axis,first)/np.maximum(1e-7,1.+dot[:,i:j,None,:])
        rot[:,0]=0.
        delta=(result[:,i:j]-c)[:,:,None,:]+rot
        out[ob.name]=delta.reshape(frames,-1,3).astype('f')
    return out

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    args=sys.argv[sys.argv.index('--')+1:]
    data=simulate(gain=float(args[1]) if len(args)>1 else .505)
    np.savez_compressed(root.parent/'scratch'/args[0]/'locks.npz',**data)
    print('HAIR saved',args[0],flush=True)
