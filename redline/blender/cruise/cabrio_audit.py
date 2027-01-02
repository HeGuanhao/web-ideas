"""Validate the studio crop separately from the working mechanical buck.
Load this script in a factory scene to inspect new geometry cheaply, or
in the saved portrait .blend to check the fully evaluated driver as well.
"""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cabrio import install,coat,record
from armature import *
from contact import scene_mesh
from quality import make

def test(scene,folder):
    native=RIG in scene.objects
    if not native:
        coat('Oxblood • pleated',(.1,.02,.02))
        coat('Veneer',(.1,.02,.02))
        scene.collection.children.link(bpy.data.collections.new('70  /  mount'))
        col=install(scene,folder)
    else:
        scene.frame_set(SEATED)
        col=next(c for c in scene.collection.children if c.name.startswith('73 '))
        assert record(scene)['pose']==json.loads((folder.parent/'film'/'door.json').read_text())['pose']
        assert not [i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file]
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    actors=[]
    for i in (0,81,108,109,110,113,120,123,126,133,167,208,242,276,298):
        if native:
            q,f,tree=scene_mesh(scene.objects[BIND[i]['name']],dg)
        else:
            q=np.load(OUT/'panels'/(str(i)+'.npy'))
            f=load(BIND[i])['tri'].astype('i')
            tree=make(q,f)
        actors.append((i,q,f,tree,q.min(0),q.max(0)))
    hits=[];minimum=1000.;nearest=None;count=0
    for ob in col.objects:
        other=ob.evaluated_get(dg)
        m=other.to_mesh()
        mat=np.array(other.matrix_world)
        v=np.empty((len(m.vertices),3),'f')
        m.vertices.foreach_get('co',v.ravel())
        v=local(v@mat[:3,:3].T+mat[:3,3])
        m.calc_loop_triangles()
        f=np.empty((len(m.loop_triangles),3),'i')
        m.loop_triangles.foreach_get('vertices',f.ravel())
        other.to_mesh_clear()
        tree=make(v,f)
        for i,p,t,ref,a,b in actors:
            count+=1
            if ((a>v.max(0)+4.)|(b<v.min(0)-4.)).any():continue
            pairs=ref.overlap(tree)
            if pairs:
                info=(ob.name,i,len(pairs),bounds(p[t[np.asarray(pairs)[:,0]]].mean(1)))
                print('INTERSECTION',info,flush=True)
                hits.append(info)
            if i==208:
                local_dist=min(tree.find_nearest(pt)[3] for pt in p)
                if local_dist<minimum:minimum=local_dist;nearest=ob.name
    print('Hand to additional trim',nearest,minimum,'mm',flush=True)
    summary={'native':native,'tested_pairs':count,'intersections':hits,'glove_to_trim_mm':minimum,'nearest':nearest}
    if native:(folder.parent/'audit'/'portrait.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
    assert not hits,hits
    print('Passed',count,'actor vs foreground pairs',flush=True)
if __name__=='__main__':test(bpy.context.scene,Path(sys.argv[-1]).resolve())
