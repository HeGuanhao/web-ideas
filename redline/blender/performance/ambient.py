"""Project the quiet take onto the approved GLB blendshapes, without a second mesh."""
import sys,json,bpy
import numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from breeze import SETTLE,PERIOD,OVERLAP,N
from animate import drapery
CACHE=HERE.parent/'scratch'/'breeze'
def basis(name):
    m=bpy.data.objects[name].data
    keys=m.shape_keys.key_blocks
    b=np.zeros((len(keys),len(m.vertices)*3),'f')
    for i,block in enumerate(keys):block.data.foreach_get('co',b[i])
    return (b[1:]-b[0]).astype(float)
def project(label,tracks):
    gram=np.zeros((7,7))
    dot=np.zeros((PERIOD+OVERLAP,7))
    sq=np.zeros(PERIOD+OVERLAP)
    n=0
    for name,values in tracks.items():
        b=basis(name)
        obs=values[-len(sq):].reshape(len(sq),-1).astype(float)
        gram+=b@b.T
        dot+=obs@b.T
        sq+=(obs*obs).sum(1)
        n+=b.shape[1]//3
    k=dot@np.linalg.inv(gram)
    q=np.clip(k,-1.,1.)
    err=sq+np.sum((q@gram-2*dot)*q,axis=1)
    rms=1000.*np.sqrt(err.mean()/n)
    print('MOTION',label,'verts',n,'variance retained',(1.-err.mean()/sq.mean()).round(6),
       'RMS mm',round(float(rms),4),'peak weights',np.round(np.abs(k).max(0),3),flush=True)
    assert np.isfinite(q).all()
    a=np.linspace(0,1,OVERLAP)[:,None]
    f=a*a*(3-2*a)
    loop=q[:PERIOD].copy()
    loop[:OVERLAP]=q[PERIOD:]*(1-f)+q[:OVERLAP]*f
    v=np.diff(np.vstack([loop,loop[:1]]),axis=0)
    dist=np.sqrt(np.sum((v@gram)*v,axis=1)/n)*1000.
    print('MOTION',label,'step rms mm, p50, p95, max, join',np.round([*np.percentile(dist,[50,95]),dist.max(),dist[-1]],4))
    assert dist[-1]<dist.max()*1.001 and dist.max()<.95
    return loop.round(6).ravel().tolist(),float(rms)
if __name__=='__main__':
    doc={'frames':PERIOD,'solverRate':42}
    with np.load(CACHE/'locks.npz') as locks:
        doc['Breeze'],hair_error=project('Breeze',locks)
    doc['Jersey'],cloth_error=project('Jersey',drapery(CACHE))
    assert hair_error<.7 and cloth_error<.34,(hair_error,cloth_error)
    text='// Quiet take. Frames 43–504 of breeze.py, including a one-second loop seam.\n'
    text+='globalThis.RedlineBreeze='+json.dumps(doc,separators=(',',':'))+';\n'
    path=HERE.parents[1]/'models'/'breeze.js'
    if '--' in sys.argv and 'trial' in sys.argv:path=CACHE/'breeze.js'
    path.write_text(text,'utf-8',newline='\n')
    print('WROTE',path)
