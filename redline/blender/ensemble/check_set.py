"""Audit a reopened high master without any fitting caches or external Python modules."""
import bpy,numpy as np,sys,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gallery import ANGLES
from orbit import record,state

def tree(obj,dg):
    g=obj.evaluated_get(dg)
    v=np.zeros(len(g.data.vertices)*3,dtype='f')
    g.data.vertices.foreach_get('co',v)
    mat=np.array(g.matrix_world)
    v=v.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
    g.data.calc_loop_triangles()
    t=np.zeros(len(g.data.loop_triangles)*3,dtype='i')
    g.data.loop_triangles.foreach_get('vertices',t)
    return BVHTree.FromPolygons(v.tolist(),t.reshape(-1,3).tolist(),all_triangles=True)
def main():
    source=Path(bpy.data.filepath)
    s=bpy.context.scene
    assert s.frame_current==131
    assert not any(img.source=='FILE' and img.users and not img.packed_file for img in bpy.data.images)
    assert not any(lib.users_id for lib in bpy.data.libraries)
    assert s.camera.name=='Orbit 030'
    people='B  /  Standing rig' in s.objects
    assert people==(source.name=='driver-v2-b2-roadster.blend')
    if not people:
        assert not bpy.data.armatures and not any(o.name.startswith('Glove') and o.type=='MESH' for o in s.objects)
    digest=s.get('pose_digest',None)
    placement=state(s)
    for part in ['Orbit','Driver']:
        for angle in ANGLES:
            cam=s.objects[f'{part} {angle:03d}'];s.camera=cam
            assert cam['azimuth']==angle
            bpy.context.view_layer.update()
            assert state(s)==placement
            if people:assert record(s)['pose']==digest
    wheels=[c for c in s.collection.children if c.name.startswith('80 ')]
    assert len(wheels)==4 and all(len(c.objects)==6 for c in wheels)
    assert sum(o.name.startswith('Buck • pedals') for o in s.objects)>=5
    assert sum(o.name.endswith('Walnut • handwheel') for o in s.objects)==1
    assert sum(o.name.startswith('Buck • Leather landing') for o in s.objects)==1
    assert sum(o.name.endswith('Windscreen') for o in s.objects)>=1
    result={'filename':source.name,'bytes':source.stat().st_size,'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'application':bpy.app.version_string,'frame':131,'pose':digest,'orbitalAngles':list(ANGLES),
            'objects':len(s.objects),'meshObjects':sum(o.type=='MESH' for o in s.objects),
            'images':sorted(i.name for i in bpy.data.images if i.packed_file and i.users),
            'meshTransforms':placement,'wheels':len(wheels)}
    if people:
        dg=bpy.context.evaluated_depsgraph_get()
        p=[o for o in s.objects if o.name.startswith(('Trousers   /   continuous fork','Loafer   /   sculpted last',
            'Loafer   /   flexible outsole','Shell   /   sewn jacket','Glove   /   continuous glove'))]
        car=[o for o in s.objects if o.type=='MESH' and o.name.startswith(('Dash ','Doors ','Floor ','Tunnel ','Instruments '))]
        refs={x.name:tree(x,dg) for x in car}
        assert len(p)>=9 and len(car)>=48
        result['interfaceMeshes']=[x.name for x in p]
        result['interiorMeshes']=len(refs)
        hits=[]
        for item in p:
            body=tree(item,dg)
            for key,other in refs.items():
                pairs=other.overlap(body)
                if pairs:hits.append([key,item.name,len(pairs)])
        result['interiorIntersections']=hits
        print('INTERIOR',len(p),len(refs),hits,flush=True)
        assert not hits
    result['status']='review'
    out=Path(sys.argv[-1])/(source.stem+'.json')
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8')
    print('VERIFIED',out.name,result['objects'],placement[:12],flush=True)
if __name__=='__main__':main()
