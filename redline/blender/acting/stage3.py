"""Shared measurements for motion on the B2 driver. Units are mm in the car frame."""
from pathlib import Path
import sys,json
import numpy as np
from cuesheet import ACT,WORK
CR=ACT.parent/'cruise'
sys.path.insert(0,str(CR))
from bindings import *
sys.path.insert(0,str(ACT))
CACHE=WORK/'survey'
def b2(i):
    return np.load(CACHE/f'{i}.npy')
def seat_reference(i,sc):
    v=b2(i)
    if i==0 and 'neck revision' in sc:
        with np.load(WORK/'neckB/fairing.npz') as correction:
            v=v.astype(float,copy=True)
            v[correction['ids']]+=correction['reference']
    return v
def samples(i):
    v=rest(i); e=BIND[i]
    w=weights(v,e['group'],e['name'])
    if e['kind']=='MESH':
        w=np.rint(1024.*w)
        w/=w.sum(1,keepdims=True)
    return w
def rotated(src,r):
    return src@r.T
def offmesh(sc):
    hidden=[]
    for e in BIND:
        ob=sc.objects.get(e['name'])
        if ob is None:continue
        for m in ob.modifiers:
            if m.type in ('SUBSURF','SOLIDIFY','BEVEL','WEIGHTED_NORMAL') and m.show_viewport:
                hidden.append(m)
                m.show_viewport=False
    return hidden
def windows(sc):
    return any(c.name.startswith('73 ') for c in sc.collection.children)
def pos(g):
    v=np.empty((len(g.data.attributes['position'].data),3),'f')
    g.data.attributes['position'].data.foreach_get('vector',v.ravel())
    mat=np.array(g.matrix_world)
    return local(v@mat[:3,:3].T+mat[:3,3])
def triangles(g):
    g.data.calc_loop_triangles()
    t=np.empty((len(g.data.loop_triangles),3),'i')
    g.data.loop_triangles.foreach_get('vertices',t.ravel())
    return t
def read_matrix(g):
    return np.array(g.matrix_world)[:3,:3]
