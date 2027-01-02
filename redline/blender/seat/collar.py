"""Sweep the jaw, throat and vest through the filmed head turns.
Run with Blender after webmesh.py and score.cjs. All probes are in mm.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
from acting import score,turn,tendon,pose_shift,breathe

def patch(p,t):
    # Keep the jaw, entire neck, stand and first rib of the vest. The
    # buried edge of the bust ends inside the jacket, below the neckline.
    tri=t[((p[t,2]>-6.)&(p[t,2]<178.)&(abs(p[t,0]-NEUTRAL[0])<104.)).any(1)]
    ids,rev=np.unique(tri.ravel(),return_inverse=True)
    return p[ids].astype(float),rev.reshape(-1,3)
def high(k):
    e=entries()[k]
    return patch(np.load(TMP/'posed'/(e['key']+'.npy')),load(e)['tri'])
def web(k):
    with np.load(TMP/'web'/(k+'.npz')) as m:
        return patch(to_driver((np.rint(to_car(m['p'])*100.)*.00001).astype('f')*1000.),m['t'])

def moved(p,params,skin=False):
    f,a,n,b,lean,*_=params
    s=pose_shift(f,a,n,b,lean)
    h=neck_weight(p)[:,None] if skin else np.zeros((len(p),1))
    # No forearm falloff in this crop.
    v=lean*np.array([.187,.012,.043])
    r=p-FULCRUM
    if skin:
        tension=tendon(p)[int(a<v[0])][1]
        r=r+tension*abs(a-v[0])
    slip=np.array([6.65*lean,2.53*breathe(f)+1.27*lean,2.15*lean-1.82*breathe(f)])
    return turn(r,v*(1.-h)+h*[a,n,b])+FULCRUM+h*s+(1.-h)*slip
def measure(name,geom,parts,frames):
    from quality import make
    p,t=geom
    spans={k:[] for k in parts}
    spans['self']=[]
    for param in frames:
        r=moved(p,param,True)
        tree=make(r,t)
        for k,(cloth,tri) in parts.items():
            pairs=tree.overlap(make(moved(cloth,param),tri))
            if pairs:spans[k].append((param[0],p[t[[i for i,j in pairs]]].mean(1)))
        hits=[i for i,j in tree.overlap(tree) if i<j and not np.any(t[i,:,None]==t[j,None,:])]
        if hits:spans['self'].append((param[0],p[t[hits]].mean(1)))
    print('SWEEP',name,len(frames),'poses',len(t),'skin triangles',flush=True)
    for k,events in spans.items():
        # Retain a location in the bind frame for the pattern cutter.
        if not events:print(k,'clear');continue
        points=np.vstack([pts for f,pts in events])
        print(k,'poses',len(events),'region',bounds(points),'first',round(events[0][0],2),'last',round(events[-1][0],2))
    if '--strict' in sys.argv:assert not any(spans.values()),name
if __name__=='__main__':
    samples=score()
    if 'short' in sys.argv:samples=samples[::11]+[samples[-1]]
    # Also test both limits of the free orbit, with the gaze directed
    # down, and the resting exposure of the cursor-controlled wallpaper.
    samples+=[(0,*np.radians((a,p,b)),l) for a,p,b,l in [
        (35.,5.3,11.2,.52),(49.,6.6,11.4,.63),(36.,4.,11.65,.39),
        (48,2.8,6.6,0),(55,6.0,7.5,.83),(55,10.,6.5,.82),
        (55,0.,6.6,0.),(55,8.,5.,.37),(-23.,7.,-2.3,-.54),
        (-22.,-6.,-2.,-.42),(42.,-7.,5.,.5)]]
    if 'high' not in sys.argv:measure('WEB',web('skin'),{'collar':web('rib'),'vest':web('shirt')},samples)
    measure('HIGH',high(0),{'collar':high(81),'rib':high(94),'vest':high(93)},samples)
