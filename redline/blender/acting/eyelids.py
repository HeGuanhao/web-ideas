"""Palpebral motion on the registered B2 face, in millimetres.
Use the measured lid loops as guides. Flesh, wet line and lash roots share
the same closure field. The tips also rotate as the upper lid glides.
"""
from beats import *
from optics import optics

GLOBES=(1,3,8,10)
LASHES=(5,12,15,16)
UPPER=(4,5,11,12)
LOWER=(6,7,13,14,15,16)
BROWS=(17,18)

def head_space(i):
    return (b2(i)-TREE[4])@ROT[4]+SPINE[4]

@lru_cache(None)
def edge(i):
    # The narrow ribbons have 92 rings. Interpolate through the centreline,
    # *after* aperture and B2 pose, instead of assuming an elliptical eye.
    p=head_space(i).reshape(92,-1,3).mean(1)
    p[:,0]=np.abs(p[:,0])
    return p

def measure(x,side):
    def h(i):
        p=edge(i)
        return np.interp(x,p[:,0],p[:,2])
    return (np.where(side>0,h(11),h(4)),np.where(side>0,h(13),h(6)))

def shapes(i):
    p=head_space(i)
    if i in LASHES:
        o=load(BIND[i])['offset']
        root=np.repeat(p[o[:-1]],np.diff(o),axis=0)
        t=np.concatenate([np.linspace(0.,1.,k) for k in np.diff(o)])
    elif i in UPPER+LOWER:
        v=p.reshape(92,-1,3)
        root=np.repeat(v.mean(axis=1),v.shape[1],axis=0)
    else:root=p.copy()
    X0,d,z=root.T
    x=np.abs(X0);side=np.sign(X0)
    a,b=measure(x,side)
    span=b-a
    # The last two rings collapse into the outer corner. Extend the
    # tangent softly rather than transporting that sharp kink up the lid.
    corner=ease(x,41.1,44.25)
    a=a*(1.-corner)+(13.025+.191*(x-41.26))*corner
    span=span*(1.-corner)+np.maximum(0.,3.76-.866*(x-41.26))*corner
    b=a+span
    centre=a+.787*span
    mask=ease(x,12.86,17.92)*ease(x,46.2,42.52)
    if i==0:
        # Taper the inner canthal blend into the surrounding orbit. Keep the
        # measured travel on the tarsal edge but diffuse it towards the brow.
        blend=ease(a-z,.23,3.58)*ease(x,26.,18.)
        soft_a=14.33-.397*(x-19.)+.024*(x-19.)**2
        soft_b=17.95+.225*(x-19.)
        a+=blend*(soft_a-a)
        b+=blend*(soft_b-b)
        span=np.maximum(.01,b-a)
        centre=a+.787*span
        mask=mask*(1.-blend)+blend*ease(x,11.,18.45)
    oval=bell((x-30.)/13.9)
    if i==0:
        # Preserve inner orbital tissue. The upper and lower corners converge
        # gradually while the edge follows the globe underneath the glasses.
        mid=.5*(a+b)+.139
        half=np.maximum(1.28,(span-1.117)*.5)
        up=ease(z,mid+half,mid-half)
        margin=b+(a-b)*up
        travel=margin-z
        surface=ease(d,73.,84.)*ease(z,-1.,6.)*ease(z,32.,25.)
        w=mask*surface*ease(travel,-10.,-1.6)*ease(travel,11.7,1.87)
    else:
        up=np.ones_like(x) if i in UPPER else np.zeros_like(x)
        w=mask if i not in BROWS else 0.*x
    # Lower lid rises slightly, retaining a visible rounded roll. The
    # superior tarsus sits forward of the lower edge at full closure.
    dz=up*(centre-a+.025)+(1.-up)*(centre-b+.195)
    dd=(up*(-.35*oval-.165)+(1.-up)*(.792*oval+.26))*(1.-.62*corner)
    close=xyz(-side*.192*oval,dd,dz)*w[:,None]
    arc=xyz(.08*side,.46*up+.128,.007*up)*w[:,None]
    # The lash itself pitches down around its own root.
    if i in LASHES:
        rootdist=p-root
        extra=60. if i in UPPER else -7.
        end=rootdist@X(extra).T-rootdist
        close+=end
        arc+=rootdist@X(extra*.5).T-rootdist-end*.5
    def patch(x0,h,sx,sz):
        return bell((x-x0)/sx)*bell((z-h)/sz)*ease(d,64.,78.)
    brow=patch(24.2,.25,18.8,7.65)+.61*patch(41.,-2.5,9.2,8.7)
    if i in (0,*BROWS):
        close+=xyz(.026*side,-.104,.177)*brow[:,None]
        raise_brow=xyz(.122*side,.052,-.783-.17*side)*brow[:,None]
    else:raise_brow=np.zeros_like(p)
    # Lower the lash root fractionally as the glance comes to rest.
    soften=xyz(-.038*side,.018,.548*up-.239*(1.-up))*(w*oval)[:,None]
    if i==0:
        cheek=patch(35.,25.,15.,7.)*ease(z,18.,22.)
        soften+=xyz(.056*side,.115,-.27)*cheek[:,None]
    if i in BROWS:soften[:]=0.
    return (close*(side>0)[:,None],close*(side<0)[:,None],arc,raise_brow,soften)

def blink(t,start,down,dwell,out):
    # Accelerating sweep, a short change of direction and an eased release.
    x=np.clip((t-start+down)/down,0.,1.)
    q=np.clip((t-start-dwell)/out,0.,1.)
    u=q*(1.+.746*(1.-q))
    return (x*x*x*(4.-3.*x))*(1.-u*u*(3.-2.*u))

def acting_rates(states):
    t=SECONDS
    blink_l=blink(t,28/30,.117,.012,.207)+blink(t,141/30,.134,.013,.236)
    blink_r=blink(t,28/30+.005,.12,.009,.214)+blink(t,141/30-.004,.125,.015,.228)
    blink0=(blink_l+blink_r)*.5
    arc=4.*blink0*(1.-blink0)
    brow=.45*curve(t,.675,1.254,1.279,2.306,.15)+.33*curve(t,2.55,3.313,3.56,4.226,.195)
    brow-=.245*curve(t,4.275,4.8,4.883,5.502)
    soften=(.32*curve(t,-.1,.0,.794,1.22)+.32*ramp(t,5.82,6.3)
            -.37*curve(t,.999,1.346,1.378,2.314)+.641*curve(t,2.65,3.73,4.237,4.834))*(1.-blink0)
    # World targets are fixed in the cabin. A saccade leads the turn, then
    # the iris counter-rotates as the chin catches up. Both eyes converge
    # on the same observer independently of which inspection camera is used.
    acquire=curve(t,.744,1.014,4.539,4.787,.23)
    h=np.array([r['head'] for r in states])
    listen=np.array([r['hold'] for r in states])
    nod=np.array([r['nod'] for r in states])
    catch=acquire-h
    du=-4.82*(1.-acquire)+1.46*np.maximum(0.,catch)+1.04*np.minimum(0.,catch)
    du+=.208*curve(t,2.744,2.839,3.218,3.31)-.26*curve(t,3.922,4.017,4.265,4.406)-.125*listen
    dv=-.609*(1.-acquire)+.367*catch+.545*np.array([r['dip'] for r in states])
    dv+=.344*nod-.128*listen+.131*curve(t,3.91,4.067,4.28,4.46)
    # The iris recedes very slightly behind the closed lid.
    dv+=.243*blink0
    return np.column_stack((blink_l,blink_r,arc,brow,soften)),du,dv

def pigment(du,dv):
    # The iris, stroma and curved specular cap travel as one. A fourth-order
    # fit transports each sample along its own meridian, not on a flat decal.
    def polynomial(u,v):
        return np.column_stack([u**a*v**b for a,b in POLY])
    POLY=[(1,0),(0,1),(2,0),(1,1),(0,2),(3,0),(2,1),(1,2),(0,3),(4,0),(3,1),(2,2),(1,3),(0,4)]
    u,v=np.meshgrid(np.linspace(-6.1,1.65,11),np.linspace(-1.32,1.38,6))
    u=u.ravel();v=v.ravel()
    inv=np.linalg.pinv(polynomial(u,v))
    def carrier(i):
        p=rest(i)
        side=np.sign(p[:,0].mean())
        _,move=optics(p,i in (3,10))
        h=3.89-.127*side;k=-.19+.115*side
        base=move(h,k)
        grid=np.stack([move(h+x,k+y)[:,1]-base[:,1] for x,y in zip(u,v)])
        coeff=inv@grid
        mm=np.zeros((len(POLY),len(p),3))
        mm[0]=move(h+1.,k)-base
        mm[1]=move(h,k+1.)-base
        mm[:,:,1]=coeff
        return mm
    return polynomial(du,dv),carrier

def setup(sc,states,graph,offset):
    rates,du,dv=acting_rates(states)
    assert abs(rates[STILL-FIRST]).max()<.00001 and abs(du[STILL-FIRST])+abs(dv[STILL-FIRST])<.00001
    tags=['B2 / '+s for s in ('Close L','Close R','Cornea arc','Brow','Focus')]
    tree=graph('03A   /   Lid sweep',tags,rates)
    depth,build=pigment(du,dv)
    knobs=['B2 / Lateral','B2 / Vertical']+['B2 / Depth '+str(i) for i in range(depth.shape[1]-2)]
    gaze=graph('03B   /   Glance',knobs,depth)
    for i in (0,*LASHES,4,6,7,11,13,14,*BROWS,*GLOBES):
        ob=sc.objects[BIND[i]['name']]
        factors=np.diag(AXIS*.001) if i==0 else ROT[4].T@np.diag(AXIS*.001)@np.linalg.inv(read_matrix(ob)).T
        if i in GLOBES:
            fields=build(i);names=knobs;nodes=gaze
        else:
            fields=shapes(i);names=tags;nodes=tree
        offset(ob,nodes,[(n,a@factors) for n,a in zip(names,fields) if np.max(abs(a))>1.e-8])
    print('Eye and lid fields installed',flush=True)
