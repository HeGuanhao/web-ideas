"""Register the exact approved pose from the packed portrait scene. No saved changes."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage3 import *
from proof import record
from armature import *
from finish import glance
from gesture import groups_for
import bpy

sc=bpy.context.scene
assert windows(sc)
offmesh(sc)
sc.frame_set(49)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
CACHE.mkdir(exist_ok=True,parents=True)
rig=sc.objects[RIG]
body=matrix_set(rig)
np.save(CACHE/'mat.npy',body)
print('Base',record(sc)['pose'],np.max(abs(body-TRANSFORMS)),flush=True)
frm={}
for i,e in enumerate(BIND[:276]):
    if 19<=i<81:continue
    ob=sc.objects[e['name']]
    g=ob.evaluated_get(dg); q=pos(g)
    np.save(CACHE/f'{i}.npy',q)
    if i<19:
        frm[str(i)]=np.array(g.matrix_world).tolist()
        if i in (0,1,4,5,17):
            v=rest(i)
            delta=(q-TREE[4])@ROT[4]+SPINE[4]-v
            if i!=17:delta-=glance(i)@ROT[4]
            err=length(delta[v[:,2]<50])
            print(i,'portrait→world',err.max().round(5), np.median(err).round(6),'basis',read_matrix(g)[0].round(3))
    assert len(q)==len(rest(i)),(i,len(q),len(rest(i)))
    if i in (108,208,242,0,1): np.save(CACHE/f'{i}_tri.npy',triangles(g))
(CACHE/'frames.json').write_text(json.dumps(frm))
for c in sc.collection.children:
    if not c.name.startswith(('70 ','73 ')):continue
    for ob in c.all_objects:
        if ob.type!='MESH':continue
        g=ob.evaluated_get(dg)
        q=pos(g)
        t=triangles(g)
        loc=q[t]
        active=np.all((loc.max(1)>[319.,-250.,234.])&(loc.min(1)<[504.,315.,525.]),axis=1)
        seat=any(a in ob.name for a in ('Backrest','Cushion','landing'))
        if seat:active[:]=True
        if not active.any():continue
        a,b=np.unique(t[active],return_inverse=True)
        label=ob.name.replace('/','-')
        np.savez(CACHE/('car_'+label+'.npz'),v=q[a],t=b.reshape(-1,3))
        print('trim',ob.name,len(a),q[a].min(0).round(),q[a].max(0).round(),flush=True)
print('Done',flush=True)
