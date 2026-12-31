"""Check the exported motion envelope on the final subdivision surface."""
import bpy,sys,json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'study')]
from verify import enter,only,build_tree,check_self
import wind,drape

def test_head(frames):
    studio=bpy.data.scenes[0]
    dg=enter(studio)
    glasses=wind.obstacle('04   Acetate')
    motions=json.loads(bpy.data.texts['Motion channels.json'].as_string())
    locks=wind.hair()
    from infill import REFINEMENTS
    assert len(locks)==117+len(REFINEMENTS)
    assert sum(1 for ob in bpy.data.objects if ob.get('motion'))==len(locks)+len(drape.SOURCE)
    issues=set()
    for frame in frames:
        studio.frame_set(frame)
        for ob in locks:
            expected=motions['Breeze']['weights'][frame-1]
            assert np.allclose([b.value for b in ob.data.shape_keys.key_blocks[1:]],expected,atol=1e-6)
            e=ob.evaluated_get(dg)
            bb=np.array(e.bound_box)
            if np.any(bb.min(0)>[.102,.034,.041]) or np.any(bb.max(0)<[-.102,-.123,-.04]): continue
            tube=BVHTree.FromObject(ob,dg,deform=True)
            if tube.overlap(glasses):
                issues.add((ob.name,frame))
                print('COLLISION',frame,ob.name,flush=True)
        if frame%10==0:print('CHECK frame',frame,len(issues),'pairs',flush=True)
    print('CHECK',len(frames),'frames,',len(issues),'hair/frame collisions',flush=True)
    return issues

def test_cloth(frames):
    studio,car,room=list(bpy.data.scenes)[:3]
    enter(car)
    toLocal=car.objects['Driver   /   Torso'].matrix_world.inverted()
    dg=enter(room)
    shells=[]
    for col in (only(car.collection.children,'80   '),only(car.collection.children,'82   ')):
        for ob in col.all_objects:
            if ob.type!='MESH':continue
            matrix=toLocal@ob.matrix_world
            bounds=np.array([matrix@wind_vector for wind_vector in map(Vector,ob.bound_box)])
            if np.any(bounds.min(0)>[.52,.19,-.102]) or np.any(bounds.max(0)<[-.26,-.54,-.547]):continue
            shells.append((ob.name,build_tree(ob.data,matrix)))
    issues=set()
    for frame in frames:
        room.frame_set(frame)
        for name in drape.SOURCE:
            ob=room.objects[name]
            st=BVHTree.FromObject(ob,dg,deform=True)
            mesh=ob.evaluated_get(dg).data
            for other,bvh in shells:
                hits=st.overlap(bvh)
                if hits:
                    pts=np.array([mesh.polygons[a].center for a,b in hits])
                    print('COLLISION',name,frame,'against',other,len(hits),pts.mean(0).round(4),flush=True)
                    issues.add((name,other,frame))
            try:check_self(mesh,st)
            except AssertionError as ex:
                print('COLLISION',name,frame,ex,flush=True)
                issues.add((name,name,frame))
        print('CHECK',frame,'coat and both forearms',len(issues),'issues',flush=True)
    return issues

def load_idle():
    # This runs on an unsaved copy. Replace just the F-curves, then run the
    # exact same contact tests that are used for the impact animation.
    path=HERE.parents[1]/'models'/'breeze.js'
    if 'performance' in sys.argv:path=HERE.parent/'scratch'/'performance'/'breeze.js'
    data=json.loads(path.read_text('utf-8').split('=',1)[1].strip().rstrip(';'))
    n=data['frames']
    motions=bpy.data.texts['Motion channels.json']
    clip=json.loads(motions.as_string())
    for label in ('Breeze','Jersey'):
        tracks=np.array(data[label]).reshape(n,7)
        clip[label]['weights']=tracks.tolist()
        ob=next(o for o in bpy.data.objects if o.get('motion')==label)
        action=ob.data.shape_keys.animation_data.action
        bag=action.layers[0].strips[0].channelbags[0]
        assert len(bag.fcurves)==7
        for fc in bag.fcurves:
            j=next(i for i,name in enumerate(clip[label]['keys']) if name in fc.data_path)
            pts=fc.keyframe_points
            pts.clear();pts.add(n)
            pts.foreach_set('co',np.column_stack([np.arange(1,n+1),tracks[:,j]]).astype('f').ravel())
            for p in pts:p.interpolation='LINEAR'
            fc.update()
    motions.clear();motions.write(json.dumps(clip))
    for sc in list(bpy.data.scenes)[:4]:
        sc.frame_end=n;sc.frame_set(n)
    return n

if __name__=='__main__':
    from mathutils import Vector
    issues=set()
    tests=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    frames=load_idle() if 'idle' in tests else 90
    if 'cloth' not in tests or 'hair' in tests:issues.update(test_head(range(1,frames+1)))
    if 'hair' not in tests or 'cloth' in tests:issues.update(test_cloth(range(1,frames+1)))
    assert not issues,f'{len(issues)} issues'
    print('DONE playback OK')
