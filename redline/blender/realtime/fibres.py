"""Rebuild the animated lashes and brows as tapered three-dimensional strips."""
from common import *

STROKES=(5,12,15,16,17,18)
def select(i,data):
    offsets=data['offset']
    rng=np.random.default_rng(306+i)
    n=len(offsets)-1
    ids=np.arange(n)
    brow=i in (17,18)
    if brow:ids=np.sort(rng.choice(n,347,replace=False))
    steps=5 if brow else 6
    a=offsets[ids];b=offsets[ids+1]-1
    return np.rint(np.linspace(a,b,steps)).astype('i').T
def ribbon(i,j,r,p,R):
    """R maps portrait directions to driver space. Up/down is the local
    eye opening. The taper follows each animated curve's own arc tangent.
    """
    brow=i in (17,18);upper=i in (5,12)
    c=p[j]
    sign=1 if i in (12,16,18) else -1
    tangent=unit(np.gradient(c,axis=1))
    face=R@unit(np.array([sign*.21,1.,-.064]))
    side=unit(np.cross(tangent,face))
    perp=unit(np.cross(side,tangent))
    width=r[j]* (2.07 if brow else 1.16 if upper else 1.56)
    width[:,-1]=np.maximum(.002,width[:,-1]*.34)
    pos=np.stack((c-width[...,None]*side,c+width[...,None]*side),axis=2).reshape(-1,3)
    norm=unit(np.stack((perp-.21*side,perp+.21*side),axis=2).reshape(-1,3))
    return pos,norm
def build():
    R=np.load(SOURCE/'bind.npy')[4,:3,:3]
    for i in STROKES:
        d=raw(i);j=select(i,d);u,w=j.shape
        x=2*np.arange(j.size,dtype='i').reshape(j.shape)[:,:-1].ravel()[:,None]
        t=np.vstack([x+[0,1,2],x+[2,1,3]])
        p,n=ribbon(i,j,d['r'],d['p'],R)
        lum=np.random.default_rng(i).uniform(.60,1.37,u)
        color=([.031,.025,.031] if i in (5,12) else [.056,.045,.052] if i in (15,16) else [.057,.045,.052])
        save(CAGE/f'{i}.npz',p=p,n=n,j=np.repeat(j.ravel(),2),t=t,kind='brow' if i>=17 else 'lashes',
             curve=j,tint=np.repeat(lum[:,None]*np.array(color),w*2,axis=0))
if __name__=='__main__':build()
