"""Generate the seated preview GLB from the same sections as the Cycles file.

Each surface is reduced separately. Project normals, portrait masks and cloth
coordinates from the high cage, then integrate a short AO lobe in seated space.
The groom is stored as indexed line lists and expanded into tapered strips by
the preview, so the guide data never has to be duplicated in the download.
"""
import sys, os, time, gzip, base64, math
from collections import defaultdict
import fast_simplification as fs
import point_cloud_utils as pc
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from pose import *
import groom
import window
import gesture

CACHE=TMP/'web'
CACHE.mkdir(exist_ok=True)
START=time.time()
def log(*a):print('%5.1fs'%(time.time()-START),*a,flush=True)

# The same compact attribute layout is also read by the depth-only pass.
ORDER='skin eye lid wet lash brow acetate lens nickel inlay root mantle fibre flyaway knit stripe rib shirt tab metal seam pants leather suede boot thread'.split()
MATS={name:i for i,name in enumerate(ORDER)}
HEADS=set(ORDER[:14])
FIBRES={'lash','brow','fibre','flyaway','thread'}
LABELS={
 'skin':'d9a092','eye':'674635','lid':'241825','wet':'b47b74',
 'lash':'25191a','brow':'30242a','acetate':'15101a','lens':'544959',
 'nickel':'c5c3c9','inlay':'ac1722','root':'8f858c','mantle':'cfc8c7',
 'fibre':'e7dfde','flyaway':'f8ede9','knit':'201e24','stripe':'e8e0d6',
 'rib':'1c1921','shirt':'f1eee9','tab':'ac171c','metal':'aeacaa',
 'seam':'1c1217','pants':'222127','leather':'211d23','suede':'292429',
 'boot':'1c171a','thread':'6a585a'}
def plan(e):
    i=int(e['key']);k=e['group'];n=e['name'];m=e['materials'][0]
    if e['kind']!='MESH':return None
    if k==1:return 'skin',73500
    if k==2:
        if 'Globe' in n:return 'eye',4200
        if 'Lash line' in n:return 'lid',1100
        if 'Meniscus' in n:return 'wet',824
        if 'Tear film' in n:return 'wet',630
        return None
    if k==4:
        if 'Lens' in n:return 'lens',568
        if 'nickel' in m:return 'nickel',212
        if 'nose rest' in n:return 'acetate',570
        return 'acetate',3000 if 'Frame' in n else 1250
    if k==5:return 'nickel',2080
    if k==6:
        if i==41:return 'root',2750
        return 'mantle',max(500,int(len(load(e)['tri'])*(.247 if i in [48,49,50,52,54] else .145)))
    if k==7:
        if i==81:return 'rib',7600
        if i==86:return 'tab',1620
        if i in (91,92):return 'metal',400
        if 'Insert' in n:return 'shirt',2100
        return None
    if k==8:
        if 'sewn jacket' in n:return 'knit',38400
        if 'racing line' in n:return 'stripe',4100
        if 'folded rib' in n:return 'rib',6330
        if 'Hem' in n:return 'rib',840
        if 'Zip' in n and 'chain' in n:return 'metal',5550
        if 'Wire' in m or 'Nickel' in m:return 'metal',420
        if 'pocket' in n:return 'seam',535
        if 'cord' in n.lower():return 'seam',300
        if 'armhole' in n:return 'seam',970
        return 'seam',570
    if k==10:
        if 'continuous' in n:return 'pants',14840
        if 'back' in n or 'hem' in n:return None
        return 'seam',315
    if k==11:
        if 'continuous' in n:return 'leather',39200
        if 'fastener' in n:return 'metal',255
        if 'brushed' in m:return 'suede',910
        if 'Welt' in m:return 'seam',735
        return 'leather',1340
    if k==12:
        if 'last' in n:return 'boot',2750
        if 'outsole' in n:return 'boot',675
        if 'heel' in n:return 'boot',480
        if 'sock' in n:return 'pants',152
        if 'apron' in n or 'saddle' in n:return 'boot',390
    return None

def safe_normals(p,t):
    n=pc.estimate_mesh_vertex_normals(p,t,weighting_type='area')
    bad=~np.isfinite(n).all(axis=1)|(np.linalg.norm(n,axis=1)<.25)
    if np.any(bad):n[bad]=[0.,1.,0.]
    return unit(n)

def folded_cuff(e,high,tri):
    """Keep each ring of the folded rib and rebuild the wale with normals.

    An unconstrained simplifier joins neighbouring raised wales, producing
    patches which catch light in blocks. Sample 118 meridians with the same
    angle on each cross section. Roll the fine ribs on the surface in GLSL.
    """
    from scipy.ndimage import gaussian_filter1d
    rows,cols,segments=29,826,118
    assert len(high)==rows*cols
    filtered=gaussian_filter1d(high.reshape(rows,cols,3),3.55,axis=1,mode='wrap')
    n=safe_normals(filtered.reshape(-1,3),tri).reshape(rows,cols,3)
    # Duplicate only one meridian for the UV seam.
    sel=np.arange(segments+1)*7%cols
    p=filtered[:,sel].reshape(-1,3)
    n=n[:,sel].reshape(-1,3)
    idx=np.arange(rows*(segments+1),dtype=np.int32).reshape(rows,segments+1)
    start=idx[:-1,:-1].reshape(-1,1)
    t=np.concatenate([start+[0,1,segments+2],start+[0,segments+2,segments+1]])
    if '.R' in e['name']:t=t[:,::-1].copy()
    # UV.v follows the length of the folded fabric, not world height.
    length=np.linalg.norm(np.diff(filtered[:,::7],axis=0),axis=-1).mean(axis=1)
    v=np.r_[0,-np.cumsum(length)]/149.
    data=np.zeros((len(p),4))
    data[:,0]=np.tile(np.linspace(0.,1.,segments+1),rows)
    data[:,1]=np.repeat(v,segments+1)
    data[:,2]=1.
    return dict(p=p,n=n,t=t,data=data)

def geom(e,mat,budget):
    v=load(e)
    high=np.ascontiguousarray(posed(e));tri=v['tri'].astype('i')
    cloth=OUT/(e['key']+'.uv.npy')
    if cloth.exists():v['uv']=np.load(cloth)
    if mat=='rib' and 'folded rib' in e['name']:return folded_cuff(e,high,tri)
    normal=safe_normals(high,tri)
    features=np.zeros((len(high),4))
    if mat=='skin':
        features[:,0]=v.get('T-zone',0)
        features[:,1]=v.get('Pore weight',0)
        features[:,2]=np.clip(v['Clay concentration']*.52,0,1)
        features[:,3]=v.get('Lip mask',0)
    if mat=='leather':
        # Leather construction markers stay independent of the animated
        # joint weights. The palm is brushed. The raised tucks are polished.
        if 'Phalanges' in v:
            features[tri.ravel(),0]=np.repeat(v['mat'].astype(float),3)
            h=v['p'][:,2]
            features[:,1]=ss(h,844.,902.)
            if '.L' in e['name']:
                # The short section under the rolled band used to be
                # covered by the ribbed cuff. Negative Y is bare wrist.
                features[:,1]-=ss(h,805.,794.)
        elif 'pin tuck' in e['name']:features[:,0]=-1.
        elif 'strap' in e['name']:features[:,0]=-2.
    if mat=='mantle':
        # A longitudinal derivative follows the groom through its bend.
        nf=high.reshape(-1,24,3)
        rings=np.arange(len(nf))
        pairs=tri//24
        keep=np.zeros(len(nf),bool)
        keep[np.min(pairs,axis=1)[np.ptp(pairs,axis=1)==1]]=True
        root=np.r_[0,np.flatnonzero(~keep[:-1])+1]
        hairEnds=np.r_[root[1:],len(nf)]
        for start,end in zip(root,hairEnds):
            count=end-start
            if count<2:continue
            a=slice(start*24,end*24)
            features[a,0]=np.tile(np.arange(24)/24.,count)
            features[a,1]=np.repeat(np.linspace(0,1,count),24)
            features[a,2]=float(start%17)/16.
        return groom.mantle(high,normal,features,root,hairEnds,int(e['key']) in [48,49,50,52,54])
    if len(tri)>budget*1.06:
        p,t=fs.simplify(high,tri,target_count=int(budget),agg=5.4)
        if len(t)==0:return
        p=np.ascontiguousarray(p,dtype='d');t=t.astype('i')
        _,it,s=pc.closest_points_on_mesh(p,high,tri)
        k=tri[it]
        # A few co-planar cap fans have zero-area source triangles.
        # For those vertices borrow the nearest corner's attributes.
        bad=~np.isfinite(s).all(axis=1)|(abs(s).max(axis=1)>2.)
        if np.any(bad):
            k[bad]=cKDTree(high).query(p[bad])[1][:,None]
            s[bad]=[1.,0.,0.]
        sample=lambda a:np.sum(a[k]*s[:,:,None],axis=1)
        n=unit(sample(normal))
        data=sample(features)
        ids=it
        use=(np.linalg.norm(n,axis=1)<.75)|(~np.isfinite(n).all(axis=1))
        if np.any(use):n[use]=safe_normals(p,t)[use]
    else:
        p=high;t=tri;n=normal;data=features
        ids=np.zeros(len(p),int);ids[tri.ravel()]=np.repeat(np.arange(len(tri)),3)
    if mat=='nickel' and e['group']==5:
        data[:,2]=v['mat'][ids]
    if mat=='stripe':
        # Keep thread at a fixed offset above the reduced double knit.
        p=p+.36*n
    if mat=='skin':
        # Keep the skin boundary close to the original socket surface.
        x,d,h=((p-NEUTRAL)/HEAD_SCALE).T
        eye=ss(d,63,78)*ss(abs(abs(x)-30),22,14)*ss(abs(h-15),10,4)
        p+=n*(eye*.018)[:,None]
    if mat in ('stripe','shirt','knit','rib','tab','pants') and 'uv' in v:
        # At pattern boundaries split shared points at texture discontinuities.
        # Extrapolate UVs within the nearest original high-res triangle.
        _,f,_=pc.closest_points_on_mesh(p[t].mean(1),high,tri)
        a,b,c=np.moveaxis(high[tri[f]],1,0)
        u,w=b-a,c-a
        dot=lambda a,b:np.sum(a*b,axis=-1)
        uu,uw,ww=dot(u,u)[:,None],dot(u,w)[:,None],dot(w,w)[:,None]
        delta=p[t]-a[:,None,:]
        du,dw=dot(delta,u[:,None,:]),dot(delta,w[:,None,:])
        det=np.maximum(uu*ww-uw**2,1e-10)
        s=(du*ww-dw*uw)/det;r=(dw*uu-du*uw)/det
        a,b,c=np.moveaxis(v['uv'][f],1,0)
        st=a[:,None,:]+s[...,None]*(b-a)[:,None,:]+r[...,None]*(c-a)[:,None,:]
        primary=np.zeros((len(p),2))
        primary[t.ravel()]=st.reshape(-1,2)
        data[:,:2]=primary
        mask=np.linalg.norm(st-primary[t],axis=-1)>.25
        if np.any(mask):
            org=t[mask];t=t.copy()
            t[mask]=len(p)+np.arange(len(org))
            p=np.vstack([p,p[org]]);n=np.vstack([n,n[org]])
            data=np.vstack([data,data[org]])
            data[-len(org):,:2]=st[mask]
    return dict(p=p,n=n,t=t,data=data)



def guides(e):
    n=e['name'];k=e['group'];i=int(e['key'])
    if k==6:
        rate=.081;steps=13;gain=4.68
        if 'Nape' in n:rate,steps=.044,11
        if 'Crown' in n:rate=.067
        if 'Temple' in n:rate,steps,gain=.229,12,3.91
        if 'Part' in n:rate,steps=.116,16
        if n.startswith(('Part  /  left','Part  /  crescent')):
            rate,steps,gain=.275,19,3.84
        if 'Forelock' in n:rate,steps,gain=.206,16,4.05
        if 'Breeze' in n or 'Air ' in n or 'filaments' in n:
            rate,steps,gain=.235,14,2.65
        if 'Hairline' in n:rate,steps,gain=.158,10,3.84
        if 'wisps' in n or 'Contour' in n or 'silhouette' in n:gain=3.3
        name='fibre' if gain>3.8 else 'flyaway'
    elif k==3:name,rate,steps,gain='brow',1.,6,2.64
    elif k==2 and 'lashes' in n:name,rate,steps,gain='lash',1.,7,1.23 if 'Upper' in n else 1.33
    elif (k==7 or k==11) and not 'top cotton' in n:
        name,rate,steps,gain='thread',1.,4,1.37
    elif k==8 and ('cuff join' in n or 'racing line' in n or 'armhole' in n):
        name,rate,steps,gain='thread',1.,3,1.38
    else:return
    v=load(e);q=posed(e)
    off=v['offset']
    rng=np.random.default_rng(7845+i)
    pick=np.sort(rng.choice(len(off)-1,round((len(off)-1)*rate),replace=False))
    offset=off[pick]
    length=np.diff(off)[pick]
    t=np.linspace(0,1,steps)
    g=offset[:,None]+(length[:,None]-1)*t[None,:]
    a=np.floor(g).astype(int);b=np.minimum(a+1,len(q)-1)
    pos=mix(q[a],q[b],g-a)
    width=(v['r'][a]*(1-g+a)+v['r'][b]*(g-a))*gain
    if k==6:
        width=width*HEAD_SCALE*(.8+.5*rng.random(len(pick))[:,None])
        width*=1.-.71*ss(t,.74,1.)
    tang=unit(np.gradient(pos,axis=1))
    light=v['light'][pick] if 'light' in v else rng.random(len(pick))*.3+.46
    if name=='brow':light*=12.
    if name=='lash':light=light*0.+(.76 if 'Upper' in n else .21)
    # Width in mm, distance from root, reflectance and per-guide phase.
    attrs=np.zeros((*width.shape,4))
    attrs[:,:,0]=width
    # A negative curve parameter denotes warm ivory topstitching.
    attrs[:,:,1]=-(1.+t) if k==8 and 'racing line' in n else t
    attrs[:,:,2]=np.clip(light[:,None]*.703,0.,1.)
    attrs[:,:,3]=rng.random(len(pick))[:,None]
    gids=np.arange(len(width)*steps,dtype='i').reshape(width.shape)
    lines=np.column_stack([gids[:,:-1].ravel(),gids[:,1:].ravel()])
    return name,dict(p=pos.reshape(-1,3),n=tang.reshape(-1,3),t=lines,data=attrs.reshape(-1,4))

def bake(parts,samples=56):
    # Local to the dressed, seated neutral pose. Exclude car and glass so
    # neither writes a permanent shadow across the face during a turn.
    scene=rtcore_scene.EmbreeScene()
    shapes=[]
    for name,m in parts.items():
        if name in FIBRES or name in ('lens','wet','seam','metal','lid','stripe'):continue
        shapes.append(TriangleMesh(scene,m['p'].astype('f'),m['t'].astype('i')))
    for name,m in parts.items():
        p,n,t=m['p'],m['n'],m['t']
        if name in ('fibre','flyaway','mantle'):
            light=groom.transmittance(p)
            m['ao']=light
            log('groom',name,np.percentile(light,[5,25,50,85,95]).round(3))
            continue
        if name in FIBRES or name in ('lens','wet','eye'):
            m['ao']=np.ones(len(p))
            continue
        n=n.astype('f')
        reach=26. if name in HEADS else 57.
        if name in ('leather','suede','seam'):reach=19.
        distance=.16 if name in HEADS else .45
        if name in ('root','mantle','knit','pants'):distance=1.12
        obj=(p+n*distance).astype('f')
        tng=unit(np.cross(n,np.roll(np.eye(3)[np.argmin(abs(n),axis=1)],0,axis=0))).astype('f')
        btn=np.cross(n,tng)
        occluded=np.zeros(len(n))
        count=samples if name in ('skin','rib','leather','knit','mantle') else 24
        for j in range(count):
            z=np.sqrt((j+.5)/count)
            phi=j*2.39996323
            d=n*z+np.sqrt(1.-z*z)*(tng*np.cos(phi)+btn*np.sin(phi))
            hit=scene.run(obj,d.astype('f'),query='DISTANCE')
            occluded+=np.clip(1.-hit/reach,0.,1.)
        ao=1.-occluded/count
        # Use adjacent samples to reduce stair steps at shallow occluders.
        a=t.ravel();b=t[:,[1,2,0]].ravel()
        for j in range(2):
            c=np.bincount(a,ao[b],minlength=len(ao))+np.bincount(b,ao[a],minlength=len(ao))
            w=np.bincount(a,minlength=len(ao))+np.bincount(b,minlength=len(ao))
            ao=np.where(w>0,ao*.46+.54*c/np.maximum(w,1.),ao)
        m['ao']=ao
        log('occlusion',name,len(p),np.percentile(ao,[5,50,90]).round(2))

def extract():
    lists=defaultdict(list)
    for e in entries():
        if e['kind']=='CURVES':
            r=guides(e)
            if r:lists[r[0]].append(r[1])
        else:
            spec=plan(e)
            if not spec:continue
            x=geom(e,*spec)
            if x is not None:lists[spec[0]].append(x)
    # Dark oral cavity behind the tiny gap between the lip rolls. It follows
    # the jaw in the same local frame, even when the mouth corners move.
    u=np.linspace(-28.,28.,25)
    x=np.repeat(u,2)
    lining=np.column_stack([x,96.-.028*x*x,np.tile([71.,90.],len(u))])
    j=np.arange(0,2*len(u)-2,2)[:,None]
    cells=np.concatenate([j+[0,1,2],j+[2,1,3]]).astype('i')
    lists['lid'].append(dict(p=NEUTRAL+HEAD_SCALE*lining,n=np.tile([0.,1.,0.],(len(x),1)),
                             t=cells,data=np.zeros((len(x),4))))
    groups={}
    for kind,items in lists.items():
        if not items:continue
        offset=0
        for item in items:
            item['t']+=offset;offset+=len(item['p'])
        piece={k:np.concatenate([x[k] for x in items]) for k in items[0]}
        for k,d in piece.items():assert np.isfinite(d).all(),(kind,k)
        groups[kind]=piece
    del lists
    log('reduction',sum(len(x['p']) for x in groups.values()),'points')
    return groups



def archive(groups):
    gesture.landmarks(groups,log)
    out=bytearray()
    data=dict(asset=dict(version='2.0',generator='REDLINE / seated B preview'),scene=0,scenes=[dict(nodes=[])],
              nodes=[],meshes=[],materials=[],bufferViews=[],buffers=[],accessors=[],
              extras=dict(hand=gesture.constants(),origin=ORIGIN.tolist(),pivot=FULCRUM.tolist(),offset=NEUTRAL.tolist(),
                          recline=RELAX.tolist(),headScale=HEAD_SCALE,neckRatio=NECK_RATIO,materialOrder=ORDER))
    def attr(a,unit=False,index=False,position=False):
        if len(a.shape)==1:a=a[:,None]
        size=a.shape[-1]
        kind={np.dtype('f'):5126,np.dtype('H'):5123,np.dtype('I'):5125,np.dtype('B'):5121}[a.dtype]
        desc=dict(bufferView=len(data['bufferViews']),componentType=kind,count=len(a),
                  type=['','SCALAR','VEC2','VEC3','VEC4'][size])
        if position:
            desc.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
        if unit:desc['normalized']=True
        data['bufferViews'].append(dict(buffer=0,byteOffset=len(out),byteLength=a.nbytes,target=34963 if index else 34962))
        out.extend(a.tobytes());out.extend(b'\0'*(-len(out)%4))
        data['accessors'].append(desc)
        return len(data['accessors'])-1
    counts=[0,0]
    for name in ORDER:
        if name not in groups:continue
        g=groups[name]
        q=g['p'];n=g['n'];extra=g['data']
        line=name in FIBRES
        # Positions in metres, 10 micrometre precision across skin and hair.
        p=(np.rint(to_car(q)*100.)*.00001).astype('f')
        n=unit(np.rint(-n[:,[0,2,1]]*511.)).astype('f')
        uv=(np.rint(extra[:,:2]*4096.)/4096.).astype('f')
        light=np.column_stack([g['ao'],extra[:,2:],np.zeros(len(p))])
        light=np.rint(np.clip(light,0,1)*255.).astype('B');light[:,3]=MATS[name]
        t=g['t'].astype('I' if len(p)>=65535 else 'H')
        at={'POSITION':attr(p,position=True),'NORMAL':attr(n),'TEXCOORD_0':attr(uv),'_LIGHT':attr(light,True)}
        if name in ('fibre','flyaway','mantle'):
            at['_GROOM']=attr(groom.outside(g['p']),True)
        if 'anchors' in g:at['_MCP']=attr(g['anchors'],True)
        if 'window' in g:
            for j in range(4):
                at['_SUN'+str(j)]=attr(g['window'][:,4*j:4*j+4],True)
        if 'jaw' in g:
            for j in range(4):
                at['_JAW'+str(j)]=attr(g['jaw'][:,4*j:4*j+4],True)
        mi=len(data['materials'])
        ix=attr(t.ravel(),index=True)
        rgb=[(v/255.)**2.2 for v in bytes.fromhex(LABELS[name])]
        material=dict(name=name,doubleSided=True,pbrMetallicRoughness=dict(
            baseColorFactor=[*rgb,.042 if name=='lens' else 1.],roughnessFactor=.49,
            metallicFactor=.88 if name in ('metal','nickel') else 0.))
        if name=='lens':material['alphaMode']='BLEND'
        data['materials'].append(material)
        prim=dict(mode=1 if line else 4,attributes=at,indices=ix,material=mi)
        data['meshes'].append(dict(name=name,primitives=[prim]))
        data['scenes'][0]['nodes'].append(len(data['nodes']))
        data['nodes'].append(dict(mesh=len(data['meshes'])-1,name='B / '+name))
        counts[0]+=len(p)
        counts[1]+=len(t)*(2 if line else 1)
        log(name,len(p),len(t), 'guides' if line else 'faces')
    data['buffers'].append(dict(byteLength=len(out)))
    s=json.dumps(data,separators=(',',':')).encode('utf8')
    s+=b' '*(-len(s)%4)
    b=struct.pack('<4sIII4s',b'glTF',2,len(s)+len(out)+28,len(s),b'JSON')+s+struct.pack('<I4s',len(out),b'BIN\0')+out
    body=gzip.compress(b,compresslevel=6,mtime=0)
    (TMP/'driver-seated.glb').write_bytes(b)
    (TMP/'driver-seated.glb.gz').write_bytes(body)
    log('PREVIEW',*counts,'compressed bytes',len(body))
if __name__=='__main__':
    cache=CACHE/'index.json'
    if '--reuse' in sys.argv:
        groups={k:dict(np.load(CACHE/(k+'.npz'))) for k in json.loads(cache.read_text())}
    else:
        groups=extract()
        bake(groups)
        if '--fit' in sys.argv:
            # Window visibility belongs to the rigid head and fixed collar.
            # Reuse it while fitting hands, never after changing either.
            for k in ('skin','eye'):
                with np.load(CACHE/(k+'.npz')) as old:
                    if np.array_equal(old['p'],groups[k]['p']):
                        for tag in ('window','jaw'):
                            if tag in old:groups[k][tag]=old[tag]
    if '--sun' in sys.argv or 'window' not in groups['skin']:
        window.transfer(groups,log)
    if '--sun' in sys.argv or 'jaw' not in groups['skin']:
        window.jaw_field(groups,FULCRUM,RELAX,log)
    if '--reuse' not in sys.argv or '--sun' in sys.argv:
        for k,v in groups.items():np.savez(CACHE/(k+'.npz'),**v)
        cache.write_text(json.dumps(list(groups)))
    archive(groups)
