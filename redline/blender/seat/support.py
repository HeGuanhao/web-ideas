"""Extract physical contact surfaces from the installed car meshes with Blender.
The exported fields are in the same driving space as the hand motion scores.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
FILE=TMP/'upholstery.npz'

def sample():
    from quality import carmesh,make
    car=list(carmesh())
    def volume(label,sources,start,lo,hi,along):
        surfaces=[]
        for name,p,t in car:
            if not name.startswith(sources):continue
            x,d,h=p.T
            if label=='rail':
                hit=(x>285.)&(d<370.)&(h>250.)&(h<400.)
            else:hit=(x>-290.)&(x<295.)&(d<405.)&(h<780.)
            t=t[hit[t].any(axis=1)]
            if not len(t):continue
            ix,k=np.unique(t.ravel(),return_inverse=True)
            surfaces.append(make(p[ix],k.reshape(-1,3)))
        print(label,len(surfaces),flush=True)
        axis=1 if label=='back' else 2
        d=3-axis
        levels=np.arange(lo[0],hi[0]+1.,3.)
        lines=np.arange(lo[1],hi[1]+1.,3.)
        data=np.full((len(levels),len(lines)),np.nan,'f')
        o=np.zeros(3)
        o[axis]=start
        v=np.eye(3)[axis]*along
        for i,x in enumerate(levels):
            o[0]=x
            for j,z in enumerate(lines):
                o[d]=z
                results=[obj.ray_cast(o,v,465.)[0] for obj in surfaces]
                distances=[pos[axis]*along for pos in results if pos is not None]
                if distances:data[i,j]=min(distances)*along
        print(label,data.shape,round(float(np.nanmin(data)),2),round(float(np.nanmax(data)),2),flush=True)
        return data,lo
    trim=('Rolled piping','Oxblood','Seat back','Saddle thread')
    top=('Dashboard','Polished nickel','Obsidian','Brushed steel','Black rubber','Burr walnut')
    a,u=volume('rail',top,213.,(267,-246),(555,360),1.)
    b,v=volume('back',trim,-125.,(-285,89),(300,527),-1.)
    c,w=volume('cushion',trim,460.,(-208,-116),(215,364),1.)
    np.savez_compressed(FILE,rail=a,rail_min=u,back=b,back_min=v,cushion=c,cushion_min=w)
from functools import lru_cache
@lru_cache(None)
def field(name):
    from scipy.ndimage import gaussian_filter,distance_transform_edt,minimum_filter
    # A padded sleeve bridges thin grooves. Use the supporting crests of
    # the upholstery and a conservative radius for the piping.
    with np.load(FILE) as f:
        table=f[name].astype(float)
        lo=f[name+'_min']
    table*=(-1. if name=='back' else 1.)
    missing=~np.isfinite(table)
    table[missing]=table[tuple(distance_transform_edt(missing,return_distances=False,return_indices=True))][missing]
    if name=='rail':return gaussian_filter(minimum_filter(table,2),.81),lo
    return gaussian_filter(minimum_filter(table,(5,3)),1.32),lo
def height(name,x,y):
    from scipy.ndimage import map_coordinates
    table,lo=field(name)
    return map_coordinates(table,[(x-lo[0])/3.,(y-lo[1])/3.],order=1,mode='nearest')
def pad(q,name,mask,spacing,radius):
    # Smooth minimum at a hard stop. No visible crease at the onset of
    # loading, and no hard projected patch that inherits panel topology.
    ix=np.flatnonzero(mask>0.)
    x,d,h=q[ix].T
    axial=1 if name=='back' else 2
    side=-1 if name=='back' else 1
    bound=height(name,x,h if axial==1 else d)-spacing
    gap=side*q[ix,axial]-bound
    q[ix,axial]-=side*mask[ix]*np.logaddexp(0.,gap/radius)*radius

if __name__=='__main__':sample()
