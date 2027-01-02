"""Build draw cages, retaining source IDs for skin, UVs and corrective transfer."""
from common import *
import subprocess
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
from gesture import groups_for,PIVOTS
from loops import face

class Reduce:
    """Single WASM worker. Index-only collapses preserve all selected samples."""
    def __init__(self):
        self.node=subprocess.Popen(['node',str(CODE/'reduce.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        self.file=RT/f'reduce-{os.getpid()}.bin'
    def __call__(self,p,t,attrs,count,locks=None,flags=('RegularizeLight','PreserveFolds')):
        if len(t)<=count:return t
        attr=np.ascontiguousarray(np.column_stack(attrs),dtype='<f4')
        assert np.isfinite(attr).all() and attr.shape[1]<=32
        if locks is None:locks=np.zeros(len(p),'B')
        with self.file.open('wb') as f:
            for data,dtype in [(t,'<u4'),(p,'<f4'),(attr,'<f4'),(locks,'B')]:
                np.asarray(data,dtype=dtype).tofile(f)
        self.node.stdin.write(json.dumps(dict(file=str(self.file),nv=len(p),nt=len(t),stride=attr.shape[1],count=count,flags=flags))+'\n')
        self.node.stdin.flush()
        line=self.node.stdout.readline()
        if not line:raise RuntimeError('Mesh simplification stopped')
        size,err=json.loads(line)
        return np.fromfile(self.file,'<i4').reshape(size,3)
    def close(self):
        self.node.stdin.close()
        assert self.node.wait()==0
        self.file.unlink(missing_ok=True)

def separate(t,uv):
    # Only duplicate UV discontinuities. Loop and vertex IDs remain traceable.
    keys=np.column_stack((t.ravel(),np.rint(uv.reshape(-1,2)*100000.).astype('i')))
    _,k,f=np.unique(keys,axis=0,return_index=True,return_inverse=True)
    return t.ravel()[k],f.reshape(-1,3).astype('i'),uv.reshape(-1,2)[k]

def unfold(st,t):
    # The source has a few inverted sub-pixel UVs inside the punctum.
    # Repair only the offending texel fan, fixing the seam boundary.
    uv=st.astype('d').copy()
    # Work in UV space only. The geometric seam remains welded.
    for k in range(64):
        a,b,c=uv[t].transpose(1,0,2)
        u=b-a;v=c-a
        bad=(u[:,0]*v[:,1]-u[:,1]*v[:,0])<=2.e-10
        if not bad.any():break
        for ids in t[bad]:
            tri=uv[ids]
            grad=(np.roll(tri,-1,0)-np.roll(tri,1,0))[:,::-1]*[1.,-1.]
            area=(grad*tri).sum()*.5
            if area<8.e-10:uv[ids]+=grad*((8.e-10-area)/np.sum(grad**2))
    log('UV repairs',k,'passes',bad.sum(),'remaining','peak',round(float(length(uv-st).max()*2048),3),'texels')
    assert not bad.any()
    return uv

def palette(i,e):
    g,n=e['group'],e['name']
    if i==0:return 'complexion',0
    if i in (1,8):return 'iris',3100
    if i in (3,10):return 'cornea',620
    if i in (4,11):return 'lashline',690
    if i in (6,13):return 'lid',520
    if i in (7,14):return 'tear',360
    if g==4:
        if 'Lens ' in n:return 'optics',304
        if 'stud' in n or 'rivet' in n:return 'pin',96
        return 'acetate',2050 if 'Frame' in n else 280 if 'nose rest' in n else 320
    if i==40:return 'hoop',1130
    if i==41:return 'roots',1320
    if g==6:return 'locks',0
    if g==7:
        if i==81:return 'stand',3500
        if i in (93,94):return 'vest',1560 if i==93 else 572
        if i==86:return 'ruby',580
        return 'pin',206
    if g==8:
        if i in (108,109):return 'jersey',15300
        if i in (110,113,123,126):return 'ribbon',0
        if i in (120,133):return 'rib',0
        if i in (97,103):return 'waist',780
        if i in (146,158):return 'links',2240
        if any(word in e['materials'][0] for word in ('Wire','Nickel')):return 'brass',211
        return 'piping',398 if 'welt' in n else 240
    if g==10:
        if i==167:return 'twill',12900
        if any(k in n for k in ('Outseam','Leg opening','Pocket   /   slant')):return 'piping',296
        return None
    if g==11:
        if i in (208,242):return ('nappa' if i==208 else 'grip'),19200 if i==208 else 11900
        if 'fastener' in n:return ('pin' if 'rim' in n else 'brass'),124
        if 'strap' in n:return 'belt',530
        if 'pin tuck' in n:return 'welt',246
        if 'turned edge' in n:return 'gusset',274
        return 'belt',248
    if g==12:
        if 'last' in n:return 'shoe',2160
        if any(k in n for k in ('outsole','stacked heel','sock')):return 'sole',543
        if any(k in n for k in ('apron','welt','saddle')):return 'burnish',337
    return None

def tape(i,data):
    # Parallel arcs across a nine-column sewn tape. Keep both selvedges.
    n=len(data['p'])//9
    ids=np.arange(len(data['p'])).reshape(n,9)
    ids=ids[np.unique(np.r_[np.arange(0,n,2),n-1])][:,[0,2,4,6,8]]
    ix=np.arange(ids.size,dtype='i').reshape(ids.shape)[:-1,:-1].ravel()[:,None]
    t=np.vstack([ix+[0,5,6],ix+[0,6,1]])
    uv=np.zeros((len(data['p']),2));uv[data['t']]=data['uv']
    j=ids.ravel();p=data['p'][j];N=data['n'][j]
    if np.median(dot(vnorm(p,t),N))<0:t=t[:,::-1].copy()
    return dict(j=j,p=p,n=N,t=t,uv=uv[j])

def cuff(i,data):
    # Keep the folded edge and one surface sample per two ribs. The relief
    # in the normal map supplies the 118 courses, even at the open edge.
    p=data['p'].reshape(29,826,3)
    smoothed=gaussian_filter1d(p,3.9,axis=1,mode='wrap').reshape(-1,3)
    n=vnorm(smoothed,data['t'])
    q=np.array([0,1,3,5,8,11,14,17,20,23,25,26,27,28])
    h=np.arange(60)*14%826
    j=(826*q[:,None]+h).ravel()
    a=np.arange(len(j)).reshape(len(q),60)[:-1,:-1].ravel()[:,None]
    t=np.vstack([a+[0,1,61],a+[0,61,60]])
    if np.median(dot(vnorm(smoothed[j],t),n[j]))<0:t=t[:,::-1].copy()
    arc=length(np.diff(p[q][:,h],axis=0)).mean(1)
    uv=np.stack([np.tile(np.linspace(0.,1.,60),len(q)),np.repeat(np.r_[0.,-np.cumsum(arc)]/149.,60)],axis=1)
    return dict(j=j,p=smoothed[j],n=n[j],t=t.astype('i'),uv=uv)

def lock_mesh(i,data):
    # Rebuild hair as tapered cross sections. All seams close on the same
    # meridian. Tangents follow the curve through its bend and split ends.
    p=data['p'];N=data['n']
    r=data['t']//24
    valid=np.zeros(len(p)//24,bool)
    valid[np.min(r,axis=1)[np.ptp(r,axis=1)==1]]=True
    begin=np.r_[0,np.flatnonzero(~valid[:-1])+1]
    detail=i in (48,49,50,52,54)
    w=8 if detail else 6
    parts=[];tris=[];out=[];k=0
    for first,last in zip(begin,np.r_[begin[1:],len(valid)]):
        n=last-first
        if n<2:continue
        # More sections on the part and flicks in the silhouette.
        steps=min(n,max(5,int(np.ceil(n*(.52 if detail else .40)))))
        rows=np.rint(np.linspace(0,n-1,steps)).astype('i')
        s=np.arange(w+1)
        j=(first+rows[:,None])*24+(s*(24//w)%24)[None,:]
        parts.append(j.ravel())
        a=np.arange(j.size).reshape(j.shape)[:-1,:-1].ravel()[:,None]+k
        tris.extend([a+[0,1,w+2],a+[0,w+2,w+1]])
        out.append(np.stack([np.tile(s/w,steps),np.repeat(rows/(n-1),w+1)],1))
        k+=j.size
    j=np.concatenate(parts)
    t=np.vstack(tris).astype('i')
    if np.median(dot(vnorm(p[j],t),N[j]))<0:t=t[:,::-1].copy()
    return dict(p=p[j],n=N[j],j=j,t=t,uv=np.vstack(out))

def guard(i,d):
    """Metric changes over the actual range. Unplayed standing B is excluded."""
    pts=d['p'].astype(float)
    lock=np.zeros(len(pts),'B');attrs=[]
    S=np.ptp(pts,axis=0).max()
    if i in (108,109,208,242,167,81,93):
        w=samples(i)
        attrs.append(w[:,np.max(w,axis=0)>.001]*.028)
    if i in (108,109):
        mask=load(BIND[i])['group_Armscye']>.5
        lock[mask]=1
        for f in (61,173):
            attrs.append((np.load(WORK/f'probe/{i}-{f}.npy')-pts)*(2.15/S))
        tape=np.vstack([raw(j)['p'][::4] for j in ((123,126) if i==108 else (110,113))])
        reach=cKDTree(tape).query(pts)[0]
        attrs.append(ease(reach,16.,.65)*.0065)
    if i in (208,242):
        groups,arc=groups_for(BIND[i])
        z=PIVOTS[np.maximum(0,groups),:,2]
        knuckle=length(np.column_stack([np.min(abs(arc[:,None]-z),1),np.zeros(len(groups))]))
        attrs.append(ease(knuckle,7.,.8)*(groups>=0)*.0048)
        if i==208:
            board=np.load(next(CACHE.glob('car_*Obs*.npz')))
            import point_cloud_utils as pc
            for f in (163,167,173,178):
                target=np.load(WORK/f'probe/{i}-{f}.npy').astype('d')
                attrs.append((target-pts)*(3.1/S))
                points=np.flatnonzero((target[:,2]>390.)&(groups>=0))
                dist=pc.closest_points_on_mesh(target[points],board['v'],board['t'])[0]
                lock[points[dist<1.25]]=1
    if i in (1,8):
        base=np.load(LAB/f'eye-{i}-Base.npy')
        attrs.extend([base*.024,np.load(LAB/f'eye-{i}-Emission.npy')*.011])
    if i in (293,315):
        lock[np.argmax(pts[:,2])]=1
    return lock,attrs

def panel(worker,i,d,name,count):
    p,n,t=d['p'],d['n'],d['t']
    if i==0:
        t,uv=face(d)
        j,t,st=separate(t,uv)
        return dict(p=p[j],n=n[j],t=t,j=j,uv=unfold(st,t))
    if name=='ribbon':return tape(i,d)
    if name=='rib':return cuff(i,d)
    if name=='locks':return lock_mesh(i,d)
    lock,attrs=guard(i,d)
    norm_scale=.009 if i in (108,109,167) else .013 if i in (208,242) else .02
    attrs.append(n*norm_scale)
    st=None
    cut=i in (40,208,242)
    if cut or 'uv' in d:
        coords=d['uv'] if 'uv' in d else np.zeros((*t.shape,2))
        if cut:coords=np.broadcast_to(np.stack((d['mat'],np.zeros(len(t))),axis=1)[:,None,:],(*t.shape,2))
        j,t,st=separate(t,coords)
        if not cut:
            attrs.append(np.zeros_like(n)[:,:2])
            scale=.12 if i in (108,109,167,93) else .025
    else:j=np.arange(len(p))
    attributes=np.column_stack(attrs)[j]
    if st is not None and not cut:attributes[:,-2:]=st*scale
    assert attributes.shape[1]<=32,(i,attributes.shape)
    low=worker(p[j],t,[attributes],count,lock[j])
    if not len(low):raise RuntimeError(i)
    keep,t=subset(low);a=j[keep]
    part=dict(p=p[a],n=n[a],t=t,j=a)
    if cut:
        mat=st[keep,0].astype('i')
        assert not np.any(np.ptp(mat[t],axis=1))
        part['material']=mat
    elif st is not None:part['uv']=st[keep]
    return part

def main(ids):
    from collections import Counter
    worker=Reduce();stats=Counter()
    try:
        for i in ids:
            e=BIND[i]
            if e['kind']!='MESH':continue
            spec=palette(i,e)
            if not spec:continue
            name,count=spec
            d=raw(i);target=panel(worker,i,d,name,count)
            stats[name]+=len(target['t'])
            if i in (0,1,8,81,108,109,120,167,208,242):log(i,name,len(d['t']),'->',len(target['t']))
            save(CAGE/f'{i}.npz',**target,kind=name)
    finally:worker.close()
    log('Bodies',sum(stats.values()),stats)
if __name__=='__main__':main(chosen(range(len(BIND))))
