"""Intersection audit on cage triangles in driving coordinates, no cuts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bindings import *
from quality import make
from buck import parse
def read(i):
    f=OUT/'panels'/(str(i)+'.npy')
    return np.load(f).astype(float) if f.exists() else evaluate(i)
def inspect():
    meshes={}
    for i in (0,81,93,94,103,108,109,110,113,120,123,126,133,167,208,242,276,297,298,319):
        e=BIND[i];p=read(i);t=load(e)['tri'];tree=make(p,t)
        meshes[i]=tree,p,t
        pairs=np.array(tree.overlap(tree))
        if not len(pairs):continue
        a,b=pairs[pairs[:,0]<pairs[:,1]].T
        bad=~(t[a,:,None]==t[b,None,:]).any(axis=(1,2))
        if bad.any():print('SELF',i,bad.sum(),bounds(p[t[a[bad]]].mean(1)),flush=True)
    for a,b in ((0,81),(0,93),(0,94),(0,108),(0,109),(108,109),(108,123),(108,126),
        (109,110),(109,113),(108,167),(109,167),(108,208),(109,242),(208,133),(242,120),(167,276),(167,298)):
        sa,p,t=meshes[a];sb=meshes[b][0]
        hits=sa.overlap(sb)
        if hits and (a,b)==(108,109):
            # The two halves share an exact edge along the centre back.
            # Keep point contacts, near misses and interior intersections.
            _,other,tf=meshes[b]
            def sewn(l,r):
                same=np.all(p[t[l],None,:]==other[tf[r]][None,:,:],axis=2)
                return int(same.any(1).sum())==2
            hits=[(l,r) for l,r in hits if not sewn(l,r)]
        if hits:
            bad=np.array(hits)[:,0]
            print('PAIR',a,b,len(bad),bounds(p[t[bad]].mean(1)),flush=True)
    for k,n,p,t in parse():
        if k not in ('pedals','wheel'):continue
        q=pedal(p) if k=='pedals' else wheel(p)
        tree=make(q,t)
        for i in ((167,293,315) if k=='pedals' else (109,120,167,242)):
            if i in meshes:s,v,f=meshes[i]
            else:v=read(i);f=load(BIND[i])['tri'];s=make(v,f)
            hits=s.overlap(tree)
            if hits:print(k,i,n,len(hits),bounds(v[f[np.asarray(hits)[:,0]]].mean(1)))
if __name__=='__main__':inspect()
