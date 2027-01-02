"""Check both the seated high cage and the actual quantized WebGL glove.
Run node blender/seat/score.cjs after webmesh.py, then run this file in Blender.
All distances are in driver-space mm. Filtering crops out unrelated geometry.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality import *
from gesture import *
def car():
    result=[]
    for name,p,t in carmesh():
        t=t[(((p[t]>[316,200,221])&(p[t]<[598,526,479])).all(axis=2)).any(axis=1)]
        if len(t):result.append((name,make(p,t)))
    return result
def high():
    e=next(x for x in entries() if 'continuous glove.L' in x['name'])
    q=np.load(TMP/'posed'/(e['key']+'.npy'))
    ids,s=groups_for(e)
    return q,load(e)['tri'],ids,s,attachment(q,ids)
def web(right=False):
    b=(TMP/'driver-seated.glb').read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    data=json.loads(b[20:20+n])
    def read(k,cols):
        a=data['accessors'][k]
        v=data['bufferViews'][a['bufferView']]
        dt={5121:'u1',5123:'u2',5125:'u4',5126:'f4'}[a['componentType']]
        return np.frombuffer(b,dtype=dt,count=a['count']*cols,offset=28+n+v.get('byteOffset',0)).reshape(-1,cols)
    part=next(m for m in data['meshes'] if m['name']=='leather')['primitives'][0]
    geom=part['attributes']
    q=to_driver(read(geom['POSITION'],3)*1000.)
    t=read(part['indices'],1).reshape(-1,3)
    light=read(geom['_LIGHT'],4)/255.
    ids=np.rint(light[:,1]*4).astype(int)-1
    s=876+light[:,2]*106
    # The GLB batches a dozen leather parts. The welt, wrist strap and
    # backstitches are intentionally sewn into the continuous shell.
    # Isolate the largest connected piece of the requested glove by topology.
    adj=[[] for _ in q]
    for ia,ib,ic in t:
        adj[ia].extend((ib,ic));adj[ib].append(ia);adj[ic].append(ia)
    seen=np.zeros(len(q),bool)
    shells=[]
    for i in np.flatnonzero((q[:,0]<-35.) if right else (q[:,0]>345.)):
        if seen[i]:continue
        stack=[i];piece=[]
        while stack:
            j=stack.pop()
            if seen[j]:continue
            seen[j]=True
            piece.append(j);stack.extend(adj[j])
        shells.append(piece)
    mask=np.zeros(len(q),bool);mask[max(shells,key=len)]=True
    weights=read(geom['_MCP'],4)/255.
    return q,t[mask[t[:,0]]],ids,s,weights
def gap(points,shell,dmax=70):
    best=(1e6,'',None)
    for n,tree in shell:
        for v in points:
            p,_,f,d=tree.find_nearest(v,min(dmax,best[0]))
            if p and d<best[0]:best=(d,n,v)
    return best
def fit(shell,margin=.40):
    q,t,ids,s,_=high()
    result=np.zeros(4)
    for i in range(4):
        sel=(ids==i)&(s>PIVOTS[i,2,-1])
        def distance(theta):
            angles=result.copy()
            angles[i]=theta
            p=flex(q[sel],ids[sel],s[sel],angles)
            # Signed separation before the first intersection.
            d=1e6
            for n,tree in shell:
                for v in p:
                    loc,_,f,r=tree.find_nearest(v,32)
                    if loc:
                        # On the outer flank, equal height does not imply contact.
                        # Use the outward direction of the actual body panel.
                        delta=np.asarray(v)-np.asarray(loc)
                        direction=np.array([.48+.011*max(0.,loc.z-335.),0.,-.36])
                        d=min(d,-r if delta@direction<0. else r)
                        if d<margin:return d
            return d
        a,b=-.25,.12
        for j in range(18):
            x=.5*(a+b)
            if distance(x)<margin:a=x
            else:b=x
        result[i]=b
    print('PRESS',np.round(result,6))
def validate(tag,geometry,shell,score):
    q,t,ids,s,weights=geometry
    selected=(q[:,0]>356.)&(q[:,1]>136.)&(q[:,2]>190.)&(q[:,2]<470.)
    t=t[selected[t].any(axis=1)]
    use,t=np.unique(t.ravel(),return_inverse=True)
    q,ids,s,t=q[use],ids[use],s[use],t.reshape(-1,3)
    tips=[np.flatnonzero((ids==i)&(s>PIVOTS[i,2,-1]+5.)) for i in range(4)]
    print(tag,'tris',len(t),'finger verts',list(map(len,tips)),flush=True)
    lengths=np.array([gap(q[sel],shell)[0] for sel in tips])
    peak=lengths.copy()
    print('Neutral',lengths.round(2),'anchor',gap(q[(ids<0)&(q[:,1]<335)],shell))
    problems=[];closest=[]
    for j,k in enumerate(score['touch']+score['beats']):
        dst=flex(q,ids,s,np.array(k['angles']),k['roll'],weights[use])
        mesh=make(dst,t)
        count=sum(len(mesh.overlap(v)) for _,v in shell)
        pairs=np.array([(a,b) for a,b in mesh.overlap(mesh) if a<b],int)
        x=0
        if len(pairs):
            a,b=pairs.T
            different=(t[a][:,:,None]!=t[b][:,None,:]).all(axis=(1,2))
            x=int(different.sum())
        if x or count:
            point=dst[t[a[different][0]]].mean(0).round(1).tolist() if x else None
            problems.append((round(k['t'],4),count,x,point))
        if 'i' in k:
            i=k['i']
            closest.append(gap(dst[tips[i]],shell)[0])
        if j%3==0:
            peak=np.maximum(peak,[gap(dst[sel][::5],shell)[0] for sel in tips])
    print(tag,'Peak',peak.round(2),'contacts',np.round(closest,3),'overlapping frames',len(problems),problems[:4],flush=True)
    return len(problems)==0 and all(.05<d<.91 for d in closest)
def wheel_check():
    """Test pad clearance against exported wheel geometry, not a torus.
    Source labels give each reduced vertex a name for the distance report.
    The overlap test always uses the actual full shell triangles.
    """
    e=next(e for e in entries() if 'continuous glove.R' in e['name'])
    v=load(e)
    p=np.load(TMP/'posed'/(e['key']+'.npy'))
    tri=v['tri']
    source=make(p,tri)
    ids,arc=groups_for(e)
    parts=[]
    for name,q,t in carmesh():
        t=t[(((q[t]>[-275,264,20])&(q[t]<[1,558,225])).all(axis=2)).any(axis=1)]
        if len(t):parts.append((name,make(q,t)))
    assert parts
    for label,q,t in [('HIGH',p,tri),('WEB',*web(True)[:2])]:
        use,ix=np.unique(t.ravel(),return_inverse=True)
        q=q[use];t=ix.reshape(-1,3)
        if label=='HIGH':f=ids[use]
        else:
            faces=[source.find_nearest(pt)[2] for pt in q]
            f=ids[tri[faces,0]]
        shell=make(q,t)
        hits=sum(len(shell.overlap(mesh)) for name,mesh in parts)
        pairs=[(i,j) for i,j in shell.overlap(shell) if i<j and not np.isin(t[i],t[j]).any()]
        pads=[gap(q[f==i],parts,24.) for i in range(4)]
        print('WHEEL',label,len(t),'self',len(pairs),'car',hits,
              'mm',[round(float(a),3) for a,b,c in pads],set(b for a,b,c in pads),flush=True)
        assert not hits and not pairs
        assert all(0.<a<2. for a,b,c in pads)
if __name__=='__main__':
    if 'wheel' in sys.argv:
        wheel_check()
        sys.exit(0)
    shell=car()
    if 'calibrate' in sys.argv:fit(shell)
    else:
        score=json.loads((TMP/'score.json').read_text('utf8'))
        assert score['hand']==constants(),'Rebuild webmesh.py and run score.cjs again'
        valid=[validate(tag,source(),shell,score) for tag,source in [('WEB',web),('HIGH',high)]]
        if not all(valid):raise RuntimeError('Glove check failed')
