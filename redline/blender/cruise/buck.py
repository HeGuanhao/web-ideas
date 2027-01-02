"""A minimal, open studio buck. Retains the original pedal
pads and rim. Exterior body and passenger furniture are not part of this set.
The stand is built around the measured driving posture in anatomy.
"""
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from anatomy import *
from quality import carmesh
import anatomy as pos
from reference import TMP
from assemble import scene_coords

def components(p,t):
    # GLB seams duplicate vertices. Join only identical rest positions.
    _,g=np.unique(np.round(p,3),axis=0,return_inverse=True)
    g=g.ravel();tri=g[t]
    G=np.arange(len(p))
    for _ in range(90):
        old=G.copy()
        np.minimum.at(G,tri,np.min(G[tri],axis=1)[:,None])
        G=G[G]
        if np.array_equal(old,G):break
    order=np.argsort(G[tri[:,0]])
    for c in np.split(order,np.flatnonzero(np.diff(G[tri[order,0]]))+1):
        if not len(c):continue
        f=t[c]
        verts=p[f.ravel()]
        yield f,verts.min(0),verts.max(0)

def parse():
    path=HERE/'sources'/'cockpit-parts.npz'
    if path.is_file():
        with np.load(path,allow_pickle=False) as data:
            for k,(key,name) in enumerate(data['labels'].tolist()):
                yield key,name,data['p'+str(k)],data['t'+str(k)]
    else:
        yield from parse_original()

def parse_original():
    for name,p,t in carmesh(depth=-535.,forward=1090.):
        if not name.startswith(('Rolled piping','Oxblood','Seat back','Saddle thread','Black rubber',
               'Satin nickel','Brushed steel','Dashboard','Polished nickel','Carbon','Bakelite','Amber brass',
               'Walnut','Vermilion','Horn','Black hide','Lacquer')):continue
        groups={}
        for f,a,b in components(p,t):
            x,d,h=(a+b)*.5
            key=None
            if name.startswith(('Oxblood','Seat back','Rolled piping','Saddle thread')):
                if -248.<x<261. and d>-398. and d<377. and b[0]<=274. and a[0]>-260.:
                    if abs(x-9.)<15. and len(f)>1000:key='seat'
                    elif name.startswith(('Saddle thread','Rolled piping')) and (d<-100. or h>620.) and h>115. and abs(x-9.)<253. and d>-392.:
                        key='welt'
            if name.startswith(('Satin nickel','Brushed steel','Black rubber','Carbon','Bakelite','Dashboard')):
                if (a[1]>765. and b[1]<1049. and a[0]>-151. and b[0]<293. and h>620. and h<908. and d<986. and a[2]>588. and (b[0]-a[0])<103.):
                    if a[2]>895. and d<850.:continue
                    key='pedals'
            if d>253. and d<465. and h>45. and h<470. and a[0]>=-210. and b[0]<=210.:
                if name.startswith(('Walnut','Brushed steel','Polished nickel','Amber brass','Horn','Vermilion','Satin nickel','Bakelite')):
                    key='wheel'
            if key:groups.setdefault(key,[]).append(f)
        for key,a in groups.items():
            f=np.vstack(a)
            ids,flat=np.unique(f.ravel(),return_inverse=True)
            yield key,name,p[ids],flat.reshape(-1,3)

def coat(label,rgb,metal=0.,rough=.46,fibre=False):
    m=bpy.data.materials.new('Studio   /   '+label)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    tree=m.node_tree
    b=tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*rgb,1)
    b.inputs['Metallic'].default_value=metal
    b.inputs['Roughness'].default_value=rough
    if fibre:
        n=tree.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=908.
        n.inputs['Detail'].default_value=2.
        co=tree.nodes.new('ShaderNodeTexCoord')
        bu=tree.nodes.new('ShaderNodeBump')
        bu.inputs['Distance'].default_value=.000415
        bu.inputs['Strength'].default_value=.62
        co.location=(-931,-128);n.location=(-705,-128);bu.location=(-440,-128)
        tree.links.new(co.outputs['Object'],n.inputs['Vector'])
        tree.links.new(n.outputs['Fac'],bu.inputs['Height'])
        tree.links.new(bu.outputs['Normal'],b.inputs['Normal'])
    return m

def setup(sc):
    from furniture import build
    mats={m.name.split(' • ',1)[-1]:m for m in bpy.data.materials if m.name.startswith(('Cabin','Shell'))}
    enamel=coat('Horn badge',(.438,.013,.018),.23,.185)
    steel=coat('Black chrome',(.346,.285,.272),.948,.238)
    bright=coat('Satin',(.55,.48,.417),.892,.288)
    dark=coat('Gunmetal',(.045,.038,.044),.88,.316)
    rubber=coat('Tread',(.009,.007,.008),0.,.664)
    apron=coat('Footwell',(.039,.025,.027),0.,.73,True)
    black=coat('Lacquer',(.007,.006,.009),.34,.222)
    black.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.577
    trim=coat('Veneer',(.147,.04,.017),.09,.254)
    # The proof has no custom glTF UV accessor. A grained polished walnut
    # finish is laid along the actual circular steering rim.
    def wood():
        n=trim.node_tree.nodes
        link=trim.node_tree.links.new
        p=n.get('Principled BSDF')
        co=n.new('ShaderNodeTexCoord');co.location=(-908,63)
        tex=n.new('ShaderNodeTexNoise');tex.location=(-518,68)
        tex.inputs['Scale'].default_value=6.1;tex.inputs['Detail'].default_value=4.8
        tex.inputs['Roughness'].default_value=.667
        uv=n.new('ShaderNodeVectorMath');uv.operation='MULTIPLY';uv.location=(-742,58)
        uv.inputs[1].default_value=(.75,6.8,.8)
        link(co.outputs['UV'],uv.inputs[0]);link(uv.outputs[0],tex.inputs[0])
        ramp=n.new('ShaderNodeValToRGB');ramp.location=(-304,124)
        for v,col in zip(ramp.color_ramp.elements,[(.028,.006,.002,1),(.316,.087,.018,1)]):v.color=col
        ramp.color_ramp.elements.new(.517).color=(.132,.027,.005,1)
        link(tex.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],p.inputs['Base Color'])
        p.inputs['Coat Weight'].default_value=.55
        p.inputs['Coat Roughness'].default_value=.184
    wood()
    col=bpy.data.collections.new('70   /   Studio buck')
    sc.collection.children.link(col)
    def surface(name,v,faces,mat,smooth=True,bev=0.):
        mesh=bpy.data.meshes.new('Buck • '+name)
        q=scene_coords(np.asarray(v))
        mesh.from_pydata(q.tolist(),[],faces)
        mesh.update()
        ob=bpy.data.objects.new(mesh.name,mesh)
        col.objects.link(ob);mesh.materials.append(mat)
        if smooth:mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
        if bev:
            m=ob.modifiers.new('Rounded edge','BEVEL')
            m.width=bev*.001;m.segments=5;m.harden_normals=True;m.angle_limit=.63
            ob.modifiers.new('Corner normals','WEIGHTED_NORMAL')
        return ob
    def box(n,c,dim,m,r=1.4,ang=0.):
        u=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
        f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        v=(.5*u*dim)@pos.rot([1,0,0],ang).T+c
        return surface(n,v,f,m,False,r)
    def rod(n,a,b,r,m,bev=.91):
        u=np.linspace(0,2*np.pi,48,endpoint=False)
        v=pos.unit(np.array(b)-a)
        first=pos.unit(np.cross(v,[1.,0.,0.] if abs(v[0])<.8 else [0.,0.,1.]))
        second=np.cross(v,first)
        R=r*(np.outer(np.cos(u),first)+np.outer(np.sin(u),second))
        p=np.vstack([R+a,R+b])
        f=[(i,(i+1)%48,48+(i+1)%48,48+i) for i in range(48)]
        f.extend([tuple(range(47,-1,-1)),tuple(range(48,96))])
        return surface(n,p,f,m,True,bev)
    for key,name,p,t in parse():
        if key in ('seat','welt'):continue
        q=p.copy();mat=mats.get(name)
        if key=='wheel':
            q=wheel(p)
            if name.startswith('Walnut'):mat=trim
            elif name.startswith(('Brushed','Polished','Amber','Satin')):mat=bright if name.startswith(('Brushed','Satin')) else steel
            elif name.startswith('Bakelite'):mat=black
        if key=='pedals':
            q=pedal(p)
            if name.startswith(('Satin','Brushed')):mat=bright
            elif name.startswith('Dashboard'):mat=apron
            else:mat=rubber

        if name.startswith('Horn pad'):mat=black
        elif name.startswith('Vermilion'):mat=enamel
        ob=surface(key+' • '+name,q,t.tolist(),mat or dark)
        if mat==trim:
            u=ob.data.uv_layers.new()
            arr=p-W0
            h=arr@np.array([0,np.sin(.401),-np.cos(.401)])
            d=arr@np.array([0,np.cos(.401),np.sin(.401)])
            ang=np.arctan2(h,arr[:,0])/(2*np.pi)
            a=ang[t]
            a=np.where(a-a[:,:1]>.5,a-1.,np.where(a-a[:,:1]<-.5,a+1.,a))
            v=np.column_stack([a.ravel(),d[t].ravel()/82.])
            u.uv.foreach_set('vector',v.astype('f').ravel())
    # The cut column always meets the centre of the boss.
    w=lambda d:W+d*AXLE
    for i,(lo,hi,r,mat) in enumerate([(14,73,29,dark),(73,81,29,bright),(76,97,22,steel),(95,102,22.5,dark),(101,144,16.4,bright),(144,154,18.,steel),(154,165,16.4,dark),(164,180,11.6,bright)]):
        rod('Steering shaft '+str(i),w(lo),w(hi),r,mat)

    # The upper shaft and lower stay share a universal joint. This
    # allows the top of the support to sit at the edge of the footbox.
    J=w(178.)
    E=np.array([32.,1105.,554.])
    A=unit(E-J)
    L=length(E-J)
    for a,z,r,mat in ((166,180,14.2,steel),(180,186,14.,dark)):
        rod('Link',w(a),w(z),r,mat)
    for a,z,r,mat in ((-2.,18.,14.,dark),(16.,39.,13.,steel),(39.,L-47.,10.5,bright),
                        (L-63.,L-30.,13.4,steel),(L-43.,L-20.,14.3,dark),(L-21.,L+2.,13.7,steel)):
        rod('Steering rack',J+A*a,J+A*z,r,mat)
    for off,r,mat in [(0.,14.2,steel),(15.,8.,bright)]:
        rod('Swivel',J-[16.+off*.2,0.,0.],J+[16.+off*.2,0.,0.],r,mat)
    box('Rack flange',E+[0.,0.,-3.7],[86.,48.,12.],steel,5.4)
    for i in (-1,1):
        rod('Rack mount bolt',E+[32.*i,0.,-13.],E+[32.*i,0.,-7.],4.5,bright)
    build(sc,surface,box,rod,steel,bright,dark,rubber,apron,black,trim)
    return col
