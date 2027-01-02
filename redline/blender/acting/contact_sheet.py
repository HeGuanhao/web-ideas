"""Check changing clothing and articulation interfaces after reopening the motion take."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage3 import *
from beats import *
from armature import *
from quality import make
from proof import record

def bounds_of(q):
    return [list(a.round(2)) for a in (q.min(0),q.max(0))]
def surface(sc,dg,i):
    g=sc.objects[BIND[i]['name']].evaluated_get(dg)
    q=pos(g)
    return q,triangles(g)
def section(q,t):
    i,f=np.unique(t,return_inverse=True)
    return make(q[i],f.reshape(-1,3))
def summarize(sc,mode):
    offmesh(sc)
    sc.frame_set(49);bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    frames={'trial':[49,61,80,99,107,112,123,131,145,161,165,180,207,224,235,246],
            'span':[49,*range(FIRST,LAST+1,4),*dict(notes())],
            'all':[49,*range(FIRST,LAST+1)]}[mode]
    trim=[110,113,123,126,116,129]
    anchors=[81,93,94,108,109,133,209]
    data={}
    for i in (0,208,*anchors,*trim):
        q,t=surface(sc,dg,i)
        p=rest(i)
        if i==0:t=t[(p[t,2]>74.).all(1)]
        if i==208:t=t[(p[t,2]<833.).all(1)]
        data[i]=t
    report=[]
    if 'neck revision' in sc:
        ids=np.load(WORK/'neckB/fairing.npz')['ids']
        region=np.isin(data[0],ids).any(1)
        sheet=data[0][region]
        basis=None
        center=rest(0)[ids]
        front=ids[(np.abs(center[:,0])<24.)&(center[:,2]>125.)&(center[:,2]<205.)]
    else:ids=None
    for f in frames:
        sc.frame_set(f);bpy.context.view_layer.update()
        points={i:pos(sc.objects[BIND[i]['name']].evaluated_get(dg)) for i in data}
        test={i:section(points[i],data[i]) for i in (0,208,*anchors)}
        log={'f':f}
        for i,j in ((0,81),(0,93),(0,94),(0,108),(0,109),(208,133),(133,209)):
            contacts=test[i].overlap(test[j])
            log[f'{i}~{j}']=len(contacts)
            if contacts and f in (49,61,168):
                hit=points[i][data[i][np.array(contacts)[:,0]]]
                print(f,i,j,len(contacts),bounds_of(hit.reshape(-1,3)),flush=True)
        if ids is not None:
            # A fold may self-intersect without reaching the collar.
            # Omit only triangles sharing a vertex; retain opposite sides.
            local=section(points[0],sheet)
            duplicates=local.overlap(local)
            log['neckSelf']=sum(1 for a,b in duplicates if a<b and
                                not set(sheet[a]).intersection(sheet[b]))
            assert log['neckSelf']==0,(f,log['neckSelf'])
            for j in [81,93,94]:
                log['neckGap'+str(j)]=round(min(test[j].find_nearest(z)[3] for z in points[0][front]),5)
            if f==49:basis=points[0][ids].copy()
            if f==STILL:assert length(basis-points[0][ids]).max()<.005
        for j in trim:
            i=108 if j>=123 else 109
            p=points[j]
            r=[test[i].find_nearest(x) for x in p]
            d=np.array([v[3] for v in r])
            if f==49:pass
            log['offset'+str(j)]=[float(x) for x in np.round([np.median(d),np.percentile(d,99),d.max()],4)]
        report.append(log)
    (WORK/('interfaces-'+mode+'.json')).write_text(json.dumps(report,indent=2))
    for k in report[0]:
        a=np.array([s[k] for s in report])
        print(k,a[0],a.min(0),a.max(0))
if __name__=='__main__':summarize(bpy.context.scene,sys.argv[-1])
