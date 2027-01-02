"""Skin-first transfer in the B2 bind frame.

Solve the residual in each vertex's pre-skin space. The temporal basis is
factored from the actual 192 samples, not from a transfer to a single still.
Each basis has a conventional glTF morph channel. Never ship sampled meshes.
"""
from common import *
from joints import REF, RIGID, weights4,dense,skin_at

BASIS=RT/'morphs'
BASIS.mkdir(exist_ok=True,parents=True)
def morph(i):
    with np.load(BASIS/f'{i}.npz',allow_pickle=False) as f:return dict(f)
def profile(i):
    # max basis count, fitting tolerances (mm), normal contribution (mm/rad).
    if i==0:return 12,.012,.24
    if i in (1,3,8,10):return 6,.009,.29
    if i in range(4,19):return 7,.009,.055
    if i in (108,109):return 8,.075,.83
    if i in (110,113,123,126):return 7,.049,.58
    if i in (120,133):return 5,.068,0.
    if i==208:return 9,.012,.134
    if i in range(209,242):return 6,.028,.1
    if i==242:return 4,.03,.1
    return 5,.083,.16

def residual(i,d,M,w,path):
    src=np.load(path,mmap_mode='r')
    F,V=LENGTH,len(w)
    cap,goal,scale=profile(i)
    p=d['p'].astype('d');n=d['n'].astype('d')
    arm=src[REF,0].astype('d')
    val=np.empty((F,V,6),'f')
    for k in range(F):
        A=skin_at(M[k],w)
        r=A[:,:,:3]
        # The cuff is a resampled folded surface. Transport the smoothed
        # rest offset with the forearm, not with a world-axis displacement.
        rhs=src[k,0]-A[:,:,3]
        mat=np.linalg.inv(r)
        val[k,:,:3]=(mat@rhs[...,None])[...,0]-arm
        val[k,:,3:]=unit((mat@src[k,1,...,None])[...,0])-n if scale>0 else 0.
    val[REF]=0.
    return val

def factor(i,val):
    cap,goal,scale=profile(i)
    # Give every mode the same practical peak weight, preserving signed
    # trajectories. Sparse thresholds are applied after this normalization.
    val[:,:,3:]*=scale
    a=val.reshape(LENGTH,-1)
    cov=np.zeros((LENGTH,LENGTH))
    for u in range(0,a.shape[1],6000):
        b=a[:,u:u+6000].astype(float)
        cov+=b@b.T
    e,x=np.linalg.eigh(cov)
    rates=x[:,::-1][:,:cap].copy()
    axes=(rates.T@a).reshape(cap,-1,6)
    norm=np.maximum(1.e-10,abs(rates).max(0))
    rates/=norm;axes*=norm[:,None,None]
    peak=np.max(length(val[:,:,:3]))
    # Check every time sample, with separate budgets for glints and skin.
    b=val.copy()
    for k in range(cap+1):
        if k: b-=np.multiply.outer(rates[:,k-1].astype('f'),axes[k-1].astype('f'))
        if k<cap and (np.max(abs(b[:,:,:3]))>goal or (scale and np.mean(b[:,:,3:]**2)>(.012*scale)**2)):
            continue
        if k<cap and np.max(length(b[:,:,:3]))>goal:continue
        break
    rates=rates[:,:k].copy()
    axes=axes[:k].copy()
    rates[REF]=0.
    if scale:
        val[:,:,3:]/=scale;axes[:,:,3:]/=scale
    # Half a hundredth of a millimetre is a fraction of one pixel at the
    # closest inspection. Use finer thresholds around lashes and contact pads.
    step=.0015 if i<=18 or i==208 else .006
    axes[:,:,:3]=np.rint(axes[:,:,:3]/step)*step
    axes[:,:,:3][length(axes[:,:,:3])<step*2.2]=0.
    axes[:,:,3:]=np.rint(axes[:,:,3:]*384.)/384.
    axes[:,:,3:][length(axes[:,:,3:])<.0105]=0.
    # Recompute the residual after pruning. These numbers do not include
    # deviations between source samples that the cage already removed.
    for j in range(k):
        val-=np.multiply.outer(rates[:,j].astype('f'),axes[j].astype('f'))
    err=length(val[:,:,:3])
    ang=np.degrees(length(val[:,:,3:]))
    stats=dict(keys=k,initial=round(float(peak),5),active=int(np.sum(np.any(axes!=0,axis=2))),
               pre_skin_error_mm=np.percentile(err,[95,99,100]).round(5).tolist(),
               normal_chord_deg=np.percentile(ang,[95,99,100]).round(4).tolist())
    return rates,axes,stats

def fit(i,M):
    d=cage(i)
    ind,mass=weights4(i,d)
    path=MOTION/f'{i}.npy'
    data=dict(ids=ind,mass=mass)
    report={'keys':0}
    if path.exists():
        w=dense(ind,mass)
        values=residual(i,d,M,w,path)
        rates,axes,report=factor(i,values)
        if len(axes):data.update(rates=rates,shape=axes[:,:,:3],normal=axes[:,:,3:])
    if report['keys'] or i in (0,208,242):log(i,report['keys'],report['initial'],'->',report['pre_skin_error_mm'],'normal',report['normal_chord_deg'][:2])
    save(BASIS/f'{i}.npz',**data)
    return report

def top():
    M=np.load(RIGID)['relative']
    out={}
    for i in chosen(list_cages()):
        out[str(i)]=fit(i,M)
    if len(sys.argv)==1:write(RT/'morph-metrics.json',out,True)
    log('Corrective channels',sum(m['keys'] for m in out.values()),sum(m.get('active',0) for m in out.values()),'samples')
if __name__=='__main__':top()
