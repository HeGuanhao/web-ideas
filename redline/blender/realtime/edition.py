"""Portable glTF masters for the two draw distances of the approved B2 assembly."""
from model import *
from coachwork import CAR,HI,Reduce,PALETTE,PARTS
from scipy.spatial.transform import Rotation
from PIL import Image
from copy import deepcopy
from gesture import groups_for
from collections import defaultdict

OUTPUT=RT/'release'
OUTPUT.mkdir(exist_ok=True,parents=True)
def with_vertices(d,j,t):
    out={}
    for k,v in d.items():
        if k=='t':out[k]=t
        elif k=='rates':out[k]=v
        elif k in ('normal','shape'):out[k]=v[:,j]
        else:out[k]=v[j]
    return out

def ribbons(d,key):
    # Select intact uniformly distributed hairs including both edges. A triangle
    # collapse across the centre of a ribbon would pinch the fibre to zero.
    p=d['p']
    if key in ('veil','flyaway'):
        # per-source step counts differ. Recover the strip breaks from the topology.
        starts=np.setdiff1d(np.arange(len(p)//2),np.unique(d['t'].min(1)//2))
        assert len(starts)==(len(p)-len(d['t']))//2
    else:
        # Each eyebrow or eyelash is also one connected strip.
        starts=np.setdiff1d(np.arange(len(p)//2),np.unique(d['t'].min(1)//2))
    ids=np.r_[0,starts+1]
    assert ids[-1]*2==len(p)
    rng=np.random.default_rng(6715+len(p));src=[];faces=[];cursor=0
    for a,b in zip(ids,ids[1:]):
        if rng.random()>{'veil':.486,'flyaway':.163,'lashes':.65,'brow':.71}[key]:continue
        n=b-a
        steps=max(5,int(np.ceil(n*.754))) if n>6 else max(3,n-1)
        rows=np.rint(np.linspace(a,b-1,steps)).astype('i')
        src.extend(np.c_[2*rows,2*rows+1].ravel())
        s=cursor+np.arange(steps-1)[:,None]*2
        faces.extend([s+[0,1,2],s+[2,1,3]])
        cursor+=steps*2
    out=with_vertices(d,np.asarray(src),np.vstack(faces).astype('i'))
    if key!='flyaway':
        s=out['p'].reshape(-1,2,3)
        s[:]+= (s-s.mean(1,keepdims=True))*(.148 if key=='veil' else .149)
    return out

def second(worker,i,key,d):
    if key in ['veil','flyaway','lashes','brow']:return ribbons(d,key)
    p=d['p'];t=d['t'];n=d['n']
    target={'complexion':.518,'iris':.30,'cornea':.48,'acetate':.38,'optics':.52,'roots':.4,'locks':.331,
            'jersey':.374,'stand':.37,'ribbon':.56,'rib':.37,'twill':.244,'glace':.481,'suede':.523,
            'wrist':.343,'links':.42,'piping':.155,'brass':.26,'belt':.19,'gusset':.19,'shoe':.312,
            'sole':.24,'burnish':.235,'pin':.235,'lashline':.57,'lid':.54,'tear':.42}.get(key,.36)
    lock=np.zeros(len(p),'B')
    attrs=[n*(.02 if key!='locks' else .011)]
    if i==0:
        # Protect the mobile margin rather than exhausting the budget on
        # an entire orbit. Reserve enough vertices for the lip and jaw.
        lock[length(d['shape'][0])>1.55]=1
    if i in (108,109):
        from scipy.spatial import cKDTree
        trim=[123,126,129,148,154] if i==108 else [110,113,116,136,142]
        samples=np.vstack([cage(j)['p'] for j in trim if j in list_cages()])
        lock[cKDTree(p).query(samples,k=1)[1]]=1
    if i in (136,139,142,148,151,154):target=.706
    if i==208:
        # Lock the tip zones of all four tapping digits forever, independently
        # of grain seams. This also keeps all eight animation beats identical.
        lock[p[:,2]>423.]=1
    if 'uv'in d:attrs.append(d['uv']*.011)
    if 'shape'in d:attrs.extend([q*(.009 if i==0 else .005) for q in d['shape'][:3]])
    if 'ids'in d and i in (108,109,208,242):
        sel=d['ids'][:,:2]
        attrs.append(np.where(sel>=19,(sel-19.)*.008,0.)*(d['mass'][:,:2]/65535.))
    choose=worker(p,t,attrs,max(14,int(len(t)*target)),lock)
    j,tris=subset(choose)
    return with_vertices(d,j,tris)

def compact_image(name):
    folder=LAB/'tour';folder.mkdir(exist_ok=True)
    dst=folder/name
    sz={'skin':1024,'skin-n':512,'veil':512,'dial':1024,'skin-r':512,'stroma':512,'iris-light':256,'registration':512}.get(dst.stem,256)
    with Image.open(LAB/name) as f:
        f.thumbnail((sz,sz),Image.Resampling.LANCZOS)
        if dst.suffix=='.png':
            if f.mode=='RGBA' and dst.stem=='veil':
                f=f.quantize(220,method=Image.Quantize.FASTOCTREE)
            f.save(dst,optimize=True)
        else:
            f.save(dst,quality=(91 if dst.stem in ('skin','stroma','dial') else 83),optimize=True,subsampling=0)
    return 'tour/'+name

def material(key,obj,light,cache):
    config=deepcopy(obj)
    if light:
        for field in ('map','orm','bump','light'):
            name=config.get(field)
            if not name:continue
            if name not in cache:cache[name]=compact_image(name)
            config[field]=cache[name]
    return config

def driver(doc,light,images):
    doc.init_rig(np.load(RIGID))
    slots=defaultdict(list)
    worker=Reduce() if light else None
    try:
        for i in list_cages():
            for key,d in panel(i):
                if light:d=second(worker,i,key,d)
                d['t']=unique_triangles(d['t'])
                slots[key].append(d)
        for j,key in enumerate(('veil','flyaway')):
            d=card(j);slots[key].append(ribbons(d,key) if light else d)
    finally:
        if worker:worker.close()
    report={}
    for key,panels in slots.items():
        report[key]=sum(len(d['t']) for d in panels)
        for n,obj in enumerate(batches(panels)):
            label='Driver_'+key+('_'+str(n+1) if n else '')
            doc.geometry(label,doc.material(key,material(key,SWATCH[key],light,images)),obj)
    return report

def carriage(doc,level,images):
    folder=CAR/level
    groups=read(folder/'groups.json')
    wheels=defaultdict(list)
    scene=doc.doc['scenes'][0]['nodes'];geom=[]
    for tag,e in groups.items():
        key=e['key'];family=tag.split('_')[0]
        d=dict(np.load(folder/(tag+'.npz')))
        if family in ('FL','FR'):
            center=np.array([-.671 if family=='FL' else .873,.312,-1.417])
            d['p']=d['p']-(center*1.e3)@TURN
        mat=doc.material('Auto_'+key,material(key,PALETTE[key],level=='tour',images))
        idx=doc.geometry(tag,mat,d)
        scene.remove(idx)
        if family in ('FL','FR'):wheels[family].append(idx)
        else:geom.append(idx)
        if e['offset']:
            copy=dict(mesh=doc.doc['nodes'][idx]['mesh'],name='Pair_'+tag)
            doc.stats.update(instances=1,instance_tris=e['faces'])
            if family=='Seat':
                copy.update(translation=e['offset']);geom.append(doc.node(copy,False))
            else:wheels['R'+family[1]].append(doc.node(copy,False))
    for name,kids in wheels.items():
        center=[-.671 if name[1]=='L' else .873,.312, -1.417 if name[0]=='F' else 1.293]
        geom.append(doc.node(dict(name='Wheel_'+name,translation=center,children=kids),False))
    doc.node(dict(name='B2 Roadster',children=geom))

def cameras(doc):
    # Standard, unshifted perspective cameras in the GLB. The exact optical shift
    # of every Blender lens is in extras, used by the offline player and importer.
    table=read(HI/'cameras.json')
    doc.doc['cameras']=[]
    for name in ['focus','actor','ivory','grip','throat','controls','cabinet','eyes','pedals']+[
        '%s-%03d'%(prefix,a) for prefix in ('orbit','driver') for a in range(30,360,60)]:
        ob=table[name];q=Rotation.from_matrix(ob['rotation']).as_quat()
        assert ob['ortho']==0.
        info=dict(name=name,type='perspective',perspective=dict(yfov=np.radians(ob['fov']),aspectRatio=ob['aspect'],znear=max(.003,ob['near']),zfar=80.),
                  extras=dict(lensShift=[ob['dx'],ob['dy']],target=ob['target']))
        doc.node(dict(name='Shot_'+name,translation=ob['position'],rotation=toc(q),camera=doc.add('cameras',info)))
    write(OUTPUT/'cameras.json',table)

def make(level):
    reg=read(HI/'registration.json')
    doc=Asset('REDLINE / B2 • '+level)
    doc.doc['extras']={**extras(),'revision':'Stage 04 / '+level,'calibration':'B2 / approved ensemble','sourceSHA256':reg['approved'],'poseId':reg['pose']}
    images={}
    report=driver(doc,level=='tour',images)
    log('Driver',sum(report.values()),report)
    current=dict(doc.stats)
    carriage(doc,level,images)
    cameras(doc)
    stats=doc.finish(OUTPUT/('Redline-'+level+'.glb'))
    stats.update(drawn=stats['triangles']+stats['instance_tris'],driver=current,driverFaces=report)
    write(OUTPUT/(level+'.json'),stats,True)
if __name__=='__main__':
    for level in sys.argv[1:] or ['tour','detail']:make(level)
