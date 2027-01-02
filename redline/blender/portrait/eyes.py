"""Sclera, sculpted iris stroma, cornea, lid margins, eyelashes and brows.
All shading is achromatic. No painted eye card or baked facial lighting.
"""
import bpy
import numpy as np
from math import pi
from studio import DETAIL
from forms import (flat,PALETTE,add_float,globe,grid_faces,mesh,ribbon,hair_curves,uvball,hermite)
from cranium import H,S,G,B,spline
if DETAIL:
    from anatomy import ocular as globe,PUPIL_Z
def wash(name,value,attr,rough,spec):
    mat=flat(name,value,rough,spec)
    nodes=mat.node_tree.nodes
    link=mat.node_tree.links.new
    tone=nodes.new('ShaderNodeAttribute');tone.attribute_name=attr
    tone.location=(-480,240)
    link(tone.outputs['Fac'],nodes['Principled BSDF'].inputs['Base Color'])
    return mat
def clear(name,strength,rough):
    m=flat(name,.25,rough,.55,1.)
    nd=m.node_tree.nodes;ln=m.node_tree.links.new
    trans=nd.new('ShaderNodeBsdfTransparent');trans.location=(-160,340)
    mix=nd.new('ShaderNodeMixShader');mix.location=(300,150);mix.inputs[0].default_value=strength
    shader=nd['Principled BSDF']
    shader.inputs['Base Color'].default_value=(.97,.97,.97,1)
    shader.inputs['Metallic'].default_value=1.
    shader.inputs['Roughness'].default_value=rough
    ln(trans.outputs[0],mix.inputs[1]);ln(shader.outputs[0],mix.inputs[2])
    ln(mix.outputs[0],nd['Material Output'].inputs[0])
    nd['Material Output'].location=(530,150)
    return m
def prep():
    M=PALETTE
    M['Orb']=wash('Porcelain   /   iris relief',.44,'Iris value',.385,.25)
    M['Wet']=clear('Clear slip   /   cornea',.041,.070)
    M['Lid']=flat('Clay   /   lash root',.034,.56,.20)
    M['Lashes']=flat('Graphite   /   lashes',.016,.46,.24)
    M['Wetline']=flat('Clay   /   tear line',.263,.26,.39)
    M['Lacrimal']=flat('Slip   /   tear film',.199,.115,.73)
    M['Sable']=wash('03  /  Brow fibres',.047,'Reflectance',.525,.245)
    if DETAIL:
        from brow import finish
        finish(M['Sable'])
    else:
        M['Mole']=flat('Graphite   /   beauty mark',.056,.66,.18)
def make_eye(c,s):
    suffix='.L' if s>0 else '.R'
    xc=30.99 if DETAIL else 31.31
    zc=PUPIL_Z if DETAIL else -.48
    n=328 if DETAIL else 184
    theta=(np.arange(n)*2*pi/n)[None,:]
    # Iris rings are concentrated around the limbus and pupil.
    rr=np.r_[.01,.3,1.,2.3,2.57,2.65,2.72,2.80,np.linspace(2.90,5.78,26),5.89,6.,6.12,6.24,6.38,6.58,7.,7.6,8.,8.55,9.]
    if DETAIL:
        rr=np.r_[rr[:8],np.linspace(2.89,5.84,51),rr[34:]]
    j=np.linspace(0,1,(37 if DETAIL else 17))[1:]
    rx=np.r_[rr,9+10.55*np.sin(j*pi*.5)]
    rz=np.r_[rr,9+4.75*np.sin(j*pi*.5)]
    h=rx[:,None]*np.cos(theta)
    k=rz[:,None]*np.sin(theta)
    x=xc+h;z=zc+k
    r=np.hypot(h,k)
    f=H(r,0,2.28)*H(r,6.6,5.1)
    r+=f*(.72 if DETAIL else 1.)*(.049*np.sin(5*theta+s)+.041*np.cos(11*theta+1.34*s)+.028*np.sin(21*theta+.7*r))
    # Interleaved radial pigment columns and an uneven collarette.
    a=theta+.022*np.sin(theta*11+.68*r)+.033*np.sin(theta*4-.68*r+s)
    grains=.40*np.sin(58*a+1.2*s)+.25*np.cos(79*a+2.3*s)+.18*np.sin(37*a-3.1)+.17*np.sin(20*a+1.7*r)
    halo=3.48+.19*np.cos(theta*11+s)+.18*np.cos(theta*16+.9)
    ridge=G((r-halo)/.17)
    val=.037+.059*H(k,3.72,-3.66)+.025*G((r-4.7)/1.05)+.044*grains+.024*ridge
    val*=.99-.27*G((r-3.14)/.36)
    val+=.027*G((r-4.28)/.91)*np.sin(a*26.7+.81*r+s)*np.sin(a*11.3+s)
    val-=.014*G((r-4.64)/.74)*np.cos(a*18.-.5*r+2.1)
    val=val*H(r,2.64,2.87)+.006*H(r,2.87,2.64)
    val=val*H(r,5.98,5.40)+.023*H(r,5.4,5.98)
    val=val*H(r,6.48,5.91)+((.315 if DETAIL else .44)-(.174 if DETAIL else .24)*H(r,8.,17.)-.12*G((r-6.)/.98))*H(r,5.91,6.48)
    # Blend the medial caruncle into the globe, with a narrow wet border.
    medial=H(x+.17*(k+2.18 if DETAIL else k+1.36)**2,21.35 if DETAIL else 21.66,18.82 if DETAIL else 18.65)
    val*=1.-.285*H(r,7.16,13.8)-.116*H(k,.01,3.)
    val=val*(1-medial)+((.135 if DETAIL else .179)+.046*G((k+2.)/.69))*medial
    if DETAIL:
        import iris
        val,detail,scatter,sclera=iris.structures(r,theta,k,s,val)
    fold=G((x-20.04+.1*(k+1.5)**2)/.68)*G((k+1.92)/2.02)
    front=globe(x,z)+.78*medial*G((k+2.25)/1.59)+.29*fold
    val+=.036*fold
    d=front-.78*H(r,6.26,2.96)-.18*H(r,2.86,2.6)+(.034*grains+.040*ridge)*H(r,2.57,2.97)*H(r,6.,5.7)
    d-=.90*H(r,12,20)*(1.-.82*medial)
    if DETAIL:d+=detail
    # The concealed third of the globe returns smoothly to the socket.
    t=np.linspace(0,.5*pi-.01,21)[1:,None]
    xx=xc+19.55*np.cos(theta)*np.cos(t)
    zz=zc+13.75*np.sin(theta)*np.cos(t)
    dd=d[-1][None,:]-(d[-1][None,:]-61.5)*np.sin(t)
    P=np.concatenate([np.stack([s*x,d,z],2),np.stack([s*xx,dd,zz],2)],0)
    F=grid_faces(len(P),n,True,True)
    eye=mesh('Globe  /  stroma & limbus'+suffix,c,P.reshape(-1,3),F,'Orb',0)
    add_float(eye.data,'Iris value',np.concatenate([val.ravel(),np.full(xx.size,.4)]))
    if DETAIL:
        iris.attach(eye,xx,sclera,scatter)
        iris.vessels(c,s,xc,zc)
    # Separate non-refracting diagnostic cornea. A real dome reflects the
    # studio sources, while preserving the position of the pupil under glass.
    t=np.linspace(.013,7.7,48)[:,None]
    steps=177
    tt=np.arange(steps)[None,:]*2*pi/steps
    xx=xc+t*np.cos(tt);zz=zc+t*np.sin(tt)
    dd=globe(xx,zz)+.044+(.63 if DETAIL else .40)*np.maximum(1-(t/6.55)**2,0)**2-.42*H(t,6.45,7.7)
    C=np.stack((s*xx,dd,zz),axis=-1)
    f=grid_faces(len(C),steps,True,False)
    f.append(list(reversed(range(steps))))
    cor=mesh('Corneal dome'+suffix,c,C.reshape(-1,3),f,'Wet',0)
    cor.visible_shadow=False
    cor.display_type='WIRE'
    cor.parent=eye
    return eye
def lid(c,s,sf,up=True):
    name=('Upper' if up else 'Lower')+('.L' if s>0 else '.R')
    rng=np.random.default_rng((701 if up else 390)+s)
    W=1 if up else -1
    xs=np.linspace(19.19,45.10,92) if DETAIL else np.linspace(18.21,47.16,76)
    pts=[]
    for u in xs:
        z,_=sf.eyelid(s*u,up)
        z+=W*(.33 if up else .16)
        pts.append((s*u,sf.face(s*u,z)-.028,z))
    pts=np.array(pts)
    # Fade the tapered edge into the lateral commissure.
    et=np.linspace(0,1,len(xs))
    if up:
        rad=.035+.548*H(et,0,.21)*(.76+.41*et)*H(et,1.,.92)
        if DETAIL:rad*=.974+.32*H(et,.53,.89)
        if DETAIL:
            pts[:,1]+=.087*H(et,.0,.16)
            rad*=1.+.165*H(et,.31,.79)
        ribbon('Lash line  /  '+name,c,pts,rad,.025+.115*rad/.45,'Lid',m=8)
    else:
        rad=.025+.303*H(et,0,.17)*H(et,1,.84)
        if DETAIL:rad*=.635
        ribbon('Meniscus  /  '+name,c,pts,rad,.96*rad,'Wetline',m=8)
        line=pts.copy()
        line[:,2]+=.248
        line[:,1]=globe(line[:,0],line[:,2])+.49+.88*H(et,.866,1.)
        if DETAIL:
            line[:,2]-=.032
            line[:,1]+=.037+.095*np.cos(3*et)
            rad*=.762+.113*np.sin(6.*et)+.079*np.cos(13.1*et)
        ribbon('Tear film /  '+name,c,line,.59*rad,1.03*rad,'Lacrimal',m=10)
        # Fit the lower hairs after the last orbital sculpt, using the
        # deformed lid surface instead of the old aperture as an anchor.
        if DETAIL:return
    # A few larger families split into individual lashes, with some negative
    # space between the families at the outer corner.
    paths=[];radii=[]
    group=52 if DETAIL else (47 if up else 26)
    for b in range(group):
        t=.092+.885*(b+rng.random()*.48)/group
        length=(.93+3.71*float(S(t*1.6))-.71*float(H(t,.84,1)))*(1 if up else .78)*rng.uniform(.79,1.12)
        hairs=rng.integers(2,5) if up else rng.integers(1,5)
        for h in range(hairs):
            T=t+rng.uniform(-.013,.013)
            p=hermite(pts,T)
            p[2]+=W*rng.uniform(.035,.26 if up else .103)
            p[1]=sf.face(p[0],p[2])-(.061 if up else .012)
            u=np.linspace(0,1,8)
            width=length*rng.uniform(.79,1.13)
            spread=(t-.39)*1.39+rng.uniform(-.12,.13)
            if DETAIL:
                width*=1.017
                spread+=rng.uniform(-.12,.17)
            if DETAIL and up:spread+=.868*H(t,.57,.94)+.108
            x=p[0]+s*(u*width*spread)
            if up:
                d=p[1]+u*width*(.91-.32*t**3)+.17*u*(1-u)
                z=p[2]+width*(-.25*u+(.43+.26*t+rng.uniform(-.12,.11))*u*u)
            else:
                d=p[1]+width*(1.15*u-.32*u*u)
                z=p[2]-width*(.66*u-.14*u*u)*rng.uniform(.81,1.11)
            if DETAIL:
                z-=.186*width*u*H(t,.62,.97)+.087*width*u
                z+=W*.117*np.sin(pi*u)*np.cos(b*.46)
                z+=.024*width*u*u
            paths.append(np.column_stack([x,d,z]))
            radii.append((.071 if DETAIL else (.107 if up else .055))*rng.uniform(.72,1.31)*np.maximum(.032,(1-u)**.7))
    hair_curves('Tapered lashes  /  '+name,c,paths,radii,'Lashes')
def build_eyes(c,sf):
    prep()
    if DETAIL:
        import iris
        iris.palette()
    for s in [-1,1]:
        make_eye(c,s)
        lid(c,s,sf)
        lid(c,s,sf,False)

def eyebrow(c,s,sf):
    from brow import shape
    return shape(c,s,sf)
def mole(c,sf):
    p=(46.,-8.9)
    if DETAIL:
        from studio import pt
        pin=bpy.data.objects['Beauty mark  /  left']
        pin.location=pt((p[0],sf.face(*p),p[1]))
        return pin
    a,b=sf.face(*p),sf.face(p[0]+1.,p[1])
    angle=np.arctan(b-a)
    t=np.cos(angle);u=np.sin(angle)
    uvball('Beauty mark  /  left',c,(p[0],a-.022,p[1]),(1.34,.256,1.18),'Mole',[[t,-u,0],[u,t,0],[0,0,1]],nu=22,nv=12)

def lower_lashes(c,sf):
    """Individual fan of lower lashes fitted to the finished external lip.

    Length is specified *in the front view*, before the extra depth required
    to leave the curving surface. A restrained inner row opens towards the
    temple. Avoid a dense clump directly underneath either iris.
    """
    PALETTE['Down']=wash('02   /   Lower lashes',.042,'Reflectance',.529,.296)
    for s in (-1,1):
        key='Lower'+('.L' if s>0 else '.R')
        edge=bpy.data.objects['Meniscus  /  '+key].data
        raw=np.empty(len(edge.vertices)*3,dtype='f')
        edge.vertices.foreach_get('co',raw)
        centers=raw.reshape(-1,8,3).mean(axis=1)*[1000.,-1000.,1000.]
        u=np.linspace(0.,1.,14)
        rng=np.random.default_rng(816517+s)
        paths=[];radii=[];shade=[]
        N=35
        # Small irregular spaces remain visible between one- and two-hair fans.
        for i in range(N):
            t=(i+rng.uniform(.09,.9))/N
            if (i in (1,4,9) and s==1) or (i in (2,6,10) and s==-1):continue
            a=.076+.871*t
            thin=H(t,.69,.09)
            fork=1+int(rng.random()<.20+.28*t)
            slope=-.28+.99*t+.30*t*t+.07*np.sin(11*t+s)+rng.uniform(-.076,.076)
            main=(.588+2.456*t**1.19)*rng.uniform(.89,1.12)
            for j in range(fork):
                at=a+.0084*j+rng.uniform(-.0027,.0027)
                p=hermite(centers,at)
                p[2]-=rng.uniform(.112,.198)
                p[1]=sf.face(p[0],p[2])-.032
                span=main*(1. if j==0 else rng.uniform(.642,.913))
                theta=slope+(.083 if j else -.022)+rng.uniform(-.09,.095)
                bend=rng.uniform(.076,.17)+.075*t
                travel=.86*u+.14*u*u
                # These are tapered flexible arcs, swept slightly toward the ear.
                x=p[0]+s*span*(np.sin(theta)*travel-bend*u*(1.-u))
                z=p[2]-span*(np.cos(theta)*travel+.095*np.sin(pi*u)*np.sin(theta))
                z+=.036*np.sin(u*pi*1.78+i)*u
                d_skin=np.array([sf.face(h,k) for h,k in zip(x,z)])
                d_free=p[1]+(.414+.712*span)*u*(2.12-1.12*u)
                d=np.maximum(d_free,d_skin-.032+.19*H(u,0.,.28)+.14*u)
                d[0]=p[1]
                paths.append(np.stack([x,d,z],axis=1))
                r=(.026+.012*t)*rng.uniform(.78,1.22)*(.87 if j else 1.)
                radii.append(r*np.maximum(.018,1.-u**1.48)**.81*(.66+.34*H(u,0.,.19)))
                shade.append(rng.uniform(.027,.053)*(.97+.64*thin+.14*j))
        o=hair_curves('Tapered lashes  /  '+key,c,paths,radii,'Down',[np.asarray(shade)])
        o['groom']='Short inside, long at outer canthus'
