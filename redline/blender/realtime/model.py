"""Assemble two independent offline assets and a compact camera catalogue."""
from asset import *
from retarget import morph,RIGID
from textures import iris_uv
from swatch import SWATCH
from collections import defaultdict

OUT=RT/'deliver'
PROP=RT/'set'
PUBLIC=('B2-driver.glb','B2-window-set.glb')

def group(i):
    return str(cage(i)['kind'])

def soften_throat(a):
    # The original sculpt has a tight chain of bevels under the larynx.
    # Filter the high shading normals in object space before sampling at
    # the reduced vertices. This changes neither silhouette nor skinning.
    from scipy.spatial import cKDTree
    h=raw(0);n=a['n'].copy()
    x,y,z=head_frame(a['p']).T
    gain=smooth((z-128.)/13.)*smooth((212.-z)/18.)*smooth((41.-abs(x))/14.)*smooth((y-15.)/12.)
    j=np.flatnonzero(gain>.001)
    p=a['p'][j]
    hood=cKDTree(h['p']).query_ball_point(p,14.)
    lengths=np.asarray([len(k) for k in hood])
    ids=np.concatenate(hood);base=np.repeat(np.arange(len(j)),lengths)
    delta=h['p'][ids]-p[base]
    weight=np.exp(-np.sum(delta**2,axis=1)/(2*4.722**2))
    weight*=np.clip(dot(h['n'][ids],n[j[base]])+.3,0.,1.)
    field=unit(np.stack([np.bincount(base,weights=weight*v,minlength=len(j)) for v in h['n'][ids].T],1))
    n[j]=unit(mix(n[j],field,.807*gain[j]))
    return n

def panel(i):
    a=cage(i);m=morph(i)
    kind=str(a['kind'])
    n=len(a['p'])
    t=a['t'];j=np.arange(n)
    ao=np.load(LAB/f'ao-{i}.npy')
    attr=dict(p=a['p'],n=soften_throat(a) if i==0 else a['n'])
    hue=np.ones((n,3),'f')
    if 'tint' in a:
        hue*=a['tint']
    # High mesh occlusion contributes a gentle contact value at creases;
    # the viewer lights move in world space, not on this vertex attribute.
    gain=.65
    if i==0:gain=.51
    if kind in ('roots','locks'):
        b=np.load(LAB/f'locks-{i}.npz')
        attr['n']=b['n']
        hue*=b['tint'];gain=.235
    if kind=='iris':attr['uv']=iris_uv(i,a['p'])
    if 'uv' in a and SWATCH.get(kind,{}).get('map'):
        uv=a['uv'].copy()
        if kind!='locks':uv[:,1]=1.-uv[:,1]
        if kind in ('rib','waist'):uv[:,0]*=2.
        attr['uv']=uv
    if i==0:
        # Central face shade comes from the actual albedo bake. Avoid
        # baking the open-eyelid shadow into the closing membrane.
        s=head_frame(attr['p']);x,y,z=s.T
        eye=np.exp(-((abs(x)-29.)/19.)**4-((z-15.)/8.5)**4)
        gain=gain*(1.-.36*eye)
    attr['tint']=hue*(1.-(1.-ao)*gain)[:,None]
    attr.update(ids=m['ids'],mass=m['mass'])
    if i in [208,242]:
        atlas=np.load(UV/f'{i}.npz')
        j=atlas['j'];t=atlas['t']
    kinds={40:['silver','band'],208:['glace','suede','wrist'],242:['glace','suede','wrist']}.get(i,[kind])
    for slot,key in enumerate(kinds):
        indices=t
        if len(kinds)>1:
            slots=a['material'][j[t]]
            assert not np.any(np.ptp(slots,axis=1))
            indices=indices[slots[:,0]==slot]
        mapping,faces=subset(indices)
        take=j[mapping]
        out={k:v[take] for k,v in attr.items()}
        if i in (208,242) and key!='wrist':out['uv']=atlas['grain'][mapping]
        assert ('uv' in out)==bool(SWATCH[key].get('map')),(i,key)
        if 'rates' in m:
            keep=np.any(m['shape'][:,take],axis=(1,2))|np.any(m['normal'][:,take],axis=(1,2))
            if np.any(keep):
                out.update(shape=m['shape'][keep][:,take],normal=m['normal'][keep][:,take],rates=m['rates'][:,keep])
        out.update(t=faces)
        yield key,out

def card(which):
    d=dict(np.load(LAB/f'cards-{which}.npz'))
    if which:d.pop('uv')
    n=len(d['p'])
    d.update(ids=np.tile(np.array([4,0,0,0],'B'),(n,1)),mass=np.tile(np.array([65535,0,0,0],'<u2'),(n,1)))
    # Face the front of a strip along the interpolated groom normal.
    t=d['t']
    a,b,c=d['p'][t].transpose(1,0,2)
    bad=np.sum(np.cross(b-a,c-a)*d['n'][t].mean(1),axis=1)<0.
    d['t'][bad]=t[bad,::-1]
    return d

def count(item):
    return item['rates'].shape[1] if 'rates' in item else 0

def batches(panels):
    # One draw per compatible surface, with bounded vertex texture memory.
    batch=[];N=K=0
    for part in panels:
        n=len(part['p']);k=count(part)
        if batch and (K+k>12 or N+n>65000 or (K+k)*(N+n)>200000):
            yield merge(batch)
            batch=[];N=K=0
        batch.append(part);N+=n;K+=k
    if batch:yield merge(batch)

def merge(group):
    if len(group)==1:return group[0]
    rows=sum(len(o['p']) for o in group)
    keys=sum(count(o) for o in group)
    out={}
    for fld in ('p','n','uv','tint','ids','mass'):
        if fld in group[0]:out[fld]=np.concatenate([o[fld] for o in group])
    if keys:
        out.update(shape=np.zeros((keys,rows,3),'f'),normal=np.zeros((keys,rows,3),'f'),
                   rates=np.column_stack([o['rates'] for o in group if count(o)]))
    x=y=0;faces=[]
    for part in group:
        n=len(part['p']);k=count(part)
        faces.append(part['t']+x)
        if k:
            for fld in ['shape','normal']:out[fld][y:y+k,x:x+n]=part[fld]
        x+=n;y+=k
    out['t']=np.concatenate(faces)
    return out

def extras():
    return dict(project='REDLINE • B2',units='m',fps=FPS,first=FIRST,bind=STILL,last=LAST-1,
                revision='03E',beats=notes(),calibration='B2 / sitting driver / country road window rig')

def actor():
    doc=Asset('B2 • Driver')
    doc.init_rig(np.load(RIGID))
    doc.doc['extras']=extras()
    slots=defaultdict(list)
    for i in list_cages():
        for key,d in panel(i):slots[key].append(d)
    slots['veil']=[card(0)]
    slots['flyaway']=[card(1)]
    for key,panels in slots.items():
        for n,obj in enumerate(batches(panels)):
            label='Driver_'+key+('_'+str(n+1) if n else '')
            doc.geometry(label,doc.material(key,SWATCH[key]),obj)
    return doc.finish(OUT/PUBLIC[0])

def stage():
    doc=Asset('B2 • Driver station')
    doc.doc['extras']=extras()
    for key in read(PROP/'objects.json'):
        section,material=key.split('-')
        d=dict(np.load(PROP/f'{key}.npz'))
        doc.geometry(section+'_'+material,doc.material(material,SWATCH[material]),d)
    return doc.finish(OUT/PUBLIC[1])

def main():
    stats={}
    stats['driver']=actor()
    stats['setting']=stage()
    poses={**read(SOURCE/'cut.json'),**read(SOURCE/'window.json')}
    cameras={key:poses[key] for key in ('cab','actor','throat','line','irises','grip','bevel','ivory','index','rig','rigside','arc','pedals','sidelong','knit','atlas','far')}
    write(OUT/'cameras.json',cameras,True)
    write(OUT/'stats.json',stats,True)
if __name__=='__main__':main()
