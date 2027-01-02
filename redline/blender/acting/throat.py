"""Reconstruct the sliding plane between the jaw and jugular notch in each
pose. A shared material chart, in mm, keeps the small thyroid relief attached
to the skin. No correction touches the mandible, vest, stripes or collar.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage3 import *
from cuesheet import FIRST,LAST,STILL,LENGTH
from scipy.interpolate import LinearNDInterpolator,CubicSpline
from scipy.ndimage import gaussian_filter1d

ROOT=WORK/'neckB'

def patch():
    with np.load(ROOT/'base.npz') as z:
        ids=z['ids'];q=z['q'].astype(float)
    x,d,h=rest(0)[ids].T
    active=ease(h,121.5,142.)*ease(h,210.4,201.5)*ease(abs(x),38.,17.5)*ease(d,16.,30.)*ease(d,74.,66.)
    use=active>1.e-7
    # Cross sections at the under-jaw plane and the anterior chest.
    # Smooth only transversely. Do not average across the animation.
    g=(d>5.)&(d<79.)&(h>118.)&(h<218.)&(abs(x)<56.)
    interp=LinearNDInterpolator(np.c_[x[g],h[g]],q[:,g].transpose(1,0,2))
    grid=np.arange(-43.,44.)
    def span(h0,sigma):
        a=interp(grid,np.full(len(grid),h0))
        assert np.isfinite(a).all()
        b=gaussian_filter1d(a,sigma=sigma,axis=0,mode='nearest')
        return CubicSpline(grid,b)(x[use]).transpose(1,0,2)
    top=span(126.,4.1)
    low=span(208.,4.4)
    X=x[use];H=h[use]
    t=(H-126.)/(208.-126.)
    k=t*(1.-t)*4.
    # A slight curved course toward the sternum. The airway occupies
    # space even with the head rotated and dipped. Preserve a subtle
    # V of the thyroid cartilage, drawn along the local forward axis.
    w=(t+.13*k*(t-.27))[None,:,None]
    target=top+(low-top)*w
    target[:,:,1]=top[:,:,1]*(1.-t)+low[:,:,1]*t-k*(10.0-.8*(t-.5))
    target[:,:,2]=top[:,:,2]*(1.-t)+low[:,:,2]*t+k*1.45
    mid=top[:,np.argmin(np.abs(X)),0]
    yaw=np.clip((mid-17.)/27.,0.,1.)[:,None]
    relief=4.32*bell(X/9.1)*bell((H-155.+.23*abs(X))/10.5)
    relief+=1.15*bell(X/16.)*bell((H-154.)/19.)
    relief+=1.72*bell((abs(X)-30.+t*22.)/6.8)*bell((H-165.)/31.)
    relief-=.48*bell((abs(X)-20.+t*12.)/4.9)*bell((H-166.)/20.)
    target[:,:,0]+=relief*(.14+.29*yaw)
    target[:,:,1]+=relief*(.99-.09*yaw)
    delta=(target-q[:,use])*active[use,None]
    delta[-1]=delta[0]
    return ids[use],delta,q[:,use]

def bake():
    ids,move,q=patch()
    w=samples(0)[ids]
    M=np.load(ROOT/'matrices.npy')
    assert M.shape==(LENGTH+1,COUNT,4,4)
    raw=[]
    for i,m in enumerate(M):
        A=(w@m[:,:3,:3].reshape(COUNT,9)).reshape(-1,3,3)
        raw.append(np.linalg.solve(A,move[i,:,:,None])[...,0])
    Y=np.array(raw).reshape(len(raw),-1)
    e,U=np.linalg.eigh(Y@Y.T)
    for K in range(4,15):
        a=U[:,-K:][:,::-1].copy()
        a/=np.abs(a).max(0)
        a[-1]=a[0]
        b=np.linalg.pinv(a)@Y
        err=length((a@b-Y).reshape(len(raw),-1,3)).max()
        print('fit',K,'max residual mm',err,flush=True)
        if err<.009:break
    assert err<.01
    np.savez(ROOT/'fairing.npz',ids=ids,axes=b.reshape(K,-1,3).astype('f'),rates=a,
             reference=move[STILL-FIRST].astype('f'))
    print('neck vertices',len(ids),'peak',np.max(length(move)),'mm')
    v=rest(0)[ids]
    j=np.argmin(v[:,0]**2+(v[:,2]-np.arange(124.,206.,5.)[:,None])**2,1)
    for f in (61,131):
        print(f,'centre mm',np.round((q+move)[f-FIRST,j].T,1))

if __name__=='__main__':bake()
