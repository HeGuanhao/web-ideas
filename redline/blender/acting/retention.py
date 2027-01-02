"""Regress deformation transfer against the motion study before retopology.
This is a disposable sampling experiment using the *old* webmesh counts,
never a web export. It does not modify a blend, pose or visible asset.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from beats import *
from gesture import PIVOTS,groups_for
SOURCE=WORK/'probe'
COUNTS={0:73500,108:38400,109:38400,208:39200,242:39200,167:14840}
CHECK=sorted({49,61,85,88,89,91,101,106,115,131,155,160,222,230,239,252,*dict(notes())})

def capture(sc):
    import bpy
    from proof import record
    SOURCE.mkdir(exist_ok=True,parents=True)
    offmesh(sc)
    anchor=np.load(ACT/'B2-motion.npz',allow_pickle=False)
    sc.frame_set(49)
    assert record(sc)['pose']==str(anchor['frame49_signature'])
    dg=bpy.context.evaluated_depsgraph_get()
    for f in CHECK:
        sc.frame_set(f);bpy.context.view_layer.update()
        for i in COUNTS:
            ob=sc.objects[BIND[i]['name']].evaluated_get(dg)
            xyz=pos(ob)
            if f==49:
                assert length(xyz-seat_reference(i,sc)).max()<.008
                np.save(SOURCE/f'tri-{i}.npy',triangles(ob))
            np.save(SOURCE/f'{i}-{f}.npy',xyz.astype('f'))
        print('Probe',f,flush=True)

def map_points(query,mesh,tri):
    import point_cloud_utils as pc
    distance,ids,bc=pc.closest_points_on_mesh(np.ascontiguousarray(query,dtype='d'),mesh,tri)
    if not np.isfinite(bc).all() or abs(bc).max()>1.01:raise ValueError('Damaged projection')
    return tri[ids],bc

def evaluate(mapping,points):
    tri,w=mapping
    return np.einsum('ij,ijk->ik',w,points[tri])

def stations(index):
    with np.load(ACT/'B2-motion.npz',allow_pickle=False) as ref:
        j=list(ref['components']).index(index)
        lo,hi=ref['starts'][j:j+2]
        return ref['point_index'][lo:hi]

def section(i,hi):
    entry=load(BIND[i])
    result={'all':np.arange(len(hi))}
    if i==0:
        for tag in ('Lid margin','Lip mask','Jaw shade','Tear trough'):
            result[tag]=np.flatnonzero(entry[tag]>.2)
    if i in [108,109]:
        for tag in ('Sleeve','Armscye'):
            result[tag]=np.flatnonzero(entry['group_'+tag]>.5)
    if i==208:
        group,arc=groups_for(BIND[i])
        piv=np.take(PIVOTS[:,:,2],np.maximum(0,group),axis=0)
        result['knuckles']=np.flatnonzero((group>=0)&(np.min(abs(arc[:,None]-piv),1)<3.))
        result['distal']=np.flatnonzero((group>=0)&(arc>piv[:,2]))
    if i==242:result['grip']=np.flatnonzero(entry['p'][:,2]>825.)
    return result

def statistics(a):
    return [round(float(x),5) for x in np.percentile(a,[50,95,99,100])]

def sample(i):
    import fast_simplification as fs
    import point_cloud_utils as pc
    point=lambda f:np.load(SOURCE/f'{i}-{f}.npy').astype('d')
    hi=point(49)
    tri=np.load(SOURCE/f'tri-{i}.npy').astype('i')
    low,faces=fs.simplify(hi.copy(),tri.copy(),target_count=COUNTS[i],agg=5.4)
    faces=np.array(faces,dtype='i',order='C')
    # Pin the base carrier ON the B2 surface and give it perfect, direct access
    # to evaluated high-mesh displacements. Any runtime approximations come later.
    to_low=map_points(low,hi,tri)
    carrier=evaluate(to_low,hi)
    back=map_points(hi,carrier,faces)
    recovered=evaluate(back,carrier)
    baseline=length(recovered-hi)
    parts=section(i,hi)
    peak=baseline.copy()
    tracking=np.zeros_like(peak)
    indices=stations(i)
    results={}
    if i==208:panel=np.load(next(CACHE.glob('car_*Obs*.npz')))
    for f in CHECK:
        ref=point(f)
        moved=evaluate(to_low,ref)
        approx=evaluate(back,moved)
        err=length(approx-ref)
        drift=length((approx-recovered)-(ref-hi))
        peak=np.maximum(peak,err)
        tracking=np.maximum(tracking,drift)
        report=dict(sparse_point_error=statistics(err[indices]),displacement_error=statistics(drift))
        if i==208 and f in dict(notes()):
            trial=moved[moved[:,2]>385.]
            d,k,b=pc.closest_points_on_mesh(np.ascontiguousarray(trial),panel['v'],panel['t'])
            p=evaluate((panel['t'][k],b),panel['v'])
            report['trial_tip_to_paint_mm']=round(float(np.min(d*np.sign(trial[:,0]-p[:,0]))),5)
        if i==0 and f in (89,131,202):
            # Saved only in scratch to inspect occlusion in the same head frame.
            np.savez(SOURCE/f'lid-{f}.npz',positions=moved,faces=faces)
        results[str(f)]=report
    stats={}
    for name,ids in parts.items():
        stats[name]=dict(n=len(ids),static=statistics(baseline[ids]),total=statistics(peak[ids]),motion=statistics(tracking[ids]))
    record=dict(name=BIND[i]['name'],source=len(tri),trial=len(faces),regions=stats,frames=results)
    print(i,len(tri),len(faces),'total',stats['all']['total'],'motion',stats['all']['motion'],flush=True)
    (SOURCE/f'read-{i}.json').write_text(json.dumps(record,ensure_ascii=False),encoding='utf8')
    return record

def exercise():
    report=dict(scope='Offline projection and deformation stress test. Not a retopologized model or web benchmark.',
                units='mm',columns=['median','p95','p99','max'],reference=49,frames=CHECK,parts={})
    for i in COUNTS:report['parts'][str(i)]=sample(i)
    (SOURCE/'transfer.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')

if __name__=='__main__':
    if 'bpy' in sys.modules:
        import bpy
        capture(bpy.context.scene)
    else:exercise()
