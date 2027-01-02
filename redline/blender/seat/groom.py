"""Optical density from the full strand groom, in millimetres.
Transfer short-range attenuation and a wide key to a sparse moving groom.
Use the whole 90k-curve source, including curves omitted in the browser.
"""
from reference import *
from scipy.ndimage import gaussian_filter, map_coordinates
from functools import lru_cache

CELL=2.30
LOW=np.array([-161.,-158.,-155.])
DIM=(147,153,138)
def cells(p):return ((p-NEUTRAL)/HEAD_SCALE-LOW)/CELL
def sample(volume,u):
    return map_coordinates(volume,u.T,order=1,mode='constant',cval=0.,prefilter=False)
@lru_cache(maxsize=1)
def volume():
    field=np.zeros(DIM,'f')
    for e in entries():
        if e['group']!=6 or e['kind']!='CURVES':continue
        f=load(e)
        src=(np.load(TMP/'posed'/(e['key']+'.npy'))-NEUTRAL)/HEAD_SCALE
        a=src[:-1];b=src[1:]
        weight=np.linalg.norm(b-a,axis=1)*np.minimum(f['r'][:-1]/.053,1.6)
        weight[f['offset'][1:-1]-1]=0.
        # A box filter along each segment, followed by Gaussian diffusion.
        for t in (.125,.375,.625,.875):
            p=np.rint(((1.-t)*a+t*b-LOW)/CELL).astype('i')
            ok=((p>=0)&(p<DIM)).all(axis=1)
            np.add.at(field,tuple(p[ok].T),weight[ok]*(.25/CELL**3))
    narrow=gaussian_filter(field,1.06)
    medium=gaussian_filter(field,2.56)
    wide=gaussian_filter(field,5.25)
    return narrow,medium,wide

def transmittance(p):
    u=cells(p);a,b,c=volume()
    # A broad, three-quarter studio source. Include multiple scattering
    # from behind the partition and from above the temple.
    ray=np.array([.48,.145,-.856])/CELL
    tau=1.45*sample(a,u)+2.96*sample(b,u)+3.36*sample(c,u)
    for field,l,h in [(a,2.,2.33),(b,5.,3.12),(b,9.,3.14),(c,14.,4.23),(c,20.,5.1),(c,28.,3.1)]:
        tau+=h*sample(field,u+ray*l)
    return np.exp(-.0162*tau)

def mantle(high,normal,features,roots,ends,detail):
    """Resample each analytic lock. Avoid dense cap fans and UV wrap seams."""
    side=12 if detail else 8
    steps=24//side
    ids=[];faces=[];n=0
    for start,end in zip(roots,ends):
        length=end-start
        if length<2:continue
        count=int(np.ceil(length*(.78 if detail else .60)))
        rows=np.rint(np.linspace(start,end-1,max(4,count))).astype(int)
        v=(24*rows[:,None]+np.arange(0,25,steps)[None,:]%24)
        a=n+np.arange(v.size).reshape(v.shape)
        ids.append(v.ravel());n+=v.size
        b=a[:-1,:-1].ravel()
        faces.extend([np.stack([b,b+1,b+side+2],axis=1),np.stack([b,b+side+2,b+side+1],axis=1)])
    i=np.concatenate(ids)
    data=features[i]
    data[side::side+1,0]=1.
    return dict(p=high[i],n=normal[i],t=np.vstack(faces).astype('i'),data=data)



def outside(p):
    """Soft underlying normal from the complete groom, including sideburns.
    Unlike screen-facing ribbon normals this stays fixed during a camera orbit.
    """
    u=cells(p)
    local=(p-NEUTRAL)/HEAD_SCALE
    def unit(a):
        return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1.e-7)
    radial=unit((local-[0.,0.,-8.])*[1.14,.94,1.])
    n=radial*.72
    for field,gain in zip(volume(),(.50,.59,.37)):
        v=np.stack([sample(np.gradient(field,axis=k),u) for k in range(3)],axis=1)
        n-=gain*unit(v)
    n=unit(n)
    n+=(np.maximum(0.,.22-np.sum(n*radial,axis=1)))[:,None]*radial
    # The first three components use the same local axes as the skin.
    # A fourth channel carries the contribution of the thin flyaway halo.
    density=sample(volume()[0],u)
    x=np.column_stack((unit(n)*.5+.5,np.exp(-density*.53)))
    return np.rint(255.*np.clip(x,0.,1.)).astype('B')
