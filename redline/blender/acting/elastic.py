"""Pose-space shape correctives fitted to the original B2 surface.

For each vertex, the desired local gradient is the closest rotation of the
seated-to-new transport. A screened edge solve softly restores local distances
at straining joints. The independent sewing meshes and curves are bound to the
same triangles, including offset normal transport. The solve is offline.
"""
from carriage import *
from scipy import sparse,linalg
from scipy.sparse.linalg import splu
from scipy.ndimage import gaussian_filter1d
import point_cloud_utils as pc

TRIMS={0:[],108:[102,*range(123,133)],109:[96,*range(110,120)],208:[*range(209,217)]}
ROOT=WORK/'fit'
PREFIX={0:'Throat',108:'Door sleeve',109:'Wheel sleeve',208:'Wrist'}

def influence(i,p,q,w):
    x,d,h=p.T
    a,b,z=q.T
    if i==0:
        jaw=62.6+58.95*ease(d,-18.,66.)+4.94*ease(d,36.,67.)
        return ease(h,jaw-6.,jaw+15.)*ease(z,20.,-9.)*ease(h,207.,178.)
    if i==208:
        return ease(h,742.,776.)*ease(h,829.,811.)*ease(z,350.,336.)
    # Isolate the bearing surface, inside of the collar, waist and zipper.
    # The biceps and side fronts can redistribute tension onto a longer run.
    gain=ease(sym(i)*a,38.,104.)*ease(h,140.,182.)*ease(h,690.,620.)
    gain*=ease(b,-301.,-255.)
    if i==108:gain*=1.-ease(z,327.,348.)*ease(a,227.,271.)
    gain*=np.maximum(ease(abs(x),73.,158.),ease(h,431.,285.))
    return gain

def screen(i,p,q,w,tri):
    g=influence(i,p,q,w)
    keep=np.flatnonzero(g>.008)
    coord=np.full(len(q),-1,dtype=int);coord[keep]=np.arange(len(keep))
    c=tri[(g[tri]>.008).any(1)]
    edges=c[:,[[0,1],[1,2],[0,2]]].reshape(-1,2)
    edges=np.unique(np.sort(edges,1),axis=0)
    e=edges[(g[edges]>.008).any(1)]
    a,b=e.T
    span=q[b]-q[a]
    # The scan's densest regions (ears, web and jacket stitching) must
    # not overpower a long edge simply because there are more samples.
    lengths=length(span)
    mean=.5*np.bincount(e.ravel(),weights=np.repeat(lengths,2),minlength=len(q))
    count=.5*np.bincount(e.ravel(),minlength=len(q))
    pitch=mean[keep]/np.maximum(count[keep],1.)
    stiffness=1./np.maximum(.28,lengths)**1.7
    E=sparse.csr_matrix((np.tile([-1.,1.],len(e)),(np.repeat(np.arange(len(e)),2),e.ravel())),shape=(len(e),len(p)))
    E=E[:,keep];gradient=E.T.multiply(stiffness[None,:]).tocsc()
    rad={0:36.5,108:34.,109:29.,208:16.5}[i]
    density=2.65*np.maximum(pitch,.2)**.3/(rad**2)
    spring=density*(1.+(1.-g[keep])**3*140.)
    L=splu((gradient@E+sparse.diags(spring)).tocsc(),permc_spec='MMD_AT_PLUS_A')
    affected=np.unique(e);mapto=np.zeros(len(p),dtype=int);mapto[affected]=np.arange(len(affected))
    A=mapto[a];B=mapto[b]
    def fit(M,raw):
        R=M[:,:3,:3]@np.transpose(TRANSFORMS[:,:3,:3],(0,2,1))
        F=(w[affected]@R.reshape(len(w.T),9)).reshape(-1,3,3)
        for _ in range(2):
            F=1.5*F-.5*(F@F.transpose(0,2,1)@F)
        exact=((F[A]+F[B])@span[...,None]).squeeze(-1)*.5
        u=np.zeros_like(q)
        u[keep]=L.solve(gradient@(exact-(raw[b]-raw[a])))
        return u*g[:,None]
    return fit

def larynx(p,s):
    # In profile the thyroid cartilage rolls into the cricoid and windpipe.
    # The chin leaving the collar previously created a second ledge below
    # that ridge. Ease the upper bulge, and restore volume under it.
    x,d,h=p.T
    direct=.78*(1.-s['head'])+.22*s['turn']
    visible=ease(d,14.,48.)*ease(h,118.,132.)*ease(h,204.,186.)
    ridge=-2.11*bell((h-144.6)/13.8)*bell(x/21.2)
    base=3.25*bell((h-177.)/20.2)*bell((x+8.7)/36.4)
    soften=.397*bell((h-161.6)/15.32)*bell((x+17.9)/27.)
    return xyz(.13,.89,.297)*(direct*visible*(ridge+base+soften))[:,None]

def interior(i,p,q,w,faces):
    # Opposing radii of the elbow. More flexion gathers the existing
    # compression folds. The taut outer run does not acquire new ripples.
    v=load(BIND[i])
    grid=np.flatnonzero((v['group_Sleeve']>.5)&(v['group_Armscye']<.5)).reshape(200,112)
    rib=np.zeros_like(q)
    rib[grid]=q[grid]-gaussian_filter1d(q[grid],4.12,axis=0,mode='nearest')
    side=i-108
    a,b,c=GOAL[side,:3];inside=unit(unit(a-b)+unit(c-b))
    d=(q-b)@inside
    y=p[:,2]
    fold=ease(y,359.,474.)*ease(y,659.,575.)*ease(d,-16.,61.)
    if i==108:fold*=ease(q[:,2],342.,310.)
    # Breathing moves the upper rib cage underneath the front, leaving
    # both zipper tapes aligned and the hem and armholes seated.
    x,depth,h=p.T
    inspiration=ease(abs(x),23.,75.)*ease(abs(x),176.,129.)*ease(depth,1.,80.)*bell((h-318.)/116.)
    air=xyz(.45*sym(side),1.38,-.74)*inspiration[:,None]
    def move(s):
        flexion=angle(s['arms'][side])-angle(GOAL[side])
        return rib*(fold*flexion*.037)[:,None]+air*s['breathe']
    return move

def basis(states,i):
    # Choose reference channels from kinematics, not from the render cameras.
    selected={0:[2,3,4],108:[0,1,2,5,6],109:[0,1,2,8,9],208:[6,7]}[i]
    features=[]
    for s in states:
        m=[]
        for j in selected:
            M=s['mat'][j];R=TRANSFORMS[j]
            m.extend(((M[:3,:3]-R[:3,:3])*90.).ravel())
            centre=SPINE[j] if j<5 else BASE[(j-5)//3,(j-5)%3]
            m.extend(((M-R)@np.r_[centre,1.])[:3])
        if i in (108,109):m.append(1.9*s['breathe'])
        features.append(m)
    Y=np.array(features)
    Y[STILL-FIRST]=0.;Y[-1]=Y[0]
    U,sv,_=np.linalg.svd(Y,full_matrices=False)
    n={0:7,108:6,109:6,208:4}[i]
    Q=U[:,:n]
    _,_,piv=linalg.qr(Q.T,pivoting=True,mode='economic')
    anchors=piv[:n]
    rates=Q@np.linalg.inv(Q[anchors])
    rates[STILL-FIRST]=0.;rates[-1]=rates[0]
    print(i,'poses',FRAMES[anchors], 'basis rms',np.sqrt(np.mean((Y-rates@Y[anchors])**2)).round(5),flush=True)
    return anchors,rates

def inv_skin(delta,w,m):
    A=(w@m[:,:3,:3].reshape(len(m),9)).reshape(-1,3,3)
    return np.linalg.solve(A,delta[:,:,None])[:,:,0]

def plane(x):
    n=unit(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]));v=unit(x[:,1]-x[:,0])
    return np.stack((v,np.cross(n,v),n),axis=-1)

def save_fields(i,primary,fields):
    fields=np.array(fields,dtype='f')
    active=length(fields).max(1)>.002
    if not active.any():return
    np.savez(ROOT/f'{primary}_{i}.npz',active=active,delta=fields[active])

def fit_part(states,i):
    indices,rates=basis(states,i)
    keys=[states[k] for k in indices]
    p=rest(i);q=b2(i);w=samples(i);v=reverse(q,w)
    tri=load(BIND[i])['tri'].astype('i')
    fix=screen(i,p,q,w,tri)
    wrinkle=interior(i,p,q,w,tri) if i in (108,109) else lambda s:0.
    raw=[];goal=[];corr=[]
    for s in keys:
        M=s['mat']
        r=skin(v,w,M)
        shift=fix(M,r)+wrinkle(s)
        if i==0:shift+=larynx(p,s)
        raw.append(r);goal.append(r+shift)
        corr.append(inv_skin(shift,w,M))
    print('adjust',i,'mm',np.round([length(d).max() for d in corr],3),flush=True)
    save_fields(i,i,corr)
    np.savez(ROOT/f'{i}.npz',rates=rates,frames=FRAMES[indices],names=[PREFIX[i]+f' / {k}' for k in FRAMES[indices]])
    for j in TRIMS[i]:
        u=b2(j);ww=samples(j);z=reverse(u,ww)
        # Every point of a stripe, leather strap or thread follows the same
        # base triangle. Retain actual piping height along the moved normal.
        distance,k,a=pc.closest_points_on_mesh(u,q,tri)
        face=tri[k]
        foot=q[face]
        off=u-(foot*a[:,:,None]).sum(1)
        initial=(plane(foot).transpose(0,2,1)@off[:,:,None])
        fields=[]
        for s,mesh in zip(keys,goal):
            M=s['mat']
            ref=mesh[face]
            moved=(ref*a[:,:,None]).sum(1)+(plane(ref)@initial)[:,:,0]
            amount=ease(distance,9.,3.5)
            if i==208:amount*=.93
            delta=(moved-skin(z,ww,M))*amount[:,None]
            fields.append(inv_skin(delta,ww,M))
        save_fields(j,i,fields)
    # Record the response on *all* edges of the active region, avoiding
    # tiny bevels, for a like-for-like out-of-sample strain comparison.
    a,b=np.unique(np.sort(tri[:,[[0,1],[1,2],[0,2]]].reshape(-1,2),1),axis=0).T
    d=length(q[b]-q[a]);ok=(d>.33)&(influence(i,p,q,w)[a]>.12)
    a,b,d=a[ok],b[ok],d[ok]
    report={}
    for f in (61,85,100,108,118,131,143,165,178,195,220,232,244,252):
        r=states[f-FIRST]
        before=skin(v,w,r['mat'])
        after=skin(v+np.tensordot(rates[f-FIRST],corr,1),w,r['mat'])
        def strain(g):return abs(length(g[b]-g[a])/d-1.)*100.
        report[f]=[[float(x) for x in np.percentile(strain(k),[50,95,99.9,100])] for k in (before,after)]
    print('p95 and p999',i,np.max(list(report.values()),axis=0)[:,1:3].round(2).tolist(),flush=True)
    (ROOT/f'strain_{i}.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    ROOT.mkdir(exist_ok=True,parents=True)
    states=path()
    for i in map(int,sys.argv[1:] or TRIMS):fit_part(states,i)
