"""Collision test against the captured high sculpt at the seated key.
Use the independent transient transfer cache, not a decimated preview."""
import os,sys,numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from coach import UP,geometry
root=Path(os.environ['REDLINE_TRANSFER'])/'raw'
def summary(p):
    return ' '.join(','.join(map(str,np.rint(a).astype(int))) for a in (p.min(0),p.max(0)))
def make(p,t):
    return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def capture(i):
    with np.load(root/(str(i)+'.npz')) as dump:
        p=dump['p'][:,[0,2,1]]*(-1.)+[-322.,1145.,418.]
        t=dump['t']
    return p,t,make(p,t),p.min(0),p.max(0)
def check():
    parts={i:capture(i) for i in (0,81,93,108,109,120,123,126,133,167,208,242,276,293,298,315)}
    for part,mat,i,p,n,uv,t in geometry():
        v=p@UP.T*1000.
        lo=v.min(0);hi=v.max(0);car=None
        for ix,(q,f,ref,a,b) in parts.items():
            if (b<lo).any() or (a>hi).any():continue
            if car is None:car=make(v,t)
            hits=ref.overlap(car)
            if not hits:continue
            bad=q[f[np.array(hits)[:,0]]].mean(1)
            print('HIT',ix,part,mat,i,len(bad),summary(bad))
if __name__=='__main__':check()
