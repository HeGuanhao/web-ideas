"""Separate closeup set in the seated frame. Re-use only the upper GLB trim.
The photographic crop has no driveable floor, chassis or running gear.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import *
from quality import make
SHELL=np.array([-78.,79.,47.])
def translate(q,n,key):
    # Narrow the outside skin below the driver's sill to let the four
    # fingertips clear it. Preserve the opposite side and glass as a unit.
    q=q.astype(float)
    u=ease(q[:,0],336.,571.)
    deriv_n=np.clip((q[:,0]-336.)/235.,0.,1.)
    q[:,0]-=64.*u
    n[:,0]/=(1.-64./235.*6.*deriv_n*(1.-deriv_n))
    # Extend the upper glazing to eye height without moving the base of
    # the screen or the door lip. The mirror and frame travel with the glass.
    if key.startswith('Shell'):
        pane=(q[:,1]>310.)&(q[:,1]<925.)&(q[:,0]>-1065.)&(q[:,0]<411.)
        if key.endswith('Obsidian coachwork'):pane&=q[:,2]<64.
        v=np.clip((306.-q[:,2])/397.,0.,1.)*pane
        # Preserve the small rigid assemblies mounted on the top rail.
        v=np.where((abs(q[:,0]+385.)<167.)&(q[:,2]<20.)&pane,1.,v)
        q[:,2]-=v*132.
        q[:,1]-=v*46.
    return q+SHELL,unit(n)
def parts(source):
    asset=source/'upper-cabin.npz'
    if not asset.is_file():asset=HERE/'sources'/'upper-cabin.npz'
    with np.load(asset,allow_pickle=False) as raw:
        for j,k in enumerate(raw['materials'].tolist()):
            if 'Tyres' in k or 'wheels' in k or 'Laced' in k:continue
            v=raw['q'+str(j)]
            n=raw['n'+str(j)].astype(float)
            t=raw['t'+str(j)]
            if k.startswith('Cabin'):
                # Omit the duplicate driver's inner door trim, seat, dash
                # instruments and lower wall. The load-bearing door pad
                # and new shaft remain attached to the fitted driver.
                p=v[t].mean(1)
                needed=(p[:,0]<-331.)|((p[:,1]>496.)&(p[:,2]<436.))|((p[:,1]<-532.)&(p[:,0]<270.))
                t=t[needed]
                if not len(t):continue
            ids,remap=np.unique(t.ravel(),return_inverse=True)
            pos,normal=translate(v[ids],n[ids],k)
            yield k,pos,remap.reshape(-1,3).astype('i'),normal
def inspect(source):
    player=[]
    for idx in (0,81,108,109,120,123,126,133,167,208,242,276,298):
        q=np.load(OUT/'panels'/(str(idx)+'.npy'))
        f=load(BIND[idx])['tri'].astype('i')
        player.append((idx,q,f,make(q,f)))
    hits=[]
    for k,q,t,n in parts(source):
        tree=make(q,t)
        for i,p,f,ref in player:
            collision=ref.overlap(tree)
            if not collision:continue
            bad=p[f[np.asarray(collision)[:,0]]].mean(1)
            print('CUT',k,i,len(bad),bounds(bad))
            hits.append((k,i,len(bad)))
    print('CROPPED BODY',len(hits),'flags')
if __name__=='__main__':inspect(Path(sys.argv[-1]))
