"""Direct geometry checks on the low cage. No images, camera occluders or eyelash masks."""
from retarget import *
from functools import lru_cache
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from retention import section, statistics, map_points, evaluate, CHECK
import point_cloud_utils as pc

M=np.load(RIGID)['relative']
class Piece:
    def __init__(self,i):
        self.i=i
        self.d=d=cage(i);self.keys=morph(i)
        self.w=dense(self.keys['ids'],self.keys['mass'])
        self.t=d['t'];self.p=d['p'].astype('d')
    def at(self,f):
        k=f-FIRST if f!=49 else REF
        p=self.p
        if 'rates' in self.keys:
            p=p+np.tensordot(self.keys['rates'][k],self.keys['shape'],1)
        a=skin_at(M[k],self.w)
        return (a[:,:,:3]@p[...,None])[...,0]+a[:,:,3]
@lru_cache(None)
def piece(i):return Piece(i)

def rays(p,t,origin,directions):
    scene=rtcore_scene.EmbreeScene()
    mesh=TriangleMesh(scene,p.astype('f'),t.astype('i'))
    return scene.run(origin.astype('f'),directions.astype('f'),query='DISTANCE')
def optical(f,get=piece):
    frame=np.load(WORK/'window-track.npy')[f-FIRST,4]
    def hit(i):
        obj=get(i);p=(obj.at(f)-frame[:3,3])@frame[:3,:3]
        u,h=np.meshgrid(np.arange(15.125,46.,.25),np.arange(9.125,21.,.25))
        origins=np.vstack([np.column_stack([sg*u.ravel(),np.full(u.size,127.),h.ravel()]) for sg in (-1.,1.)])
        return rays(p,obj.t,origins,np.tile([0.,-1.,0.],(len(origins),1))).reshape(2,-1),u.ravel()
    face,u=hit(0)
    out=[]
    for j,i in enumerate((1,8)):
        globe=hit(i)[0][j];wet=hit(i+2)[0][j]
        visible=np.minimum(globe,wet)<face[j]-.004
        out.append([int(visible.sum()),int((visible&((u<18)|(u>42))).sum())])
    return out
def surface(i):
    obj=piece(i)
    hi=raw(i)['p'].astype(float)
    parts=section(i,hi)
    anchor=map_points(hi,obj.p,obj.t)
    p0=evaluate(anchor,obj.p)
    base=length(p0-hi)
    peak=base.copy();drift=np.zeros(len(base))
    included=0.
    for f in CHECK:
        p=obj.at(f)
        q=evaluate(anchor,p)
        ref=np.load(WORK/f'probe/{i}-{f}.npy').astype(float)
        peak=np.maximum(peak,length(q-ref))
        drift=np.maximum(drift,length((q-p0)-(ref-hi)))
        included=max(included,length(p-ref[obj.d['j']]).max())
    stats={}
    for name,ids in parts.items():
        stats[name]=dict(n=len(ids),static=statistics(base[ids]),total=statistics(peak[ids]),motion=statistics(drift[ids]))
    return dict(triangles=len(obj.t),source_vertex_peak_mm=round(float(included),6),regions=stats)

def contact(get=piece,door=None,frames=None):
    if door is None:
        d=np.load(next(CACHE.glob('car_*Obs*.npz')))
        door=d['v'],d['t']
    V,T=door
    obj=get(208)
    from gesture import groups_for
    ids,arc=groups_for(BIND[208])
    group=ids[obj.d['j']]
    result={}
    for f in frames if frames is not None else dict(notes()):
        v=obj.at(f)
        m=(v[:,2]>376)&(group>=0)
        trial=np.ascontiguousarray(v[m],dtype='d')
        d,k,b=pc.closest_points_on_mesh(trial,np.ascontiguousarray(V,dtype='d'),T.astype('i'))
        p=evaluate((T[k],b),V)
        clearance=d*np.sign(trial[:,0]-p[:,0])
        result[f]=[round(float(clearance[group[m]==i].min()),5) for i in range(4)]
    return result
if __name__=='__main__':
    result=dict(frames=CHECK,units='mm',columns=['median','p95','p99','max'],low={},eyes={},touch=contact())
    log(result['touch'])
    for f in (61,87,88,89,90,91,131,201,202,203,252):
        result['eyes'][f]=optical(f)
        log('rays',f,result['eyes'][f])
    for i in (0,108,109,208,242,167):
        summary=surface(i)
        log(i,summary['source_vertex_peak_mm'],[(r,v['total'][1:]) for r,v in summary['regions'].items()])
        result['low'][i]=summary
    write(RT/'surface-check.json',result,True)
