"""Fine hair transition grown from the forehead into the high side part."""
import numpy as np
from math import pi
from cranium import G,H,spline
from forms import hair_curves

def edge(x):
    # Offset centre only a little from the nasal axis. Off-centre crest,
    # lowered into the forehead and softly lifted again towards the temples.
    base=spline(x,[(-65,28),(-45,46.41),(-31,53.3),(-17,56.6),(-7,56.02),
                   (-2,54.34),(3.78,50.61),(10.,53.99),(19,56.87),(28,56.12),
                   (36,51.32),(49,44.19),(62,30.23)])
    return base+.213*np.sin(.64*x+.27)+.149*np.sin(1.34*x+2.15)+.129*np.cos(2.126*x-1.59)

def wire(g,sf):
    # Grow short groups with irregular single-hair and two-hair follicles.
    # Root points are ray-cast rather than projected to an approximate plane.
    rng=np.random.default_rng(220753)
    paths=[];radii=[];vals=[]
    T=np.linspace(0.,1.,14)
    for i in range(3070):
        x=rng.uniform(-39.,48.)
        # Extra follicles at the foot of the part close the notch.
        if i<984:x=rng.uniform(-6.4,25.6)
        v=rng.random()
        row=7.93*v**1.15
        soft=rng.random()<.061
        if soft:row=rng.uniform(-1.62,2.24)
        z=edge(x)+row+rng.normal(0,.45 if soft else .31)
        near=np.tanh((x-3.33)/2.57)
        fwd=np.tanh((x-3.57)/11.6)
        s=1. if rng.random()<.5+.50*near else -1.
        for k in range(1+(rng.random()<.28)):
            x0=x+rng.normal(0,.125)
            z0=z+rng.normal(0,.127)
            t=T
            trans=rng.normal(0,.163)
            length=rng.uniform(14.7,24.6)*(.78+.26*H(row,0.,3.7))
            if soft:length*=rng.uniform(.69,.83)
            # Early portion sweeps up close to skin. The outer portion
            # arcs sideways under the silver crest; roots remain distinct.
            tip=(length*(.92+.23*abs(fwd)))*s
            arc=(.41*near+.39*s+trans+.39)*(1.-t)
            xx=x0+length*t*arc+tip*t**1.77+np.sin(pi*t)*rng.uniform(-.68,.89)
            zz=z0+length*(.79+.22*rng.random())*np.sin(t*(1.63+.16*abs(fwd)))
            zz-=t**2.35*length*(.112+.156*abs(fwd))
            zz+=.26*np.sin(2*pi*t+i*.34)*t
            if soft:
                zz-=t**1.7*length*.24
                zz+=.54*np.sin(pi*t)*np.cos(i*.94)
            sk=[]
            for X,Z in zip(xx,zz):
                p=sf.cast((X,145.,Z),(0,-1,0))
                sk.append(p[1] if p is not None else sk[-1]-3.)
            sk=np.array(sk)
            release=length*rng.uniform(.38,.78)
            d=sk-.081+release*(.56*t+.58*np.sin(.73*pi*t)**1.62)
            d+=t*.41*np.sin(i*.23+t*7.26)
            paths.append(np.stack((xx,d,zz),axis=1))
            r=rng.uniform(.047,.073)*(.56 if soft else 1.)*(.79+.21*H(row,0,2.4))
            radii.append(r*(.57+.43*H(t,0,.21))*(.027+.973*H(t,1.,.45)**.63))
            vals.append(rng.uniform(.467,.874)*(.74+.26*soft))
    obj=hair_curves('Hairline   /   individual roots',g.fibers,paths,radii,'Fibres',[np.array(vals)])
    obj['root layout']='Individual follicles on sculpt. No painted hairline.'

def feather(sf):
    """Soften only the short roots underneath the approved silhouette."""
    import bpy
    hair=bpy.data.objects['Hairline   /   individual roots'].data
    pos=hair.attributes['position'].data
    p=np.empty(len(pos)*3,'f')
    pos.foreach_get('vector',p)
    q=p.reshape(len(hair.curves),-1,3)*[1000.,-1000.,1000.]
    x,d,z=np.moveaxis(q.copy(),-1,0)
    a=x[:,0:1]
    t=np.linspace(0.,1.,q.shape[1])[None,:]
    w=H(abs(a-4.),24.,14.)*H(t,.73,.0)
    rng=np.random.default_rng(7017)
    wobble=rng.normal(size=a.shape)
    wispy=rng.random(a.shape)<.095
    fan=.41*np.sin(a*.7+2.45)+.27*np.cos(a*1.15)
    v=a-3.68
    # Lower shoulders on both sides of the peak. Blend the small near-black
    # triangle into a succession of finer roots at different heights.
    dz=1.26*G(v/3.3)-1.18*G((abs(v)-7.72)/4.21)
    dz+=.66*wobble+fan-.98*wispy
    dx=(.51*np.sin(v*.72)+rng.normal(0,.62,a.shape))*w
    dx+=w*np.sin(t*pi*1.4)*rng.normal(0.,1.91,a.shape)
    a1=x+dx;b1=z+w*dz
    mask=(w>0.)&(t<.45)
    depth=np.zeros_like(x)
    depth[mask]=np.array([sf.face(a2,b2)-sf.face(a0,b0)
                  for a2,b2,a0,b0 in zip(a1[mask],b1[mask],x[mask],z[mask])])
    d+=depth*H(t,.445,.065)
    d+=.27*np.sin(pi*t*1.66)*w*wobble
    p=np.stack((a1,d,b1),axis=2)
    pos.foreach_set('vector',(p*[.001,-.001,.001]).astype('f').ravel())
    radius=hair.attributes['radius'].data
    r=np.empty(len(radius),'f')
    radius.foreach_get('value',r)
    rows=H(z[:,:1]-edge(a),.2,4.32)
    r*=np.maximum(.236,1.-w*(.57-.43*rows+.245*wispy)).ravel()
    radius.foreach_set('value',r)
    hair.update_tag()

    # A few roots of the outer wave previously grazed the forehead in
    # parallel. Tuck those sections below the skin until the comb rises.
    h=bpy.data.objects['Part  /  left  /  strands'].data
    ps=h.attributes['position'].data
    p=np.empty(len(ps)*3,'f');ps.foreach_get('vector',p)
    xyz=p.reshape(-1,3)*[1000.,-1000.,1000.]
    x,d,z=xyz.T
    m=H(x,16.,24.)*H(x,46.,34.)*H(d,73.,88.)*H(d,114.,105.)*H(z,45.,50.)*H(z,61.,55.)
    # Return stray roots into the mass rather than letting parallel
    # silhouettes skim the forehead on the open side of the part.
    under=H(x,12.,24.)*H(x,49.,34.)*H(z,43.,50.)*H(z,62.,56.)*H(d,78.,93.)
    z+=3.83*under
    d-=m*1.42
    ps.foreach_set('vector',(xyz*[.001,-.001,.001]).astype('f').ravel())
    h.update_tag()
