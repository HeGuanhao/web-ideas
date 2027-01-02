"""Native deformed-mesh tests. Run on a freshly reopened .blend without saving.
--quick inspects representative frames. --strict fails on body/car collisions.
Without --quick test all authored key times, including the fractional poses.
"""
from pathlib import Path
import bpy,sys,math,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from reference import load,entries,TMP,bounds
from quality import make,carmesh
from skeleton import RIG,evaluate,AXIS,BASE
import limbs
from acting import score,breathe,shoulder

def setup(ids):
    sc=bpy.context.scene
    points={}
    for i,e in enumerate(entries()):
        ob=sc.objects[e['name']]
        if i not in ids:
            ob.hide_viewport=True
            continue
        ob.hide_viewport=False
        for m in ob.modifiers:
            if m.type in ('SUBSURF','SOLIDIFY','BEVEL','WEIGHTED_NORMAL'):m.show_viewport=False
        p=np.load(TMP/'posed'/(e['key']+'.npy')).astype(float)
        points[i]=ob,p,load(e).get('tri')
    return points

def live(parts,graph):
    q={}
    for n,(ob,p,t) in parts.items():
        g=ob.evaluated_get(graph)
        data=g.data.attributes['position'].data
        assert len(data)==len(p),(n,len(p),len(data))
        xyz=np.empty((len(p),3),'f')
        data.foreach_get('vector',xyz.ravel())
        m=np.array(g.matrix_world)
        q[n]=((xyz@m[:3,:3].T+m[:3,3])*1000.-BASE)*AXIS
    return q

def sample_check(q,refs,frame,lean,pose):
    worst={}
    for i,x in q.items():
        if i==208:continue
        ob,p,t=refs[i]
        k=entries()[i]['group']
        # A deterministic sample of every component including cuffs,
        # soles and thread curves. Compare to unquantized panel skinning.
        skip=max(1,len(x)//710)
        p=p[::skip]
        indices,w=limbs.bind(p,k)
        local=p.copy()
        if k==8:
            rib=shoulder(p)
            local+=(lean*rib[0][1]+lean*lean*rib[1][1]+breathe(frame)*rib[2][1])*(1.-w.sum(1))[:,None]
        R,b=limbs.transforms(pose)
        target=local.copy()
        for j in (0,1):
            dest=(R[indices,j]@local[...,None])[...,0]+b[indices,j]
            target+=w[:,j,None]*(dest-local)
        diff=np.linalg.norm(x[::skip]-target,axis=1)
        worst[i]=diff.max()
    return worst

def cut(q,t,eligible):
    tgt=t[eligible[t].any(axis=1)]
    if not len(tgt):return None
    ids,w=np.unique(tgt.ravel(),return_inverse=True)
    return make(q[ids],w.reshape(-1,3)),tgt

def pass_through(quick=False,strict=False):
    sc=bpy.context.scene
    keys=score(sc['pose yaw'],sc['pose pitch'])
    if quick:
        select=[1,25,56,68,82,88,104,120,145,174,195,214,250,270]
        keys=[min(keys,key=lambda x:abs(x[0]-v)) for v in select]
    parts=setup([108,109,110,111,113,117,119,120,123,124,126,130,132,133,167,208,242,296,318])
    car=[]
    for label,p,t in carmesh(depth=-453.):
        x,d,h=p.T
        group=cut(p,t,(x>-335.)&(x<612.)&(d>-452.)&(d<863.)&(h>45.)&(h<906.))
        if group:car.append((label,group[0]))
    failures=set()
    stretches=[];support=[];hinges=[];angular=[]
    allerrors={}
    for index,k in enumerate(keys):
        f=k[0];sc.frame_set(math.floor(f),subframe=f-math.floor(f))
        graph=bpy.context.evaluated_depsgraph_get()
        rig=sc.objects[RIG].evaluated_get(graph)
        actual,R=evaluate(rig)
        pose=limbs.solve(k[4],breathe(f))[0]
        q=live(parts,graph)
        stretches.append(np.abs(limbs.span(np.diff(actual,axis=1))-limbs.span(np.diff(limbs.LINKS,axis=1))).max())
        support.append(np.linalg.norm(actual[:,2:]-limbs.LINKS[:,2:],axis=-1).max())
        hinges.append(np.linalg.norm(actual-pose,axis=-1).max())
        angular.append(limbs.angle(actual))
        if '--motion' not in sys.argv:
            for i,err in sample_check(q,parts,f,k[4],pose).items():
                allerrors[i]=max(err,allerrors.get(i,0.))
        if '--joints' in sys.argv:continue
        # Planted ends covered by the glove action/clearance suite have
        # their own sweep. Check the adjacent sleeves and trouser hems here.
        check_self=index in (0,1,len(keys)//2,len(keys)-1) or '--self' in sys.argv
        for i in (108,109,120,133,167,110,113,123,126):
            p=q[i];t=parts[i][2]
            if t is None:continue
            if i==167 and not check_self:
                t=t[((p[t,2]>575.)|(p[t,1]>170.)).any(1)]
            body=make(p,t)
            def fail(tag,ids):
                if (i,tag) not in failures:
                    print('HIT',f,i,tag,len(ids),bounds(p[t[ids]].mean(1)),flush=True)
                failures.add((i,tag))
            if check_self:
                pairs=np.array([(a,b) for a,b in body.overlap(body) if a<b],int)
                if len(pairs):
                    a,b=pairs.T
                    apart=(t[a,:,None]!=t[b,None,:]).all(axis=(1,2))
                    if apart.any():fail('self',a[apart])
            for label,prop in car:
                hit=[a for a,b in body.overlap(prop)]
                if hit:fail(label,hit)
        if index%10==0:print('POSE',index+1,'/',len(keys),'frame',round(f,2),flush=True)
    print('LINKS',len(keys),'stretch %.6f support %.6f hinge %.6f mm'%(max(stretches),max(support),max(hinges)))
    print('FLEXION',np.column_stack([np.min(angular,axis=0),np.max(angular,axis=0)]).round(3).tolist())
    print('MESH',[(i,round(float(e),4)) for i,e in allerrors.items()])
    print('SWEEP',len(failures),'colliding pairs',flush=True)
    if strict:
        assert max(stretches)<.002 and max(support)<.05 and max(hinges)<.06
        assert max(allerrors.values(),default=0.)<.06
        assert not failures,failures

if __name__=='__main__':pass_through('--quick' in sys.argv,'--strict' in sys.argv)
