"""Contact report for raw posing cages in the seated coordinate system.
Run in background Blender with no source file to keep memory use low.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import *
from mathutils.bvhtree import BVHTree
def make(p,t):
    return BVHTree.FromPolygons(p.tolist(),t.tolist(),all_triangles=True)
def carmesh(depth=-320.,forward=940.):
    for g in ['trim','shell']:
        src=TMP.parent/(g+'.glb')
        b=src.read_bytes()
        n=struct.unpack_from('<I',b,12)[0]
        data=json.loads(b[20:20+n])
        def read(k):
            a=data['accessors'][k];v=data['bufferViews'][a['bufferView']]
            dt={5121:'u1',5123:'u2',5125:'u4',5126:'f4'}[a['componentType']]
            sz={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
            return np.frombuffer(b,dtype=dt,count=a['count']*sz,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,sz)
        def node(idx,m):
            a=data['nodes'][idx]
            if 'matrix' in a:m=m@np.array(a['matrix']).reshape(4,4).T
            if 'translation' in a:
                m=m.copy();m[:3,3]+=m[:3,:3]@np.array(a['translation'])
            if 'rotation' in a or 'scale' in a:
                from mathutils import Quaternion
                x,y,z,w=a.get('rotation',(0,0,0,1))
                m=m.copy();m[:3,:3]=m[:3,:3]@np.asarray(Quaternion((w,x,y,z)).to_matrix())@np.diag(a.get('scale',[1.]*3))
            if 'mesh' in a:
                for prim in data['meshes'][a['mesh']]['primitives']:
                    if 'EXT_mesh_gpu_instancing' in a.get('extensions',{}):continue
                    p=read(prim['attributes']['POSITION'])
                    t=read(prim['indices']).reshape(-1,3) if 'indices' in prim else np.arange(len(p)).reshape(-1,3)
                    p=to_driver((p@m[:3,:3].T+m[:3,3])*1000.)
                    inside=((p>[-320,depth,0])&(p<[620,forward,940])).all(axis=1)
                    t=t[inside[t].any(axis=1)]
                    if len(t):
                        yield data['materials'][prim['material']]['name'].split(' • ',1)[1],p,t
            for j in a.get('children',[]):yield from node(j,m)
        for idx in data['scenes'][data.get('scene',0)]['nodes']:yield from node(idx,np.eye(4))
def base(n):
    return n.startswith(('Shell   /   sewn','Cuff   /   folded','Glove   /   continuous','Loafer   /   sculpted','Loafer   /   flexible','Loafer   /   stacked','Trousers','Stand  /','Zip   /   tape','Hem   /   knit','Sleeve   /   racing'))
def inspect():
    parts=[]
    for e in entries():
        if not base(e['name']):continue
        q=np.load(TMP/'posed'/(e['key']+'.npy'))
        v=load(e)
        parts.append((e['name'],q,v['tri'],make(q,v['tri'])))
    car=dict()
    for n,p,t in carmesh():
        car.setdefault(n,[]).append(make(p,t))
    for i,(n,p,t,tree) in enumerate(parts):
        pairs=np.array([(a,b) for a,b in tree.overlap(tree) if a<b],int)
        if len(pairs):
            a,b=pairs.T
            different=(t[a][:,:,None]!=t[b][:,None,:]).all(axis=(1,2))
            if different.any():
                print('SELF',n,len(a[different]),bounds(p[t[a[different]]].mean(1)))
                if 'glove' in n or 'jacket' in n:
                    o=load(next(e for e in entries() if e['name']==n))
                    label=o.get('Phalanges')
                    if label is not None:
                        from collections import Counter
                        print('PAIRS',Counter((int(label[ia]),int(label[ib])) for ia,ib in pairs[different]).most_common(9))
                    print('ORIG',bounds(o['p'][t[pairs[different].ravel()]].mean(1)))
        for label,pieces in car.items():
            pairs=[a for obj in pieces for a,b in tree.overlap(obj)]
            if len(pairs):print('CAR',n,label,len(pairs),bounds(p[t[pairs]].mean(1)))
        for m,u,w,obj in parts[:i]:
            if n.startswith('Sleeve') and m.startswith(('Sleeve','Shell')):continue
            if n.startswith('Loafer') and m.startswith('Loafer'):continue
            if n.startswith('Zip') or m.startswith('Zip'):continue
            pairs=[a for a,b in tree.overlap(obj)]
            if pairs:print('TRIM',n,m,len(pairs),bounds(p[t[pairs]].mean(1)))
if __name__=='__main__':inspect()
