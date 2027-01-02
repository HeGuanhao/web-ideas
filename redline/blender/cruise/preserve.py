"""One-time extraction of the approved glove poses and console meshes.
Do not silently change the frozen reference data after edits to the car.
Requires an original GLB export when regenerating cockpit-parts.npz.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy import *
from buck import parse_original

def save():
    target=HERE/'sources'
    target.mkdir(exist_ok=True)
    glove=target/'grips.npz'
    if not glove.exists():
        entries={e['key']:np.load(TMP/'posed'/(e['key']+'.npy')) for e in BIND if e['group']==11}
        assert len(entries)==68
        np.savez_compressed(glove,**entries)
    parts=target/'cockpit-parts.npz'
    if not parts.exists():
        data={}
        labels=[]
        for k,n,p,t in parse_original():
            if k not in ('pedals','wheel'):continue
            i=str(len(labels))
            data['p'+i]=p
            data['t'+i]=t
            labels.append([k,n])
        assert {k for k,n in labels}=={'pedals','wheel'}
        np.savez_compressed(parts,labels=np.array(labels),**data)
    for path in [glove,parts]:print(path.name,path.stat().st_size)
if __name__=='__main__':save()
