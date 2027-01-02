"""Coordinate conventions and file names of the REDLINE B2 transfer."""
from pathlib import Path
import sys, os, json, math, time
import numpy as np

CODE = Path(__file__).resolve().parent
sys.path.insert(0,str(CODE.parent/'acting'))
from stage3 import *
from cuesheet import notes, STILL, FIRST, LAST, FPS, LENGTH
RT = Path(os.getenv('REDLINE_TRANSFER', WORK/'transfer')).resolve()
SOURCE = RT/'raw'
CAGE = RT/'cages'
MOTION = RT/'targets'
UV = RT/'atlas'
LAB = RT/'bakes'
for folder in (SOURCE,CAGE,MOTION,UV,LAB):
    folder.mkdir(parents=True,exist_ok=True)
# Change of basis between driver millimetres and right-handed glTF metres.
YUP = np.array([[1.,0.,0.],[0.,0.,1.],[0.,-1.,0.]])
TURN = YUP @ np.diag(AXIS)
O = YUP@ZERO
def vector(p):
    return p@TURN.T
def world(q):
    return (vector(q)+O)*.001
def write(file,v,pretty=False):
    file.write_text(json.dumps(v,ensure_ascii=False,indent=2 if pretty else None,separators=(',',':')),encoding='utf-8')
def read(file):
    return json.loads(file.read_text(encoding='utf-8'))
def raw(i):
    with np.load(SOURCE/f'{i}.npz',allow_pickle=False) as r:
        return dict(r)
def cage(i):
    with np.load(CAGE/f'{i}.npz',allow_pickle=False) as r:
        return dict(r)
def save(file,**a):
    np.savez(file,**{k:(v.astype('f') if isinstance(v,np.ndarray) and v.dtype==np.dtype('d') else v) for k,v in a.items()})
def log(*args):
    print(*args,flush=True)
def vnorm(p,t):
    a,b,c=p[t].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    out=np.stack([np.bincount(t.ravel(),weights=np.repeat(v,3),minlength=len(p)) for v in n.T],axis=1)
    return unit(out)
def smooth(x):
    return ease(x,0.,1.)
def head_frame(p):
    ref=np.load(SOURCE/'bind.npy',allow_pickle=False)[4]
    return (p-ref[:3,3])@ref[:3,:3]
def subset(t):
    a,b=np.unique(t,return_inverse=True)
    return a,b.reshape(t.shape).astype('i')
def unique_triangles(t):
    # An edge collapse can leave opposite faces of a subpixel tube as the
    # same triangle twice. All such surfaces are already two-sided.
    # Keep the earliest winding, just like Blender's mesh validation.
    _,idx=np.unique(np.sort(t,axis=1),axis=0,return_index=True)
    return t[np.sort(idx)] if len(idx)!=len(t) else t
def list_cages():
    return sorted(int(p.stem) for p in CAGE.glob('*.npz') if p.stem.isdecimal())
def chosen(default):
    return list(map(int,sys.argv[1:])) if len(sys.argv)>1 else default
