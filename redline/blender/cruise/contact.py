"""Broad and narrow contact checks in millimetres, using actual triangles."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bindings import *
from test_fit import read
from quality import make
import bpy,json
from buck import setup
def scene_mesh(obj,dg):
    g=obj.evaluated_get(dg)
    m=np.array(g.matrix_world)
    p=np.empty((len(g.data.vertices),3),'f')
    g.data.vertices.foreach_get('co',p.ravel())
    q=local(p@m[:3,:3].T+m[:3,3])
    g.data.calc_loop_triangles()
    t=np.empty((len(g.data.loop_triangles),3),'i')
    g.data.loop_triangles.foreach_get('vertices',t.ravel())
    return q,t,make(q,t)
def measure(sc,co,final=False):
    dg=bpy.context.evaluated_depsgraph_get()
    stand={}
    review=dict(intersections=[],distances={},tested=[],units='mm',method='closest surface from actor vertices / triangle BVH')
    for o in co.all_objects:
        if o.type!='MESH':continue
        q,t,tr=scene_mesh(o,dg)
        stand[o.name]=tr,q.min(0),q.max(0)
    for i in (0,81,97,103,108,109,120,133,167,208,242,276,293,296,298,315,318):
        if final:q,t,tr=scene_mesh(sc.objects[BIND[i]['name']],dg)
        else:
            q=read(i);t=load(BIND[i])['tri'];tr=make(q,t)
        review['tested'].append(BIND[i]['name'])
        contacts={}
        lo=q.min(0);hi=q.max(0)
        for name,(tree,a,b) in stand.items():
            radius=200. if ('Walnut' in name and i==167) else 20.
            if np.any(lo>b+radius) or np.any(hi<a-radius):continue
            hits=tr.overlap(tree)
            if hits:
                bad=np.asarray(hits)[:,0]
                print('HIT',i,name,len(bad),bounds(q[t[bad]].mean(1)),flush=True)
                review['intersections'].append([i,name,len(bad)])
            if not any(k in name for k in ['pedals','landing','Cushion','Backrest','Walnut','Heel mat']):continue
            pts=q[np.all((q>=a-radius)&(q<=b+radius),axis=1)]
            if len(pts):
                seg=pts
                d=np.array([tree.find_nearest(v)[3] for v in seg])
                ix=d.argmin()
                contacts[name]=(d[ix],seg[ix])
        if contacts:
            review['distances'][str(i)]={k:round(float(v[0]),5) for k,v in contacts.items()}
            best=sorted(contacts.items(),key=lambda a:a[1][0])[:3 if i in (108,109,167) else 1]
            print('GAP',i,[(k[7:27],round(v[0].item(),3),v[1].round(1).tolist()) for k,v in best],flush=True)
    return review

if __name__=='__main__':
    sc=bpy.context.scene
    if '--final' in sys.argv:
        sc.frame_set(49)
        col=next(c for c in sc.collection.children if c.name.startswith('70 '))
    else:
        col=setup(sc)
    bpy.context.view_layer.update()
    review=measure(sc,col,'--final' in sys.argv)
    if '--audit' in sys.argv:
        dest=Path(sys.argv[sys.argv.index('--audit')+1])
        dest.mkdir(parents=True,exist_ok=True)
        (dest/'contact.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
        assert not review['intersections'],review['intersections']
