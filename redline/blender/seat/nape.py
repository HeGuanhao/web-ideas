"""Use the dependency graph, including its dual quaternion neck and garment nodes.
Run in a fresh Blender process with a saved seated scene. Never saves the file.
"""
import bpy, numpy as np, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from quality import make
from reference import entries,load,bounds
def main():
    sc=bpy.context.scene
    data=entries()
    parts=[0,81,93,94]
    items=[]
    for i in parts:
        e=data[i]
        o=sc.objects[e['name']]
        for m in o.modifiers:
            if m.type in ('SUBSURF','SOLIDIFY','BEVEL'):m.show_viewport=False
        raw=load(e)
        items.append((i,o,raw['tri'],len(raw['p'])))
    ctrl=next(o for o in sc.objects if o.name.startswith('Look  /'))
    def evaluate(i,o,t,n):
        a=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        assert len(a.data.vertices)==n,(o.name,len(a.data.vertices),n)
        v=np.empty((n,3),'f')
        a.data.vertices.foreach_get('co',v.ravel())
        m=np.asarray(a.matrix_world)
        p=(1000.*(v@m[:3,:3].T+m[:3,3])+[322,418,-1145])*[-1,1,-1]
        tri=t[((p[t,2]>22.)&(p[t,2]<179.)).any(1)]
        ids,k=np.unique(tri.ravel(),return_inverse=True)
        q=p[ids]
        return q,ids[k.reshape(-1,3)],make(q,k.reshape(-1,3)),p
    tests=[1,25,55,62,67,70,78,82,97,110,117,175,193,205,220]
    failures=0
    for f in tests:
        sc.frame_set(f)
        ac=evaluate(*items[0])
        for val in items[1:]:
            a=evaluate(*val)
            collisions=a[2].overlap(ac[2])
            if collisions:
                x=[k for k,b in collisions]
                loc=a[3][a[1][x]].mean(1)
                print('overlap',f,val[0],len(x),bounds(loc),flush=True)
                failures+=1
        if f in (1,25,62,82,193):
            print('orient',f,np.round(np.rad2deg(ctrl.rotation_euler[:]),2),flush=True)
    print('NAPE',len(tests),'views in',sc.name,'intersections',failures)
    if '--strict' in sys.argv:assert failures==0
if __name__=='__main__':main()
