"""One set of weights for meshes, thread curves and anatomical volumes.
Weight IDs and socket positions stay in bind space throughout the fitting.
"""
from anatomy import *
NAMES=BACK+tuple(n for i in range(4) for n in names(i))
COUNT=len(NAMES)
def weights(p,k,name=''):
    x,d,h=p.T
    w=np.zeros((len(x),COUNT))
    if k<=6:
        if k==1:
            # The nape begins to twist above the mandibular angle. The
            # chin, by contrast, stays on the skull until its underside.
            # A common height band used to bunch up the front of the neck.
            root=62.6+58.95*ease(d,-18.,66.)+4.94*ease(d,36.,67.)
            t=ease(h,root,180.+17.*ease(d,-36.,45.))
            throat=.704*t*(1.-t)
            w[:,2]=t-.5*throat
            w[:,3]=throat
            w[:,4]=1.-t-.5*throat
        else:w[:,4]=1.
        return w
    if k==7:
        w[:,2]=1.
        return w
    if k in (8,11):
        elbow=ease(h,456.,603.)
        hand=ease(h,747.,817.)
        if k==11:
            arm=np.ones(len(p))
        elif any(n in name for n in ('Cuff','cuff','Sleeve   /   underarm')):
            arm=np.ones(len(p))
        else:
            # Across the deltoid the fraction grows along the sleeve, past
            # the actual armscye seam, instead of starting at the ear.
            arm=ease(abs(x),125.,242.)*ease(h,161.,256.)
            arm+=(1.-arm)*ease(h,275.,431.)*ease(abs(x),161.,191.)
            arm*=ease(abs(x),146.,188.)*ease(h,584.,476.) if not any(n in name for n in ('Sleeve','sleeve.','racing line')) else ease(abs(x),146.,188.)
            if 'sewn jacket' in name or 'racing line' in name:
                arm+=ease(h,201.,315.)*ease(abs(x),135.,183.)*.43*(1.-arm)*ease(h,452.,371.)
                arm+=(1.-arm)*ease(abs(x),151.,181.)*ease(h,336.,431.)
        flex=ease(h,343.,508.)
        base=ease(h,514.,693.)
        w[:,0]=base*(1.-arm)
        w[:,1]=(1.-base)*flex*(1.-arm)
        w[:,2]=(1.-flex)*(1.-arm)*(1.-base)
        for n,mask in enumerate((x>=0,x<0)):
            l=5+3*n
            t=arm*mask
            w[:,l]=t*(1.-elbow)
            w[:,l+1]=t*elbow*(1.-hand)
            w[:,l+2]=t*elbow*hand
    elif k in (10,12):
        leg=ease(h+.34*d,686.,906.) if k==10 else np.ones(len(h))
        knee=ease(h,1118.,1314.)
        foot=ease(h,1596.,1704.) if k==12 else ease(h,1620.,1730.)*.33
        if k==12 and 'sock' not in name:foot=np.ones(len(h))
        w[:,0]=1.-leg
        left=ease(x,-17.,17.)+(ease(h,842.,902.)*((x>=0).astype(float)-ease(x,-17.,17.)))
        for n,t in enumerate((leg*left,leg*(1.-left))):
            l=11+3*n
            w[:,l]=t*(1.-knee)
            w[:,l+1]=t*knee*(1.-foot)
            w[:,l+2]=t*knee*foot
    else:raise ValueError(k)
    assert np.max(np.abs(w.sum(1)-1.))<1.e-6
    return np.diff(np.rint(np.cumsum(w,axis=1)*1024.),axis=1,prepend=0)/1024.

def matrix(r,a,b):
    out=np.eye(4)
    out[:3,:3]=r
    out[:3,3]=b-r@a
    return out

def transforms():
    out=[matrix(r,a,b) for r,a,b in zip(ROT,SPINE,TREE)]
    for i in range(4):
        r=frame(BASE[i]);R=frame(GOAL[i])
        out+=[matrix(R[n]@r[n].T,BASE[i,n],GOAL[i,n]) for n in range(2)]
        out+=[matrix(WRIST[i],BASE[i,2],GOAL[i,2])]
    return np.stack(out)
TRANSFORMS=transforms()
def skin(p,w,m=TRANSFORMS):
    T=(w@m[:,:3,:].reshape(COUNT,12)).reshape(-1,3,4)
    return (T[:,:,:3]@p[...,None])[:,:,0]+T[:,:,3]
def reverse(q,w,m=TRANSFORMS):
    T=(w@m[:,:3,:].reshape(COUNT,12)).reshape(-1,3,4)
    return np.linalg.solve(T[:,:,:3],(q-T[:,:,3])[...,None])[:,:,0]
def evaluate(i):
    p=rest(i)
    w=weights(p,BIND[i]['group'],BIND[i]['name'])
    return skin(p,w)
