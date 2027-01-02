"""Audit the *saved* actions, sampled geometry and optical closure.
Run separately on both files. Units are car-space mm, samples before Subdivision.
"""
import sys,hashlib,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage3 import *
from armature import *
from proof import record,project
from knuckles import CENTRES
from inspection import test as reference_test
from quality import make
from beats import *
from gesture import groups_for,PIVOTS

def digest(a,quant=1000.):
    return hashlib.sha256(np.rint(a*quant).astype('<i8').tobytes()).hexdigest()

def eye_rays(sc,dg):
    """A frontal grid over each opening, in the moving head frame.
    Count wet cornea or sclera visible through the lid mesh. The glasses,
    lashes and hair are intentionally ignored so nothing else masks a gap.
    """
    m=matrix_set(sc.objects[RIG])[4]
    def bvh(i):
        g=sc.objects[BIND[i]['name']].evaluated_get(dg)
        p=(pos(g)-m[:3,3])@m[:3,:3]
        t=triangles(g)
        mask=(np.abs(p[:,0])<55.)&(p[:,1]>63.)&(p[:,2]<29.)&(p[:,2]>2.)
        f=t[mask[t].any(1)]
        a,k=np.unique(f,return_inverse=True)
        return make(p[a],k.reshape(-1,3))
    face=bvh(0)
    result=[]
    for j,sg in [(1,-1),(8,1)]:
        globe=bvh(j)
        cornea=bvh(j+2)
        samples=0;edge=0
        for u in np.arange(15.125,46.,.25):
            for h in np.arange(9.125,21.,.25):
                p=(sg*u,127.,h);direction=(0.,-1.,0.)
                a=face.ray_cast(p,direction)[3]
                b=globe.ray_cast(p,direction)[3]
                c=cornea.ray_cast(p,direction)[3]
                if min(b or 1000.,c or 1000.)<(a or 1000.)-.004:
                    samples+=1
                    if u<18 or u>42:edge+=1
        result.append((samples,edge))
    return result

def cut_centres(q,ids,arc,f):
    """MCP is the calibrated pivot. The two distal hinges and tip are
    measured on the evaluated glove in transverse strips. They describe
    the finger shape; they aren't extra bones in the native rig.
    """
    m,off=wrist((f-FIRST)/FPS)
    centers=[]
    for i in range(4):
        keep=ids==i
        row=[m@CENTRES[i,0]+off]
        for z in [*PIVOTS[i,1:,2],arc[keep].max()-1.4]:
            p=q[keep&(abs(arc-z)<2.65)]
            row.append(.5*(p.max(0)+p.min(0)))
        centers.append(row)
    return centers

def digit_projection(sc,curves):
    w=sc.render.resolution_x;h=sc.render.resolution_y
    sc.render.resolution_x=1392;sc.render.resolution_y=960
    shots={}
    for shot in ['ivory','index']:
        cam=sc.objects['Study • '+shot]
        assert abs(cam['aspect']-1.45)<1.e-5
        def uv(p):
            a=project(sc,cam,point(p))
            return [round(a.x,6),round(1.-a.y,6)]
        shots[shot]=[[[uv(p) for p in row] for row in arr] for arr in curves]
    sc.render.resolution_x=w;sc.render.resolution_y=h
    (WORK/'knuckle-guides.json').write_text(json.dumps(shots,separators=(',',':')),encoding='utf8')

def footprint(sc,dg):
    trace=[]
    for i in (0,1,3,5,8,10,11,12,17,18,81,93,94,108,109,110,111,123,124,133,167,208,209,227,242,276,293,298,315):
        g=sc.objects[BIND[i]['name']].evaluated_get(dg)
        q=pos(g)
        assert np.all(np.isfinite(q))
        trace.append(q[::max(1,len(q)//96)])
    return np.vstack(trace)

def base_plate(sc,dg):
    ob=sc.objects['03   /   Door contact · cutaway']
    g=ob.evaluated_get(dg)
    return make(pos(g),triangles(g))

def audit(sc):
    assert sc.render.fps==30 and sc.frame_preview_start==FIRST and sc.frame_preview_end==LAST-1
    assert not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
    assert not bpy.data.libraries
    correction=np.load(WORK/'neckB/fairing.npz') if 'neck revision' in sc else None
    def seated(i,q):
        if i!=0 or correction is None:return q
        expect=q.astype(float,copy=True)
        expect[correction['ids']]+=correction['reference']
        return expect
    report=dict(scene=sc.name,release=sc['release'],source=sc['parent take'],fps=FPS,range=[FIRST,LAST-1],samples=[],eyes={},strike={},neck=sc.get('neck revision','01'),stand=reference_test(sc,True,seated))
    offmesh(sc)
    sc.frame_set(49);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    car=windows(sc)
    if not car:plate=base_plate(sc,dg)
    ids,arc=groups_for(BIND[208])
    b2sample=footprint(sc,dg)
    rig=sc.objects[RIG]
    hero=record(sc)['pose']
    def residual():
        return np.array([local(np.array(sc.objects['Plant  /  '+names(i)[2]].location))-
                         local(np.array(rig.pose.bones[names(i)[2]].head)) for i in range(4)])
    # B2 carries a small fixed IK solver residual at each ankle. Preserve that
    # pose and measure additional drift separately from absolute target error.
    base_residual=residual()
    target_drift=[]
    ref=[pos(sc.objects[BIND[k]['name']].evaluated_get(dg)) for k in [242,293,315]]
    tracks=[]
    goal_errors=[];length_errors=[];rigid=[];centres=[]
    for f in range(FIRST,LAST+1):
        sc.frame_set(f);bpy.context.view_layer.update()
        pose=record(sc)['pose']
        data=np.stack([np.stack([local(np.array(rig.pose.bones[n].head)) for n in names(i)]+[local(np.array(rig.pose.bones[names(i)[-1]].tail))]) for i in range(4)])
        flexion=np.array([angle(p) for p in data])
        assert np.all((flexion>=LIMITS[:,0])&(flexion<=LIMITS[:,1]))
        error=residual()
        goal_errors.append(length(error))
        target_drift.append(length(error-base_residual))
        length_errors.append(abs(length(np.diff(data,axis=1))-length(np.diff(BASE,axis=1))))
        m=matrix_set(rig)
        q=footprint(sc,dg)
        if f==FIRST:start=q.copy()
        if f==STILL:
            report['reference_error_mm']=float(length(q-b2sample).max())
            assert pose==hero
        if f==LAST:report['repeat_error_mm']=float(length(q-start).max())
        if f in (61,85,87,88,89,90,91,93,96,108,131,174,199,200,201,202,203,205,208,211,215,252):
            report['eyes'][f]=eye_rays(sc,dg)
        hand=pos(sc.objects[BIND[208]['name']].evaluated_get(dg))
        if car and f<LAST:centres.append(cut_centres(hand,ids,arc,f))
        if f in dict(notes()):
            i=dict(notes())[f]
            test=hand[(ids==i)&(arc>PIVOTS[i,2,2]+1.)]
            if not car:
                gap=min(plate.find_nearest(point)[3] for point in test)
                report['strike'][f]=round(float(gap),5)
        item=[]
        for i,reg in enumerate([242,293,315]):
            pts=pos(sc.objects[BIND[reg]['name']].evaluated_get(dg))-ref[i]
            if reg==242:
                # The wrist above the glove moves with the forearm. The
                # steering contact belongs to the glove beyond the band.
                pts=pts[rest(242)[:,2]>825.]
            item.append(length(pts).max())
        rigid.append(item)
        report['samples'].append(dict(f=f,bones=pose,surface=digest(q),
                                      flex=np.round(flexion,4).tolist()))
        tracks.append(m)
        if (f-FIRST)%24==0:print('Audit',f,flush=True)
    report['sample_count']=len(q)
    report['rigid_contact_drift_mm']=np.max(rigid,axis=0).round(6).tolist()
    report['goal_error_mm']=np.max(goal_errors,axis=0).round(6).tolist()
    report['baseline_goal_error_mm']=length(base_residual).round(6).tolist()
    report['target_drift_mm']=np.max(target_drift,axis=0).round(6).tolist()
    report['length_error_mm']=float(np.max(length_errors))
    for k in ['reference_error_mm','repeat_error_mm','length_error_mm','goal_error_mm','rigid_contact_drift_mm','strike']:
        print(k,report[k],flush=True)
    print('palpebral rays',[(i,report['eyes'][i]) for i in [89,131,202]],flush=True)
    name='window' if car else 'full'
    (WORK/(name+'-test.json')).write_text(json.dumps(report,ensure_ascii=False,indent=1),encoding='utf8')
    np.save(WORK/(name+'-track.npy'),tracks)
    if car:digit_projection(sc,centres)
    assert report['reference_error_mm']<.02
    assert report['repeat_error_mm']<.02
    assert report['length_error_mm']<.005
    assert max(report['goal_error_mm'])<.06 and max(report['target_drift_mm'])<.02
    assert max(report['target_drift_mm'][2:])<.001
    assert max(report['rigid_contact_drift_mm'])<.025
    if not car:assert max(report['strike'].values())<.3 and min(report['strike'].values())>.04

if __name__=='__main__':audit(bpy.context.scene)
