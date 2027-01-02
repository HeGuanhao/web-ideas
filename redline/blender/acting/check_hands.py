"""Cross-check the four contacts against the reopened B2 window set."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage3 import *
from beats import *
from gesture import groups_for,PIVOTS
from quality import make
import bpy
from armature import RIG,matrix_set

def narrow(q,t,keep):
    idx,faces=np.unique(t[keep],return_inverse=True)
    return make(q[idx],faces.reshape(-1,3))

def painted(sc,mode):
    offmesh(sc)
    sc.frame_set(FIRST)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    objs={i:sc.objects[BIND[i]['name']] for i in (108,109,133,208,242)}
    def mesh(o):return o.evaluated_get(dg)
    tri={k:triangles(mesh(o)) for k,o in objs.items()}
    trees={}
    for ob in sc.objects:
        if any(k in ob.name for k in ('Leather landing','Obsidian coachwork','Walnut • handwheel','Buck • Backrest')):
            if ob.type!='MESH':continue
            if 'Backrest' in ob.name and not ob.name.endswith('Backrest'):continue
            g=mesh(ob)
            q=pos(g)
            trees[ob.name.rsplit(' • ',1)[-1]]=make(q,triangles(g))
    print(list(trees.keys()),flush=True)
    hand=tri[208]
    ids,s=groups_for(BIND[208])
    sets=[(ids==i)&(s>PIVOTS[i,2,2]+1.) for i in range(4)]
    faces=[((ids[hand]==i)&(s[hand]>892.)).all(1) for i in range(4)]
    # Test the moving fingers against each other and each surface.
    logs=[]
    indices=range(FIRST,LAST+1) if mode=='all' else sorted({61,72,93,110,120,131,145,150,155,178,201,220,227,242,253}|{v for f,j in notes() for v in [f,f-3,f+1]})
    for f in indices:
        sc.frame_set(f);bpy.context.view_layer.update()
        log=dict(frame=f)
        q=pos(mesh(objs[208]))
        def dist(t,q):
            return round(min(t.find_nearest(p)[3] for p in q),5)
        paint=trees['Obsidian coachwork']
        log['tips']=[dist(paint,q[a]) for a in sets]
        a=q[(q[:,0]<379.)&(q[:,2]>349.)&(q[:,1]<179.)]
        log['wrist']=dist(trees['Leather landing'],a)
        probe=narrow(q,hand,(q[hand,2]>346.).any(1))
        log['cut']=len(paint.overlap(probe))+len(trees['Leather landing'].overlap(probe))
        finger=[narrow(q,hand,a) for a in faces]
        log['between']=[len(r.overlap(t)) for i,r in enumerate(finger) for t in finger[i+1:]]
        for i in [108,109]:
            r=pos(mesh(objs[i]))
            if i==108:
                edge=(r[:,2]>342.)&(r[:,0]>260.)&(r[:,0]<380.)&(r[:,2]<378.)
                log['elbow']=dist(trees['Leather landing'],r[edge])
                log['cut']+=len(narrow(r,tri[i],edge[tri[i]].any(1)).overlap(trees['Leather landing']))
            seat=(r[:,1]<-266.)&(r[:,2]>-14.)&(r[:,2]<421.)&(abs(r[:,0])<161.)
            log['back'+str(i)]=dist(trees['Backrest'],r[seat])
            log['cut']+=len(narrow(r,tri[i],seat[tri[i]].any(1)).overlap(trees['Backrest']))
        logs.append(log)
        if f in dict(notes()) or (log['cut'] or max(log['between'])) and f%5==0:
            print(f,log,flush=True)
    (WORK/('contacts-'+mode+'.json')).write_text(json.dumps(logs,indent=1))
    print('Bounds',flush=True)
    for k in logs[0]:
        a=np.array([row[k] for row in logs])
        print(k,a.min(0),a.max(0),flush=True)

if __name__=='__main__':painted(bpy.context.scene,sys.argv[-1])
