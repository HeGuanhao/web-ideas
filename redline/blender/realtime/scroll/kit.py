"""Compact, registered close-up parts from the approved B2 transfer.

Inputs are the same arrays as edition.py, at full Blender resolution, before
simplification. Only these small binary deliveries are needed for an HTML build.
"""
import sys, gzip, json, hashlib, struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from coachwork import PARTS, KIND, source, points, CAR, HI, PALETTE, W
from collections import defaultdict
from scipy.spatial import cKDTree
OUT=Path(__file__).resolve().parent/'geometry'
ROOT=OUT.parents[3]
OUT.mkdir(exist_ok=True)
lock=read(ROOT/'masters/ensemble-v2.lock.json')
origin=read(HI/'registration.json')
assert lock['sha256']==origin['approved'] and lock['pose']==origin['pose']
assert hashlib.sha256((ROOT/'blender'/lock['filename']).read_bytes()).hexdigest()==lock['sha256']

def mesh(p,n,t,**other):
    return dict(p=p,n=n,t=t,**other)

def join(parts):
    if len(parts)==1:return parts[0]
    counts=np.cumsum([0]+[len(v['p']) for v in parts])
    attrs={key:np.concatenate([v[key] for v in parts]) for key in parts[0] if key!='t'}
    return dict(**attrs,t=np.concatenate([v['t']+i for i,v in zip(counts,parts)]))

def partial(d,t):
    j,r=subset(t)
    return {k:(v[j] if k!='t' else r) for k,v in d.items()}

def record(label,groups,drop=None):
    doc={'sha256':origin['approved'],'cuts':drop,'units':'m','surfaces':[]}
    body=[]
    def field(meta,name,array,width,scale=1):
        m=array.reshape(len(array),-1)
        a=np.rint(m*scale).astype(np.int64)
        g=a.copy();g[1:]-=a[:-1]
        body.append(np.ascontiguousarray(g.astype('<u'+str(width))).view(np.uint8).T.tobytes())
        meta[name]=[len(m),m.shape[1],width,scale]
    count=0
    for (role,target),values in groups.items():
        o=join(values)
        p=world(o['p'])
        t=o['t']
        n=unit(vector(o['n']))
        assert t.max()<len(p) and t.min()>=0
        mid=(p.min(0)+p.max(0))*.5
        scale=min(1e6,int(65520./np.ptp(p,axis=0).max()))
        item={'role':role,'name':target,'mid':mid.tolist(),'attributes':{}}
        meta=item['attributes']
        # 16-bit coordinates within local bounds. For a 130 mm glove this
        # yields about two microns per code. No quantization of bone matrices.
        field(meta,'p',p-mid,2,scale)
        field(meta,'n',n,2,30500)
        if 'uv' in o:field(meta,'uv',o['uv'],2,min(28000,int(32760./max(1,abs(o['uv']).max()))))
        if 'basis' in o:
            assert o['basis'].max()<65536
            field(meta,'base',o['basis'],2)
            field(meta,'blend',o['blend'][:,:2],1,255)
        if 'bone' in o:field(meta,'bone',o['bone'],1)
        field(meta,'tri',t,2 if len(p)<65536 else 4)
        count+=len(t);doc['surfaces'].append(item)
    raw=json.dumps(doc,separators=(',',':')).encode()
    data=gzip.compress(struct.pack('<I',len(raw))+raw+b''.join(body),compresslevel=8,mtime=0)
    (OUT/(label+'.r6')).write_bytes(data)
    print(label, 'parts',len(groups),'faces',count,'bytes',len(data),flush=True)

def fixture(i,key):
    a=source(i)
    if i==80 or i==84:pedal_links(a,i)
    d=points(a,key)
    if key=='carpet':
        x,y,z=d['p'].T
        d['uv']=np.stack([x,y-z*.62],1)/283.
    if key=='dash':
        x,y,z=d['p'].T
        d['uv']=np.stack([x-y*.21,z+x*.75],1)/332.
    if key=='walnut' and i==7:
        from surfaces import separate
        p,t=d['p'],d['t']
        q=(p-W)@X(-np.degrees(PITCH))
        uv=np.stack([np.arctan2(q[:,2],q[:,0]),np.arctan2(q[:,1],np.hypot(q[:,2],q[:,0])-190.)],1)[t]/(2.*np.pi)
        for j in range(2):
            m=uv[:,:,j];wrap=np.ptp(m,axis=1)>.5
            m[wrap]+=(m[wrap]<0.).astype(float)
        ids,t,uv=separate(t,uv)
        d=dict(p=p[ids],n=d['n'][ids],t=t,uv=uv*[3.,1.])
    return d

def pedal_links(a,number):
    # The buck has an unloaded static gaiter, flush against a solid bezel.
    # Keep the three original pedals and their exact tread planes. Return
    # the upper ends of the links a few mm forward of the panel so they
    # can swing through the full stroke. JS seats the flexible bellows.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    p=world(a['p'])
    t=a['c'][a['t']]
    links=coo_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,axis=1).ravel())),shape=(len(p),len(p)))
    _,labels=connected_components(links,directed=False)
    remove=np.zeros(len(t),bool)
    altered=0
    for index in np.unique(labels):
        ix=labels==index
        v=p[ix];height=np.ptp(v[:,1]);x=v[:,0].mean()
        if number==84:
            if len(v)==238 and height<.077:
                remove|=labels[t[:,0]]==index
                altered+=1
        elif height>.18 and np.ptp(v[:,0])<.023:
            # Bent nickel stock. Deform before splitting the loop normals.
            lift,mid=(.024,.400) if x>-.26 else (.014,.448) if x<-.37 else (.014,.442)
            def offset(y):
                return lift*smooth((y-mid+.080)/.075)*(1.-smooth((y-mid-.002)/.055))
            v[:,2]+=offset(v[:,1]);p[ix]=v
            corners=ix[a['c']]
            y=p[a['c'][corners],1]
            k=(offset(y+.0002)-offset(y-.0002))/.0004
            n=a['n'][corners]
            n[:,1]-=k*n[:,2];a['n'][corners]=unit(n)
            altered+=1
    assert altered==3,(number,altered)
    a['p']=(1000*p-O)@TURN
    a['t']=a['t'][~remove]

def fittings():
    # Each range in the checked Tour assembly was merged in source order.
    # Strip just the superseded faces, including the unanimated needles.
    parts=read(CAR/'tour/stats.json')['parts']
    cuts=defaultdict(list);total=defaultdict(int)
    groups=defaultdict(list)
    moving=set([80,82,83,84,85,*range(676,686),*range(701,711)])
    upgrade=set([0,1,3,4,5,6,7,81,86,87,88,89,90,91,711,712,713,714,715,716,717,718,719,720,721,722,723,724,725])
    seats={next(o['index'] for o in PARTS if o['group']==70 and o['mat']==e['mat']
                and o['name'][4:]==e['name'][9:]) for e in PARTS if e['group']==74}
    for index,num in parts.items():
        i=int(index);e=PARTS[i]
        if i in seats or e['group']==80:continue
        key=KIND[e['mat']] if i!=28 else 'dash'
        name='Body_'+key
        start=total[name];total[name]+=num
        if i not in moving and i not in upgrade:continue
        cuts[name].append([start,num])
        d=fixture(i,key)
        c=world(d['p'])[d['t']].mean(1)
        x,y,z=c.T
        roles=np.full(len(c),'case',dtype='<U10')
        if i in (80,82,83,84,85):
            # Keep the grommet, screws, hinge and mounting plate in place.
            swing=((y<.388)|((abs(x+.212)<.011)|(abs(x+.447)<.011))&(i==80))
            roles[(x>-.271)&swing]='throttle'
            roles[(abs(x+.447)<.054)&swing]='clutch'
        if 676<=i<=685:
            boot=(x<.146)&(z>-.003)&(z<.14)&(y>.472)
            if i in (676,683):roles[boot]='boot'
            if i in (678,679,680,681,682,684):roles[(y>.537)&(z<.145)]='stick'
        if 701<=i<=710:roles[:]='dial'+str((i-701)//2)
        for role in np.unique(roles):
            part=partial(d,d['t'][roles==role])
            groups[role,name].append(part)
    for k in cuts:
        d=np.load(CAR/'tour'/(k+'.npz'))
        assert len(d['t'])==total[k],(k,len(d['t']),total[k])
    record('cockpit',groups,cuts)
if __name__=='__main__' and 'cockpit' in sys.argv:fittings()

def transfer(d,src,offset):
    """Correspondence to the Detail mesh in the approved bind frame.
    Project in 3D, use normal agreement to disambiguate lips and the eyelids.
    Encode a barycentric triplet for GPU morph/skin reconstruction at load time.
    """
    p,n,faces=src['p'],src['n'],src['t']
    a,b,c=p[faces].transpose(1,0,2)
    cen=(a+b+c)/3.
    nn=n[faces].mean(1)
    tree=cKDTree(cen)
    ix=[];weight=[]
    for begin in range(0,len(d['p']),4096):
        v=d['p'][begin:begin+4096]
        nor=d['n'][begin:begin+4096]
        index=tree.query(v,k=20)[1]
        x=a[index];e=b[index]-x;f=c[index]-x
        y=v[:,None,:]-x
        ee=dot(e,e);ef=dot(e,f);ff=dot(f,f)
        det=np.maximum(ee*ff-ef*ef,1e-14)
        ye=dot(y,e);yf=dot(y,f)
        r=(ye*ff-yf*ef)/det
        s=(yf*ee-ye*ef)/det
        w=np.stack([1-r-s,r,s],-1).clip(0.,1.)
        w/=w.sum(-1)[...,None]
        error=np.sum((e*w[:,:,1:2]+f*w[:,:,2:3]-y)**2,axis=2)
        cost=error+.007*(1.-dot(nn[index],nor[:,None,:]))**2
        j=np.arange(len(v));k=cost.argmin(1)
        ix.append(faces[index[j,k]])
        weight.append(w[j,k])
    ids=np.vstack(ix)
    w=np.vstack(weight)
    if 'uv' in src and 'uv' not in d:
        uv=np.sum(src['uv'][ids]*w[:,:,None],axis=1)
        # Split the occasional high triangle which bridges two UV islands.
        # Keep the high position and normal. Borrow coordinates locally.
        t=d['t']
        bad=np.max(np.ptp(uv[t],axis=1),axis=1)>.08
        if bad.any():
            from surfaces import separate
            tr=uv[t]
            at=tree.query(d['p'][t[bad]].mean(1))[1]
            j=faces[at]
            m=src['uv'][j]
            v=d['p'][t[bad]]-p[j][:,:1]
            a=p[j[:,1:]]-p[j][:,:1]
            s=v@np.linalg.pinv(a,rcond=1e-4)
            tr[bad]=m[:,:1]+s@(m[:,1:]-m[:,:1])
            keep,tri,uv=separate(t,tr)
            d={**d,'p':d['p'][keep],'n':d['n'][keep],'t':tri}
            w=w[keep];ids=ids[keep]
        d['uv']=uv
    return dict(**d,basis=ids+offset,blend=w)

def threads(i):
    # Original saddle / apron / welt stitches. The general Tour decimator
    # drops these submillimetre thread splines. Make just five sides on
    # the web, preserving the authored lift, endpoints and varying gauge.
    a=raw(i)
    assert np.all(np.diff(a['offset'])==6)
    p=a['p'].reshape(-1,6,3)
    radius=a['r'].reshape(-1,6)
    tangent=unit(p[:,5]-p[:,0])
    normal=unit(np.cross(tangent,np.eye(3)[np.argmin(abs(tangent),1)]))
    binormal=np.cross(tangent,normal)
    angles=np.arange(5)*(2*np.pi/5.)
    ring=normal[:,None]*np.cos(angles)[None,:,None]+binormal[:,None]*np.sin(angles)[None,:,None]
    keep=[0,1,4,5]
    pos=p[:,keep,None]+radius[:,keep,None,None]*ring[:,None,:,:]
    ids=np.arange(len(pos)*20).reshape(-1,4,5)[:,:-1]
    nei=np.roll(ids,-1,2)
    tri=np.stack([ids,nei,ids+5,ids+5,nei,nei+5],axis=-1).reshape(-1,3)
    return mesh(pos.reshape(-1,3),np.tile(ring[:,None,:,:],(1,4,1,1)).reshape(-1,3),tri)

def portrait():
    from model import panel
    from textures import iris_uv
    from surfaces import separate
    from retarget import morph
    groups=defaultdict(list)
    count=defaultdict(int)
    def emit(role,label,o):
        print(role,label,len(o['p']),len(o['t']), flush=True)
        groups[role,'Driver_'+label].append(o)
    for i in [0,1,8,208,242]:
        a=raw(i)
        for slot,(key,low) in enumerate(panel(i)):
            p,n,t=a['p'],a['n'],a['t']
            if i==0:
                j,t,uv=separate(t,a['uv'])
                uv[:,1]=1.-uv[:,1]
                d=mesh(p[j],n[j],t,uv=uv)
            elif i in (1,8):
                # The posterior half of the closed globe cannot enter a shot.
                keep=head_frame(p)[:,1]>75.0
                take,tr=subset(t[keep[t].any(1)])
                d=mesh(p[take],n[take],tr,uv=iris_uv(i,p[take]))
            else:
                take,tr=subset(t[a['mat']==slot])
                d=mesh(p[take],n[take],tr)
            d=transfer(d,low,count[key])
            emit('head' if i<10 else 'hand',key,d)
            count[key]+=len(low['p'])
    # Frame, nose saddle, lenses, hoop. The tiny rivets are batched with
    # glove hardware in B2 so the original rivet batch remains active.
    for i in list(range(19,41))+[276,277,289,293,294,296,297,298,299,311,315,316,318,319]:
        key=str(cage(i)['kind'])
        if key=='pin':continue
        a=raw(i)
        for slot,label in enumerate(['silver','band'] if i==40 else [key]):
            t=a['t'][a['mat']==slot] if i==40 else a['t']
            take,tr=subset(t)
            o=mesh(a['p'][take],a['n'][take],tr)
            bind=4 if i<41 else 13 if i<298 else 16
            # Use the sock binding at the calf end, the shoe end at the ankle.
            bone=np.full(len(take),bind,'B')
            if i in (297,319):
                m=morph(i);low=cage(i)
                j=cKDTree(low['p']).query(o['p'])[1]
                bone=m['ids'][j,0]
            emit('head' if i<41 else 'feet',label,dict(**o,bone=bone))
    for base,bone in [(276,13),(298,16)]:
        for step in (4,5,7,9,11,16):
            a=raw(base+step)
            o=mesh(a['p'],a['n'],a['t'])
            emit('feet','burnish',dict(**o,bone=np.full(len(o['p']),bone,'B')))
        for step in (2,3,6,8,10,12,14,15,19):
            o=threads(base+step)
            emit('feet','cobbler',dict(**o,bone=np.full(len(o['p']),bone,'B')))
    record('portrait',groups)
if __name__=='__main__' and 'portrait' in sys.argv:portrait()

def comb():
    # Extra B2 fibres for the face crop. Keep the original groom and
    # per-fibre colour, no photographic overlay or replacement silhouette.
    from grooming import optical
    rng=np.random.default_rng(9728)
    allowed={56:71,57:124,58:151,59:159,60:144,61:156,62:510,
        63:586,64:615,65:612,66:93,67:215,68:136,69:147,70:260,71:56,
        72:49,73:94,74:32,75:99,76:57,77:65,78:45,79:21,80:431}
    R=np.load(SOURCE/'bind.npy')[4,:3,:3]
    bins=[]
    for i,num in allowed.items():
        d=raw(i)
        offset=d['offset']
        steps=18 if i in [63,64,65,69,70] else 9 if i in [62,80] else 13
        indices=rng.choice(len(offset)-1,num,replace=False)
        p=np.linspace(offset[indices],offset[indices+1]-1,steps).T
        j=p.astype(int);k=np.minimum(j+1,len(d['p'])-1)
        pts=mix(d['p'][j],d['p'][k],p-j).reshape(-1,3)
        n,a=optical(head_frame(pts))
        nm=(n@R.T)
        # Gentle lift separates threads from the coarser cards beneath.
        lift=.61 if i not in (62,80) else .26
        w=world(pts+nm*lift)
        rad=d['r'][j]*(1.-p+j)+d['r'][k]*(p-j)
        rad*=rng.uniform(.88,1.55,(num,1))
        shade=.264+.826*a**1.16
        shade*=np.repeat(d['light'][indices]**.73,steps)
        shade*=np.repeat(rng.uniform(.83,1.16,num),steps)
        shade*=np.tile(.76+.24*ease(np.linspace(0.,1.,steps),0.,.36),num)
        bins.append((num,steps,w.reshape(num,steps,3),rad,shade.reshape(num,steps)))
    centre=np.array([-.308,1.328,.586])
    data=[];offset=0;runs=[]
    for num,steps,w,r,l in bins:
        p=np.rint((w-centre)*112000).astype(int)
        assert abs(p).max()<=32766
        p[:,1:]-=p[:,:-1]
        buf=p.astype('<i2').reshape(-1,3).copy().view(np.uint8)
        size=(r.reshape(-1,1)*1100).round().clip(1,255).astype('B')
        light=(l.reshape(-1,1)*148).round().clip(1,255).astype('B')
        data.append(np.hstack([buf,size,light]));runs.append([num,steps])
    block=np.vstack(data)
    header=json.dumps({'runs':runs,'origin':centre.tolist(),'samples':len(block),
        'scale':112000,'sha256':origin['approved']},separators=(',',':')).encode('ascii')
    compressed=gzip.compress(struct.pack('<I',len(header))+header+block.T.tobytes(),compresslevel=8,mtime=0)
    (OUT/'fibres.r6').write_bytes(compressed)
    print('Extra fibres:',sum(allowed.values()),len(block),len(compressed))
if __name__=='__main__' and 'fibres' in sys.argv:comb()
