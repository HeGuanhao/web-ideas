"""Measure decoded glTF, not the intermediate cages. Includes the browser
transport, actual accessors, sparse morph reconstruction and hierarchical skin.
"""
from common import *
from measure import optical,CHECK,rays,section,statistics,map_points,evaluate
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
import struct,gzip
from functools import lru_cache
from gesture import groups_for
import point_cloud_utils as pc
from types import SimpleNamespace

DIR=RT/'release'
DT={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def decode(path):
    block=gzip.decompress(path.read_bytes())
    n=struct.unpack_from('<I',block)[0]
    data=bytearray(block[4+n:])
    for off,count,w,b,scale in json.loads(block[4:4+n]):
        a=np.frombuffer(data,'B',count*w*b,off).reshape(w*b,count)
        q=np.ascontiguousarray(a.T).view('<u2' if b==2 else '<i4')
        q=np.cumsum(q,axis=0,dtype=q.dtype)
        if scale:q=(q.astype('d')/scale).astype('f')
        a[:]=q.view('B').reshape(a.shape)
    return data

class GLB:
    def __init__(self,level,filtered=True):
        raw=decode(DIR/(level+'.r4')) if filtered else (DIR/('Redline-'+level+'.glb')).read_bytes()
        n=struct.unpack_from('<I',raw,12)[0]
        d=self.doc=json.loads(raw[20:20+n])
        self.buf=raw[28+n:]
        self.nodes=d['nodes']
        self.meshes={m['name']:m['primitives'][0] for m in d['meshes']}
        self.mats={k:d['materials'][m['material']]['name'] for k,m in self.meshes.items()}
        self.w={}
        anim=d['animations'][0];bones=d['skins'][0];j=bones['joints']
        loc=np.tile([self.nodes[i]['translation'] for i in j],(LENGTH+1,1,1))
        rot=np.tile([self.nodes[i]['rotation'] for i in j],(LENGTH+1,1,1))
        for c in anim['channels']:
            k=c['target']['node'];a=anim['samplers'][c['sampler']]
            v=self.data(a['output']).reshape(LENGTH+1,-1)
            assert abs(v[0]-v[-1]).max()<1.e-7
            key=c['target']['path']
            if key=='weights':self.w[self.nodes[k]['name']]=v
            elif key=='rotation':rot[:,k]=v
            else:loc[:,k]=v
        T=np.tile(np.eye(4),(LENGTH+1,len(j),1,1))
        T[:,:,:3,3]=loc
        T[:,:,:3,:3]=Rotation.from_quat(rot.reshape(-1,4)).as_matrix().reshape(*rot.shape[:2],3,3)
        def expand(parent):
            for i in self.nodes[parent].get('children',[]):
                T[:,i]=T[:,parent]@T[:,i]
                expand(i)
        expand(bones['skeleton'])
        self.M=T@self.data(bones['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        self.rest=T
        self.err=abs(self.M[STILL-FIRST]-np.eye(4)).max()
        assert self.err<.000005
        assert abs(self.M[-1]-self.M[0]).max()<1.e-7
    @lru_cache(None)
    def data(self,i):
        a=self.doc['accessors'][i];w=WIDTH[a['type']]
        def view(key,typ):
            d=self.doc['bufferViews'][key]
            return np.frombuffer(self.buf,DT[typ],d['byteLength']//np.dtype(DT[typ]).itemsize,d['byteOffset'])
        result=np.zeros((a['count'],w))
        if 'bufferView'in a:result[:]=view(a['bufferView'],a['componentType']).reshape(-1,w)
        if 'sparse'in a:
            s=a['sparse']
            j=view(s['indices']['bufferView'],s['indices']['componentType'])
            result[j]=view(s['values']['bufferView'],a['componentType']).reshape(-1,w)
        if a.get('normalized'):result/=np.iinfo(DT[a['componentType']]).max
        return result
    @lru_cache(None)
    def surface(self,*materials):
        names=[k for k,v in self.mats.items() if v in materials]
        xyz=[];weights=[];targets=[];faces=[];offset=0
        for key in names:
            obj=self.meshes[key];attr=obj['attributes']
            p=self.data(attr['POSITION']);xyz.append(p)
            faces.append(self.data(obj['indices']).reshape(-1,3).astype('i')+offset)
            w=np.zeros((len(p),31))
            if 'JOINTS_0'in attr:
                ids=self.data(attr['JOINTS_0']).astype('i')
                mass=self.data(attr['WEIGHTS_0'])
                for c in range(4):w[np.arange(len(p)),ids[:,c]]+=mass[:,c]
                assert np.max(abs(w.sum(1)-1.))<1.e-6
                weights.append(w)
            if 'targets'in obj:
                delta=np.stack([self.data(a['POSITION']) for a in obj['targets']])
                targets.append((offset,len(p),self.w[key],delta))
            offset+=len(p)
        p=np.vstack(xyz);w=np.vstack(weights) if weights else None;t=np.vstack(faces)
        def at(f):
            k=f-FIRST if f!=49 else STILL-FIRST
            q=p.copy()
            for i,n,curve,delta in targets:q[i:i+n]+=np.tensordot(curve[k],delta,1)
            if w is not None:
                M=(w@self.M[k,:,:3].reshape(-1,12)).reshape(-1,3,4)
                q=np.einsum('bij,bj->bi',M[:,:,:3],q)+M[:,:,3]
            return (q*1000.-O)@TURN
        return SimpleNamespace(p=at(STILL),at=at,t=t)

def metric(db,parts,i):
    obj=db.surface(*parts)
    hi=raw(i)['p'].astype(float)
    origin=map_points(hi,obj.p,obj.t)
    p=evaluate(origin,obj.p)
    base=length(hi-p);peak=base.copy();motion=base*0.
    for f in CHECK:
        q=evaluate(origin,obj.at(f))
        ref=np.load(WORK/f'probe/{i}-{f}.npy').astype(float)
        peak=np.maximum(peak,length(q-ref))
        motion=np.maximum(motion,length((q-p)-(ref-hi)))
    out={}
    for key,j in section(i,hi).items():
        out[key]=dict(static=statistics(base[j]),total=statistics(peak[j]),motion=statistics(motion[j]))
    return out

def run(level):
    db=GLB(level)
    log('Test',level,'bind',db.err)
    report=dict(rest=db.err,units='mm',frames=CHECK,order=['p50','p95','p99','max'],impact=[],eyes={},areas={})
    # Move bracketing samples from the actual movie, closed and open.
    def get(i):return db.surface({0:'complexion',1:'iris',3:'cornea',8:'iris',10:'cornea'}[i])
    for f in [61,88,89,90,131,202,203,252]:
        r=optical(f,get)
        report['eyes'][f]=r
        log('eye',f,r)
    for i,keys in [(0,('complexion',)),(108,('jersey',)),(109,('jersey',)),(167,('twill',)),(208,('glace','suede','wrist')),(242,('glace','suede','wrist'))]:
        out=metric(db,keys,i)
        log(i,[(k,v['total'][1]) for k,v in out.items()])
        report['areas'][i]=out
    glove=db.surface('glace','suede','wrist')
    group,arc=groups_for(BIND[208])
    dist,idx=cKDTree(raw(208)['p']).query(glove.p)
    keep=(dist<.034)&(group[idx]>=0)
    door=db.surface('Auto_polish')
    V=door.p;T=door.t
    T=T[(V[T,0].mean(1)>272)&(V[T,1].mean(1)>-203)&(V[T,1].mean(1)<498)]
    for f,finger in notes():
        p=glove.at(f);q=p[keep&(group[idx]==finger)&(p[:,2]>376)]
        d,k,b=pc.closest_points_on_mesh(np.ascontiguousarray(q),np.ascontiguousarray(V),T)
        s=evaluate((T[k],b),V)
        gap=float(np.min(d*np.sign(q[:,0]-s[:,0])))
        report['impact'].append(dict(frame=f,digit=finger,gap=round(gap,5)))
    log('door',[e['gap'] for e in report['impact']])
    write(DIR/(level+'-metrics.json'),report,True)
    assert all(.04<e['gap']<.36 for e in report['impact'])
    for eye in range(2):
        assert report['eyes'][131][eye][0]>1750
        assert max(report['eyes'][f][eye][0] for f in (89,202))<50
    GLB.data.cache_clear();GLB.surface.cache_clear()

if __name__=='__main__':
    for label in sys.argv[1:] or ['tour','detail']:run(label)
